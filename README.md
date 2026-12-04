# SSH Manager

A personal SSH launcher with a dark desktop interface. Add, edit, delete, search, and group connections. Double-click a connection or select **Connect** to open system SSH in an external terminal.

![SSH Manager with fictional sample connections](docs/screenshots/ssh-manager.png)

## Run

Install Python 3.11 or newer and the system OpenSSH client, then run from this directory:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ssh_manager
```

On macOS and Linux, use `.venv/bin/python` instead. With uv installed, `uv venv --python 3.12` and `uv pip install -r requirements.txt` also work.

## Connections and authentication

Use **New connection** to enter a name, hostname/IP, username, port, group, and optional private key path. Select a connection to edit or delete it. Groups appear in the sidebar. Search includes names, addresses, usernames, and groups.

Use **New group** to create a group, including an empty one. Right-click a group to rename or delete it. Deleting a group moves its connections to **Default**, which cannot be renamed or deleted. Drag a connection onto a sidebar group to reassign it, or select its group in the connection editor. The sidebar scrolls when groups exceed the available space.

Drag connections up or down to change their order. The order is saved across restarts. Reordering in a group or search view changes only the visible connections' slots; hidden connections stay in place. New connections appear at the end.

The app saves metadata under the operating system's user configuration directory. Writes are atomic. An unreadable configuration disables editing so it cannot be accidentally overwritten.

Passwords and key passphrases are prompted for by SSH in the terminal. Existing SSH agents and SSH configuration remain available. Saved passwords, credential-store integration, custom terminal selection, and encrypted export are not implemented in this first version. Private key contents are never copied into the configuration.

Windows uses an OpenSSH console window. macOS uses Terminal via AppleScript. Linux detects GNOME Terminal, Konsole, Xfce Terminal, or xterm. The external terminal handles server fingerprint verification and authentication errors. A successful launch does not imply a successful SSH connection. Terminal windows may close when SSH exits.

## Verification

```powershell
python -m unittest discover -s tests -v
```

The platform launch adapters need real-device testing on Windows, macOS, and Linux before release.

## Windows installer

Download the installer from [GitHub Releases](https://github.com/adamz01h/vc_sshmanager/releases/latest).

Run `dist/installer/SSHManager-Setup-0.1.0-windows-x64.exe` to install for the current user. Python is bundled. Setup creates a Start menu shortcut, offers a desktop shortcut, and includes an uninstaller. Saved connections remain in the user configuration directory when upgrading or uninstalling. Windows OpenSSH Client must be installed separately if it is not already available.

To rebuild on Windows, install the build requirements and Inno Setup 6:

```powershell
uv pip install -r requirements-build.txt
.venv\Scripts\python packaging\build_windows.py
```

Use `--compiler "PATH\TO\ISCC.exe"` when the compiler is installed outside its standard location. For the local build tool downloaded during initial setup, use `--compiler "build\tools\inno\ISCC.exe"`.

Build dependencies are separate from application dependencies. The standalone application folder is `dist/SSHManager`; keep the entire folder together. Generated files and local compiler tools are ignored by Git. The installer is currently unsigned. macOS and Linux packages need their own platform builds and are not provided yet.
