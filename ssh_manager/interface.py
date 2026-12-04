"""Desktop interface for managing personal SSH connections."""

from dataclasses import replace
from html import escape
from pathlib import Path
import subprocess
from urllib.parse import urlencode

from PySide6.QtCore import QMimeData, QPoint, Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QInputDialog, QMenu,
    QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QSpinBox,
    QVBoxLayout, QWidget,
)

from ssh_manager.launcher import launch_connection
from ssh_manager.models import Connection
from ssh_manager.storage import ConnectionStore
from ssh_manager.ssh_config import export_config, read_config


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

    def mimeData(self, items: list[QListWidgetItem]) -> QMimeData:
        mime_data = super().mimeData(items)
        if items:
            identifier = items[0].data(Qt.ItemDataRole.UserRole)
            mime_data.setData("application/x-ssh-connection", identifier.encode("utf-8"))
        return mime_data


class GroupList(QListWidget):
    connection_dropped = Signal(str, str)
    order_changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDropIndicatorShown(True)
        self.setAutoScroll(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setMinimumHeight(80)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.source() is self:
            super().dragEnterEvent(event)
        elif isinstance(event.source(), ConnectionList):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        item = self.itemAt(event.position().toPoint())
        if event.source() is self:
            if item is not None and item.data(Qt.ItemDataRole.UserRole)[0] == "all":
                event.ignore()
                return
            super().dragMoveEvent(event)
            return
        if isinstance(event.source(), ConnectionList) and item is not None:
            filter_kind, group = item.data(Qt.ItemDataRole.UserRole)
            if filter_kind == "group":
                super().dragMoveEvent(event)
                event.setDropAction(Qt.DropAction.CopyAction)
                event.accept()
                return
        event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        if event.source() is self:
            super().dropEvent(event)
            if event.isAccepted():
                self.order_changed.emit()
            return
        item = self.itemAt(event.position().toPoint())
        if not isinstance(event.source(), ConnectionList) or item is None:
            event.ignore()
            return
        filter_kind, group = item.data(Qt.ItemDataRole.UserRole)
        if filter_kind != "group":
            event.ignore()
            return
        identifier = bytes(event.mimeData().data("application/x-ssh-connection")).decode("utf-8")
        # Copy action prevents Qt from deleting the source row after reassignment.
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()
        self.connection_dropped.emit(identifier, group)


class ConnectionDialog(QDialog):
    def __init__(self, connection: Connection, parent: QWidget, groups: list[str] | None = None) -> None:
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
        self.group_input = QComboBox()
        self.group_input.addItems(groups or [connection.group])
        self.group_input.setCurrentText(connection.group)
        self.key_input = QLineEdit(connection.key_path)
        self.key_input.setPlaceholderText("Optional — use a key file or your SSH agent")
        key_layout = QHBoxLayout()
        key_layout.addWidget(self.key_input)
        browse_button = QPushButton("Browse…")
        browse_button.clicked.connect(self.browse_key)
        key_layout.addWidget(browse_button)
        form.addRow("Name", self.name_input)
        form.addRow("Address", self.hostname_input)
        form.addRow("Username", self.username_input)
        form.addRow("Port", self.port_input)
        form.addRow("Group", self.group_input)
        form.addRow("Private key", key_layout)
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
            group=self.group_input.currentText(),
            key_path=self.key_input.text().strip(),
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
        self.groups = ["Default"]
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
        brand = QLabel("SSH MANAGER")
        brand.setObjectName("brand")
        sidebar_layout.addWidget(brand)
        sidebar_layout.addSpacing(24)
        self.new_group_button = QPushButton("+  New group")
        self.new_group_button.clicked.connect(self.create_group)
        sidebar_layout.addWidget(self.new_group_button)
        self.group_list = GroupList()
        self.group_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.group_list.customContextMenuRequested.connect(self.show_group_menu)
        self.group_list.connection_dropped.connect(self.move_connection_to_group)
        self.group_list.order_changed.connect(self.save_group_order)
        self.group_list.setToolTip("Right-click a group to rename or delete it. Drag a connection here to move it.")
        self.group_list.currentRowChanged.connect(self.refresh_connections)
        sidebar_layout.addWidget(self.group_list)
        github_icon_path = (Path(__file__).parent / "assets" / "github.svg").as_posix()
        credit_label = QLabel(
            '<a href="https://github.com/adamz01h/vc_sshmanager" '
            'style="color: #ffffff; text-decoration: none;">'
            f'<img src="{github_icon_path}" width="18" height="18" alt="GitHub" />'
            '</a>'
        )
        credit_label.setObjectName("workspace")
        credit_label.setTextFormat(Qt.TextFormat.RichText)
        credit_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        credit_label.setOpenExternalLinks(True)
        credit_label.setToolTip("View SSH Manager on GitHub")
        footer_layout = QHBoxLayout()
        footer_layout.addWidget(credit_label)

        issue_body = (
            "## Summary\nDescribe the problem or request.\n\n"
            "## Steps to reproduce\n1. \n2. \n3. \n\n"
            "## Expected behavior\nWhat should happen?\n\n"
            "## Actual behavior\nWhat happened instead?\n\n"
            "## Environment\n- Operating system and version:\n- App version:\n\n"
            "## Additional details\nAdd screenshots or error messages if helpful.\n"
            "Remove passwords, private keys, and sensitive connection details before submitting.\n"
        )
        issue_parameters = urlencode({"title": "", "body": issue_body})
        issue_url = "https://github.com/adamz01h/vc_sshmanager/issues/new?" + issue_parameters
        issue_icon_path = (Path(__file__).parent / "assets" / "issue.svg").as_posix()
        issue_label = QLabel(
            f'<a href="{escape(issue_url, quote=True)}">'
            f'<img src="{issue_icon_path}" width="18" height="18" alt="Open an issue" />'
            '</a>'
        )
        issue_label.setObjectName("workspace")
        issue_label.setTextFormat(Qt.TextFormat.RichText)
        issue_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        issue_label.setOpenExternalLinks(True)
        issue_label.setToolTip("Open an issue on GitHub")
        issue_label.setAccessibleName("Open an issue on GitHub")
        footer_layout.addWidget(issue_label)
        footer_layout.addStretch()
        sidebar_layout.addLayout(footer_layout)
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
        transfer_layout = QHBoxLayout()
        self.import_button = QPushButton("Import SSH config")
        self.import_button.clicked.connect(self.import_ssh_config)
        export_button = QPushButton("Export SSH config")
        export_button.clicked.connect(self.export_ssh_config)
        transfer_layout.addWidget(self.import_button)
        transfer_layout.addWidget(export_button)
        transfer_layout.addStretch()
        content_layout.addLayout(transfer_layout)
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
            self.groups = list(self.store.groups)
        except (OSError, ValueError) as error:
            self.storage_available = False
            self.connection_list.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
            self.add_button.setEnabled(False)
            self.import_button.setEnabled(False)
            self.new_group_button.setEnabled(False)
            self.group_list.setAcceptDrops(False)
            self.group_list.setDragEnabled(False)
            QMessageBox.critical(self, "Configuration could not be loaded", f"{error}\n\nEditing is disabled to protect your data. Repair the file and restart.")
        self.refresh_groups()

    def import_ssh_config(self) -> None:
        if not self.storage_available:
            return
        filename, selected_filter = QFileDialog.getOpenFileName(
            self, "Import OpenSSH configuration", str(Path.home() / ".ssh" / "config")
        )
        if not filename:
            return
        try:
            result = read_config(Path(filename))
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Could not import SSH config", str(error))
            return
        existing_names = set()
        for connection in self.connections:
            existing_names.add(connection.name.casefold())
        imported_connections = []
        for connection in result.connections:
            if connection.name.casefold() in existing_names:
                result.warnings.append(f"Skipped {connection.name}: a connection with that name already exists.")
            else:
                imported_connections.append(connection)
                existing_names.add(connection.name.casefold())
        summary = f"Import {len(imported_connections)} connections into Default? Existing connections will be kept."
        preview = QMessageBox(self)
        preview.setWindowTitle("Import SSH config")
        preview.setText(summary)
        preview.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        preview.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if result.warnings:
            preview.setInformativeText("Some entries need attention. Expand details to review skipped entries and warnings.")
            preview.setDetailedText("\n".join(result.warnings))
        if preview.exec() != QMessageBox.StandardButton.Ok or not imported_connections:
            return
        self.persist_connections([*self.connections, *imported_connections])

    def export_ssh_config(self) -> None:
        try:
            contents = export_config(self.connections)
        except ValueError as error:
            QMessageBox.warning(self, "Could not export SSH config", str(error))
            return
        filename, selected_filter = QFileDialog.getSaveFileName(
            self, "Export all connections as OpenSSH configuration", str(Path.home() / "ssh-manager-config")
        )
        if not filename:
            return
        destination = Path(filename)
        if destination.resolve() == (Path.home() / ".ssh" / "config").resolve():
            QMessageBox.warning(self, "Choose a separate file", "Export to a separate file, then review and merge it into your SSH config manually.")
            return
        try:
            destination.write_text(contents, encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(self, "Could not export SSH config", str(error))
            return
        QMessageBox.information(self, "Export complete", f"Exported {len(self.connections)} connections.")

    def selected_connection(self) -> Connection | None:
        item = self.connection_list.currentItem()
        if item is None:
            return None
        identifier = item.data(Qt.ItemDataRole.UserRole)
        for connection in self.connections:
            if connection.identifier == identifier:
                return connection
        return None

    def request_group_name(self, title: str, current_name: str = "") -> str | None:
        name, accepted = QInputDialog.getText(self, title, "Group name:", text=current_name)
        if not accepted:
            return None
        name = name.strip()
        if not name:
            QMessageBox.warning(self, title, "Enter a group name.")
            return None
        for existing_name in self.groups:
            if existing_name != current_name and existing_name.casefold() == name.casefold():
                QMessageBox.warning(self, title, "A group with that name already exists.")
                return None
        return name

    def create_group(self) -> None:
        if not self.storage_available:
            return
        name = self.request_group_name("Create group")
        if name is None:
            return
        updated_groups = list(self.groups)
        updated_groups.append(name)
        self.persist_connections(self.connections, updated_groups)

    def show_group_menu(self, position: QPoint) -> None:
        if not self.storage_available:
            return
        item = self.group_list.itemAt(position)
        if item is None:
            return
        filter_kind, group = item.data(Qt.ItemDataRole.UserRole)
        if filter_kind != "group":
            return
        menu = QMenu(self)
        rename_action = menu.addAction("Rename group…")
        delete_action = menu.addAction("Delete group…")
        rename_action.setEnabled(group != "Default")
        delete_action.setEnabled(group != "Default")
        selected_action = menu.exec(self.group_list.viewport().mapToGlobal(position))
        if selected_action == rename_action:
            self.rename_group(group)
        elif selected_action == delete_action:
            self.delete_group(group)

    def rename_group(self, group: str) -> None:
        if not self.storage_available or group == "Default":
            return
        name = self.request_group_name("Rename group", group)
        if name is None or name == group:
            return
        updated_groups = []
        for existing_group in self.groups:
            if existing_group == group:
                updated_groups.append(name)
            else:
                updated_groups.append(existing_group)
        updated_connections = []
        for connection in self.connections:
            if connection.group == group:
                updated_connections.append(replace(connection, group=name))
            else:
                updated_connections.append(connection)
        self.persist_connections(updated_connections, updated_groups)

    def delete_group(self, group: str) -> None:
        if not self.storage_available or group == "Default":
            return
        answer = QMessageBox.question(
            self, "Delete group?", f'Delete "{group}"? Its connections will move to Default.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        updated_groups = []
        for existing_group in self.groups:
            if existing_group != group:
                updated_groups.append(existing_group)
        updated_connections = []
        for connection in self.connections:
            if connection.group == group:
                updated_connections.append(replace(connection, group="Default"))
            else:
                updated_connections.append(connection)
        self.persist_connections(updated_connections, updated_groups)

    def move_connection_to_group(self, identifier: str, group: str) -> None:
        if not self.storage_available or group not in self.groups:
            return
        updated_connections = []
        for connection in self.connections:
            if connection.identifier == identifier:
                updated_connections.append(replace(connection, group=group))
            else:
                updated_connections.append(connection)
        self.persist_connections(updated_connections)

    def save_group_order(self) -> None:
        if not self.storage_available:
            return
        updated_groups = []
        for row in range(self.group_list.count()):
            item = self.group_list.item(row)
            filter_kind, group = item.data(Qt.ItemDataRole.UserRole)
            if filter_kind == "group":
                updated_groups.append(group)
        if not self.persist_connections(self.connections, updated_groups):
            self.refresh_groups()

    def refresh_groups(self) -> None:
        previous_item = self.group_list.currentItem()
        previous_filter = None
        if previous_item is not None:
            previous_filter = previous_item.data(Qt.ItemDataRole.UserRole)
        self.group_list.blockSignals(True)
        self.group_list.clear()
        filters = [("All connections", ("all", ""))]
        groups = list(self.groups)
        for connection in self.connections:
            if connection.group not in groups:
                groups.append(connection.group)
        for group in groups:
            filters.append((group, ("group", group)))
        selected_row = 0
        for label, filter_value in filters:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, filter_value)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled)
            if filter_value[0] == "all":
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDragEnabled)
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
            if filter_kind == "group" and connection.group != filter_group:
                continue
            searchable_text = " ".join([connection.name, connection.hostname, connection.username, connection.group]).casefold()
            if search_text not in searchable_text:
                continue
            authentication_label = "SSH agent / password"
            if connection.key_path:
                authentication_label = "Private key"
            item = QListWidgetItem(f"{connection.name}\n{connection.username}@{connection.hostname}:{connection.port}    •    {connection.group}    •    {authentication_label}")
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

    def persist_connections(self, updated_connections: list[Connection], groups: list[str] | None = None) -> bool:
        try:
            self.store.save(updated_connections, groups)
        except OSError as error:
            QMessageBox.critical(self, "Could not save connections", str(error))
            return False
        self.connections = updated_connections
        self.groups = list(self.store.groups)
        self.refresh_groups()
        return True

    def add_connection(self) -> None:
        connection = Connection.create()
        current_item = self.group_list.currentItem()
        if current_item is not None:
            filter_kind, group = current_item.data(Qt.ItemDataRole.UserRole)
            if filter_kind == "group":
                connection.group = group
        dialog = ConnectionDialog(connection, self, self.groups)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.persist_connections([*self.connections, dialog.connection])

    def edit_connection(self) -> None:
        connection = self.selected_connection()
        if connection is None:
            return
        dialog = ConnectionDialog(connection, self, self.groups)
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
