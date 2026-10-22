
from math import ceil
import traceback
from collections.abc import Iterator

from PySide6 import QtGui, QtWidgets, QtCore
from lexer import Lexer
from parser import Parser
from syntax_tree import *
from error import BreakError, ContinueError, Error
from ui.theme import apply_theme
from ui.ui import Ui_MainWindow

# .\.venv\Scripts\pyside6-uic.exe .\ui\window.ui -o .\ui\ui.py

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

        self.variables: dict[str, Any] = {}
        self.functions: dict[str, FunctionDefinition] = {}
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
                        self.variables[node.variable] = i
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
                    self.variables[variable] = 0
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
                            self.variables[variable] += 1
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
        elif isinstance(node, VariableReference):
            if node.name == "true":
                return True
            elif node.name == "false":
                return False
            elif node.name == "null":
                return None
            elif node.name in self.variables:
                return self.variables[node.name]
            raise Error(f"Undefined variable: {node.name}", node.line_n, self._line(node.line_n), node.column, node.length)
        elif isinstance(node, FunctionCall):
            if node.name == "print":
                self.print(*(self.eval(param) for param in node.params))
            elif node.name == "forward":
                if not self._can_enter(self.robot_x + self.dx, self.robot_y + self.dy):
                    self.print("Cannot move forward, wall in the way!", color="orange")
                    return
                self.robot_x += self.dx
                self.robot_y += self.dy
                self.draw()
            elif node.name == "turn":
                self.dx, self.dy = -self.dy, self.dx
            elif node.name == "place":
                if self.grid[self.robot_x][self.robot_y] == 2:
                    self.print("A rock is already placed here!", color="orange")
                self.grid[self.robot_x][self.robot_y] = 2
                self.draw()
            elif node.name == "pickup":
                if self.grid[self.robot_x][self.robot_y] != 2:
                    self.print("No rock to pick up here!", color="orange")
                self.grid[self.robot_x][self.robot_y] = 0
                self.draw()
            elif node.name in self.functions:
                return self.eval(self.functions[node.name])
        elif isinstance(node, Operation):
            left = self.eval(node.left)
            right = self.eval(node.right)
            print(f"Evaluating operation: {left} ({type(left).__name__}) {node.operator.name} {right} ({type(right).__name__})")
            
            match node.operator:
                case TokenType.PLUS:
                    if self._is_number(left, right): return left + right
                    if self._is_string(left, right): return left + right
                case TokenType.MINUS:
                    if self._is_number(left, right): return left - right
                case TokenType.STAR:
                    if self._is_number(left, right): return left * right
                # case TokenType.SLASH:
                    # if self._is_number(left, right): return left / right
                case TokenType.DOUBLESLASH:
                    if self._is_number(left, right): return left // right
                case TokenType.PERCENT:
                    if self._is_number(left, right): return left % right
                case TokenType.EQUAL:
                    return left == right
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
                if node.variable != "_": self.variables[node.variable] = i
                for stmt in node.body:
                    self.eval(stmt)
                self.variables.pop(node.variable)
        elif isinstance(node, WhileLoop):
            condition = self.eval(node.condition)
            variable = node.variable
            if variable != "_": self.variables[variable] = condition
            if not isinstance(condition, bool):
                raise Error(f"Invalid condition type: {type(condition).__name__} - expected bool", node.line_n, self._line(node.line_n), node.column, node.length)
            while condition:
                for stmt in node.body:
                    self.eval(stmt)
                condition = self.eval(node.condition)
            self.variables.pop(variable)
        elif isinstance(node, Continue):
            return
        elif isinstance(node, Break):
            return

    def try_eval(self, node: SyntaxTreeNode) -> Any:
        try:
            return self.eval(node)
        except Exception as e:
            self.print("Error:", e, color="red")
            self.stop()
        
    def stop(self, restart: bool = True) -> None:
        self.ui.btn_play.setDisabled(False)
        self.ui.btn_stop.setDisabled(True)
        self.timer.stop()
        if restart: self.restart()
        self.execution = None
        self.variables = {}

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
