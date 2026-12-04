# SSH Manager

A personal SSH launcher with a dark desktop interface. Add, edit, delete, search, group, and favorite connections. Double-click a connection or select **Connect** to open system SSH in an external terminal.

## Run

Install Python 3.11 or newer and the system OpenSSH client, then run from this directory:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ssh_manager
```

On macOS and Linux, use `.venv/bin/python` instead. With uv installed, `uv venv --python 3.12` and `uv pip install -r requirements.txt` also work.

## Connections and authentication

Use **New connection** to enter a name, hostname/IP, username, port, group, and optional private key path. Select a connection to edit or delete it. Favorites and groups appear in the sidebar. Search includes names, addresses, usernames, and groups.

Drag connections up or down to change their order. The order is saved across restarts. Reordering in a group, favorites, or search view changes only the visible connections' slots; hidden connections stay in place. New connections appear at the end.

The app saves metadata under the operating system's user configuration directory; the exact path appears in the status bar. Writes are atomic. An unreadable configuration disables editing so it cannot be accidentally overwritten.

Passwords and key passphrases are prompted for by SSH in the terminal. Existing SSH agents and SSH configuration remain available. Saved passwords, credential-store integration, custom terminal selection, encrypted export, and packaged installers are not implemented in this first version. Private key contents are never copied into the configuration.

Windows uses an OpenSSH console window. macOS uses Terminal via AppleScript. Linux detects GNOME Terminal, Konsole, Xfce Terminal, or xterm. The external terminal handles server fingerprint verification and authentication errors. A successful launch does not imply a successful SSH connection. Terminal windows may close when SSH exits.

## Verification

```powershell
python -m unittest discover -s tests -v
```

The platform launch adapters need real-device testing on Windows, macOS, and Linux before release.
