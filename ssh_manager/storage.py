"""Atomic local storage for connection metadata, never secrets."""

import json
import os
from pathlib import Path
import sys
import tempfile

from ssh_manager.models import Connection


def configuration_path() -> Path:
    if sys.platform == "win32":
        configuration_root = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        configuration_root = Path.home() / "Library" / "Application Support"
    else:
        configuration_root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return configuration_root / "SSH Manager" / "connections.json"


class ConnectionStore:
    def __init__(self, file_path: Path | None = None) -> None:
        self.file_path = file_path or configuration_path()
        self.groups = ["Default"]

    def load(self) -> list[Connection]:
        if not self.file_path.exists():
            return []
        try:
            contents = json.loads(self.file_path.read_text(encoding="utf-8"))
            saved_groups = contents.get("groups", [])
            if not isinstance(saved_groups, list):
                raise ValueError("Invalid group list.")
            groups = []
            for group in saved_groups:
                if not isinstance(group, str) or not group.strip():
                    raise ValueError("Invalid group name.")
                if group == "Personal":
                    group = "Default"
                if group not in groups:
                    groups.append(group)
            if "Default" not in groups:
                groups.insert(0, "Default")
            if contents["version"] != 1:
                raise ValueError("Unsupported configuration version.")
            connections = []
            identifiers = set()
            for entry in contents["connections"]:
                # Older configurations may still include the removed Favorites field.
                entry.pop("favorite", None)
                connection = Connection(**entry)
                if connection.group == "Personal":
                    connection.group = "Default"
                for field_name in ("identifier", "name", "hostname", "username", "group", "key_path"):
                    if not isinstance(getattr(connection, field_name), str):
                        raise ValueError("Invalid text field in configuration.")
                if type(connection.port) is not int or not 1 <= connection.port <= 65535:
                    raise ValueError("Invalid port in configuration.")
                if not connection.identifier or connection.identifier in identifiers:
                    raise ValueError("Missing or duplicate connection identifier.")
                identifiers.add(connection.identifier)
                if connection.group not in groups:
                    groups.append(connection.group)
                connections.append(connection)
            self.groups = groups
            return connections
        except (ValueError, TypeError, KeyError) as error:
            raise ValueError(f"Cannot read {self.file_path}. The file has been preserved. {error}") from error

    def save(self, connections: list[Connection], groups: list[str] | None = None) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        saved_groups = list(self.groups)
        if groups is not None:
            saved_groups = list(groups)
        for connection in connections:
            if connection.group not in saved_groups:
                saved_groups.append(connection.group)
        contents = {"version": 1, "connections": [], "groups": saved_groups}
        for connection in connections:
            contents["connections"].append(connection.to_dictionary())
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.file_path.parent, delete=False) as temporary_file:
                temporary_path = Path(temporary_file.name)
                json.dump(contents, temporary_file, indent=2, ensure_ascii=False)
                temporary_file.write("\n")
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_path, self.file_path)
            self.groups = saved_groups
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()
