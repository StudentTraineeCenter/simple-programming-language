from math import ceil

from PySide6 import QtGui, QtWidgets, QtCore
from interpreter import Interpreter
from ui.theme import apply_theme
from ui.ui import Ui_MainWindow

# .\.venv\Scripts\pyside6-uic.exe .\ui\window.ui -o .\ui\ui.py


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self._canvas_resize_timer = QtCore.QTimer(self)
        self._canvas_resize_timer.setSingleShot(True)
        self._canvas_resize_timer.timeout.connect(self._resize_canvas)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.ui.slider_speed.setMaximum(60)
        self.ui.slider_speed.setValue(10)
        self.current_code = self.ui.txt_program.toPlainText()
        self.interpreter = Interpreter()

        self.ui.actionOpen.triggered.connect(self.open_file)
        self.ui.btn_play.clicked.connect(self.play)
        self.ui.btn_pause.clicked.connect(self.pause)
        self.ui.btn_stop.clicked.connect(self.stop)
        self.ui.txt_program.textChanged.connect(self.on_input)
        self.canvas = QtGui.QPixmap()
        self.canvas_width = 0
        self.canvas_height = 0
        self.origin_x = 0
        self.origin_y = 0
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.step)
        self.execution_period = 1000
        self._paused = False

        self._set_running(False)
        self.ui.txt_program.setFocus()

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        super().resizeEvent(event)
        self._canvas_resize_timer.start(0)

    def open_file(self) -> None:
        file_dialog = QtWidgets.QFileDialog(self)
        file_dialog.setNameFilter("Josef Files (*.jsf)")
        if file_dialog.exec():
            selected_file = file_dialog.selectedFiles()[0]
            with open(selected_file, "r") as f:
                self.current_code = f.read()
                self.ui.txt_program.setPlainText(self.current_code)

    def play(self) -> None:
        if self._paused:
            self._paused = False
            self._set_running(True)
            self.timer.start(self.execution_period)
            return

        self.timer.stop()
        self.ui.txt_output.clear()
        if not self.interpreter.start(self.current_code):
            self._flush_output()
            self._set_running(False)
            self.draw()
            return

        self._set_running(True)
        self.execution_period = 1000 // self.ui.slider_speed.value()
        self.timer.start(self.execution_period)
        self.draw()

    def pause(self) -> None:
        if not self.interpreter.running or not self.timer.isActive():
            return

        self.timer.stop()
        self._paused = True
        self._set_running(True)

    def step(self) -> None:
        running = self.interpreter.step()
        self._flush_output()
        self.draw()
        if not running:
            self._set_running(False)

    def stop(self, restart: bool = True) -> None:
        self.timer.stop()
        self._paused = False
        self.interpreter.stop(restart)
        self._flush_output()
        self._set_running(False)
        self.draw()

    def _set_running(self, running: bool) -> None:
        if not running:
            self._paused = False
        self.ui.btn_play.setDisabled(running and not self._paused)
        self.ui.btn_pause.setDisabled(not running or self._paused)
        self.ui.btn_stop.setDisabled(not running)

    def _flush_output(self) -> None:
        for message, color in self.interpreter.drain_output():
            self.print(message, color=color)

    def print(self, *args, color: str = "black") -> None:
        args = [self._str(arg).replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>") for arg in args]
        cursor = self.ui.txt_output.textCursor()
        cursor.movePosition(QtGui.QTextCursor.MoveOperation.End)
        cursor.insertHtml(f'<span style="color: {color};">[{self._time()}] {" ".join(args)}</span><br>')
        self.ui.txt_output.setTextCursor(cursor)
        self.ui.txt_output.verticalScrollBar().setValue(self.ui.txt_output.verticalScrollBar().maximum())

    def _str(self, obj: object) -> str:
        if obj is True:
            return "true"
        if obj is False:
            return "false"
        if obj is None:
            return "null"
        return str(obj)

    def _time(self) -> str:
        return QtCore.QTime.currentTime().toString("HH:mm:ss")

    def on_input(self) -> None:
        new_code = self.ui.txt_program.toPlainText()
        old_code = self.current_code
        self.current_code = new_code
        difference = len(new_code) - len(old_code)
        cursor_position = self.ui.txt_program.textCursor().position()
        if difference <= 0:
            removed = old_code[(cursor_position):(cursor_position - difference)]
            if removed == " ":
                line_start = new_code.rfind("\n", 0, cursor_position) + 1
                line = new_code[line_start:cursor_position]
                if line.strip():
                    return
                if len(line) % 2 == 1:
                    new_code = new_code[:cursor_position - 1] + new_code[cursor_position:]
                    self._set_program(new_code, cursor_position - 1)
        else:
            added = new_code[(cursor_position - difference):(cursor_position)]
            if added == "\n":
                last_line_start = new_code.rfind("\n", 0, cursor_position - difference) + 1
                last_line = new_code[last_line_start:cursor_position - difference]

                indent = len(last_line) - len(last_line.lstrip())
                if last_line.strip().endswith(":"):
                    indent += 2
                new_code = new_code[:cursor_position] + " " * indent + new_code[cursor_position:]
                self._set_program(new_code, cursor_position + indent)
            elif added == "\t":
                new_code = new_code[:cursor_position - 1] + " " * 2 + new_code[cursor_position:]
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
        width = self.interpreter.width
        height = self.interpreter.height

        if self.canvas.width() / self.canvas.height() > width / height:
            self.canvas_height = size.height()
            self.canvas_width = int(self.canvas_height * width / height)
            self.origin_y = 0
            self.origin_x = (size.width() - self.canvas_width) // 2
        else:
            self.canvas_width = size.width()
            self.canvas_height = int(self.canvas_width * height / width)
            self.origin_x = 0
            self.origin_y = (size.height() - self.canvas_height) // 2

        self.draw()

    def draw(self) -> None:
        self._clear()
        image_paths = {
            "ground": "assets/ground.png",
            "wall": "assets/wall.png",
            "rock": "assets/rock.png",
            "robot": "assets/robot.png",
        }
        for object_name, x, y in self.interpreter.objects():
            self._draw_image(image_paths[object_name], x, y)
        self.ui.canvas.setPixmap(self.canvas)

    def _draw_image(self, image_path: str, x: int, y: int, size: int = 1) -> None:
        painter = self._painter()
        image = QtGui.QPixmap(image_path)
        scale = size / max(image.width(), image.height())
        painter.drawPixmap(*self._transform(x, y, int(image.width() * scale), int(image.height() * scale)), image)
        painter.end()

    def _transform(self, x: float, y: float, width: float, height: float) -> tuple[int, int, int, int]:
        transformed_x = int(self.origin_x + x * self.canvas_width / self.interpreter.width)
        transformed_y = int(self.origin_y + y * self.canvas_height / self.interpreter.height)
        transformed_width = ceil(width * self.canvas_width / self.interpreter.width)
        transformed_height = ceil(height * self.canvas_height / self.interpreter.height)
        return transformed_x, transformed_y, transformed_width, transformed_height

    def _painter(self) -> QtGui.QPainter:
        return QtGui.QPainter(self.canvas)


def main() -> None:
    app = QtWidgets.QApplication()
    apply_theme(app)

    window = MainWindow()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
