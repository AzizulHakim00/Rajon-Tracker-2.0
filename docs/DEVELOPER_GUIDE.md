# Development and QA

Install the Windows x64 lockfile with Python 3.13 in a virtual environment. Use a temporary profile and mark all recording input as synthetic.

~~~powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:RAJON_TRACKER_DATA_DIR = Join-Path $env:TEMP ('rajon-qa-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --self-test --check-encoder
.\.venv\Scripts\python.exe scripts\build_release.py
~~~

To render synthetic screenshots with Windows fonts, temporarily set QT_QPA_PLATFORM to windows and pass --self-test --screenshot to main.py. The packaged startup smoke test uses a fresh profile and runs offline. Use the separate device checklist for interactive testing.
