
from PySide6 import QtGui, QtWidgets

def apply_theme(app: QtWidgets.QApplication) -> None:
    app.setStyle("Fusion")

    light_palette = QtGui.QPalette()
    light_palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor("white"))
    light_palette.setColor(QtGui.QPalette.ColorRole.WindowText, QtGui.QColor("black"))
    light_palette.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor("white"))
    light_palette.setColor(QtGui.QPalette.ColorRole.AlternateBase, QtGui.QColor("#f0f0f0"))
    light_palette.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor("black"))
    light_palette.setColor(QtGui.QPalette.ColorRole.Button, QtGui.QColor("#f0f0f0"))
    light_palette.setColor(QtGui.QPalette.ColorRole.ButtonText, QtGui.QColor("black"))
    light_palette.setColor(QtGui.QPalette.ColorRole.Highlight, QtGui.QColor("#308cc6"))
    light_palette.setColor(QtGui.QPalette.ColorRole.HighlightedText, QtGui.QColor("white"))
    app.setPalette(light_palette)
