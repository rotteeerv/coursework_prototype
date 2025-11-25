import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from app.models.db import init_db
from app.ui.widgets import FinanceTabs
from app.ui import styles

def main():
    init_db()
    app = QApplication(sys.argv)
    app.setStyleSheet(styles.LIGHT)

    win = QMainWindow()
    win.setWindowTitle("Особисті фінанси — курсова")
    tabs = FinanceTabs()  # без аргументов
    win.setCentralWidget(tabs)
    win.resize(1200, 780)
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
