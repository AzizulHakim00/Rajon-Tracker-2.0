import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import database
from services.migration import import_legacy


class ProfileImportTests(unittest.TestCase):
    def test_both_legacy_shapes_preserve_ids_and_privacy(self):
        for recording_table in (False, True):
            with self.subTest(recording_table=recording_table), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                legacy = root / "legacy.db"
                target = root / "new" / "tracker.db"
                database.init_db(legacy)
                with closing(sqlite3.connect(legacy)) as conn, conn:
                    conn.executescript("""
                        DROP INDEX idx_activity_session_offset;
                        ALTER TABLE activity_logs DROP COLUMN session_offset;
                        PRAGMA user_version=0;
                        INSERT INTO projects (id, name, created_at) VALUES (30,'Sample','2026-01-01');
                        INSERT INTO sessions (id, project_id, task_type_id, start_time, duration_seconds, status, created_at)
                        VALUES (45,30,0,'2026-01-01',30,'Completed','2026-01-01');
                        UPDATE settings SET value='1' WHERE key='record_activity';
                    """)
                    if recording_table:
                        conn.executescript("""
                            CREATE TABLE recording_events (
                                id INTEGER PRIMARY KEY,
                                session_id INTEGER REFERENCES sessions(id),
                                clip_path TEXT
                            );
                            INSERT INTO recording_events VALUES (60,45,'legacy-clip.mp4');
                        """)
                before = legacy.read_bytes()
                counts, backup = import_legacy(legacy, target)
                self.assertEqual(legacy.read_bytes(), before)
                self.assertEqual(counts["projects"], 1)
                self.assertEqual(counts["sessions"], 1)
                self.assertEqual(counts.get("recording_events"), 1 if recording_table else None)
                with closing(sqlite3.connect(backup)) as conn:
                    self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 0)
                with closing(sqlite3.connect(target)) as conn:
                    self.assertEqual(conn.execute("SELECT id, duration_seconds FROM sessions").fetchone(), (45, 30))
                    self.assertEqual(conn.execute("SELECT value FROM settings WHERE key='record_activity'").fetchone(), ("0",))
                    if recording_table:
                        self.assertEqual(conn.execute("SELECT * FROM recording_events").fetchone(),
                                         (60, 45, "legacy-clip.mp4"))
                with self.assertRaises(FileExistsError):
                    import_legacy(legacy, target)

    def test_rejects_non_tracker_database_without_creating_target(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            legacy = root / "unrelated.db"
            with closing(sqlite3.connect(legacy)) as conn:
                conn.execute("CREATE TABLE unrelated(id)")
            target = root / "tracker.db"
            with self.assertRaisesRegex(ValueError, "unsupported projects schema"):
                import_legacy(legacy, target)
            self.assertFalse(target.exists())
