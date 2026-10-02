
from PySide6 import QtGui, QtWidgets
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
        self.ui.txt_program.textChanged.connect(self.on_input)
        self.canvas = QtGui.QPixmap()

        self.show()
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
            print(f"Selected file: {selected_file}")

    def play(self) -> None:
        print("Playing")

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
                print(indent)
                new_code = new_code[:cursor_position] + " " * indent + new_code[cursor_position:]
                self._set_program(new_code, cursor_position + 1 * indent)
            elif added == "\t":
                # Convert tab to spaces
                print("Tab detected")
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
        self._clear()

        painter = self._painter()
        painter.drawLine(0, 0, self.canvas.width(), self.canvas.height())
        painter.end()

        self._draw_image(painter, "assets/robot.png", 0, 0, 40)
        self.ui.canvas.setPixmap(self.canvas)

    def _draw_image(self, painter: QtGui.QPainter, image_path: str, x: int, y: int, size: int = 40) -> None:
        painter = self._painter()
        image = QtGui.QPixmap(image_path)
        scale = size / max(image.width(), image.height())
        painter.drawPixmap(x, y, int(image.width() * scale), int(image.height() * scale), image)
        painter.end()

    def _painter(self) -> QtGui.QPainter:
        painter = QtGui.QPainter(self.canvas)
        return painter

app = QtWidgets.QApplication()
apply_theme(app)

window = MainWindow()
app.exec()
