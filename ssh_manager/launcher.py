"""Launch system SSH in an external terminal without shell interpolation."""

from pathlib import Path
import shutil
import subprocess
import sys

from ssh_manager.models import Connection


def ssh_arguments(connection: Connection) -> list[str]:
    connection.validate()
    arguments = ["ssh", "-p", str(connection.port), "-l", connection.username]
    if connection.key_path:
        arguments.extend(["-i", str(Path(connection.key_path).expanduser())])
    arguments.extend(["--", connection.hostname])
    return arguments


def launch_connection(connection: Connection) -> None:
    arguments = ssh_arguments(connection)
    if shutil.which("ssh") is None:
        raise RuntimeError("OpenSSH was not found. Install the OpenSSH client and add it to PATH.")
    if sys.platform == "win32":
        subprocess.Popen(arguments, creationflags=subprocess.CREATE_NEW_CONSOLE)
        return
    if sys.platform == "darwin":
        # AppleScript receives a shell command built with POSIX-safe argument quoting.
        import shlex
        command = shlex.join(arguments)
        escaped_command = command.replace("\\", "\\\\").replace('"', '\\"')
        script = f'tell application "Terminal"\nactivate\ndo script "{escaped_command}"\nend tell'
        subprocess.run(["osascript", "-e", script], check=True, capture_output=True)
        return
    terminal_options = [
        ("gnome-terminal", ["--"]),
        ("konsole", ["-e"]),
        ("xfce4-terminal", ["--execute"]),
        ("xterm", ["-e"]),
    ]
    for executable, separator in terminal_options:
        if shutil.which(executable):
            subprocess.Popen([executable, *separator, *arguments])
            return
    raise RuntimeError("Install a supported terminal: GNOME Terminal, Konsole, Xfce Terminal, or xterm.")
