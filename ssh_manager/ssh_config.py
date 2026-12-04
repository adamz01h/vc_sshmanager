"""Import and export the host fields supported by this launcher.

Never execute configuration commands. Unsupported configuration is reported
instead of guessing how advanced SSH options should be translated.
"""

from dataclasses import dataclass, replace
from fnmatch import fnmatchcase
import getpass
from pathlib import Path
import re
import shlex

from ssh_manager.models import Connection


@dataclass
class ImportResult:
    connections: list[Connection]
    warnings: list[str]


def matches_host(alias: str, patterns: list[str]) -> bool:
    matched = False
    for pattern in patterns:
        if pattern.startswith("!"):
            if fnmatchcase(alias.lower(), pattern[1:].lower()):
                return False
        elif fnmatchcase(alias.lower(), pattern.lower()):
            matched = True
    return matched


def read_config(file_path: Path) -> ImportResult:
    blocks = []
    patterns = ["*"]
    options = []
    aliases = []
    warnings = []
    supported_options = {"hostname", "user", "port", "identityfile"}
    for line_number, line in enumerate(file_path.read_text(encoding="utf-8-sig").splitlines(), 1):
        stripped_line = line.strip()
        if not stripped_line or stripped_line.startswith("#"):
            continue
        # Only the keyword separator is normalized; '=' inside a value is preserved.
        normalized_line = re.sub(r"^([^\s=]+)\s*=\s*", r"\1 ", stripped_line)
        try:
            tokens = shlex.split(normalized_line, comments=True)
        except ValueError as error:
            raise ValueError(f"Line {line_number}: {error}") from error
        if len(tokens) < 2:
            raise ValueError(f"Line {line_number}: expected a keyword and value.")
        keyword = tokens[0].lower()
        values = tokens[1:]
        if keyword in ("include", "match"):
            raise ValueError(f"Line {line_number}: {tokens[0]} is not supported. Import a file with explicit Host entries instead.")
        if keyword == "host":
            blocks.append((patterns, options))
            patterns = values
            options = []
            for alias in values:
                if not any(character in alias for character in "*?![") and alias not in aliases:
                    aliases.append(alias)
        else:
            if keyword in supported_options and len(values) != 1:
                raise ValueError(f"Line {line_number}: quote values containing spaces.")
            options.append((keyword, values[0]))
    blocks.append((patterns, options))

    connections = []
    for alias in aliases:
        resolved_options = {}
        unsupported_options = set()
        for block_patterns, block_options in blocks:
            if not matches_host(alias, block_patterns):
                continue
            for keyword, value in block_options:
                if keyword not in supported_options:
                    unsupported_options.add(keyword)
                elif keyword not in resolved_options:
                    resolved_options[keyword] = value
                elif keyword == "identityfile":
                    unsupported_options.add("multiple IdentityFile entries")
        if unsupported_options:
            warnings.append(f"Skipped {alias}: unsupported options: {', '.join(sorted(unsupported_options))}.")
            continue
        try:
            connection = Connection.create()
            connection.name = alias
            connection.hostname = resolved_options.get("hostname", alias).replace("%h", alias)
            connection.username = resolved_options.get("user", getpass.getuser())
            connection.port = int(resolved_options.get("port", "22"))
            key_path = resolved_options.get("identityfile", "")
            key_path = key_path.replace("%d", str(Path.home())).replace("%h", connection.hostname)
            key_path = key_path.replace("%r", connection.username)
            if "%" in key_path or "%" in connection.hostname:
                raise ValueError("unsupported token expansion")
            if key_path.lower() == "none":
                raise ValueError("IdentityFile none is not supported")
            if key_path:
                expanded_path = Path(key_path).expanduser()
                if not expanded_path.is_absolute():
                    expanded_path = Path.home() / ".ssh" / expanded_path
                connection.key_path = str(expanded_path)
            # Keep missing key references editable; report them without losing the host.
            replace(connection, key_path="").validate()
            if connection.key_path and not Path(connection.key_path).is_file():
                warnings.append(f"{alias}: key file is missing; update its path before connecting.")
            connections.append(connection)
        except ValueError as error:
            warnings.append(f"Skipped {alias}: {error}")
    if not aliases:
        warnings.append("No explicit Host aliases found. Wildcard Host rules do not create connections.")
    return ImportResult(connections, warnings)


def quoted_value(value: str) -> str:
    if any(character in value for character in "\r\n\x00"):
        raise ValueError("Configuration values cannot contain line breaks or null characters.")
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def export_config(connections: list[Connection]) -> str:
    lines = ["# Exported by SSH Manager. Groups are not part of OpenSSH configuration.", ""]
    used_aliases = set()
    for connection in connections:
        replace(connection, key_path="").validate()
        base_alias = re.sub(r"[^A-Za-z0-9_.-]+", "-", connection.name).strip("-.")
        if not base_alias:
            base_alias = "server"
        alias = base_alias
        suffix = 2
        while alias.lower() in used_aliases:
            alias = f"{base_alias}-{suffix}"
            suffix += 1
        used_aliases.add(alias.lower())
        lines.extend([f"Host {alias}", f"    HostName {quoted_value(connection.hostname)}",
                      f"    User {quoted_value(connection.username)}", f"    Port {connection.port}"])
        if connection.key_path:
            lines.append(f"    IdentityFile {quoted_value(connection.key_path)}")
        lines.append("")
    return "\n".join(lines)
