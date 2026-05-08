import sys

from PyQt6.QtWidgets import QApplication

from app import FocusMonsterApp

if __name__ == "__main__":
    qapp = QApplication(sys.argv)
    qapp.setApplicationName("Focus Monster")
    focus_app = FocusMonsterApp(qapp)
    sys.exit(qapp.exec())
