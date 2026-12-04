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

    def load(self) -> list[Connection]:
        if not self.file_path.exists():
            return []
        try:
            contents = json.loads(self.file_path.read_text(encoding="utf-8"))
            if contents["version"] != 1:
                raise ValueError("Unsupported configuration version.")
            connections = []
            identifiers = set()
            for entry in contents["connections"]:
                connection = Connection(**entry)
                for field_name in ("identifier", "name", "hostname", "username", "group", "key_path"):
                    if not isinstance(getattr(connection, field_name), str):
                        raise ValueError("Invalid text field in configuration.")
                if type(connection.port) is not int or not 1 <= connection.port <= 65535:
                    raise ValueError("Invalid port in configuration.")
                if type(connection.favorite) is not bool:
                    raise ValueError("Invalid favorite value in configuration.")
                if not connection.identifier or connection.identifier in identifiers:
                    raise ValueError("Missing or duplicate connection identifier.")
                identifiers.add(connection.identifier)
                connections.append(connection)
            return connections
        except (ValueError, TypeError, KeyError) as error:
            raise ValueError(f"Cannot read {self.file_path}. The file has been preserved. {error}") from error

    def save(self, connections: list[Connection]) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        contents = {"version": 1, "connections": []}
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
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()
