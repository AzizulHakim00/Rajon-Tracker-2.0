# Project status

## 2.0.0-alpha.3

The interactive normal-session and report walkthrough passed on the packaged Windows desktop app. A fresh hosted Windows VM exercised actual installation and uninstall, and the local Windows recorder encoded and decoded a known live test pattern on the one physical display. Two-display acceptance and public redistribution remain open.

## 2.0.0-alpha.2

First-run foreground tracking now requires an explicit selection. The smoke rerun tested onboarding, productivity and exam sessions, Excel and PDF files and database backup using synthetic data. See [test results](TEST_RESULTS.md) and the draft pull request's checks.

## 2.0.0-alpha.1

Development branch is feature/unified-tracking-engine. The baseline is Tracker-v2 c7b44e003097bad5cf420c66ff25da05e1d7e44c. The original hotfix at 4173b211539608648666e300d058172df4fb9b2b informed the migration, reporting and recording requirements. The Git branch tip identifies the exact current revision. Local Windows binaries were built from the application code in 39de794b132aaedc3551aa3168f18e7414d1f714.

- Verified reference refs, recent Windows jobs, published release inventories and the initially empty destination.
- Corrected multi-segment idle accounting, separate timer display, selected-project export and reporting privacy defaults.
- Added explicit legacy profile import with integrity checks, a preserved copy and independent installation data paths.
- Added selected-display capture, subprocess validation, topology checks and bounded disk use.
- Verified 45 Windows tests, both synthetic legacy shapes, a native-rendered sample screenshot and the updated Python lockfile scan.

## Open engineering work

Recording catalog and conversion, configurable retention, report analytics and cancellation, full-data backup and restore UI, comprehensive project management, exam scheduling, accessibility matrix and sanitized diagnostics remain pending. See [known limitations](KNOWN_LIMITATIONS.md) and [release checklist](RELEASE_CHECKLIST.md). Clean-device acceptance and rights review remain open.

## QA artifact and repository status

Portable extraction, SHA-256 checks, frozen startup, FFmpeg availability, and setup payload extraction and startup passed locally. After authorization, the Tracker-v2 history and alpha source were published to the production repository. Follow the branch checks in [draft pull request #1](https://github.com/AzizulHakim00/Rajon-Tracker-2.0/pull/1). The binaries are unsigned and remain local QA artifacts. Fresh-account installation and live selected-monitor recording are open acceptance items.
