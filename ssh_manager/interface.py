"""Desktop interface for managing personal SSH connections."""

from dataclasses import replace
import subprocess

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QSpinBox,
    QVBoxLayout, QWidget,
)

from ssh_manager.launcher import launch_connection
from ssh_manager.models import Connection
from ssh_manager.storage import ConnectionStore


STYLE = """
QWidget { background: #101522; color: #e5eaf5; font-family: 'Segoe UI'; font-size: 14px; }
QMainWindow { background: #101522; }
QLabel#title { font-size: 28px; font-weight: 700; }
QLabel#subtitle { color: #97a5bf; }
QLabel#workspace, QLabel#brand { color: #ffffff; background: transparent; }
QFrame#sidebar { background: #151c2d; border-radius: 14px; }
QLineEdit, QSpinBox { background: #1b2438; border: 1px solid #34415c; border-radius: 7px; padding: 10px; selection-background-color: #345e9e; }
QLineEdit:focus, QSpinBox:focus { border: 1px solid #66aaff; }
QPushButton { background: #26344d; color: #e5eaf5; border: 1px solid #364765; border-radius: 7px; padding: 10px 16px; }
QPushButton:hover { background: #344969; }
QPushButton:disabled { color: #65718a; background: #1a2233; }
QPushButton#primary { background: #3478e5; border-color: #3478e5; color: white; font-weight: 600; }
QPushButton#primary:hover { background: #478bf7; }
QPushButton#primary:disabled { color: #65718a; background: #1a2233; border-color: #364765; }
QListWidget { background: transparent; color: #e5eaf5; selection-color: #ffffff; selection-background-color: #233957; border: none; outline: none; }
QListWidget::item { background: #1b2438; border: 1px solid transparent; border-radius: 10px; padding: 18px; margin-bottom: 9px; }
QListWidget::item:selected { background: #233957; color: #ffffff; border: 1px solid #66aaff; }
QListWidget::item:hover { background: #26344d; }
QDialog { background: #101522; }
QCheckBox { padding: 8px 0; }
"""


class ConnectionList(QListWidget):
    order_changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDropIndicatorShown(True)
        self.setToolTip("Drag connections up or down to change their saved order.")

    def dropEvent(self, event: QDropEvent) -> None:
        super().dropEvent(event)
        # Persist only after Qt finishes moving rows, so rebuilding the view is safe.
        if event.isAccepted():
            self.order_changed.emit()


class ConnectionDialog(QDialog):
    def __init__(self, connection: Connection, parent: QWidget) -> None:
        super().__init__(parent)
        self.connection = connection
        self.setWindowTitle("Connection details")
        self.setMinimumWidth(490)
        layout = QVBoxLayout(self)
        heading = QLabel("Connection details")
        heading.setObjectName("title")
        layout.addWidget(heading)
        form = QFormLayout()
        form.setSpacing(14)
        self.name_input = QLineEdit(connection.name)
        self.hostname_input = QLineEdit(connection.hostname)
        self.hostname_input.setPlaceholderText("192.168.1.10 or server.example.com")
        self.username_input = QLineEdit(connection.username)
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(connection.port)
        self.group_input = QLineEdit(connection.group)
        self.key_input = QLineEdit(connection.key_path)
        self.key_input.setPlaceholderText("Optional — use a key file or your SSH agent")
        key_layout = QHBoxLayout()
        key_layout.addWidget(self.key_input)
        browse_button = QPushButton("Browse…")
        browse_button.clicked.connect(self.browse_key)
        key_layout.addWidget(browse_button)
        self.favorite_input = QCheckBox("Show in favorites")
        self.favorite_input.setChecked(connection.favorite)
        form.addRow("Name", self.name_input)
        form.addRow("Address", self.hostname_input)
        form.addRow("Username", self.username_input)
        form.addRow("Port", self.port_input)
        form.addRow("Group", self.group_input)
        form.addRow("Private key", key_layout)
        form.addRow("", self.favorite_input)
        layout.addLayout(form)
        note = QLabel("Passwords and key passphrases are entered in the external terminal.\nPrivate keys remain in their original files.")
        note.setObjectName("subtitle")
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save_details)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def browse_key(self) -> None:
        file_path, selected_filter = QFileDialog.getOpenFileName(self, "Select private key")
        if file_path:
            self.key_input.setText(file_path)

    def save_details(self) -> None:
        updated_connection = replace(
            self.connection,
            name=self.name_input.text().strip(),
            hostname=self.hostname_input.text().strip(),
            username=self.username_input.text().strip(),
            port=self.port_input.value(),
            group=self.group_input.text().strip() or "Personal",
            key_path=self.key_input.text().strip(),
            favorite=self.favorite_input.isChecked(),
        )
        try:
            updated_connection.validate()
        except ValueError as error:
            QMessageBox.warning(self, "Check connection details", str(error))
            return
        self.connection = updated_connection
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.store = ConnectionStore()
        self.connections = []
        self.storage_available = True
        self.setWindowTitle("SSH Manager")
        self.resize(1100, 740)
        self.setMinimumSize(800, 550)
        container = QWidget()
        self.setCentralWidget(container)
        root_layout = QHBoxLayout(container)
        root_layout.setContentsMargins(24, 24, 24, 24)
        root_layout.setSpacing(24)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(215)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 22, 18, 18)
        brand = QLabel("SSH / MANAGER")
        brand.setObjectName("brand")
        sidebar_layout.addWidget(brand)
        sidebar_layout.addSpacing(24)
        self.group_list = QListWidget()
        self.group_list.currentRowChanged.connect(self.refresh_connections)
        sidebar_layout.addWidget(self.group_list)
        local_label = QLabel("PERSONAL WORKSPACE\nStored on this device")
        local_label.setObjectName("workspace")
        sidebar_layout.addWidget(local_label)
        root_layout.addWidget(sidebar)
        content_layout = QVBoxLayout()
        content_layout.setSpacing(16)
        header_layout = QHBoxLayout()
        title_layout = QVBoxLayout()
        title = QLabel("Your connections")
        title.setObjectName("title")
        title_layout.addWidget(title)
        subtitle = QLabel("Your servers, one click away.")
        subtitle.setObjectName("subtitle")
        title_layout.addWidget(subtitle)
        header_layout.addLayout(title_layout)
        header_layout.addStretch()
        self.add_button = QPushButton("+  New connection")
        self.add_button.setObjectName("primary")
        self.add_button.clicked.connect(self.add_connection)
        header_layout.addWidget(self.add_button)
        content_layout.addLayout(header_layout)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search names, addresses, usernames, or groups…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.refresh_connections)
        content_layout.addWidget(self.search_input)
        self.connection_list = ConnectionList()
        self.connection_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.connection_list.itemSelectionChanged.connect(self.update_actions)
        self.connection_list.itemDoubleClicked.connect(self.connect_selected)
        self.connection_list.order_changed.connect(self.save_connection_order)
        content_layout.addWidget(self.connection_list)
        self.empty_label = QLabel("No connections yet. Add your first server to get started.")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setObjectName("subtitle")
        content_layout.addWidget(self.empty_label)
        action_layout = QHBoxLayout()
        self.count_label = QLabel()
        self.count_label.setObjectName("subtitle")
        action_layout.addWidget(self.count_label)
        action_layout.addStretch()
        self.delete_button = QPushButton("Delete")
        self.delete_button.clicked.connect(self.delete_connection)
        self.edit_button = QPushButton("Edit")
        self.edit_button.clicked.connect(self.edit_connection)
        self.connect_button = QPushButton("Connect  ↗")
        self.connect_button.setObjectName("primary")
        self.connect_button.clicked.connect(self.connect_selected)
        for button in (self.delete_button, self.edit_button, self.connect_button):
            action_layout.addWidget(button)
        content_layout.addLayout(action_layout)
        root_layout.addLayout(content_layout, 1)
        try:
            self.connections = self.store.load()
        except (OSError, ValueError) as error:
            self.storage_available = False
            self.connection_list.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
            self.add_button.setEnabled(False)
            QMessageBox.critical(self, "Configuration could not be loaded", f"{error}\n\nEditing is disabled to protect your data. Repair the file and restart.")
        self.refresh_groups()
        self.statusBar().showMessage(f"Local storage: {self.store.file_path}")

    def selected_connection(self) -> Connection | None:
        item = self.connection_list.currentItem()
        if item is None:
            return None
        identifier = item.data(Qt.ItemDataRole.UserRole)
        for connection in self.connections:
            if connection.identifier == identifier:
                return connection
        return None

    def refresh_groups(self) -> None:
        previous_item = self.group_list.currentItem()
        previous_filter = None
        if previous_item is not None:
            previous_filter = previous_item.data(Qt.ItemDataRole.UserRole)
        self.group_list.blockSignals(True)
        self.group_list.clear()
        filters = [("All connections", ("all", "")), ("★  Favorites", ("favorites", ""))]
        groups = set()
        for connection in self.connections:
            groups.add(connection.group)
        for group in sorted(groups, key=str.casefold):
            filters.append((group, ("group", group)))
        selected_row = 0
        for label, filter_value in filters:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, filter_value)
            self.group_list.addItem(item)
            if filter_value == previous_filter:
                selected_row = self.group_list.count() - 1
        self.group_list.setCurrentRow(selected_row)
        self.group_list.blockSignals(False)
        self.refresh_connections()

    def refresh_connections(self) -> None:
        previous_connection = self.selected_connection()
        self.connection_list.clear()
        current_group = self.group_list.currentItem()
        filter_kind, filter_group = ("all", "")
        if current_group is not None:
            filter_kind, filter_group = current_group.data(Qt.ItemDataRole.UserRole)
        search_text = self.search_input.text().casefold().strip()
        for connection in self.connections:
            if filter_kind == "favorites" and not connection.favorite:
                continue
            if filter_kind == "group" and connection.group != filter_group:
                continue
            searchable_text = " ".join([connection.name, connection.hostname, connection.username, connection.group]).casefold()
            if search_text not in searchable_text:
                continue
            favorite_marker = ""
            if connection.favorite:
                favorite_marker = "★  "
            authentication_label = "SSH agent / password"
            if connection.key_path:
                authentication_label = "Private key"
            item = QListWidgetItem(f"{favorite_marker}{connection.name}\n{connection.username}@{connection.hostname}:{connection.port}    •    {connection.group}    •    {authentication_label}")
            item.setData(Qt.ItemDataRole.UserRole, connection.identifier)
            self.connection_list.addItem(item)
            if previous_connection is not None and previous_connection.identifier == connection.identifier:
                self.connection_list.setCurrentItem(item)
        visible_count = self.connection_list.count()
        self.count_label.setText(f"{visible_count} of {len(self.connections)} connections")
        self.empty_label.setVisible(visible_count == 0)
        if self.connections:
            self.empty_label.setText("No connections match this view.")
        else:
            self.empty_label.setText("No connections yet. Add your first server to get started.")
        self.update_actions()

    def update_actions(self) -> None:
        has_selection = self.selected_connection() is not None
        self.connect_button.setEnabled(has_selection)
        self.edit_button.setEnabled(has_selection and self.storage_available)
        self.delete_button.setEnabled(has_selection and self.storage_available)

    def save_connection_order(self) -> None:
        if not self.storage_available:
            return
        connections_by_identifier = {}
        for connection in self.connections:
            connections_by_identifier[connection.identifier] = connection

        visible_connections = []
        visible_identifiers = set()
        for row in range(self.connection_list.count()):
            item = self.connection_list.item(row)
            identifier = item.data(Qt.ItemDataRole.UserRole)
            visible_connections.append(connections_by_identifier[identifier])
            visible_identifiers.add(identifier)

        # Replace only visible slots; hidden connections retain their positions.
        updated_connections = []
        visible_position = 0
        for connection in self.connections:
            if connection.identifier in visible_identifiers:
                updated_connections.append(visible_connections[visible_position])
                visible_position += 1
            else:
                updated_connections.append(connection)

        if not self.persist_connections(updated_connections):
            self.refresh_connections()

    def persist_connections(self, updated_connections: list[Connection]) -> bool:
        try:
            self.store.save(updated_connections)
        except OSError as error:
            QMessageBox.critical(self, "Could not save connections", str(error))
            return False
        self.connections = updated_connections
        self.refresh_groups()
        return True

    def add_connection(self) -> None:
        dialog = ConnectionDialog(Connection.create(), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.persist_connections([*self.connections, dialog.connection])

    def edit_connection(self) -> None:
        connection = self.selected_connection()
        if connection is None:
            return
        dialog = ConnectionDialog(connection, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        updated_connections = []
        for saved_connection in self.connections:
            if saved_connection.identifier == connection.identifier:
                updated_connections.append(dialog.connection)
            else:
                updated_connections.append(saved_connection)
        self.persist_connections(updated_connections)

    def delete_connection(self) -> None:
        connection = self.selected_connection()
        if connection is None:
            return
        answer = QMessageBox.question(self, "Delete connection?", f'Delete "{connection.name}"? Your server and key files will not be changed.', QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        updated_connections = []
        for saved_connection in self.connections:
            if saved_connection.identifier != connection.identifier:
                updated_connections.append(saved_connection)
        self.persist_connections(updated_connections)

    def connect_selected(self) -> None:
        connection = self.selected_connection()
        if connection is None:
            return
        try:
            launch_connection(connection)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            QMessageBox.warning(self, "Could not launch SSH", str(error))
            return
        self.statusBar().showMessage(f"Opened external terminal for {connection.name}", 8000)
