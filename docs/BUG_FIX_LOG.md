# Alpha bug fixes

- The activity correction previously adjusted only the open segment. Integer offsets on the session's monotonic timeline allow the pause transaction to correct earlier segments that overlapped the same idle period.
- The live usage display initially double-counted activity after checkpointing. It now uses closed segments plus a single current live segment. The full Windows regression suite passed after correction.
- Report export previously favored the running project and rendered on the GUI thread. It now captures the selected project and renders on a Qt worker.
- The build spec parsed each dotted component as an integer. Windows version metadata now uses the numeric prefix while retaining the alpha suffix in display metadata.
- Packaging checks found advisories for inherited fpdf2, Pillow and setuptools pins. Updated the three pins and reran the audit and regression suite.
