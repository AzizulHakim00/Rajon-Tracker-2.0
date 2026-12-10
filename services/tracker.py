import time
import datetime
from PySide6.QtCore import QObject, Signal, QTimer
import database
from services.window_monitor import get_active_window_info
from services.idle_monitor import get_idle_duration_seconds
from database import get_setting

class TrackerService(QObject):
    # Signals for UI updates
    time_updated = Signal(str)  # HH:MM:SS format
    status_updated = Signal(str) # "Active", "Paused", "Idle"
    focus_updated = Signal(str, str, str) # app_name, window_title, website

    # Signal when idle threshold reached (requires user choice)
    idle_threshold_reached = Signal(int) # amount of idle minutes

    def __init__(self):
        super().__init__()
        self.is_running = False
        self.is_paused = False
        self.session_id = None
        self.project_id = None
        self.task_type_id = None

        # Timing variables
        self.start_timestamp = 0
        self.current_session_seconds = 0
        self.historical_project_seconds = 0
        self.idle_seconds_accumulated = 0

        # Activity logging
        self.current_log_id = None
        self.current_activity = None
        self.log_start_offset = 0

        # Qt timer for ticking every second
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self._tick)

    def start_session(self, project_id, custom_start_dt=None):
        if self.is_running:
            return False

        now = time.monotonic()
        start_time = custom_start_dt.isoformat() if custom_start_dt else None
        self.session_id = database.create_session(project_id, start_time)
        self.project_id = project_id
        self.is_running = True
        self.is_paused = False
        self.start_timestamp = now
        self.last_checkpoint = now
        self.current_session_seconds = (
            max(0, int(time.time() - custom_start_dt.timestamp())) if custom_start_dt else 0
        )
        self.idle_seconds_accumulated = 0
        self.historical_project_seconds = database.get_project_total_time(project_id)
        self.refresh_activity()
        self.tick_timer.start(1000)
        self.status_updated.emit("Active")
        self._update_display()
        return True

    def current_elapsed_seconds(self):
        if not self.is_running or self.is_paused:
            return self.current_session_seconds
        return self.current_session_seconds + max(0, int(time.monotonic() - self.start_timestamp))

    def project_total_seconds(self, project_id):
        if self.is_running and self.project_id == project_id:
            return self.historical_project_seconds + self.current_elapsed_seconds()
        return database.get_project_total_time(project_id)

    def checkpoint(self):
        elapsed = self.current_elapsed_seconds()
        if self.is_running and not self.is_paused:
            database.checkpoint_session(self.session_id, elapsed, self.idle_seconds_accumulated, self.current_log_id)
            self.last_checkpoint = time.monotonic()
        return elapsed

    def pause_session(self, idle_seconds=0):
        if not self.is_running or self.is_paused:
            return
        elapsed = self.current_elapsed_seconds()
        idle_seconds = max(0, min(idle_seconds, elapsed - self.current_session_seconds))
        duration = elapsed - idle_seconds
        idle_total = self.idle_seconds_accumulated + idle_seconds
        status = "Idle" if idle_seconds else "Paused"
        database.pause_tracked_session(self.session_id, elapsed, duration, idle_total, status)
        self.is_paused = True
        self.current_session_seconds = duration
        self.idle_seconds_accumulated = idle_total
        self.current_log_id = None
        self.current_activity = None
        self.focus_updated.emit("", "", "")
        self.status_updated.emit("Idle / Auto-paused" if idle_seconds else "Paused")
        self._update_display()

    def resume_session(self):
        if not self.is_running or not self.is_paused:
            return
        database.update_session_status(self.session_id, "Active", self.current_session_seconds)
        self.start_timestamp = time.monotonic()
        self.last_checkpoint = self.start_timestamp
        self.is_paused = False
        self.refresh_activity()
        self.status_updated.emit("Active")

    def stop_session(self, note="", *, finish_exam=False):
        if not self.is_running:
            return False
        elapsed = self.current_elapsed_seconds()
        self._close_current_activity()
        database.finish_session(
            self.session_id, elapsed, self.idle_seconds_accumulated, note, finish_exam=finish_exam
        )
        self.tick_timer.stop()
        self.is_running = False
        self.is_paused = False
        self.session_id = None
        self.current_session_seconds = 0
        self.time_updated.emit("00:00:00")
        self.status_updated.emit("Stopped")
        return True

    def _update_display(self):
        total = self.current_elapsed_seconds()
        hours, remainder = divmod(total, 3600)
        minutes, seconds = divmod(remainder, 60)
        self.time_updated.emit(f"{hours:02d}:{minutes:02d}:{seconds:02d}")

    def _tick(self):
        if not self.is_running or self.is_paused:
            return
        try:
            idle_timeout_min = max(1, min(120, int(get_setting("idle_timeout_minutes", "10"))))
        except (TypeError, ValueError):
            idle_timeout_min = 10
        idle_sec = min(int(get_idle_duration_seconds()), self.current_elapsed_seconds() - self.current_session_seconds)
        if idle_sec >= idle_timeout_min * 60:
            self.pause_session(idle_sec)
            self.idle_threshold_reached.emit(idle_timeout_min)
            return
        if time.monotonic() - self.last_checkpoint >= 5:
            self.checkpoint()
        self.refresh_activity()
        self._update_display()

    def refresh_activity(self):
        """Apply the saved preference before asking Windows for a foreground title."""
        if not self.is_running or self.is_paused:
            return

        activity = None
        if database.get_setting("record_activity", "0") == "1":
            foreground = get_active_window_info()
            if foreground[1]:
                activity = foreground

        if activity == self.current_activity:
            return

        offset = self.current_elapsed_seconds()
        self._close_current_activity(offset)
        if activity is None:
            self.focus_updated.emit("", "", "")
            return

        app_name, process_name, window_title, website = activity
        self.log_start_offset = offset
        self.current_log_id = database.add_activity_log(
            self.session_id, app_name, process_name, window_title, website,
            datetime.datetime.now().isoformat(), offset,
        )
        self.current_activity = activity
        self.focus_updated.emit(app_name or "", window_title or "", website or "")

    def _close_current_activity(self, offset=None):
        if self.current_log_id is not None:
            if offset is None:
                offset = self.current_elapsed_seconds()
            duration = max(0, offset - self.log_start_offset)
            database.update_activity_log_end(self.current_log_id, datetime.datetime.now().isoformat(), duration)
            self.current_log_id = None
            self.current_activity = None

    def live_activity(self, project_id):
        if self.project_id == project_id and self.current_log_id is not None:
            seconds = max(0, self.current_elapsed_seconds() - self.log_start_offset)
            return self.current_log_id, seconds
        return None

    def get_project_usage(self, project_id):
        live = self.live_activity(project_id)
        usage = database.get_project_usage(project_id, include_open=live is None)
        if live is None:
            return usage

        app_name, process_name, _, website = self.current_activity
        activity_name = website or app_name or process_name
        _, running_seconds = live
        for entry in usage:
            if entry["name"] == activity_name:
                entry["total_seconds"] += running_seconds
                break
        else:
            usage.append({"name": activity_name, "total_seconds": running_seconds})
        return sorted(usage, key=lambda entry: entry["total_seconds"], reverse=True)
