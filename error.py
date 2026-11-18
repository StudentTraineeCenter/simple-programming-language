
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

class ContinueError(Exception):
    pass

class BreakError(Exception):
    pass

class ReturnError(Exception):
    def __init__(self, value):
        super().__init__()
        self.value = value
