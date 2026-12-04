# SSH Manager

**Your servers, one click away.**

A desktop SSH launcher for keeping your connections organized. Save server details, arrange them into groups, and open sessions in an external terminal from a clean, local-first interface.

[Download for Windows](https://github.com/adamz01h/vc_sshmanager/releases) · [Report an issue](https://github.com/adamz01h/vc_sshmanager/issues/new) · [Developer guide](docs/development.md)

![SSH Manager showing grouped sample connections in its dark interface](docs/screenshots/ssh-manager.png)

## Features

- **Manage connections:** add, edit, and remove servers with saved addresses, usernames, ports, and SSH key paths.
- **Organize your workspace:** create, rename, and delete groups, including empty groups.
- **Drag and drop:** reorder connections or move them onto a sidebar group.
- **Find servers quickly:** search by connection name, address, username, or group.
- **Keep your workflow:** launch system SSH in an external terminal with existing SSH keys and agents.
- **Stay local:** connection metadata is stored on your device. No account or cloud service is required.

## Install

### Windows x64

1. Open [GitHub Releases](https://github.com/adamz01h/vc_sshmanager/releases) and download the Windows setup `.exe` from the release assets.
2. Run the installer. It installs for your user account and offers a desktop shortcut.
3. Open **SSH Manager** from the Start menu.

Python is included in the installer. The **OpenSSH Client** must be available on your system; check by running `ssh -V` in a terminal. If it is missing, install OpenSSH Client through Windows Optional Features.

The installer is currently unsigned. Saved connections are retained when upgrading or uninstalling.

### macOS and Linux

Source launch support is included for macOS and Linux. Packaged installers are currently available for Windows only; the macOS and Linux launch adapters still need testing on real devices. See [running from source](docs/development.md#run-from-source).

## Get started

1. Select **New connection** and enter a name, server address, username, and port.
2. Choose a group and, optionally, an existing private key file.
3. Save the connection, then double-click it or select **Connect**.

SSH opens in an external terminal, where you confirm the server fingerprint and enter any required password or key passphrase.

![Connection editor with sample server details, group selection, and private key picker](docs/screenshots/connection-editor.png)

*Screenshots use fictional sample connections.*

## Organize connections

Select **New group** to create a group. Right-click a group to rename or delete it. The sidebar scrolls when the group list grows.

Drag sidebar groups up or down to arrange them. Their order is saved across restarts; **All connections** stays at the top.

Drag a connection onto a group to move it, or change its group through **Edit**. Deleting a group keeps its connections and moves them to **Default**. The Default group is always available and cannot be renamed or deleted.

Drag connections up or down to change their saved order. In a filtered view, only visible connections change positions; hidden connections stay in place.

## Authentication and local data

Use **Import SSH config** to load explicit hosts from `~/.ssh/config` or another OpenSSH configuration file. Review the import summary before saving. Existing connection names are skipped; imported hosts go into Default. Basic HostName, User, Port, and IdentityFile fields and matching Host defaults are supported. Hosts using other options are skipped with a report; Include and Match require a simplified file. Missing key files are reported for correction in the editor.

Use **Export SSH config** to export all connections to a separate file for review and manual merging. Export generates unique SSH-safe aliases from connection names. Groups and advanced SSH settings are not exported, and the app will not directly overwrite `~/.ssh/config`.

SSH Manager stores connection details and references to key files. Passwords and key passphrases are entered in the terminal; the app does not save them. Private key contents stay in their original files.

Connection metadata is saved as JSON in your operating system's user configuration directory. This file is not encrypted, so treat saved addresses and usernames as private. Writes are atomic, and editing is disabled if the configuration cannot be read to protect existing data.

Windows opens an OpenSSH console window, macOS uses Terminal, and Linux detects GNOME Terminal, Konsole, Xfce Terminal, or xterm. Authentication, server identity checks, and connection errors are handled by SSH in that terminal.

## Support and development

Found a problem or have a suggestion? [Open an issue](https://github.com/adamz01h/vc_sshmanager/issues/new) with your operating system, app version, and steps to reproduce it. You can also use the issue icon inside the app. Remove sensitive connection details from screenshots and logs before sharing them.

For source setup, tests, and installer builds, see the [developer guide](docs/development.md). Project goals and readability standards are documented in [AGENTS.md](AGENTS.md).

## License

Open source under the [MIT License](LICENSE).
