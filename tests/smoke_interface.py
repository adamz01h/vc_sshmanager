"""Offscreen UI verification using isolated configuration storage."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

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
        connection = Connection("smoke-id", "Development", "127.0.0.1", "developer", group="Lab")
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
        hidden_connection = Connection("hidden", "Hidden", "hidden.example.com", "developer", group="Other")
        second_connection = Connection("second", "Second", "second.example.com", "developer", group="Lab")
        assert window.persist_connections([connection, hidden_connection, second_connection])
        window.search_input.setText("Lab")
        assert window.connection_list.count() == 2
        moved_item = window.connection_list.takeItem(1)
        window.connection_list.insertItem(0, moved_item)
        window.connection_list.order_changed.emit()
        assert store.load() == [second_connection, hidden_connection, connection]
        window.search_input.clear()
        assert window.connection_list.item(0).text().startswith("Second")
        moved_item = window.connection_list.takeItem(2)
        window.connection_list.insertItem(0, moved_item)
        window.connection_list.order_changed.emit()
        assert store.load() == [connection, second_connection, hidden_connection]
        with patch("ssh_manager.interface.QInputDialog.getText", return_value=("Empty group", True)):
            window.create_group()
        reloaded_store = ConnectionStore(store.file_path)
        reloaded_store.load()
        assert "Empty group" in reloaded_store.groups
        window.move_connection_to_group(connection.identifier, "Empty group")
        assert store.load()[0].group == "Empty group"
        with patch("ssh_manager.interface.QInputDialog.getText", return_value=("Renamed group", True)):
            window.rename_group("Empty group")
        assert store.load()[0].group == "Renamed group"
        assert "Empty group" not in window.groups
        editor = ConnectionDialog(window.connections[0], window, window.groups)
        editor.group_input.setCurrentText("Default")
        editor.save_details()
        assert editor.connection.group == "Default"
        with patch("ssh_manager.interface.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
            window.delete_group("Renamed group")
        assert store.load()[0].group == "Default"
        assert "Renamed group" not in window.groups
        many_groups = list(window.groups)
        for number in range(25):
            many_groups.append(f"Test group {number}")
        assert window.persist_connections(window.connections, many_groups)
        application.processEvents()
        assert window.group_list.verticalScrollBar().maximum() > 0
        moved_group = window.group_list.takeItem(1)
        window.group_list.addItem(moved_group)
        window.group_list.order_changed.emit()
        assert window.groups[-1] == "Default"
        reloaded_store = ConnectionStore(store.file_path)
        reloaded_store.load()
        assert reloaded_store.groups == window.groups
        assert window.group_list.item(0).text() == "All connections"
        assert window.persist_connections([])
        assert window.connection_list.count() == 0
        window.close()
    print("Interface smoke check passed: empty state, persistence, selection, search, editor, removal.")


if __name__ == "__main__":
    main()
