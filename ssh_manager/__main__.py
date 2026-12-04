"""Run with python -m ssh_manager."""

import sys

from PySide6.QtWidgets import QApplication

from ssh_manager.interface import MainWindow, STYLE


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("SSH Manager")
    application.setStyle("Fusion")
    application.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
