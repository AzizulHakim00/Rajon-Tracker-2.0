import sqlite3
import datetime
import os
from contextlib import closing
from pathlib import Path
from config import APP_DATA_DIR, DB_PATH, DEFAULT_SETTINGS

VALID_PROJECT_MODES = {"normal", "exam"}

def get_connection(path=None):
    conn = sqlite3.connect(DB_PATH if path is None else path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn

def init_db(path=None):
    conn = get_connection(path)
    c = conn.cursor()
    c.execute("BEGIN IMMEDIATE")
    if c.execute("PRAGMA user_version").fetchone()[0] > 1:
        conn.close()
        raise ValueError("The database was created by a newer version of Rajon Tracker.")

    # Projects Table
    c.execute('''
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        mode TEXT NOT NULL DEFAULT 'normal',
        exam_completed INTEGER NOT NULL DEFAULT 0,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT
    )
    ''')

    ensure_project_schema(c)
    
    # Project Files Table
    c.execute('''
    CREATE TABLE IF NOT EXISTS project_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        file_name TEXT NOT NULL,
        file_path TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(project_id) REFERENCES projects(id)
    )
    ''')
    
    # Task Types Table
    c.execute('''
    CREATE TABLE IF NOT EXISTS task_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT
    )
    ''')
    
    # Sessions Table
    c.execute('''
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        task_type_id INTEGER NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT,
        duration_seconds INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL,
        is_auto_paused INTEGER NOT NULL DEFAULT 0,
        idle_seconds INTEGER NOT NULL DEFAULT 0,
        note TEXT,
        created_at TEXT NOT NULL,
        checkpoint_at TEXT,
        FOREIGN KEY(project_id) REFERENCES projects(id),
        FOREIGN KEY(task_type_id) REFERENCES task_types(id)
    )
    ''')

    c.execute("PRAGMA table_info(sessions)")
    if "checkpoint_at" not in {row["name"] for row in c.fetchall()}:
        c.execute("ALTER TABLE sessions ADD COLUMN checkpoint_at TEXT")

    # Older releases used task_type_id=0 without creating that task type.
    c.execute("INSERT OR IGNORE INTO task_types (id, name, created_at) VALUES (0, 'General', ?)",
              (datetime.datetime.now().isoformat(),))
    
    # Activity Logs Table
    c.execute('''
    CREATE TABLE IF NOT EXISTS activity_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER,
        app_name TEXT,
        process_name TEXT,
        window_title TEXT,
        website_domain TEXT,
        activity_type TEXT,
        start_time TEXT NOT NULL,
        end_time TEXT,
        duration_seconds INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY(session_id) REFERENCES sessions(id)
    )
    ''')
    
    # Settings Table
    c.execute('''
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    ''')
    
    activity_columns = {row["name"] for row in c.execute("PRAGMA table_info(activity_logs)")}
    if "session_offset" not in activity_columns:
        c.execute("ALTER TABLE activity_logs ADD COLUMN session_offset INTEGER")
    c.execute("CREATE INDEX IF NOT EXISTS idx_activity_session_offset ON activity_logs(session_id, session_offset)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sessions_project ON sessions(project_id)")
    c.execute("PRAGMA user_version=1")

    # Insert default settings if they don't exist
    now_iso = datetime.datetime.now().isoformat()
    for key, value in DEFAULT_SETTINGS.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
                  (key, value, now_iso))

    current_export_folder = os.path.join(APP_DATA_DIR, "exports")
    c.execute(
        "UPDATE settings SET value=?, updated_at=? WHERE key='export_folder' AND value=?",
        (DEFAULT_SETTINGS["export_folder"], now_iso, current_export_folder)
    )
        
    conn.commit()
    conn.close()


def ensure_project_schema(cursor):
    cursor.execute("PRAGMA table_info(projects)")
    existing_columns = {row["name"] for row in cursor.fetchall()}

    if "mode" not in existing_columns:
        cursor.execute("ALTER TABLE projects ADD COLUMN mode TEXT NOT NULL DEFAULT 'normal'")
    if "exam_completed" not in existing_columns:
        cursor.execute("ALTER TABLE projects ADD COLUMN exam_completed INTEGER NOT NULL DEFAULT 0")

    cursor.execute(
        "UPDATE projects SET mode='normal' WHERE mode IS NULL OR LOWER(mode) NOT IN ('normal', 'exam')"
    )
    cursor.execute("UPDATE projects SET exam_completed=0 WHERE exam_completed IS NULL")

# --- Settings ---
def get_setting(key, default_value=None):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key=?", (key,))
    row = c.fetchone()
    conn.close()
    if row:
        return row['value']
    return default_value

def set_setting(key, value):
    conn = get_connection()
    c = conn.cursor()
    c.execute("REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
              (key, str(value), datetime.datetime.now().isoformat()))
    conn.commit()
    conn.close()

# --- Projects ---
def get_projects(active_only=False):
    conn = get_connection()
    c = conn.cursor()
    if active_only:
        c.execute("SELECT * FROM projects WHERE is_active = 1 ORDER BY name")
    else:
        c.execute("SELECT * FROM projects ORDER BY name")
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_project_by_id(project_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM projects WHERE id=?", (project_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def get_project_total_time(project_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT SUM(duration_seconds) as total FROM sessions WHERE project_id=?", (project_id,))
    row = c.fetchone()
    conn.close()
    return row['total'] if row and row['total'] else 0

def add_project(name, description="", mode="normal"):
    mode = (mode or "normal").strip().lower()
    if mode not in VALID_PROJECT_MODES:
        mode = "normal"

    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO projects (name, description, mode, created_at) VALUES (?, ?, ?, ?)",
            (name, description, mode, datetime.datetime.now().isoformat()),
        )
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False
    conn.close()
    return success


def mark_exam_project_completed(project_id):
    conn = get_connection()
    c = conn.cursor()
    if c.execute("SELECT 1 FROM sessions WHERE project_id=? AND status IN ('Active','Paused','Idle') LIMIT 1", (project_id,)).fetchone():
        conn.close()
        raise ValueError("Cannot finish an exam with an unfinished session")
    c.execute(
        "UPDATE projects SET exam_completed=1, updated_at=? WHERE id=? AND mode='exam'",
        (datetime.datetime.now().isoformat(), project_id),
    )
    conn.commit()
    conn.close()

def delete_project(project_id):
    conn = get_connection()
    c = conn.cursor()
    try:
        with conn:
            if c.execute("SELECT 1 FROM sessions WHERE project_id=? AND status IN ('Active','Paused','Idle') LIMIT 1", (project_id,)).fetchone():
                raise ValueError("Stop the active session before archiving this project")
            # Archiving keeps reports and linked activity available.
            c.execute("UPDATE projects SET is_active=0, updated_at=? WHERE id=?",
                      (datetime.datetime.now().isoformat(), project_id))
    finally:
        conn.close()
    return True

# --- Task Types ---
def get_task_types(active_only=False):
    conn = get_connection()
    c = conn.cursor()
    if active_only:
        c.execute("SELECT * FROM task_types WHERE is_active = 1 ORDER BY name")
    else:
        c.execute("SELECT * FROM task_types ORDER BY name")
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def add_task_type(name):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO task_types (name, created_at) VALUES (?, ?)",
                  (name, datetime.datetime.now().isoformat()))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False
    conn.close()
    return success

# --- Sessions ---
def create_session(project_id, start_time_iso=None):
    conn = get_connection()
    c = conn.cursor()
    if not start_time_iso:
        start_time_iso = datetime.datetime.now().isoformat()
        
    try:
        with conn:
            c.execute("BEGIN IMMEDIATE")
            project = c.execute("SELECT mode, exam_completed, is_active FROM projects WHERE id=?", (project_id,)).fetchone()
            if not project or not project["is_active"]:
                raise ValueError("Project does not exist or is archived")
            if project["mode"] == "exam" and project["exam_completed"]:
                raise ValueError("This exam is already completed")
            if c.execute("SELECT 1 FROM sessions WHERE status IN ('Active','Paused','Idle') LIMIT 1").fetchone():
                raise ValueError("Another session is unfinished")
            c.execute('''INSERT INTO sessions (project_id, task_type_id, start_time, status, created_at, checkpoint_at)
                         VALUES (?, ?, ?, ?, ?, ?)''',
                      (project_id, 0, start_time_iso, 'Active', start_time_iso, start_time_iso))
            session_id = c.lastrowid
    finally:
        conn.close()
    return session_id

def update_session_status(session_id, status, duration_seconds=None, idle_seconds=None, end_time=None):
    conn = get_connection()
    c = conn.cursor()
    updates = ["status=?"]
    params = [status]
    
    if duration_seconds is not None:
        updates.append("duration_seconds=?")
        params.append(duration_seconds)
    if idle_seconds is not None:
        updates.append("idle_seconds=?")
        params.append(idle_seconds)
    if end_time is not None:
        updates.append("end_time=?")
        params.append(end_time)
    if duration_seconds is not None or status in ("Paused", "Idle"):
        updates.append("checkpoint_at=?")
        params.append(datetime.datetime.now().isoformat())
        
    params.append(session_id)
    
    query = f"UPDATE sessions SET {', '.join(updates)} WHERE id=?"
    c.execute(query, tuple(params))
    conn.commit()
    conn.close()


def get_project_totals():
    conn = get_connection()
    try:
        return {row["project_id"]: int(row["total"] or 0) for row in conn.execute(
            "SELECT project_id, SUM(duration_seconds) AS total FROM sessions GROUP BY project_id")}
    finally:
        conn.close()


def get_sessions(project_id):
    conn = get_connection()
    try:
        return [dict(row) for row in conn.execute(
            "SELECT * FROM sessions WHERE project_id=? ORDER BY start_time DESC, id DESC", (project_id,))]
    finally:
        conn.close()


def save_settings(mapping):
    conn = get_connection()
    try:
        with conn:
            now = datetime.datetime.now().isoformat()
            conn.executemany("REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
                             [(key, str(value), now) for key, value in mapping.items()])
    finally:
        conn.close()


def backup_database(path):
    target = Path(path).resolve()
    if target == Path(DB_PATH).resolve() or (target.exists() and target.samefile(DB_PATH)):
        raise ValueError("Choose a backup file other than the live database.")
    if target.exists():
        raise FileExistsError("Choose a new backup filename.")
    from services.migration import copy_database
    copy_database(Path(DB_PATH), target)
    return path


def recover_interrupted_sessions():
    conn = get_connection()
    now = datetime.datetime.now().isoformat()
    try:
        with conn:
            rows = conn.execute("SELECT id, COALESCE(checkpoint_at,start_time) AS stopped_at FROM sessions WHERE status IN ('Active','Paused','Idle')").fetchall()
            for row in rows:
                conn.execute("UPDATE sessions SET status='Interrupted', end_time=? WHERE id=?",
                             (row["stopped_at"], row["id"]))
                conn.execute("UPDATE activity_logs SET end_time=?, duration_seconds=CASE WHEN session_offset IS NULL THEN MAX(0, CAST(ROUND((julianday(?) - julianday(start_time))*86400) AS INTEGER)) ELSE duration_seconds END WHERE session_id=? AND end_time IS NULL",
                             (row["stopped_at"], row["stopped_at"], row["id"]))
            return len(rows)
    finally:
        conn.close()


def finish_session(session_id, duration_seconds, idle_seconds=0, note="", finish_exam=False,
                   end_time=None):
    conn = get_connection()
    end_time = end_time or datetime.datetime.now().isoformat()
    try:
        with conn:
            session = conn.execute("SELECT project_id, status FROM sessions WHERE id=?", (session_id,)).fetchone()
            if not session or session["status"] not in ("Active", "Paused", "Idle"):
                raise ValueError("Session is not unfinished")
            conn.execute("UPDATE sessions SET status='Completed', duration_seconds=?, idle_seconds=?, note=?, end_time=?, checkpoint_at=? WHERE id=?",
                         (max(0, int(duration_seconds)), max(0, int(idle_seconds)), note, end_time, end_time, session_id))
            if finish_exam:
                changed = conn.execute("UPDATE projects SET exam_completed=1, updated_at=? WHERE id=? AND mode='exam' AND exam_completed=0",
                                       (end_time, session["project_id"]))
                if changed.rowcount != 1:
                    raise ValueError("Exam is not available to finish")
    finally:
        conn.close()
    
# --- Activity Logs ---
def add_activity_log(session_id, app_name, process_name, window_title, website_domain, start_time, session_offset=None):
    conn = get_connection()
    c = conn.cursor()
    c.execute('''INSERT INTO activity_logs (session_id, app_name, process_name, window_title, website_domain, start_time, created_at, session_offset)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (session_id, app_name, process_name, window_title, website_domain, start_time, datetime.datetime.now().isoformat(), session_offset))
    log_id = c.lastrowid
    conn.commit()
    conn.close()
    return log_id

def update_activity_log_end(log_id, end_time, duration_seconds):
    if not log_id:
        return
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE activity_logs SET end_time=?, duration_seconds=? WHERE id=?",
              (end_time, duration_seconds, log_id))
    conn.commit()
    conn.close()

def checkpoint_session(session_id, elapsed, idle_total, activity_id=None):
    now = datetime.datetime.now().isoformat()
    with closing(get_connection()) as conn, conn:
        conn.execute(
            "UPDATE sessions SET duration_seconds=?, idle_seconds=?, checkpoint_at=? WHERE id=? AND status='Active'",
            (elapsed, idle_total, now, session_id),
        )
        if activity_id is not None:
            conn.execute(
                "UPDATE activity_logs SET duration_seconds=MAX(0, ? - session_offset) "
                "WHERE id=? AND session_id=? AND end_time IS NULL",
                (elapsed, activity_id, session_id),
            )


def pause_tracked_session(session_id, elapsed, duration, idle_total, status):
    now = datetime.datetime.now()
    with closing(get_connection()) as conn, conn:
        conn.execute(
            "UPDATE sessions SET status=?, duration_seconds=?, idle_seconds=?, checkpoint_at=? WHERE id=?",
            (status, duration, idle_total, now.isoformat(), session_id),
        )
        # Session offsets omit earlier pauses and use the current running interval's active clock.
        # Closed segments are selected only when their measured extent intersects the cutoff.
        rows = conn.execute(
            "SELECT id, start_time, session_offset FROM activity_logs WHERE session_id=? "
            "AND session_offset IS NOT NULL AND (end_time IS NULL OR "
            "(? > ? AND session_offset + duration_seconds > ?))",
            (session_id, elapsed, duration, duration),
        )
        for row in rows:
            seconds = max(0, duration - row["session_offset"])
            start = datetime.datetime.fromisoformat(row["start_time"])
            conn.execute(
                "UPDATE activity_logs SET end_time=?, duration_seconds=? WHERE id=?",
                ((start + datetime.timedelta(seconds=seconds)).isoformat(), seconds, row["id"]),
            )


def get_today_usage():
    today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    conn = get_connection()
    c = conn.cursor()
    query = '''
    SELECT 
        COALESCE(NULLIF(website_domain, ''), app_name, process_name) as name,
        SUM(duration_seconds) as total_seconds
    FROM activity_logs
    WHERE start_time >= ?
    GROUP BY name
    ORDER BY total_seconds DESC
    '''
    c.execute(query, (today_start,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_project_usage(project_id, *, include_open=True):
    conn = get_connection()
    c = conn.cursor()
    query = '''
    SELECT 
        COALESCE(NULLIF(a.website_domain, ''), a.app_name, a.process_name) as name,
        SUM(a.duration_seconds) as total_seconds
    FROM activity_logs a
    JOIN sessions s ON a.session_id = s.id
    WHERE s.project_id = ? AND (? OR a.end_time IS NOT NULL)
    GROUP BY name
    ORDER BY total_seconds DESC
    '''
    c.execute(query, (project_id, include_open))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# --- Project Files ---
def add_project_file(project_id, file_name, file_path):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO project_files (project_id, file_name, file_path, created_at) VALUES (?, ?, ?, ?)",
              (project_id, file_name, file_path, datetime.datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return True

def get_project_files(project_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM project_files WHERE project_id=? ORDER BY created_at DESC", (project_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def remove_project_file(file_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM project_files WHERE id=?", (file_id,))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
