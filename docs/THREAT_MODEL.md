# Threat model

The profile contains private window titles, project names, notes, local file references and optional screen video. Protection depends on local Windows account permissions and the user's handling of files and backups.

| Threat | Current control | Remaining review |
|---|---|---|
| Unwanted foreground collection | Disabled by default, no foreground lookup when disabled, closes active segments when revoked | Physical verification on normal user profiles |
| Capturing the wrong display | Per-start selection and confirmation, native bounds and display-change abort | Mixed-DPI, negative-offset and hotplug acceptance |
| Disclosure through reports | Foreground detail requires export-time opt-in. Excel cells containing user text are written as literals | Free text entered by the user can still contain private material |
| Malformed archives or database copies | Installer path checks, read-only legacy snapshots, SQLite integrity and reference validation | Full restore archive workflow and schema hardening |
| Encoder interruption | Isolated process, Windows Job Object, timeout, staged file and decode validation | Lock screen and suspend/resume validation |
| Vulnerable dependencies or unsigned update | Pinned build inputs, package advisory checks, SHA-256 package hashes | Native codec and DLL review, redistribution review and signing decision |

No automatic credential, keyboard, clipboard or browser-history collection is used. This app is designed for contextual review and offline operation.
