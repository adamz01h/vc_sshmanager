"""Capture the real interface with isolated, fictional connection data."""

from pathlib import Path
import os
import sys
import tempfile
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from ssh_manager.interface import ConnectionDialog, MainWindow, STYLE
from ssh_manager.models import Connection
from ssh_manager.storage import ConnectionStore


def main() -> None:
    if sys.platform == "win32" and os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        windows_directory = Path(os.environ.get("WINDIR", "C:/Windows"))
        os.environ.setdefault("QT_QPA_FONTDIR", str(windows_directory / "Fonts"))
    application = QApplication([])
    application.setStyle("Fusion")
    application.setStyleSheet(STYLE)
    repository_path = Path(__file__).resolve().parent.parent
    screenshot_path = repository_path / "docs" / "screenshots" / "ssh-manager.png"
    screenshot_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as temporary_directory:
        store = ConnectionStore(Path(temporary_directory) / "connections.json")
        store.save([
            Connection("sample-web", "Production Web", "web.example.com", "deploy", group="Production"),
            Connection("sample-api", "Production API", "api.example.com", "deploy", port=2222, group="Production"),
            Connection("sample-staging", "Staging Server", "staging.example.com", "developer", group="Development"),
            Connection("sample-lab", "Home Lab", "192.0.2.40", "admin", group="Default"),
            Connection("sample-backup", "Backup Server", "backup.example.com", "backup", group="Default"),
        ])
        with patch("ssh_manager.interface.ConnectionStore", return_value=store):
            window = MainWindow()
        window.resize(1100, 740)
        window.show()
        window.connection_list.setCurrentRow(0)
        application.processEvents()
        if not window.grab().save(str(screenshot_path)):
            raise RuntimeError("Could not save the application screenshot.")
        editor = ConnectionDialog(window.connections[0], window, window.groups)
        editor.show()
        application.processEvents()
        editor_path = screenshot_path.parent / "connection-editor.png"
        if not editor.grab().save(str(editor_path)):
            raise RuntimeError("Could not save the connection editor screenshot.")
        editor.close()
        window.close()
    print(f"Saved screenshot to {screenshot_path}")


if __name__ == "__main__":
    main()
