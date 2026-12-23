
from syntax_tree import SyntaxTreeNode


class Error(Exception):
    def __init__(self, message: str, line_n: int, line: str, column: int, length: int):
        super().__init__(message)
        self.message = message
        self.line_n = line_n
        self.line = line
        self.column = column
        self.length = length or 1

    def __str__(self):
        return f"{self.message} (line {self.line_n}):\n{self.line}\n{' ' * (self.column)}{'^' * self.length}"

    @classmethod
    def from_token(cls, message: str, token) -> Exception:
        if token is None:
            return Exception(message)
        return cls(message, token.ln, token.line, token.cn, token.len)

    @classmethod
    def from_node(cls, message: str, node: SyntaxTreeNode, line: str) -> "Error":
        return cls(message, node.line_n, line, node.column, node.length)

class ContinueError(Exception):
    pass

class BreakError(Exception):
    pass
