from pathlib import Path
import tempfile
import unittest

from ssh_manager.models import Connection
from ssh_manager.ssh_config import export_config, read_config


class ConfigTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config"
            path.write_text(text, encoding="utf-8")
            return read_config(path)

    def test_aliases_defaults_and_first_value(self):
        result = self.parse('Host web api\n HostName=example.com\n User deploy\nHost * !api\n Port 2222\nHost *\n User ignored\n')
        self.assertEqual([connection.name for connection in result.connections], ["web", "api"])
        self.assertEqual([connection.port for connection in result.connections], [2222, 22])
        self.assertEqual(result.connections[0].username, "deploy")

    def test_advanced_hosts_are_reported(self):
        result = self.parse("Host remote\n ProxyJump gateway\nHost simple\n User admin\n")
        self.assertEqual([connection.name for connection in result.connections], ["simple"])
        self.assertIn("proxyjump", result.warnings[0])

    def test_include_and_match_are_not_executed(self):
        for directive in ("Include other", "Match exec something"):
            with self.assertRaises(ValueError):
                self.parse(directive)

    def test_export_round_trip_unique_aliases(self):
        connections = [Connection("one", "Web server", "example.com", "admin", port=2222),
                       Connection("two", "Web server", "192.0.2.1", "deploy")]
        result = self.parse(export_config(connections))
        self.assertEqual([connection.name for connection in result.connections], ["Web-server", "Web-server-2"])
        self.assertEqual(result.connections[0].port, 2222)

    def test_export_prevents_config_injection(self):
        connection = Connection("one", "Example", "example.com", "admin", key_path="key\nProxyCommand bad")
        with self.assertRaises(ValueError):
            export_config([connection])
