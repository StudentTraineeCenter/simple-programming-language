
from dataclasses import dataclass, field

from token_type import OPERATORS, SPECIAL_CHARS, TokenType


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

    @classmethod
    def parse_string(cls, text: str) -> 'Lexer':
        lexer = cls()
        lexer.text = text
        lexer.len = len(text)
        return lexer

    @classmethod
    def parse_file(cls, file_path: str) -> 'Lexer':
        with open(file_path, "r") as f:
            text = f.read()
        return cls.parse_string(text)

    def tokenize(self) -> list[Statement]:
        statements: list[Statement] = []
        statement: Statement = Statement()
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
                        raise Exception(f"Invalid indentation at line {statement.ln}")
                    statement.indent = self.indent // 2
                    statements.append(statement)
                statement = Statement(ln=self.ln)
                self.advance()
                self.is_start = True

            elif char == " ":
                # Indentation
                if self.is_start:
                    self.indent += 1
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
                statement.tokens.append(self.read_word())

            elif self.is_special_char(char):
                # Read operator
                self.is_start = False
                statement.tokens.append(self.read_operator())

            else:
                raise Exception(f"Unknown character: {char}")

        if statement:
            if self.indent % 2 != 0:
                raise Exception(f"Invalid indentation at line {statement.ln}")
            statement.indent = self.indent // 2
            statements.append(statement)

        with open("examples/tokens.txt", "w") as f:
            f.write("\n".join(statement.__repr__() for statement in statements))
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
        return char in OPERATORS

    def is_digit(self, char: str) -> bool:
        return char in "0123456789"

    def is_special_char(self, char: str) -> bool:
        return char in SPECIAL_CHARS

    def read_number(self) -> Token:
        number = ""
        ln, cn, pos = self.ln, self.cn, self.pos

        while self.is_digit(self.char()):
            number += self.char()
            self.advance()

        return Token(type=TokenType.INTEGER, value=number, ln=ln, cn=cn, pos=pos, len=len(number))

    def read_string(self) -> Token:
        string = ""
        ln, cn, pos = self.ln, self.cn, self.pos
        escaped = False

        while True:
            if not self.advance():
                raise Exception("Unterminated string literal")

            char = self.char()

            if char == "\\" and not escaped:
                escaped = True
            elif char == "\"" and not escaped:
                break
            elif char == "\n":
                raise Exception("Unterminated string literal")
            else:
                string += char
                escaped = False

        self.advance()
        return Token(type=TokenType.STRING, value=string, ln=ln, cn=cn, pos=pos, len=len(string))

    def read_word(self) -> Token:
        word = ""
        ln, cn, pos = self.ln, self.cn, self.pos

        while self.is_letter(self.char()):
            word += self.char()
            self.advance()

        return Token(type=TokenType.IDENTIFIER, value=word, ln=ln, cn=cn, pos=pos, len=len(word))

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
                type = TokenType.SLASH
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
            raise Exception(f"Unknown operator: {op}")

        return Token(type=type, value="", ln=ln, cn=cn, pos=pos, len=self.pos-pos)
        
                
if __name__ == "__main__":
    print(*Lexer().parse_file("examples/1.jsf").tokenize(), sep="\n")
