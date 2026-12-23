
from dataclasses import dataclass
from enum import Enum, auto

class TokenType(Enum):
    IDENTIFIER  = auto()
    TYPE        = auto()

    IF          = auto()
    ELSE        = auto()
    ELIF        = auto()
    FOR         = auto()
    FROM        = auto()
    TO          = auto()
    WHILE       = auto()
    CONTINUE    = auto()
    BREAK       = auto()

    ASSIGN      = auto()
    PLUS        = auto()
    MINUS       = auto()
    STAR        = auto()
    # SLASH       = auto()
    PERCENT     = auto()
    DOUBLESLASH = auto()
    GREATER     = auto()
    LESS        = auto()
    GREATEREQUAL= auto()
    LESSEQUAL   = auto()
    EQUAL       = auto()
    NOT_EQUAL   = auto()
    NOT         = auto()
    AND         = auto()
    OR          = auto()

    INTEGER     = auto()
    STRING      = auto()

    LPAREN      = auto()
    RPAREN      = auto()
    COLON       = auto()
    COMMA       = auto()

    UNKNOWN     = auto()
    EOF         = auto()

    def __str__(self) -> str:
        return self.name

OPERATORS = {
    "=": TokenType.ASSIGN,
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "%": TokenType.PERCENT,
    "//": TokenType.DOUBLESLASH,
    ">": TokenType.GREATER,
    "<": TokenType.LESS,
    ">=": TokenType.GREATEREQUAL,
    "<=": TokenType.LESSEQUAL,
    "==": TokenType.EQUAL,
    "!=": TokenType.NOT_EQUAL,
    "&&": TokenType.AND,
    "||": TokenType.OR
}

SPECIAL_CHARS = OPERATORS | {"(": TokenType.LPAREN, ")": TokenType.RPAREN, ",": TokenType.COMMA, ":": TokenType.COLON, "/": None, "&": None, "|": None, "!": TokenType.NOT}
DATA_TYPES = ["int", "str", "bool"]
KEYWORDS = {
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "elif": TokenType.ELIF,
    "for": TokenType.FOR,
    "from": TokenType.FROM,
    "to": TokenType.TO,
    "while": TokenType.WHILE,
    "continue": TokenType.CONTINUE,
    "break": TokenType.BREAK,
}

# Highest priority operators split first
OPERATOR_PRIORITY = {
    TokenType.NOT:          0,

    TokenType.STAR:         1,
    # TokenType.SLASH:        1,
    TokenType.PERCENT:      1,
    TokenType.DOUBLESLASH:  1,

    TokenType.PLUS:         2,
    TokenType.MINUS:        2,

    TokenType.GREATER:      3,
    TokenType.LESS:         3,
    TokenType.GREATEREQUAL: 3,
    TokenType.LESSEQUAL:    3,
    TokenType.EQUAL:        3,
    TokenType.NOT_EQUAL:    3,

    TokenType.AND:          4,
    TokenType.OR:           5,
}
