"""Run with python -m ssh_manager."""

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from ssh_manager.interface import MainWindow, STYLE


def main() -> int:
    if sys.platform == "win32":
        # Give the taskbar a distinct identity instead of grouping us with Python.
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SSHManager.Desktop")

    application = QApplication(sys.argv)
    application.setApplicationName("SSH Manager")
    icon_path = Path(__file__).parent / "assets" / "terminal.svg"
    application.setWindowIcon(QIcon(str(icon_path)))
    application.setStyle("Fusion")
    application.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
