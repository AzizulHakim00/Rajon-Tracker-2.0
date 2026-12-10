# Changelog

## 2.0.0-alpha.3

- Clarified the setup wizard's foreground tracking disclosure.
- Added diagnostics for unattended installation and uninstall.
- Added disposable Windows installer lifecycle checks, native synthetic display capture, and a regression for signed monitor offsets.

## 2.0.0-alpha.2

- Fixed first-run onboarding so acknowledging local storage leaves foreground tracking disabled unless the user explicitly selects it.
- Added an automated regression and a frozen startup check for the privacy default.

## 2.0.0-alpha.1

- Introduced a separate 2.0 profile and explicit legacy import.
- Corrected monotonic idle accounting across foreground activity segments.
- Scoped consent-based recording to a selected display and validated staged output.
- Moved report rendering to a background worker and honored the selected project.
- Added Windows alpha packaging and verification checks.

## 1.2.1 - 2026-12-10

- Show foreground app and tab status live, recognize more browser processes, and share AI title matching across the dashboard and reports.
- Include the current foreground interval when exporting an active project.

## 1.2.0 - 2026-12-10

- Add consent-based Windows desktop recording with visible recording status and local H.264 MP4 output.
- Finalize video asynchronously and allow retry after encoder failure.
- Restore timer checkpoints, correct idle accounting, and finalize exams atomically.
- Restore the Windows build script and frozen-app smoke test.

## 1.1.1 - 2026-12-10

- Apply the activity recording preference before reading the foreground app or
  window title. Saving Settings takes effect during an active session.
- Show elapsed time for the current activity in the dashboard usage breakdown.
- Track foreground changes between apps even when their window titles match.

## 1.1.0 - 2026-09-23

- Guided university/profile setup and local-activity privacy controls.
- Refreshed dashboard, explicit timer controls, project search, and clearer modes.
- Checkpointed tracking, interrupted-session recovery, and safer exam completion.
- Data-preserving Windows setup and uninstall.
- Institution-aware Excel/PDF reports, Unicode shaping, and literal spreadsheet text.
- Isolated regression tests, reproducible build scripts, dependency pins, Windows CI,
  and Microsoft Store packaging preparation.

This is the first release candidate from the reorganized project. Certification,
publisher signing, and public release are separate from local build verification.
