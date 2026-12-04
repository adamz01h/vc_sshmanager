# SSH Manager v0.1.2

- Import basic host entries from OpenSSH configuration files with a review step before saving.
- Skip duplicate connection names and report unsupported settings or missing key files.
- Export connections as OpenSSH configuration with unique host aliases.
- Export to a separate file for review and manual merging into your existing SSH config.
- Added the MIT license.

Import supports HostName, User, Port, IdentityFile, and matching Host defaults. Include and Match require a simplified file; hosts using other options are skipped with a report. Groups are not included in exports.

Install over the previous version to update. Saved connections and groups are retained.

Download and run **SSHManager-Setup-0.1.2-windows-x64.exe** below. Python is included. Windows OpenSSH Client is required to launch SSH sessions. Passwords and key passphrases are entered in the external terminal.

The installer is unsigned. macOS and Linux installers are not included in this release.
