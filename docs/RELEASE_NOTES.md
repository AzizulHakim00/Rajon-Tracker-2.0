# 2.0.0-alpha.3

The Windows setup now describes foreground tracking as opt-in and exposes a diagnostic log for unattended tests. QA includes an actual packaged desktop walkthrough, installation and uninstall on a disposable Windows VM, and live recording of a synthetic pattern on one physical display. Multi-monitor recording remains a separate acceptance check.

## 2.0.0-alpha.2

First-run onboarding now keeps foreground tracking off when users acknowledge local storage without opting into collection. Existing profile settings are preserved. If you configured alpha.1, review the Activity preference before your next session.

## 2.0.0-alpha.1

This engineering preview brings the Tracker-v2 baseline into the production repository with explicit profile migration, corrected idle accounting, selected-display capture and background reporting. It retains offline tracking and Excel/PDF generation, and it treats foreground titles and recordings as opt-in data.

The packages are intended for local Windows QA. See the [known limitations](KNOWN_LIMITATIONS.md) and [device acceptance checklist](RELEASE_CHECKLIST.md).
