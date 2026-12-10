# Rajon Tracker 2.0

Rajon Tracker is an offline Windows desktop app for project timing, opt-in foreground activity, session screen recording and local Excel and PDF reports. This repository contains the **2.0.0-alpha.1** engineering preview.

![Rajon Tracker dashboard with synthetic projects](docs/alpha-dashboard.png)

## Run the application

The alpha targets Windows 11 x64. Extract the entire portable ZIP and run Rajon_Tracker.exe from the extracted folder, or run the per-user setup package in an isolated test account. The binaries are unsigned local QA artifacts. See the [installation guide](docs/INSTALLATION_GUIDE.md) and [known limitations](docs/KNOWN_LIMITATIONS.md).

Create a project, select Start and use the session timer. Settings controls optional foreground tracking, which is off by default. During a session, a recording requires choosing a display and confirming consent. To export a project, select it and choose Excel or PDF. Activity details are optional.

## Build from source

Run these commands in PowerShell from the repository folder.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe main.py
~~~

For tests and package creation, see the [developer guide](docs/DEVELOPER_GUIDE.md). The [engineering audit](docs/ENGINEERING_AUDIT.md) records the upstream commits and baseline decisions. See the [migration guide](docs/MIGRATION_GUIDE.md) before importing legacy data.

## Privacy and support

Data stays in the local profile by default. The app records foreground titles only when enabled. Treat titles and recordings as sensitive and use synthetic data in GitHub issues. [Privacy details](docs/PRIVACY.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Issues](https://github.com/AzizulHakim00/Rajon-Tracker-2.0/issues)

The inherited icon and research-lab attribution are retained in this preview. The owner has yet to choose a source-code license or confirm public binary redistribution rights. See [third-party notices](THIRD_PARTY_NOTICES.md) and the [release checklist](docs/RELEASE_CHECKLIST.md).
