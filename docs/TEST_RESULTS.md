# Windows alpha test evidence

Windows x64 build 26300, CPython 3.13 and PySide6 6.10.2. The Windows unittest suite ran 45 tests in 5.877 seconds with zero failures and zero skips. Coverage over application, UI, packaging and service modules was 65% by statement. TrackerService measured 93%, migration 80% and recorder 69%. The separate source and frozen startup checks are outside these coverage figures.

- Synthetic FFmpeg tests verified H.264 decoding, YUV420p, invalid input, missing encoder, forced termination and retry.
- Qt tests covered onboarding, foreground consent, selected project preservation, distinct selected and running project export, and a mocked display-consent flow.
- The importer was also exercised using a synthetic database created by each exact legacy implementation.
- Scoped Ruff checks for syntax and unresolved names passed. The updated locked Python package audit reported no known vulnerabilities. It does not cover the embedded FFmpeg build or every native runtime DLL.
- A synthetic dashboard screenshot was rendered with the Windows Qt backend and reviewed. The initial offscreen screenshot rendered missing glyphs on this host.

The [developer guide](DEVELOPER_GUIDE.md) records reproduction commands. Device acceptance remains open.
