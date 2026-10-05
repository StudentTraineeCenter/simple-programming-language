
from dataclasses import dataclass
from enum import Enum, auto

class TokenType(Enum):
    KEYWORD     = auto()
    IDENTIFIER  = auto()
    TYPE        = auto()

    ASSIGN      = auto()
    PLUS        = auto()
    MINUS       = auto()
    STAR        = auto()
    SLASH       = auto()
    PERCENT     = auto()
    DOUBLESLASH = auto()
    GREATER     = auto()
    LESS        = auto()
    GREATEREQUAL= auto()
    LESSEQUAL   = auto()
    EQUAL       = auto()

    INTEGER     = auto()
    STRING      = auto()

    LPAREN      = auto()
    RPAREN      = auto()
    COLON       = auto()
    COMMA       = auto()

    UNKNOWN     = auto()
    EOF         = auto()

OPERATORS = ["=", "+", "-", "*", "/", "%", "//", ">", "<", ">=", "<=", "=="]
SPECIAL_CHARS = OPERATORS + ["(", ")", ",", ":"]
