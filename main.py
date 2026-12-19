
from enum import Enum, member
from math import ceil
import traceback
from collections.abc import Iterator
from typing import Callable

from PySide6 import QtGui, QtWidgets, QtCore
from lexer import Lexer
from parser import Parser
from syntax_tree import *
from error import BreakError, ContinueError, ReturnError, Error
from ui.theme import apply_theme
from ui.ui import Ui_MainWindow

# .\.venv\Scripts\pyside6-uic.exe .\ui\window.ui -o .\ui\ui.py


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
            raise ValueError(f"Invalid data type: {value.__class__.__name__}")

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
                raise ValueError(f"Invalid data type: {type.name}")

    @property
    def name(self) -> str:
        return self._name

    @property
    def value(self) -> Any | None:
        return self._value

    @value.setter
    def value(self, new_value: Any | None) -> None:
        if self.const:
            raise ValueError("Cannot modify a constant variable")
        new_type = self._get_type(new_value)
        if new_type != self.type:
            raise ValueError(f"Cannot assign {new_value.__class__.__name__} to {self.type.name}")
        self._value = new_value
        self.type = new_type



class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.current_code = self.ui.txt_program.toPlainText()

        self.ui.actionOpen.triggered.connect(self.open_file)
        self.ui.btn_play.clicked.connect(self.play)
        self.ui.btn_stop.clicked.connect(self.stop)
        self.ui.txt_program.textChanged.connect(self.on_input)
        self.canvas = QtGui.QPixmap()
        self.canvas_width = 0
        self.canvas_height = 0
        self.origin_x = 0
        self.origin_y = 0
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.step)

        self.nodes = []
        self.execution: Iterator[SyntaxTreeNode] | None = None

        self.variables: dict[str, Variable] = {}
        self.execution_period = 1000

        self.r_width = 16
        self.r_height = 10

        self._setup_grid()

        self.robot_x = 0
        self.robot_y = 0
        self.dx = 1
        self.dy = 0

        self.ui.btn_stop.setDisabled(True)
        self.show()
        self.ui.txt_program.setFocus()
        self._resize_canvas()

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        super().resizeEvent(event)
        self._resize_canvas()

    def open_file(self) -> None:
        file_dialog = QtWidgets.QFileDialog(self)
        file_dialog.setNameFilter("Josef Files (*.jsf)")
        if file_dialog.exec():
            selected_file = file_dialog.selectedFiles()[0]
            with open(selected_file, "r") as f:
                self.current_code = f.read()
                self.ui.txt_program.setPlainText(self.current_code)

    def play(self) -> None:
        self.stop()
        self.ui.txt_output.clear()

        try:
            statements = Lexer.parse_string(self.current_code).tokenize()
            self.nodes = Parser.parse(statements, True)
        except Error as e:
            self.print(str(e), color="red")
            print(traceback.format_exc())
            return
        except Exception as e:
            self.print("Error:", e, color="red")
            print(traceback.format_exc())
            return
        
        self.execution = self._execute_nodes(self.nodes)
        self.ui.btn_play.setDisabled(True)
        self.ui.btn_stop.setDisabled(False)
        self.execution_period = 1000 // self.ui.slider_speed.value()
        self.timer.start(self.execution_period)

        self.draw()

    def step(self) -> None:
        if self.execution is None:
            self.execution = self._execute_nodes(self.nodes)

        try:
            node = next(self.execution)
        except StopIteration:
            self.stop(False)
            return

        self.try_eval(node)

    def _execute_nodes(self, nodes: list[SyntaxTreeNode]) -> Iterator[SyntaxTreeNode]:
        for node in nodes:
            if isinstance(node, IfStatement):
                condition = self.eval(node.condition)
                if not isinstance(condition, bool):
                    raise Error(f"Invalid condition type: {type(condition).__name__} - expected bool", node.line_n, self._line(node.line_n), node.column, node.length)
                branch = node.then_branch if condition else node.else_branch
                yield from self._execute_nodes(branch)
            elif isinstance(node, ForLoop):
                start = self.eval(node.start)
                end = self.eval(node.end)
                if not self._is_number(start, end):
                    raise Error(f"Invalid for loop range: {type(start).__name__}, {type(end).__name__} - expected int", node.line_n, self._line(node.line_n), node.column, node.length)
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
                        raise Error(f"Invalid condition type: {type(condition).__name__} - expected bool", node.line_n, self._line(node.line_n), node.column, node.length)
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
                            raise Error(f"Invalid condition type: {type(condition).__name__} - expected bool", node.line_n, self._line(node.line_n), node.column, node.length)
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
        elif isinstance(node, Null):
            return None
        elif isinstance(node, VariableReference):
            if node.name == "true":
                return True
            elif node.name == "false":
                return False
            elif node.name == "null":
                return None
            elif node.name in self.variables:
                return self.variables[node.name].value
            raise Error(f"Undefined variable: {node.name}", node.line_n, self._line(node.line_n), node.column, node.length)
        elif isinstance(node, FunctionCall):
            if not node.name in self.variables:
                raise Error(f"Undefined function: {node.name}", node.line_n, self._line(node.line_n), node.column, node.length)
            function = self.variables[node.name].value
            if isinstance(function, FunctionDefinition):
                if len(node.params) > len(function.params):
                    raise Error(
                        f"Too many arguments for {function.name}: expected {len(function.params)}, got {len(node.params)}",
                        node.line_n,
                        self._line(node.line_n),
                        node.column,
                        node.length,
                    )

                argument_values = [self.eval(param) for param in node.params]
                saved_variables: dict[str, Variable | None] = {}

                for index, parameter in enumerate(function.params):
                    if index < len(argument_values):
                        value = argument_values[index]
                    elif parameter.default_value is not None:
                        value = self.eval(parameter.default_value)
                    else:
                        value = None

                    parameter_type = Type(parameter.type)
                    if value is not None:
                        actual_type = Variable._get_type(value)
                        if actual_type != parameter_type:
                            raise Error(
                                f"Invalid parameter type: {actual_type.name} - expected {parameter.type}",
                                parameter.line_n,
                                self._line(parameter.line_n),
                                parameter.column,
                                parameter.length,
                            )

                    saved_variables[parameter.name] = self.variables.get(parameter.name)
                    self.variables[parameter.name] = Variable(
                        parameter.name,
                        value,
                        parameter_type,
                        False,
                    )

                returned_value = None
                did_return = False
                try:
                    for stmt in function.body:
                        self.eval(stmt)
                except ReturnError as return_error:
                    did_return = True
                    returned_value = return_error.value
                finally:
                    for name, previous in saved_variables.items():
                        if previous is None:
                            self.variables.pop(name, None)
                        else:
                            self.variables[name] = previous

                return_type = Type(function.return_type)
                if not did_return and return_type != Type.null:
                    raise Error(
                        f"Function {function.name} did not return a value - expected {function.return_type}",
                        node.line_n,
                        self._line(node.line_n),
                        node.column,
                        node.length,
                    )
                if did_return and Variable._get_type(returned_value) != return_type:
                    raise Error(
                        f"Invalid return type: {Variable._get_type(returned_value).name} - expected {function.return_type}",
                        node.line_n,
                        self._line(node.line_n),
                        node.column,
                        node.length,
                    )
                return returned_value if did_return else None
            elif isinstance(function, Callable):
                return function(*(self.eval(param) for param in node.params))
            else:
                raise Error(f"{node.name} is not a function", node.line_n, self._line(node.line_n), node.column, node.length)
        elif isinstance(node, UnaryOperation):
            operand = self.eval(node.operand)
            match node.operator:
                case TokenType.NOT:
                    if isinstance(operand, bool):
                        return not operand
                    raise Error(f"Invalid operand type for NOT: {type(operand).__name__} - expected bool", node.line_n, self._line(node.line_n), node.column, node.length)
                case _:
                    raise Error(f"Unknown unary operator: {node.operator}", node.line_n, self._line(node.line_n), node.column, node.length)
        elif isinstance(node, Operation):
            left = self.eval(node.left)
            right = self.eval(node.right)
            
            match node.operator:
                case TokenType.PLUS:
                    if self._is_number(left, right): return left + right
                    if self._is_string(left, right): return left + right
                case TokenType.MINUS:
                    if self._is_number(left, right): return left - right
                case TokenType.STAR:
                    if self._is_number(left, right): return left * right
                case TokenType.DOUBLESLASH:
                    if self._is_number(left, right): return left // right
                case TokenType.PERCENT:
                    if self._is_number(left, right): return left % right
                case TokenType.EQUAL:
                    return left == right
                case TokenType.NOT_EQUAL:
                    return left != right
                case TokenType.AND:
                    if self._is_bool(left, right): return left and right    
                case TokenType.OR:
                    if self._is_bool(left, right): return left or right
                case TokenType.GREATER:
                    if self._is_number(left, right): return left > right
                case TokenType.LESS:
                    if self._is_number(left, right): return left < right
                case TokenType.GREATEREQUAL:
                    if self._is_number(left, right): return left >= right
                case TokenType.LESSEQUAL:
                    if self._is_number(left, right): return left <= right
                case _: raise Error(f"Unknown operator: {node.operator}", node.line_n, self._line(node.line_n), node.column, node.length)
            raise Error(f"Invalid operands for {node.operator.name}: {type(left).__name__}, {type(right).__name__}", node.line_n, self._line(node.line_n), node.column, node.length)
        elif isinstance(node, IfStatement):
            condition = self.eval(node.condition)
            if not isinstance(condition, bool):
                raise Error(f"Invalid condition type: {type(condition).__name__} - expected bool", node.line_n, self._line(node.line_n), node.column, node.length)
            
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
                raise Error(f"Invalid for loop range: {type(start).__name__}, {type(end).__name__} - expected int", node.line_n, self._line(node.line_n), node.column, node.length)
            for i in range(start, end):
                if node.variable != "_": self.variables[node.variable] = Variable(node.variable, i, Type.int)
                for stmt in node.body:
                    self.eval(stmt)
                self.variables.pop(node.variable)
        elif isinstance(node, WhileLoop):
            condition = self.eval(node.condition)
            variable = node.variable
            if variable != "_": self.variables[variable] = Variable(variable, condition, Type.bool)
            if not isinstance(condition, bool):
                raise Error(f"Invalid condition type: {type(condition).__name__} - expected bool", node.line_n, self._line(node.line_n), node.column, node.length)
            while condition:
                for stmt in node.body:
                    self.eval(stmt)
                condition = self.eval(node.condition)
            if variable != "_":
                self.variables.pop(variable)
        elif isinstance(node, Return):
            value = None if node.value is None else self.eval(node.value)
            raise ReturnError(value)
        elif isinstance(node, Continue):
            return
        elif isinstance(node, Break):
            return
        elif isinstance(node, VariableDeclaration):
            if node.name == "_":
                return
            if node.name in self.variables:
                raise Error(f"Variable already defined: {node.name}", node.line_n, self._line(node.line_n), node.column, node.length)
            if node.value is not None:
                value = self.eval(node.value)
                if Type(node.type) != Variable._get_type(value):
                    raise Error(f"Invalid variable type: {Variable._get_type(value).name} - expected {node.type}", node.line_n, self._line(node.line_n), node.column, node.length)
            else:
                value = Variable._default_value(Type(node.type))
            self.variables[node.name] = Variable(node.name, value, Type(node.type) or Variable._get_type(value), False)
        elif isinstance(node, FunctionDefinition):
            if node.name in self.variables:
                raise Error(f"{node.name} is already defined", node.line_n, self._line(node.line_n), node.column, node.length)
            self.variables[node.name] = Variable(node.name, node, Type.fn, True)
        elif isinstance(node, VariableAssignment):
            if node.name not in self.variables:
                raise Error(f"Variable not defined: {node.name}", node.line_n, self._line(node.line_n), node.column, node.length)
            value = self.eval(node.value)
            if self.variables[node.name].type != Variable._get_type(value):
                raise Error(f"Invalid variable type: {Variable._get_type(value).name} - expected {self.variables[node.name].type}", node.line_n, self._line(node.line_n), node.column, node.length)
            self.variables[node.name].value = value

    def try_eval(self, node: SyntaxTreeNode) -> Any:
        try:
            return self.eval(node)
        except Error as e:
            self.print("Error:", e, color="red")
            self.stop()
        except Exception as e:
            self.print("Error:", e, color="red")
            self.print("At line:", node.line_n, color="red")
            self.stop()

    def builtin_print(self, *args) -> None:
        self.print(*args)

    def builtin_forward(self) -> None:
        if not self._can_enter(self.robot_x + self.dx, self.robot_y + self.dy):
            self.print("Cannot move forward, wall in the way!", color="orange")
            return
        self.robot_x += self.dx
        self.robot_y += self.dy
        self.draw()

    def builtin_turn(self) -> None:
        self.dx, self.dy = -self.dy, self.dx
        self.draw()

    def builtin_place(self) -> None:
        if self.grid[self.robot_x][self.robot_y] == 2:
            self.print("A rock is already placed here!", color="orange")
            return
        self.grid[self.robot_x][self.robot_y] = 2
        self.draw()

    def builtin_pickup(self) -> None:
        if self.grid[self.robot_x][self.robot_y] != 2:
            self.print("No rock to pick up here!", color="orange")
            return
        self.grid[self.robot_x][self.robot_y] = 0
        self.draw()
        
    def builtin_is_wall(self) -> bool:
        return not self._can_enter(self.robot_x + self.dx, self.robot_y + self.dy)

    def builtin_is_rock(self) -> bool:
        return self.grid[self.robot_x][self.robot_y] == 2

    def builtin_is_border(self) -> bool:
        return not (0 <= self.robot_x + self.dx < self.r_width) or not (0 <= self.robot_y + self.dy < self.r_height)
    
    def stop(self, restart: bool = True) -> None:
        self.ui.btn_play.setDisabled(False)
        self.ui.btn_stop.setDisabled(True)
        self.timer.stop()
        if restart: self.restart()
        self.execution = None
        self.variables = {}
        self.variables["print"]     = Variable("print",     self.builtin_print,     Type.fn.null, True)
        self.variables["forward"]   = Variable("forward",   self.builtin_forward,   Type.fn.null, True)
        self.variables["turn"]      = Variable("turn",      self.builtin_turn,      Type.fn.null, True)
        self.variables["place"]     = Variable("place",     self.builtin_place,     Type.fn.null, True)
        self.variables["pickup"]    = Variable("pickup",    self.builtin_pickup,    Type.fn.null, True)
        self.variables["is_wall"]   = Variable("is_wall",   self.builtin_is_wall,   Type.fn.bool, True)
        self.variables["is_rock"]   = Variable("is_rock",   self.builtin_is_rock,   Type.fn.bool, True)
        self.variables["is_border"] = Variable("is_border", self.builtin_is_border, Type.fn.bool, True)

    def restart(self) -> None:
        self._setup_grid()
        self.robot_x = 0
        self.robot_y = 0
        self.dx = 1
        self.dy = 0

    def _can_enter(self, x: int, y: int) -> bool:
        if not (0 <= x < self.r_width) or not (0 <= y < self.r_height): return False
        if self.grid[x][y] == 1: return False
        return True

    def _time(self) -> str:
        return QtCore.QTime.currentTime().toString("HH:mm:ss")

    def _is_number(self, *args) -> bool:
        for arg in args:
            if not isinstance(arg, int):
                return False
        return True

    def _is_bool(self, *args) -> bool:
        for arg in args:
            if not isinstance(arg, bool):
                return False
        return True

    def _is_string(self, *args) -> bool:
        for arg in args:
            if not isinstance(arg, str):
                return False
        return True

    def _str(self, obj: Any) -> str:
        if obj is True: return "true"
        if obj is False: return "false"
        if obj is None: return "null"
        return str(obj)

    def print(self, *args, color: str = "black") -> None:
        args = [self._str(arg).replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>") for arg in args]
        cursor = self.ui.txt_output.textCursor()
        cursor.movePosition(QtGui.QTextCursor.MoveOperation.End)
        cursor.insertHtml(f'<span style="color: {color};">[{self._time()}] {" ".join(args)}</span><br>')
        self.ui.txt_output.setTextCursor(cursor)
        # Scroll to the bottom
        self.ui.txt_output.verticalScrollBar().setValue(self.ui.txt_output.verticalScrollBar().maximum())

    def on_input(self) -> None:
        new_code = self.ui.txt_program.toPlainText()
        old_code = self.current_code
        self.current_code = new_code
        difference = len(new_code) - len(old_code)
        cursor_position = self.ui.txt_program.textCursor().position()
        if difference <= 0:
            # Code deleted
            removed = old_code[(cursor_position):(cursor_position - difference)]
            if removed == " ":
                # Remove indentation
                line_start = new_code.rfind("\n", 0, cursor_position) + 1
                line = new_code[line_start:cursor_position]
                if line.strip(): return
                if len(line) % 2 == 1:
                    new_code = new_code[:cursor_position-1] + new_code[cursor_position:]
                    self._set_program(new_code, cursor_position - 1)
        else:
            # Code added
            added = new_code[(cursor_position-difference):(cursor_position)]
            if added == "\n":
                # Auto indentation
                last_line_start = new_code.rfind("\n", 0, cursor_position - difference) + 1
                last_line = new_code[last_line_start:cursor_position - difference]
                
                indent = len(last_line) - len(last_line.lstrip())
                if last_line.strip().endswith(":"): indent += 2
                new_code = new_code[:cursor_position] + " " * indent + new_code[cursor_position:]
                self._set_program(new_code, cursor_position + 1 * indent)
            elif added == "\t":
                # Convert tab to spaces
                new_code = new_code[:cursor_position-1] + " " * 2 + new_code[cursor_position:]
                self._set_program(new_code, cursor_position + 1)

    def _set_program(self, code: str, cursor: int | None = None) -> None:
        self.current_code = code
        self.ui.txt_program.setPlainText(code)
        if cursor is not None:
            self._set_cursor(cursor)

    def _set_cursor(self, position: int) -> None:
        cursor = self.ui.txt_program.textCursor()
        cursor.setPosition(position)
        self.ui.txt_program.setTextCursor(cursor)

    def _clear(self) -> None:
        self.canvas.fill(QtGui.QColor("white"))
        self.ui.canvas.setPixmap(self.canvas)

    def _resize_canvas(self) -> None:
        size = self.ui.canvas.size()
        if size.isEmpty():
            return

        self.canvas = QtGui.QPixmap(size)

        if self.canvas.width() / self.canvas.height() > self.r_width / self.r_height:
            self.canvas_height = size.height()
            self.canvas_width = int(self.canvas_height * self.r_width / self.r_height)
            self.origin_y = 0
            self.origin_x = (size.width() - self.canvas_width) // 2
        else:
            self.canvas_width = size.width()
            self.canvas_height = int(self.canvas_width * self.r_height / self.r_width)
            self.origin_x = 0
            self.origin_y = (size.height() - self.canvas_height) // 2

        self.draw()

    def draw(self) -> None:
        self._clear()
        for x in range(self.r_width):
            for y in range(self.r_height):
                if self.grid[x][y] == 0:
                    self._draw_image("assets/ground.png", x, y)
                elif self.grid[x][y] == 1:
                    self._draw_image("assets/wall.png", x, y)
                elif self.grid[x][y] == 2:
                    self._draw_image("assets/ground.png", x, y)
                    self._draw_image("assets/rock.png", x, y)
        
        self._draw_image("assets/robot.png", self.robot_x, self.robot_y)
        self.ui.canvas.setPixmap(self.canvas)

    def _setup_grid(self) -> None:
        self.grid = [[0 for _ in range(self.r_height)] for _ in range(self.r_width)]

    def _line(self, line_n: int) -> str:
        lines = self.current_code.splitlines()
        if 0 <= line_n - 1 < len(lines):
            return lines[line_n - 1]
        return ""

    def _draw_image(self, image_path: str, x: int, y: int, size: int = 1) -> None:
        painter = self._painter()
        image = QtGui.QPixmap(image_path)
        scale = size / max(image.width(), image.height())
        painter.drawPixmap(*self._transform(x, y, int(image.width() * scale), int(image.height() * scale)), image)
        painter.end()

    def _transform(self, x: float, y: float, width: float, height: float) -> tuple[int, int, int, int]:
        transformed_x = int(self.origin_x + x * self.canvas_width / self.r_width)
        transformed_y = int(self.origin_y + y * self.canvas_height / self.r_height)
        transformed_width = ceil(width * self.canvas_width / self.r_width)
        transformed_height = ceil(height * self.canvas_height / self.r_height)
        return transformed_x, transformed_y, transformed_width, transformed_height

    def _painter(self) -> QtGui.QPainter:
        painter = QtGui.QPainter(self.canvas)
        return painter

app = QtWidgets.QApplication()
apply_theme(app)

window = MainWindow()
app.exec()
