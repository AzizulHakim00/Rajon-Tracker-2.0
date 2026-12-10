"""Explicit migration from either legacy desktop database."""

import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import database


def publish_new_file(staged, target):
    if os.name == "nt":
        # Windows rename fails atomically if an existing file occupies the destination.
        staged.rename(target)
    else:
        os.link(staged, target)


def verify_database(conn, *, references=False):
    if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("SQLite integrity verification failed.")
    if references and conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("The imported database contains invalid references.")


def copy_database(source, target):
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".rajon-backup-") as folder:
        staged = Path(folder) / "copy.db"
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(staged)) as copy:
                original.backup(copy)
                verify_database(copy)
        publish_new_file(staged, target)


def import_legacy(source, target):
    source = source.resolve(strict=True)
    target = target.resolve()
    if target.exists() or target == source:
        raise FileExistsError("Choose an unused Rajon Tracker 2.0 profile.")
    target.parent.mkdir(parents=True, exist_ok=True)
    required = {
        "projects": {"id", "name", "is_active", "created_at"},
        "task_types": {"id", "name", "created_at"},
        "sessions": {"id", "project_id", "task_type_id", "duration_seconds", "status", "start_time", "end_time"},
        "project_files": {"id", "project_id", "file_path"},
        "activity_logs": {"id", "session_id", "start_time", "duration_seconds"},
        "settings": {"key", "value", "updated_at"},
    }
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".rajon-migrate-") as folder:
        backup = Path(folder) / "legacy.db"
        staged = Path(folder) / "import.db"
        copy_database(source, backup)
        with closing(sqlite3.connect(backup)) as conn:
            if conn.execute("PRAGMA user_version").fetchone()[0] != 0:
                raise ValueError("Select a database from one of the two legacy applications.")
            for table, columns in required.items():
                actual = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
                if not columns <= actual:
                    raise ValueError(f"The legacy database has an unsupported {table} schema.")
            tables = ["projects", "project_files", "sessions", "activity_logs"]
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='recording_events'").fetchone():
                tables.append("recording_events")
            counts = {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}

        copy_database(backup, staged)
        database.init_db(staged)
        with closing(database.get_connection(staged)) as conn:
            with conn:
                conn.execute(
                    "UPDATE settings SET value='0' WHERE key IN ('record_activity', 'start_with_windows')"
                )
                conn.execute("UPDATE settings SET value=? WHERE key='export_folder'",
                             (str(target.parent / "exports"),))
            verify_database(conn, references=True)
            for table, count in counts.items():
                if conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] != count:
                    raise ValueError(f"The migration changed the number of rows in {table}.")

        backup_destination = target.with_name(target.stem + ".legacy-backup.db")
        publish_new_file(backup, backup_destination)
        publish_new_file(staged, target)
    return counts, backup_destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Legacy rajon_tracker.db")
    args = parser.parse_args()
    try:
        counts, backup = import_legacy(args.source, Path(database.DB_PATH))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Import could not be completed: {exc}\n")
    print(f"Imported {counts}. Verified legacy backup: {backup}")


if __name__ == "__main__":
    main()
