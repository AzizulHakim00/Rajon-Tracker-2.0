# Rajon Tracker

Rajon Tracker is an offline Windows desktop app for tracking time on projects and exams. It stores sessions and optional activity details in a local SQLite database and exports project reports to Excel or PDF.

**Version 1.2.1 release candidate · Windows 11 x64**

## Features

- Organize regular projects and one-session exam projects in a searchable dashboard.
- Start, pause, resume, and finish a timer. The app pauses after inactivity and saves progress periodically for recovery after an interruption.
- Choose whether to record the foreground application and window title during active sessions.
- Export session history and recorded activity with your university or organization name.

The dashboard shows the current foreground app or browser tab title. AI-related highlights use recorded titles and app names, such as ChatGPT, Claude, Gemini, and Perplexity Comet.

## Run on Windows

Install 64-bit Python 3.13 and run these commands in PowerShell.

```powershell
git clone https://github.com/AzizulHakim00/Tracker-v2.git
cd Tracker-v2
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe main.py
```

On first launch, enter your university or organization, or use `Independent`. You can change your profile and activity recording settings later. After installation, the app runs offline.

## Repository layout

| Path | Contents |
| --- | --- |
| `main.py`, `config.py`, `database.py` | App entry point, settings, and SQLite storage |
| `ui/`, `assets/` | Windows, dialogs, styles, and icons |
| `services/` | Session tracking, idle detection, foreground monitoring, and report export |
| `scripts/`, `installers/windows/`, `Rajon_Tracker.spec` | Source archiving, Windows installer source, and PyInstaller configuration |
| `tests/`, `.github/workflows/` | Regression tests and Windows CI configuration |
| `docs/` | Architecture, privacy, and release notes |

## Activity recording

Enable **Settings → Activity** and start or resume a timer to save foreground app and window title information. Pause or stop ends the current activity entry. Saving the setting takes effect during an active session. Previously saved activity remains in the local database. The **Project Usage Breakdown** shows whether activity tracking is off, ready, paused, or reading a window. Switch between tabs and allow a second for the next foreground sample. Only the tab currently shown in the foreground browser is sampled. If its title gives no clue about the site, the app shows the recorded title without guessing the address.

## Screen recording

1. Start a project timer on Windows, select **Record screen**, and confirm.
2. The status bar and window title show when capture is active. Use **Stop recording** to save. Pausing or ending the timer also stops capture. Start a new recording after resuming the timer.
3. Use **Recordings folder** to open your local videos. Files use H.264 MP4 and contain the desktop image from all visible displays. Capture has no audio.

Leave the app open while it displays **Saving video**. If the encoder fails, the dashboard reports an error and you can retry. An interrupted capture may leave a `.part` file. Finalized videos have the `.mp4` extension. Existing project history is independent of those files.

## Checks and packaging

Run the isolated startup check after installing dependencies.

```powershell
.\.venv\Scripts\python.exe -B main.py --self-test --check-encoder
.\.venv\Scripts\python.exe scripts/build_release.py
```

The Windows build writes a portable ZIP, per-user setup EXE, and SHA-256 checksums to `dist/`. The build smoke-tests the frozen app and verifies that its FFmpeg binary provides desktop capture and H.264 encoding. See the [release checklist](docs/RELEASE_CHECKLIST.md).

## Local data

The app stores its database, diagnostic logs, and default exports under `%LOCALAPPDATA%\Rajon Tracker`. Use Settings to turn off foreground activity recording or create a database backup. Set `RAJON_TRACKER_DATA_DIR` to use a separate profile for development. The startup self-test uses a temporary profile.

Read the [privacy information](docs/PRIVACY.md) for details on window titles, report contents, and data retention.

## Project documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

A public license for the application source has yet to be selected. The files in `licenses/` cover third-party components listed in the notices.
