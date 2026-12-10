# Release gates

Run the steps on an interactive clean Windows 11 x64 account using synthetic data. Save relevant results with the exact package filenames and SHA-256 values.

1. Verify checksums, extract the portable package, and run it with network disconnected and no Python installation.
2. Install and uninstall using Setup. Confirm Start menu and desktop shortcuts and preservation of a sample profile across reinstall.
3. Use both legacy migration paths on copied data and compare project counts, IDs, session totals and recording paths. Rehearse backup recovery in another profile.
4. Run a productivity and exam session with pause, resume, manual start, interruption, sleep and recovery. Compare session, project and report time.
5. Test keyboard focus and resizing at 100%, 125%, 150% and 200% scaling. Test English and Bangla project names and report output.
6. Use two displays with distinct test content. Confirm only the selected display appears in playback, including negative monitor offsets and mixed DPI. Try hotplug, lock screen, sleep, low space, stop, cancel and closing during finalization.
7. Open Excel and PDF exports, check pagination, totals and opt-in activity details, and verify that exports for a selected project cannot switch to the active project.
8. Complete the native dependency and FFmpeg license/security review, confirming corresponding source and inherited branding rights. Obtain the application licensing and release authorization.
9. Verify GitHub checks for the exact release revision before creating a release. Document unsigned status or verified signing details accurately.

Keep the alpha binaries as local QA files pending release gates. This checklist does not confer compatibility, certification or distribution approval.
