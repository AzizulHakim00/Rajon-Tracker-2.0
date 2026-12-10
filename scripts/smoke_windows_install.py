"""Verify the actual setup lifecycle on a disposable GitHub-hosted Windows VM."""

import argparse
import hashlib
import os
import platform
import subprocess
import sys
import tempfile
import time
import winreg
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from installers.windows import setup_installer as installer


def registration():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, installer.UNINSTALL_KEY) as key:
            return winreg.QueryValueEx(key, "InstallLocation")[0]
    except FileNotFoundError:
        return None


def run(*args):
    subprocess.run(args, check=True, timeout=180)


def run_setup(*args):
    with tempfile.TemporaryDirectory(prefix="rajon-setup-diagnostic-") as folder:
        log = Path(folder) / "diagnostic.log"
        try:
            run(*args, "--diagnostic-log", log)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if log.is_file():
                print(log.read_text(encoding="utf-8"), file=sys.stderr, flush=True)
            raise


def file_hash(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setup", type=Path)
    args = parser.parse_args()
    require(os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
            "Use a disposable GitHub-hosted runner for this installation test.")
    paths = installer.resolve_paths()
    keys = ("install_dir", "app_data_dir", "start_menu_dir", "desktop_shortcut")
    require(registration() is None and not any(paths[key].exists() for key in keys),
            "The current Windows profile already contains a Rajon Tracker installation or data.")
    print(f"Testing full per-user installation on {platform.platform()}", flush=True)

    setup = args.setup.resolve(strict=True)
    run_setup(setup, "--silent")
    install_dir = paths["install_dir"]
    app = install_dir / installer.APP_EXE_NAME
    uninstaller = install_dir / installer.UNINSTALL_EXE_NAME
    links = [paths[key] for key in ("app_shortcut", "uninstall_shortcut", "desktop_shortcut")]
    require(app.is_file() and uninstaller.is_file(), "Installed executables are missing.")
    require(all(path.is_file() for path in links), "Expected Windows shortcuts are missing.")
    require(registration() == str(install_dir), "Windows uninstall registration is missing.")
    run(app, "--self-test", "--check-encoder")
    print("PASS silent installation, shortcuts, registration and installed executable startup", flush=True)

    paths["app_data_dir"].mkdir(parents=True, exist_ok=True)
    data = paths["app_data_dir"] / "qa-user-data.txt"
    data.write_text("Synthetic data retained during setup and uninstall.\n", encoding="utf-8")
    checksum = file_hash(data)
    run_setup(setup, "--silent")
    require(file_hash(data) == checksum and all(path.is_file() for path in links),
            "Reinstall altered profile data or removed shortcuts.")
    print("PASS reinstall with existing user data", flush=True)

    run_setup(uninstaller, "--uninstall", "--silent")
    deadline = time.monotonic() + 30
    while install_dir.exists() and time.monotonic() < deadline:
        time.sleep(0.25)
    require(not install_dir.exists(), "Uninstall did not remove the program directory.")
    require(registration() is None and not any(path.exists() for path in links),
            "Uninstall left shortcuts or registration behind.")
    require(file_hash(data) == checksum, "Uninstall altered profile data.")
    print("PASS registered uninstaller removed program and shortcuts and preserved profile data", flush=True)


if __name__ == "__main__":
    main()
