import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile

app = QApplication(sys.argv)

loader = QUiLoader()
file = QFile("design.ui")
file.open(QFile.ReadOnly)

window = loader.load(file)
file.close()

window.show()

sys.exit(app.exec())