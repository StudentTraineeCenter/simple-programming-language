import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtWidgets

from main import MainWindow


class CanvasResizeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_canvas_pixmap_uses_final_widget_size_after_show(self):
        window = MainWindow()
        try:
            window.show()
            self.application.processEvents()
            self.application.processEvents()

            self.assertEqual(window.canvas.size(), window.ui.canvas.size())
            self.assertGreater(window.canvas_width, 48)
            self.assertGreater(window.canvas_height, 30)
            initial_size = window.canvas.size()

            window.resize(window.width() + 100, window.height() + 100)
            self.application.processEvents()
            self.application.processEvents()

            self.assertEqual(window.canvas.size(), window.ui.canvas.size())
            self.assertNotEqual(window.canvas.size(), initial_size)
        finally:
            window.close()
            self.application.processEvents()


if __name__ == "__main__":
    unittest.main()
