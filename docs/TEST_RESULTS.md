# Windows alpha test evidence

## Desktop and installer acceptance follow-up

- Operated the alpha.2 portable dashboard directly on Windows 11 Home. Started and stopped a 21-second sample session, saved a note, exported Excel and PDF, and closed the app. The workbook matched SQLite and the PDF was complete.
- Opened the actual alpha.2 setup wizard and confirmed that a blank institution is rejected.
- A fresh Windows Server 2025 hosted VM installed, reinstalled and uninstalled the build, checked shortcuts and Apps registration, and preserved a synthetic profile marker. An initial unattended uninstall exited unsuccessfully. The two diagnostic reruns passed the complete lifecycle.
- On the Windows 11 host, the real recorder captured and decoded an opaque synthetic pattern on one physical monitor. The test removed the temporary clip. CI also has a probe that reports when a usable display is unavailable. A hardware two-display or mixed-DPI test remains open.

## 2.0.0-alpha.2 rerun

The smoke test found a first-run privacy defect in alpha.1. The foreground-tracking checkbox was preselected even though the SQLite default was off. Alpha.2 keeps it unchecked and verifies the default in both the UI regression and packaged startup check.

The functional retest used a fresh synthetic profile. It exercised first-run acknowledgment, normal session start/pause/resume/stop with a note, exam completion, background Excel and PDF export, database backup integrity and enumeration of the host's one display. The workbook matched the selected project and persisted session duration while another project was active. Recording tests use synthetic input. Live multi-monitor capture and installation in a clean Windows account remain open.

## 2.0.0-alpha.1 baseline

Windows x64 build 26300, CPython 3.13 and PySide6 6.10.2. The Windows unittest suite ran 45 tests in 5.877 seconds with zero failures and zero skips. Coverage over application, UI, packaging and service modules was 65% by statement. TrackerService measured 93%, migration 80% and recorder 69%. The separate source and frozen startup checks are outside these coverage figures.

- Synthetic FFmpeg tests verified H.264 decoding, YUV420p, invalid input, missing encoder, forced termination and retry.
- Qt tests covered onboarding, foreground consent, selected project preservation, distinct selected and running project export, and a mocked display-consent flow.
- The importer was also exercised using a synthetic database created by each exact legacy implementation.
- Scoped Ruff checks for syntax and unresolved names passed. The updated locked Python package audit reported no known vulnerabilities. It does not cover the embedded FFmpeg build or every native runtime DLL.
- A synthetic dashboard screenshot was rendered with the Windows Qt backend and reviewed. The initial offscreen screenshot rendered missing glyphs on this host.

The [developer guide](DEVELOPER_GUIDE.md) records reproduction commands. Device acceptance remains open.
