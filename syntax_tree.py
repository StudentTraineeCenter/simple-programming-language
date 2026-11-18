
from dataclasses import dataclass, field
from typing import Any

from token_type import TokenType


@dataclass
class SyntaxTreeNode:
    line_n: int = field(default=0, kw_only=True)
    column: int = field(default=0, kw_only=True)
    length: int = field(default=0, kw_only=True)

    def __repr__(self):
        return self.print()

    def __str__(self):
        return self.print()

    def print(self, level: int = 0, connect: list[bool] = []) -> str:
        data = getattr(self, "__dataclass_fields__", {})
        result = type(self).__name__ + "\n"
        
        if not data:
            return result.rstrip("\n")
        
        for n, key in enumerate(data.keys()):
            if key in ["line_n", "column", "length"]:
                continue
            value = getattr(self, key, "")
            result += " "
            result += "".join("│ " if c else "  " for c in connect)
            result += "├" if n < len(data) - 1 else "└"
            val_str = self._format(value, level + 1, connect + [n != len(data) - 1])
            result += f" {key}: {val_str}\n"
        return result.rstrip("\n")

    @staticmethod
    def _format(element, level: int = 0, connect: list[bool] = []) -> str:
        if isinstance(element, SyntaxTreeNode):
            return element.print(level, connect)
        elif isinstance(element, list):
            result = "\n"
            for n, item in enumerate(element):
                result += " "
                result += "".join("│ " if c else "  " for c in connect)
                result += "├" if n < len(element) - 1 else "└"
                result += f" {SyntaxTreeNode._format(item, level + 1, connect + [n == len(element) - 2])}\n"
            return result.rstrip("\n")
        else:
            return str(element)


@dataclass
class VariableDeclaration(SyntaxTreeNode):
    name: str
    type: str
    value: SyntaxTreeNode | None

@dataclass
class VariableAssignment(SyntaxTreeNode):
    name: str
    value: SyntaxTreeNode

@dataclass
class Integer(SyntaxTreeNode):
    value: int

@dataclass
class Operation(SyntaxTreeNode):
    left: SyntaxTreeNode
    operator: TokenType
    right: SyntaxTreeNode

@dataclass
class UnaryOperation(SyntaxTreeNode):
    operator: TokenType
    operand: SyntaxTreeNode

@dataclass
class VariableReference(SyntaxTreeNode):
    name: str

@dataclass
class FunctionCall(SyntaxTreeNode):
    name: str
    params: list[SyntaxTreeNode]

@dataclass
class IfStatement(SyntaxTreeNode):
    condition: SyntaxTreeNode
    then_branch: list[SyntaxTreeNode]
    else_branch: list[SyntaxTreeNode]

@dataclass
class ForLoop(SyntaxTreeNode):
    variable: str
    start: SyntaxTreeNode
    end: SyntaxTreeNode
    body: list[SyntaxTreeNode]

@dataclass
class WhileLoop(SyntaxTreeNode):
    variable: str
    condition: SyntaxTreeNode
    body: list[SyntaxTreeNode]

@dataclass
class StringLiteral(SyntaxTreeNode):
    value: str

@dataclass
class Boolean(SyntaxTreeNode):
    value: bool

@dataclass
class Null(SyntaxTreeNode):
    pass

@dataclass
class FunctionDefinition(SyntaxTreeNode):
    name: str
    return_type: str
    params: list['Parameter']
    body: list[SyntaxTreeNode]

@dataclass
class Parameter(SyntaxTreeNode):
    name: str
    type: str
    default_value: SyntaxTreeNode | None = None

@dataclass
class Return(SyntaxTreeNode):
    value: SyntaxTreeNode | None = None

@dataclass
class Continue(SyntaxTreeNode):
    pass

@dataclass
class Break(SyntaxTreeNode):
    pass
