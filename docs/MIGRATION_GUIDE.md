# Import a legacy profile

Close both Tracker versions. Run the source commands below before first launch of the 2.0 profile, or set RAJON_TRACKER_DATA_DIR to an unused folder. Use a real copy of your database if you want to rehearse the import first.

~~~powershell
$legacy = Join-Path $env:LOCALAPPDATA 'Rajon Tracker\rajon_tracker.db'
.\.venv\Scripts\python.exe -m services.migration $legacy
~~~

Import uses a SQLite-consistent copy and creates a second verified backup alongside the imported database. It preserves source data, identifiers and recording metadata. It reports table row counts after import. Review the report and open a project to confirm its expected history. The copy retains legacy video paths and activity history. Foreground collection resets to off, and exports use the new profile's exports folder.

Imports refuse to replace an existing database. Keep the legacy application and its files until you verify your new profile. For rollback, close 2.0 and reopen the legacy version using its original profile.
