"""Behavioral checks for storage and SSH argument safety."""

from pathlib import Path
import tempfile
import unittest

from ssh_manager.launcher import ssh_arguments
from ssh_manager.models import Connection
from ssh_manager.storage import ConnectionStore


class ConnectionTests(unittest.TestCase):
    def connection(self) -> Connection:
        return Connection("test-id", "Production", "example.com", "admin")

    def test_arguments_keep_host_separate_from_options(self) -> None:
        self.assertEqual(ssh_arguments(self.connection()), ["ssh", "-p", "22", "-l", "admin", "--", "example.com"])

    def test_option_like_host_is_rejected(self) -> None:
        connection = self.connection()
        connection.hostname = "-oProxyCommand=bad"
        with self.assertRaises(ValueError):
            ssh_arguments(connection)

    def test_missing_key_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            connection = self.connection()
            connection.key_path = str(Path(directory) / "missing-key")
            with self.assertRaises(ValueError):
                connection.validate()

    def test_storage_round_trip_and_update(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = ConnectionStore(Path(directory) / "connections.json")
            self.assertEqual(store.load(), [])
            connection = self.connection()
            store.save([connection])
            self.assertEqual(store.load(), [connection])
            connection.name = "Updated name"
            store.save([connection])
            self.assertEqual(store.load()[0].name, "Updated name")
            store.save([])
            self.assertEqual(store.load(), [])

    def test_corrupt_configuration_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "connections.json"
            path.write_text("broken configuration", encoding="utf-8")
            with self.assertRaises(ValueError):
                ConnectionStore(path).load()
            self.assertEqual(path.read_text(encoding="utf-8"), "broken configuration")

    def test_empty_groups_survive_reload(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "connections.json"
            store = ConnectionStore(path)
            store.save([], ["Default", "Production"])
            reloaded_store = ConnectionStore(path)
            self.assertEqual(reloaded_store.load(), [])
            self.assertEqual(reloaded_store.groups, ["Default", "Production"])

    def test_legacy_favorites_are_ignored_and_removed_on_save(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "connections.json"
            connection = self.connection()
            entry = connection.to_dictionary()
            entry["favorite"] = True
            path.write_text(json.dumps({"version": 1, "connections": [entry]}), encoding="utf-8")
            store = ConnectionStore(path)
            self.assertEqual(store.load(), [connection])
            store.save([connection])
            self.assertNotIn("favorite", path.read_text(encoding="utf-8"))

    def test_personal_group_migrates_to_default(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "connections.json"
            connection = self.connection()
            connection.group = "Personal"
            contents = {
                "version": 1,
                "groups": ["Personal", "Default"],
                "connections": [connection.to_dictionary()],
            }
            path.write_text(json.dumps(contents), encoding="utf-8")
            store = ConnectionStore(path)
            connections = store.load()
            self.assertEqual(connections[0].group, "Default")
            self.assertEqual(store.groups, ["Default"])
            store.save(connections)
            self.assertNotIn("Personal", path.read_text(encoding="utf-8"))

    def test_legacy_connections_supply_groups(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "connections.json"
            connection = self.connection()
            connection.group = "Legacy group"
            contents = {"version": 1, "connections": [connection.to_dictionary()]}
            path.write_text(json.dumps(contents), encoding="utf-8")
            store = ConnectionStore(path)
            self.assertEqual(store.load(), [connection])
            self.assertEqual(store.groups, ["Default", "Legacy group"])


if __name__ == "__main__":
    unittest.main()
