from collections.abc import Iterator
from enum import Enum, member
from pathlib import Path
from typing import Any, Callable

from error import BreakError, ContinueError, Error
from lexer import Lexer
from parser import Parser
from syntax_tree import *
from token_type import OPERATORS

DEBUG_OUTPUT_DIRECTORY = Path(__file__).resolve().parent / "log"


class Type(Enum):
    int = "int"
    str = "str"
    bool = "bool"
    null = "null"

    @member
    class fn(Enum):
        null = "f_null"
        int = "f_int"
        str = "f_str"
        bool = "f_bool"


class Variable:
    def __init__(self, name: str, value: Any | None = None, type: Type | None = None, const: bool = False):
        self._name = name
        self._value = value
        self.const = const
        if type is not None:
            self.type = type
        else:
            self.type = self._get_type(value)

    @staticmethod
    def _get_type(value: Any) -> Type:
        if value is None:
            return Type.null
        if isinstance(value, bool):
            return Type.bool
        elif isinstance(value, str):
            return Type.str
        elif isinstance(value, int):
            return Type.int
        else:
            raise ValueError(f"Invalid data type: {Variable.get_type(value)} (expected int, str, bool, or null)")

    @staticmethod
    def _default_value(type: Type) -> Any:
        match type:
            case Type.int:
                return 0
            case Type.str:
                return ""
            case Type.bool:
                return False
            case Type.null:
                return None
            case _:
                raise ValueError(f"Invalid data type: {type.name} (expected int, str, bool, or null)")

    @staticmethod
    def get_type(value: Any) -> str:
        if value is None:
            return "null"
        if isinstance(value, bool):
            return "bool"
        if isinstance(value, str):
            return "str"
        if isinstance(value, int):
            return "int"
        return value.__class__.__name__

    @property
    def name(self) -> str:
        return self._name

    @property
    def value(self) -> Any | None:
        return self._value

    @value.setter
    def value(self, new_value: Any | None) -> None:
        if self.const:
            raise ValueError(f"Cannot modify '{self.name}' because it is a built-in constant")
        new_type = self._get_type(new_value)
        if new_type != self.type:
            raise ValueError(f"Cannot assign {Variable.get_type(new_value)} to '{self.name}', it is declared as {Variable.get_type(self.type)}")
        self._value = new_value
        self.type = new_type


class Interpreter:
    def __init__(self, width: int = 16, height: int = 10):
        self.width = width
        self.height = height
        self.code = ""
        self.nodes: list[SyntaxTreeNode] = []
        self.execution: Iterator[SyntaxTreeNode] | None = None
        self.variables: dict[str, Variable] = {}
        self.output: list[tuple[str, str]] = []
        self.running = False
        self.current_node: SyntaxTreeNode | None = None
        self.restart()
        self._reset_variables()

    def start(self, code: str) -> bool:
        self.stop()
        self.output.clear()
        self.code = code

        try:
            self._write_debug_file("tokens.txt", "")
            self._write_debug_file("ast.txt", "")
            statements = Lexer.parse_string(self.code).tokenize()
            self._write_debug_file("tokens.txt", "\n".join(repr(statement) for statement in statements))
            self.nodes = Parser.parse(statements)
            self._write_debug_file("ast.txt", "\n".join(str(node) for node in self.nodes))
        except Error as error:
            self.emit(str(error), "red")
            return False
        except Exception as error:
            self.emit(f"Unexpected error while preparing the program: {error}", "red")
            return False

        self.execution = self._execute_nodes(self.nodes)
        self.running = True
        return True

    def _write_debug_file(self, name: str, content: str) -> None:
        DEBUG_OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
        (DEBUG_OUTPUT_DIRECTORY / name).write_text(content, encoding="utf-8")

    def step(self) -> bool:
        if not self.running:
            return False
        if self.execution is None:
            self.execution = self._execute_nodes(self.nodes)

        node: SyntaxTreeNode | None = None
        try:
            node = next(self.execution)
            self.eval(node)
        except StopIteration:
            self.stop(restart=False)
            return False
        except Error as error:
            self.emit(f"Error: {error}", "red")
            self.stop()
            return False
        except Exception as error:
            self.emit(f"Unexpected interpreter error: {error}", "red")
            line_n = node.line_n if node is not None else self.current_node.line_n if self.current_node is not None else None
            if line_n is not None:
                self.emit(f"At line: {line_n}", "red")
            self.stop()
            return False
        return True

    def stop(self, restart: bool = True) -> None:
        self.running = False
        self.execution = None
        if restart:
            self.restart()
        self._reset_variables()

    def restart(self) -> None:
        self.grid = [[0 for _ in range(self.height)] for _ in range(self.width)]
        self.robot_x = 0
        self.robot_y = 0
        self.dx = 1
        self.dy = 0

    def objects(self) -> Iterator[tuple[str, int, int]]:
        for x in range(self.width):
            for y in range(self.height):
                if self.grid[x][y] == 0:
                    yield "ground", x, y
                elif self.grid[x][y] == 1:
                    yield "wall", x, y
                elif self.grid[x][y] == 2:
                    yield "ground", x, y
                    yield "rock", x, y
        yield "robot", self.robot_x, self.robot_y

    def drain_output(self) -> list[tuple[str, str]]:
        output = self.output
        self.output = []
        return output

    def emit(self, message: str, color: str = "black") -> None:
        self.output.append((message, color))

    def _execute_nodes(self, nodes: list[SyntaxTreeNode]) -> Iterator[SyntaxTreeNode]:
        for node in nodes:
            self.current_node = node
            if isinstance(node, IfStatement):
                condition = self.eval(node.condition)
                if not isinstance(condition, bool):
                    raise Error.from_node(f"Invalid condition type: {Variable.get_type(condition)} - expected bool", node, self._line(node.line_n))
                branch = node.then_branch if condition else node.else_branch
                yield from self._execute_nodes(branch)
            elif isinstance(node, ForLoop):
                start = self.eval(node.start)
                end = self.eval(node.end)
                if not self._is_number(start, end):
                    raise Error.from_node(f"Invalid for loop range: {Variable.get_type(start)}, {Variable.get_type(end)} - expected int", node, self._line(node.line_n))
                for i in range(start, end):
                    if node.variable != "_":
                        self.variables[node.variable] = Variable(node.variable, i, Type.int)
                    try:
                        yield from self._execute_nodes(node.body)
                    except BreakError:
                        break
                    except ContinueError:
                        continue
                    finally:
                        if node.variable != "_":
                            self.variables.pop(node.variable, None)
            elif isinstance(node, WhileLoop):
                variable = node.variable
                if variable != "_":
                    self.variables[variable] = Variable(variable, 0, Type.int, True)
                try:
                    condition = self.eval(node.condition)
                    if not isinstance(condition, bool):
                        raise Error.from_node(f"Invalid condition type: {Variable.get_type(condition)} - expected bool", node, self._line(node.line_n))
                    while condition:
                        try:
                            yield from self._execute_nodes(node.body)
                        except BreakError:
                            break
                        except ContinueError:
                            pass
                        if variable != "_":
                            var = self.variables[variable]
                            assert isinstance(var._value, int)
                            var._value += 1
                        condition = self.eval(node.condition)
                        if not isinstance(condition, bool):
                            raise Error.from_node(f"Invalid condition type: {Variable.get_type(condition)} - expected bool", node, self._line(node.line_n))
                finally:
                    if variable != "_":
                        self.variables.pop(variable, None)
            else:
                yield node
                if isinstance(node, Break):
                    raise BreakError
                if isinstance(node, Continue):
                    raise ContinueError

    def eval(self, node: SyntaxTreeNode) -> Any:
        if isinstance(node, StringLiteral):
            return node.value
        elif isinstance(node, Integer):
            return node.value
        elif isinstance(node, Boolean):
            return node.value
        elif isinstance(node, VariableReference):
            if node.name == "true":
                return True
            elif node.name == "false":
                return False
            elif node.name in self.variables:
                return self.variables[node.name].value
            raise Error.from_node(f"Undefined variable: {node.name}", node, self._line(node.line_n))
        elif isinstance(node, FunctionCall):
            if node.name not in self.variables:
                raise Error.from_node(f"Undefined function: {node.name}", node, self._line(node.line_n))
            function = self.variables[node.name].value
            if isinstance(function, Callable):
                argument_values = [self.eval(param) for param in node.params]
                return function(*argument_values)
            else:
                raise Error.from_node(f"{node.name} is not a function", node, self._line(node.line_n))
        elif isinstance(node, UnaryOperation):
            operand = self.eval(node.operand)
            match node.operator:
                case TokenType.NOT:
                    if isinstance(operand, bool):
                        return not operand
                    raise Error.from_node(f"Invalid operand type for NOT: {Variable.get_type(operand)} - expected bool", node, self._line(node.line_n))
                case TokenType.MINUS:
                    if isinstance(operand, int) and not isinstance(operand, bool):
                        return -operand
                    raise Error.from_node(f"Invalid operand type for MINUS: {Variable.get_type(operand)} - expected int", node, self._line(node.line_n))
                case _:
                    raise Error.from_node(f"Unknown unary operator: {node.operator}", node, self._line(node.line_n))
        elif isinstance(node, Operation):
            left = self.eval(node.left)
            right = self.eval(node.right)

            match node.operator:
                case TokenType.PLUS:
                    if self._is_number(left, right):
                        return left + right
                    if self._is_string(left, right):
                        return left + right
                case TokenType.MINUS:
                    if self._is_number(left, right):
                        return left - right
                case TokenType.STAR:
                    if self._is_number(left, right):
                        return left * right
                case TokenType.DOUBLESLASH:
                    if self._is_number(left, right):
                        return left // right
                case TokenType.PERCENT:
                    if self._is_number(left, right):
                        return left % right
                case TokenType.EQUAL:
                    if type(left) is not type(right):
                        raise Error.from_node(f"Invalid operands for ==: {Variable.get_type(left)}, {Variable.get_type(right)}", node, self._line(node.line_n))
                    return left == right
                case TokenType.NOT_EQUAL:
                    if type(left) is not type(right):
                        raise Error.from_node(f"Invalid operands for !=: {Variable.get_type(left)}, {Variable.get_type(right)}", node, self._line(node.line_n))
                    return left != right
                case TokenType.AND:
                    if self._is_bool(left, right):
                        return left and right
                case TokenType.OR:
                    if self._is_bool(left, right):
                        return left or right
                case TokenType.GREATER:
                    if self._is_number(left, right):
                        return left > right
                case TokenType.LESS:
                    if self._is_number(left, right):
                        return left < right
                case TokenType.GREATEREQUAL:
                    if self._is_number(left, right):
                        return left >= right
                case TokenType.LESSEQUAL:
                    if self._is_number(left, right):
                        return left <= right
                case _:
                    raise Error.from_node(f"Unknown operator: {node.operator}", node, self._line(node.line_n))
            op = ([o for o in OPERATORS.keys() if OPERATORS[o] == node.operator]+[str(node.operator)]).pop()
            raise Error.from_node(f"Invalid operands for {op}: {Variable.get_type(left)}, {Variable.get_type(right)}", node, self._line(node.line_n))
        elif isinstance(node, IfStatement):
            condition = self.eval(node.condition)
            if not isinstance(condition, bool):
                raise Error.from_node(f"Invalid condition type: {Variable.get_type(condition)} - expected bool", node, self._line(node.line_n))

            if condition:
                for stmt in node.then_branch:
                    self.eval(stmt)
            else:
                for stmt in node.else_branch:
                    self.eval(stmt)
        elif isinstance(node, ForLoop):
            start = self.eval(node.start)
            end = self.eval(node.end)
            if not self._is_number(start, end):
                raise Error.from_node(f"Invalid for loop range: {Variable.get_type(start)}, {Variable.get_type(end)} - expected int", node, self._line(node.line_n))
            if start > end:
                raise Error.from_node(f"Invalid for loop range: start ({start}) is greater than end ({end})", node, self._line(node.line_n))
            for i in range(start, end):
                if node.variable != "_":
                    self.variables[node.variable] = Variable(node.variable, i, Type.int)
                for stmt in node.body:
                    self.eval(stmt)
                if node.variable != "_":
                    self.variables.pop(node.variable)
        elif isinstance(node, WhileLoop):
            condition = self.eval(node.condition)
            variable = node.variable
            if variable != "_":
                self.variables[variable] = Variable(variable, condition, Type.bool)
            if not isinstance(condition, bool):
                raise Error.from_node(f"Invalid condition type: {Variable.get_type(condition)} - expected bool", node, self._line(node.line_n))
            while condition:
                for stmt in node.body:
                    self.eval(stmt)
                condition = self.eval(node.condition)
            if variable != "_":
                self.variables.pop(variable)
        elif isinstance(node, Continue):
            return
        elif isinstance(node, Break):
            return
        elif isinstance(node, VariableDeclaration):
            if node.name == "_":
                return
            if node.name in self.variables:
                raise Error.from_node(f"Variable already defined: {node.name}", node, self._line(node.line_n))
            if node.value is not None:
                value = self.eval(node.value)
                if Type(node.type) != Variable._get_type(value):
                    raise Error.from_node(f"Invalid variable type: {Variable.get_type(value)} - expected {node.type}", node, self._line(node.line_n))
            else:
                value = Variable._default_value(Type(node.type))
            self.variables[node.name] = Variable(node.name, value, Type(node.type) or Variable._get_type(value), False)
        elif isinstance(node, VariableAssignment):
            if node.name == "_":
                return
            if node.name not in self.variables:
                raise Error.from_node(f"Variable not defined: {node.name}", node, self._line(node.line_n))
            value = self.eval(node.value)
            if self.variables[node.name].type != Variable._get_type(value):
                raise Error.from_node(f"Invalid variable type: {Variable.get_type(value)} - expected {Variable.get_type(self.variables[node.name].type)}", node, self._line(node.line_n))
            self.variables[node.name].value = value

    def builtin_print(self, *args: Any) -> None:
        self.emit(" ".join(self._str(arg) for arg in args))

    def builtin_forward(self) -> None:
        if not self._can_enter(self.robot_x + self.dx, self.robot_y + self.dy):
            self.emit("Cannot move forward, wall in the way!", "orange")
            return
        self.robot_x += self.dx
        self.robot_y += self.dy

    def builtin_turn(self) -> None:
        self.dx, self.dy = -self.dy, self.dx

    def builtin_place(self) -> None:
        if self.grid[self.robot_x][self.robot_y] == 2:
            self.emit("A rock is already placed here!", "orange")
            return
        self.grid[self.robot_x][self.robot_y] = 2

    def builtin_pickup(self) -> None:
        if self.grid[self.robot_x][self.robot_y] != 2:
            self.emit("No rock to pick up here!", "orange")
            return
        self.grid[self.robot_x][self.robot_y] = 0

    def builtin_is_wall(self) -> bool:
        return not self._can_enter(self.robot_x + self.dx, self.robot_y + self.dy)

    def builtin_is_rock(self) -> bool:
        return self.grid[self.robot_x][self.robot_y] == 2

    def builtin_is_border(self) -> bool:
        return not (0 <= self.robot_x + self.dx < self.width) or not (0 <= self.robot_y + self.dy < self.height)

    def _reset_variables(self) -> None:
        self.variables = {
            "print": Variable("print", self.builtin_print, Type.fn.null, True),
            "forward": Variable("forward", self.builtin_forward, Type.fn.null, True),
            "turn": Variable("turn", self.builtin_turn, Type.fn.null, True),
            "place": Variable("place", self.builtin_place, Type.fn.null, True),
            "pickup": Variable("pickup", self.builtin_pickup, Type.fn.null, True),
            "is_wall": Variable("is_wall", self.builtin_is_wall, Type.fn.bool, True),
            "is_rock": Variable("is_rock", self.builtin_is_rock, Type.fn.bool, True),
            "is_border": Variable("is_border", self.builtin_is_border, Type.fn.bool, True),
        }

    def _can_enter(self, x: int, y: int) -> bool:
        if not (0 <= x < self.width) or not (0 <= y < self.height):
            return False
        if self.grid[x][y] == 1:
            return False
        return True

    def _is_number(self, *args: Any) -> bool:
        return all(isinstance(arg, int) and not isinstance(arg, bool) for arg in args)

    def _is_bool(self, *args: Any) -> bool:
        return all(isinstance(arg, bool) for arg in args)

    def _is_string(self, *args: Any) -> bool:
        return all(isinstance(arg, str) for arg in args)

    def _str(self, obj: Any) -> str:
        if obj is True:
            return "true"
        if obj is False:
            return "false"
        if obj is None:
            return "null"
        return str(obj)

    def _line(self, line_n: int) -> str:
        lines = self.code.splitlines()
        if 0 <= line_n - 1 < len(lines):
            return lines[line_n - 1]
        return ""
