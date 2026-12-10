# SQLite schema

Schema 1 uses SQLite foreign-key enforcement and a five-second busy timeout. Settings and profile values are keyed strings. Projects contain mode, archive and exam completion state. Sessions link projects and task types and retain checkpoints, activity-independent durations, idle totals and notes. Project file rows contain local references and do not copy files.

Foreground activity references its session. Newly collected rows include a nullable session_offset column measured in whole seconds on the active session timeline. Rows from predecessors have no session offset. Recovering an interrupted new session uses its persisted activity duration instead of recomputing that duration from local clock timestamps.

Migration preserves additional tables such as the original hotfix's recording_events. Those rows remain available in SQLite. This alpha has no recording catalog UI for them. See the [migration guide](MIGRATION_GUIDE.md).
