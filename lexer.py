
from dataclasses import dataclass, field
from error import Error
from token_type import DATA_TYPES, KEYWORDS, OPERATORS, SPECIAL_CHARS, TokenType


@dataclass
class Statement:
    line: str = ""
    tokens: list['Token'] = field(default_factory=list)
    ln: int = 1
    indent: int = 0

    def __bool__(self) -> bool:
        return len(self.tokens) > 0

    def __repr__(self) -> str:
        return f"Statement - ln {self.ln}, indent {self.indent}: {''.join("\n  " + token.__repr__() for token in self.tokens)}\n"
    
    def __getitem__(self, index: int) -> 'Token':
        return self.tokens[index]

@dataclass
class Token:
    type: TokenType
    value: str
    ln: int = 1
    cn: int = 0
    pos: int = 0
    len: int = 0
    line: str = ""

    def __repr__(self):
        if self.value: return f"{self.type.name}({self.value})"
        return f"{self.type.name}"

class Lexer:
    def __init__(self):
        self.text = ""
        self.line = ""
        self.pos = 0
        self.ln = 1
        self.cn = 0
        self.len = 0
        self.is_start = True
        self.indent = 0
        self.tokens = []
        self.lines = []

    @classmethod
    def parse_string(cls, text: str) -> 'Lexer':
        lexer = cls()
        lexer.text = text
        lexer.len = len(text)
        lexer.lines = text.splitlines()
        return lexer

    @classmethod
    def parse_file(cls, file_path: str) -> 'Lexer':
        with open(file_path, "r") as f:
            text = f.read()
        return cls.parse_string(text)

    def tokenize(self) -> list[Statement]:
        statements: list[Statement] = []
        statement: Statement = Statement(line=self.lines[self.ln-1] if self.ln-1 < len(self.lines) else "", ln=self.ln)
        self.indent = 0
        self.is_start = True

        while self.pos < self.len:
            char = self.char()

            if char == "#":
                # Comment, skip to the end of the line
                self.is_start = False
                while self.advance(): pass

            elif char == "\n":
                # New line, create a new statement
                if statement:
                    if self.indent % 2 != 0:
                        raise Error.from_token(f"Invalid indentation at line {statement.ln}", statement.tokens[-1] if statement.tokens else None)
                    statement.indent = self.indent // 2
                    statements.append(statement)
                statement = Statement(ln=self.ln, line=self.lines[self.ln-1] if self.ln-1 < len(self.lines) else "")
                self.advance()
                self.indent = 0
                self.is_start = True

            elif char == " ":
                # Indentation
                if self.is_start:
                    self.indent += 1
                self.advance()

            elif char == "\t":
                if self.is_start:
                    raise Error(
                        "Tabs are not allowed for indentation "
                        "(use 2 spaces for each block level)",
                        self.ln,
                        self.line,
                        self.cn,
                        1,
                    )
                self.is_start = False
                self.advance()

            elif char == "\"":
                # Read a string literal
                self.is_start = False
                statement.tokens.append(self.read_string())

            elif char.isspace():
                # Skip whitespace
                self.is_start = False
                self.advance()

            elif self.is_digit(char):
                # Read a number
                self.is_start = False
                statement.tokens.append(self.read_number())

            elif self.is_letter(char):
                # Read a word
                self.is_start = False
                statement.tokens.append(self.read_word(True))

            elif self.is_special_char(char):
                # Read operator
                self.is_start = False
                statement.tokens.append(self.read_operator())

            else:
                raise Error(
                    f"Unknown character: {char} "
                    "(remove this character or replace it with supported syntax)",
                    self.ln,
                    self.lines[self.ln - 1] if self.ln - 1 < len(self.lines) else "",
                    self.cn,
                    1,
                )

        if statement:
            if self.indent % 2 != 0:
                raise Error(
                    "Invalid indentation "
                    "(indent each block with an even number of spaces, usually 2)",
                    statement.ln,
                    statement.line,
                    0,
                    statement.indent,
                )
            statement.indent = self.indent // 2
            statements.append(statement)

        return statements

    def char(self, d: int = 0) -> str:
        if not (0 <= self.pos + d < self.len): return ""
        return self.text[self.pos + d]

    def advance(self) -> bool:
        self.line += self.char()
        self.pos += 1
        self.cn += 1

        if self.pos >= self.len: return False

        if self.char() == "\n":
            self.ln += 1
            self.cn = 0
            self.line = ""
            return False
        
        return True

    def is_letter(self, char: str) -> bool:
        return char.isalpha() or char == "_"

    def is_operator(self, char: str) -> bool:
        return char in OPERATORS.keys()

    def is_digit(self, char: str) -> bool:
        return bool(char) and char in "0123456789"

    def is_special_char(self, char: str) -> bool:
        return char in SPECIAL_CHARS.keys()

    def read_number(self) -> Token:
        number = ""
        ln, cn, pos = self.ln, self.cn, self.pos

        while self.is_digit(self.char()):
            number += self.char()
            self.advance()

        return Token(type=TokenType.INTEGER, value=number, ln=ln, cn=cn, pos=pos, len=len(number), line=self.line)

    def read_string(self) -> Token:
        string = ""
        ln, cn, pos = self.ln, self.cn, self.pos

        while True:
            if not self.advance():
                raise Error("Unterminated string literal", ln, self.lines[ln-1] if ln-1 < len(self.lines) else "", cn, self.cn - cn)

            char = self.char()

            if char == "\\":
                if not self.advance():
                    raise Error("Unterminated string literal", ln, self.lines[ln-1] if ln-1 < len(self.lines) else "", cn, self.cn - cn)
                escaped_char = self.char()
                escapes = {'"': '"', "\\": "\\", "n": "\n"}
                if escaped_char not in escapes:
                    raise Error(
                        f"Invalid escape sequence \\{escaped_char} "
                        '(use \\\" for a quote, \\\\ for a backslash, or \\n for a new line)',
                        ln,
                        self.lines[ln-1] if ln-1 < len(self.lines) else "",
                        self.cn - 1,
                        2,
                    )
                string += escapes[escaped_char]
            elif char == "\"":
                break
            elif char == "\n":
                raise Error("Unterminated string literal", ln, self.lines[ln-1] if ln-1 < len(self.lines) else "", cn, self.cn - cn)
            else:
                string += char

        self.advance()
        return Token(type=TokenType.STRING, value=string, ln=ln, cn=cn, pos=pos, len=len(string), line=self.lines[ln-1] if ln-1 < len(self.lines) else "")

    def read_word(self, allow_numbers: bool = False) -> Token:
        word = ""
        ln, cn, pos = self.ln, self.cn, self.pos

        while self.is_letter(self.char()) or (allow_numbers and self.is_digit(self.char())):
            word += self.char()
            self.advance()

        if word in KEYWORDS:
            type = KEYWORDS[word]
            value = ""
        elif word in DATA_TYPES:
            type = TokenType.TYPE
            value = word
        else:
            type = TokenType.IDENTIFIER
            value = word
        
        return Token(type=type, value=value, ln=ln, cn=cn, pos=pos, len=len(word), line=self.lines[ln-1] if ln-1 < len(self.lines) else "")

    def read_operator(self) -> Token:
        op = self.char()
        ln, cn, pos = self.ln, self.cn, self.pos
        type = TokenType.UNKNOWN
        self.advance()

        if op == "=":
            if self.char() == "=":
                type = TokenType.EQUAL
                self.advance()
            else:
                type = TokenType.ASSIGN
        elif op == "!":
            if self.char() == "=":
                type = TokenType.NOT_EQUAL
                self.advance()
            else:
                type = TokenType.NOT
        elif op == "&":
            if self.char() == "&":
                type = TokenType.AND
                self.advance()
            else:
                raise Error(
                    f"Unknown operator: {op} "
                    "(use && for and, || for or, // for integer division)",
                    ln,
                    self.lines[ln-1] if ln-1 < len(self.lines) else "",
                    cn,
                    1,
                )
        elif op == "|":
            if self.char() == "|":
                type = TokenType.OR
                self.advance()
            else:
                raise Error(f"Unknown operator: {op} (use || for or)", ln, self.lines[ln-1] if ln-1 < len(self.lines) else "", cn, 1)
        elif op == "+":
            type = TokenType.PLUS
        elif op == "-":
            type = TokenType.MINUS
        elif op == "*":
            type = TokenType.STAR
        elif op == "/":
            if self.char() == "/":
                type = TokenType.DOUBLESLASH
                self.advance()
            else:
                raise Error(f"Unknown operator: {op} (use // for integer division)", ln, self.lines[ln-1] if ln-1 < len(self.lines) else "", cn, 1)
        elif op == "%":
            type = TokenType.PERCENT
        elif op == ">":
            if self.char() == "=":
                type = TokenType.GREATEREQUAL
                self.advance()
            else:
                type = TokenType.GREATER
        elif op == "<":
            type = TokenType.LESS
            if self.char() == "=":
                type = TokenType.LESSEQUAL
                self.advance()
        elif op == "(":
            type = TokenType.LPAREN
        elif op == ")":
            type = TokenType.RPAREN
        elif op == ",":
            type = TokenType.COMMA
        elif op == ":":
            type = TokenType.COLON

        if type == TokenType.UNKNOWN:
            raise Error(f"Unknown operator: {op}", ln, self.lines[ln-1] if ln-1 < len(self.lines) else "", cn, 1)

        return Token(type=type, value="", ln=ln, cn=cn, pos=pos, len=self.pos-pos, line=self.lines[ln-1] if ln-1 < len(self.lines) else "")
