"""Build the Windows application and optionally compile its installer."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, help="Path to Inno Setup's ISCC.exe")
    arguments = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Build Windows installers on Windows.")

    repository_path = Path(__file__).resolve().parent.parent
    build_path = repository_path / "build"
    build_path.mkdir(exist_ok=True)
    icon_path = build_path / "terminal.ico"
    application = QApplication([])
    icon = QIcon(str(repository_path / "ssh_manager" / "assets" / "terminal.svg"))
    if not icon.pixmap(256, 256).save(str(icon_path), "ICO"):
        raise RuntimeError("Could not generate the Windows application icon.")

    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
         "--name", "SSHManager", "--icon", str(icon_path),
         "--paths", str(repository_path),
         "--add-data", f"{repository_path / 'ssh_manager' / 'assets'}:ssh_manager/assets",
         "--distpath", str(repository_path / "dist"), "--workpath", str(build_path / "pyinstaller"),
         "--specpath", str(build_path), str(repository_path / "packaging" / "entrypoint.py")],
        cwd=repository_path,
        check=True,
    )

    compiler_path = arguments.compiler
    if compiler_path is None:
        compiler_executable = shutil.which("ISCC.exe")
        if compiler_executable:
            compiler_path = Path(compiler_executable)
        else:
            program_files = Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
            compiler_path = program_files / "Inno Setup 6" / "ISCC.exe"
    if not compiler_path.is_file():
        print("Standalone app built at dist/SSHManager/SSHManager.exe.")
        raise SystemExit("Installer compiler missing. Install Inno Setup 6 or pass --compiler PATH.")
    subprocess.run([str(compiler_path.resolve()), str(repository_path / "packaging" / "windows.iss")], check=True)
    print("Installer created in dist/installer.")


if __name__ == "__main__":
    main()
