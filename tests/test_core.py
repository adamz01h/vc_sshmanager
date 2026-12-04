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


if __name__ == "__main__":
    unittest.main()
