"""Offscreen UI verification using isolated configuration storage."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QDialog

from ssh_manager.interface import ConnectionDialog, MainWindow, STYLE
from ssh_manager.models import Connection
from ssh_manager.storage import ConnectionStore


def main() -> None:
    application = QApplication([])
    application.setStyle("Fusion")
    application.setStyleSheet(STYLE)
    with tempfile.TemporaryDirectory() as directory:
        store = ConnectionStore(Path(directory) / "connections.json")
        with patch("ssh_manager.interface.ConnectionStore", return_value=store):
            window = MainWindow()
        window.show()
        application.processEvents()
        assert window.connection_list.count() == 0
        connection = Connection("smoke-id", "Development", "127.0.0.1", "developer", group="Lab", favorite=True)
        assert window.persist_connections([connection])
        assert window.connection_list.count() == 1
        window.connection_list.setCurrentRow(0)
        assert window.edit_button.isEnabled()
        window.search_input.setText("missing")
        assert window.connection_list.count() == 0
        window.search_input.clear()
        assert window.connection_list.count() == 1
        dialog = ConnectionDialog(connection, window)
        dialog.name_input.setText("Updated development")
        dialog.save_details()
        assert dialog.result() == QDialog.DialogCode.Accepted
        assert dialog.connection.name == "Updated development"
        assert window.persist_connections([])
        assert window.connection_list.count() == 0
        window.close()
    print("Interface smoke check passed: empty state, persistence, selection, search, editor, removal.")


if __name__ == "__main__":
    main()
