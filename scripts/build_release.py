"""Build and smoke-test the Windows portable app and per-user setup."""
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_version(source):
    for node in ast.parse(source.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(name, ast.Name) and name.id == "APP_VERSION" for name in node.targets
        ):
            return ast.literal_eval(node.value)
    raise ValueError("APP_VERSION missing")


def create_portable_zip(app, archive):
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as output:
        for path in sorted(app.rglob("*")):
            if path.is_file():
                output.write(path, path.relative_to(app.parent).as_posix())


def pyinstaller(*args):
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", *map(str, args)],
                   cwd=ROOT, check=True)


def main():
    if sys.platform != "win32":
        raise SystemExit("Build the Windows packages on Windows.")
    version = read_version(ROOT / "config.py")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory(dir=ROOT / "build" if (ROOT / "build").exists() else None) as scratch:
        stage = Path(scratch)
        pyinstaller("--workpath", stage / "work-app", "--distpath", stage, ROOT / "Rajon_Tracker.spec")
        app = stage / "Rajon_Tracker"
        diagnostic = stage / "frozen-smoke.log"
        try:
            subprocess.run([app / "Rajon_Tracker.exe", "--self-test", "--check-encoder",
                            "--diagnostic-log", diagnostic], cwd=stage, check=True, timeout=90)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if diagnostic.is_file():
                print(diagnostic.read_text(encoding="utf-8"), file=sys.stderr)
            raise
        print("Frozen startup and Windows screen encoder checks passed.", flush=True)

        portable = stage / f"Rajon_Tracker_{version}_Windows_x64_Portable.zip"
        create_portable_zip(app, portable)
        with zipfile.ZipFile(portable) as archive:
            invalid_member = archive.testzip()
            if invalid_member or "Rajon_Tracker/Rajon_Tracker.exe" not in archive.namelist():
                raise RuntimeError(f"Portable archive verification failed: {invalid_member}")
        portable.replace(stage / "payload.zip")
        release = stage / "release.json"
        release.write_text(json.dumps({"version": version}), encoding="utf-8")
        setup_name = f"Rajon_Tracker_{version}_Windows_x64_Setup"
        pyinstaller("--workpath", stage / "work-setup", "--specpath", stage,
                    "--distpath", stage, "--onefile", "--windowed", "--name", setup_name,
                    "--icon", ROOT / "assets/icons/rajon_tracker.ico",
                    "--add-data", f"{stage / 'payload.zip'}:.",
                    "--add-data", f"{release}:.",
                    ROOT / "installers/windows/setup_installer.py")

        subprocess.run([stage / f"{setup_name}.exe", "--self-test"],
                       cwd=stage, check=True, timeout=180)
        print("Setup payload extraction and extracted startup checks passed.", flush=True)

        checksum_lines = []
        for source, filename in ((stage / "payload.zip", portable.name),
                                 (stage / f"{setup_name}.exe", f"{setup_name}.exe")):
            with source.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            destination = dist / filename
            temp_destination = destination.with_suffix(destination.suffix + ".tmp")
            with source.open("rb") as stream, temp_destination.open("wb") as output:
                shutil.copyfileobj(stream, output)
            os.replace(temp_destination, destination)
            checksum_lines.append(f"{digest}  {filename}\n")
        (dist / f"Rajon_Tracker_{version}_SHA256SUMS.txt").write_text(
            "".join(checksum_lines), encoding="utf-8"
        )


if __name__ == "__main__":
    main()
