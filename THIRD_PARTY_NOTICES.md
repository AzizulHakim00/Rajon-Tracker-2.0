# Third-party software

Rajon Tracker bundles third-party components. The QA build includes license files
under the bundled runtime's licenses directory and metadata for selected Python
distributions. The audit also produces a separate software inventory. Bundled
notices and this inventory are inputs to the public redistribution review.

- CPython: Python Software Foundation license; https://www.python.org/downloads/source/
- PySide6/Shiboken6 and Qt: open-source LGPL/GPL license options; this application
  uses the LGPL-covered Widgets/Core/Gui modules with shared libraries. Qt and
  PySide6 version is 6.10.2. Sources: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.2-src/
  and https://download.qt.io/official_releases/qt/6.10/6.10.2/submodules/
- openpyxl: MIT; https://openpyxl.readthedocs.io/
- fpdf2: LGPL-3.0; https://github.com/py-pdf/fpdf2
- Pillow: HPND and bundled dependency licenses; https://python-pillow.org/
- Screen encoding uses the FFmpeg executable distributed by imageio-ffmpeg 0.6.0.
  Project and binary-build information: https://github.com/imageio/imageio-ffmpeg
  FFmpeg source and notices: https://ffmpeg.org/download.html
- psutil: BSD-3-Clause; https://github.com/giampaolo/psutil
- uharfbuzz/HarfBuzz: MIT and HarfBuzz notices; https://github.com/harfbuzz/uharfbuzz
- fontTools: MIT; https://github.com/fonttools/fonttools
- PyInstaller bootloader: GPL with the PyInstaller distribution exception;
  https://pyinstaller.org/en/stable/license.html

The portable/installed application uses an ordinary directory of shared Qt DLLs;
it does not intentionally prohibit replacing those libraries or debugging their
modifications. Rebuild from source with the versions in requirements-lock.txt or
compatible modified libraries. LGPL users retain their rights under the applicable
license. Review Qt's distribution guidance before public distribution:
https://www.qt.io/licensing/open-source-lgpl-obligations

Windows fonts are read from the user's Windows installation for PDF generation.
Their font files are not copied into this application's distribution.
