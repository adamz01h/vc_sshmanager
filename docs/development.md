# Development

SSH Manager uses Python, PySide6 Essentials, and Python's standard library. Build tools are separate from runtime dependencies.

## Run from source

Install Python 3.11 or newer and the system OpenSSH client. From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ssh_manager
```

On macOS and Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ssh_manager
```

With uv, use `uv venv --python 3.12` and `uv pip install -r requirements.txt` to prepare the environment.

## Tests

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
$env:QT_QPA_PLATFORM = 'offscreen'
$env:QT_QPA_FONTDIR = 'C:\Windows\Fonts'
.venv\Scripts\python -m tests.smoke_interface
```

Platform launch adapters need real-device testing before claiming support for a release.

## Windows installer

Build on Windows with Inno Setup 6 installed:

```powershell
uv pip install -r requirements-build.txt
$env:PYTHONPATH = (Get-Location).Path
.venv\Scripts\python packaging\build_windows.py
```

Use `--compiler "PATH\TO\ISCC.exe"` for a compiler outside its standard location. The local compiler used during initial setup is `build\tools\inno\ISCC.exe`, if present.

The installer is written to `dist/installer/`. The standalone application is `dist/SSHManager/SSHManager.exe`; distribute the entire application folder together. Generated files and local compiler tools are ignored by Git. Installers are currently unsigned.

Release notes live in `packaging/release-notes.md`. The optional GitHub Actions workflow builds Windows releases from version tags when Actions are enabled. The installer version and asset names currently use `0.1.1`; update them together before releasing a new version. Repository Actions are currently disabled, so releases are uploaded manually.

## Screenshots

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONPATH = (Get-Location).Path
.venv\Scripts\python packaging\capture_screenshot.py
```

This captures the actual interface and editor with temporary storage and fictional data. It does not read or modify saved connections. Images are written to `docs/screenshots/`.
