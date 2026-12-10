"""Explicit desktop recording using an FFmpeg child process."""
import ctypes
import logging
import shutil
import sys
import subprocess
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import imageio_ffmpeg
from PySide6.QtCore import QObject, QProcess, QTimer, Signal

log = logging.getLogger(__name__)

MIN_FREE_BYTES = 256 * 1024 * 1024
MAX_RECORDING_BYTES = 2 * 1024 * 1024 * 1024


def windows_displays():
    """Return physical-pixel rectangles relative to the Windows primary display."""
    import win32api

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    set_context = user32.SetThreadDpiAwarenessContext
    set_context.argtypes = [ctypes.c_void_p]
    set_context.restype = ctypes.c_void_p
    previous = set_context(ctypes.c_void_p(-4))  # Per-monitor aware v2
    if not previous:
        raise OSError("Could not determine the native display coordinates.")
    try:
        return sorted(
            (win32api.GetMonitorInfo(handle)["Device"], tuple(rect))
            for handle, _, rect in win32api.EnumDisplayMonitors()
        )
    finally:
        set_context(previous)


def selected_display_input(bounds):
    left, top, right, bottom = bounds
    if right <= left or bottom <= top:
        raise ValueError("The selected display has invalid dimensions.")
    return ["-f", "gdigrab", "-framerate", "15", "-draw_mouse", "1",
            "-offset_x", str(left), "-offset_y", str(top),
            "-video_size", f"{right-left}x{bottom-top}", "-i", "desktop"]


def encoder_path():
    if getattr(sys, "frozen", False):
        directory = Path(sys._MEIPASS) / "imageio_ffmpeg" / "binaries"
        for path in directory.glob("ffmpeg-win-*.exe"):
            return str(path)
        raise RuntimeError(f"The bundled FFmpeg executable is missing from {directory}.")
    return imageio_ffmpeg.get_ffmpeg_exe()


def check_windows_encoder():
    program = encoder_path()
    for flag, name in (("-devices", "gdigrab"), ("-encoders", "libx264")):
        result = subprocess.run(
            [program, "-hide_banner", flag], check=True, capture_output=True, text=True,
            timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if name not in result.stdout.split():
            raise RuntimeError(f"Screen encoder does not provide {name}.")


class ScreenRecorder(QObject):
    state_changed = Signal(str)
    saved = Signal(str)
    failed = Signal(str)

    def __init__(self, directory: Path, parent=None):
        super().__init__(parent)
        self.directory = directory
        self.state = "idle"
        self._output = None
        self._staging = None
        self._frames = 0
        self._progress = b""
        self._failure = ""
        self._job = None
        self._process = QProcess(self)
        self._process.started.connect(self._started)
        self._process.readyReadStandardOutput.connect(self._read_progress)
        self._process.readyReadStandardError.connect(self._read_errors)
        self._process.errorOccurred.connect(self._process_error)
        self._process.finished.connect(self._finished)
        self._deadline = QTimer(self)
        self._deadline.setSingleShot(True)
        self._deadline.timeout.connect(self._timed_out)
        self._validator = QProcess(self)
        self._validator.finished.connect(self._validated)
        self._validator.errorOccurred.connect(self._validator_error)
        self._watch = QTimer(self)
        self._watch.setInterval(1000)
        self._watch.timeout.connect(self._check_capture_limits)
        self._displays = None
        self._last_frame_count = 0
        self._stalled_ticks = 0

    def _set_state(self, state):
        self.state = state
        self.state_changed.emit(state)

    def start(self, session_id, *, display=None, input_args=None):
        if self.state != "idle":
            return
        try:
            self._displays = None
            if input_args is None:
                self._displays = windows_displays()
                if display not in self._displays:
                    raise ValueError("Select an available display before recording.")
                input_args = selected_display_input(display[1])
            program = encoder_path()
            self._program = program
            self.directory.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(self.directory).free < MIN_FREE_BYTES:
                raise OSError("Less than 256 MiB is available for recording.")
        except (OSError, RuntimeError, ValueError, ImportError) as exc:
            log.warning("Unable to initialize screen recording: %s", exc)
            self.failed.emit("Could not start screen recording. Check FFmpeg and the recordings folder.")
            return

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        name = f"session-{session_id}-{stamp}-{uuid4().hex[:8]}"
        self._output = self.directory / f"{name}.mp4"
        self._staging = self.directory / f"{name}.part"
        self._frames = 0
        self._progress = b""
        self._failure = ""
        self._last_frame_count = 0
        self._stalled_ticks = 0
        args = ["-hide_banner", "-loglevel", "warning", "-nostats", "-stats_period", "0.25",
                "-progress", "pipe:1", "-n", *input_args, "-an",
                "-vf", "scale='min(1920,iw)':'min(1080,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
                "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
                "-pix_fmt", "yuv420p", "-crf", "25", "-threads", "2",
                "-movflags", "+faststart", "-f", "mp4", str(self._staging)]
        self._set_state("starting")
        self._deadline.start(15000)
        self._process.start(program, args)

    def stop(self):
        if self.state not in ("starting", "recording"):
            return
        self._watch.stop()
        self._set_state("saving")
        self._deadline.start(12000)
        if self._process.state() == QProcess.ProcessState.Running:
            self._process.write(b"q\n")

    def _started(self):
        if sys.platform == "win32":
            try:
                self._guard_process()
            except Exception as exc:
                log.warning("Could not bind encoder to the application lifetime: %s", exc)
                self._failure = "Windows could not isolate the screen encoder. Recording stopped."
                self._process.kill()
                return
        if self.state == "saving":
            self._process.write(b"q\n")

    def _guard_process(self):
        import win32api
        import win32con
        import win32job

        job = win32job.CreateJobObject(None, "Local\\RajonTrackerEncoder-" + uuid4().hex)
        info = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
        info["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, info)
        process = win32api.OpenProcess(
            win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE, False, int(self._process.processId())
        )
        try:
            win32job.AssignProcessToJobObject(job, process)
        finally:
            process.Close()
        self._job = job

    def _read_progress(self):
        self._progress += bytes(self._process.readAllStandardOutput())
        *lines, self._progress = self._progress.split(b"\n")
        for line in lines:
            if line.startswith(b"frame="):
                frames = line.partition(b"=")[2].strip()
                if frames.isdigit():
                    self._frames = int(frames)
        if self._frames and self.state == "starting" and not self._failure:
            self._deadline.stop()
            self._set_state("recording")
            self._watch.start()

    def _read_errors(self):
        message = bytes(self._process.readAllStandardError()).decode("utf-8", errors="replace").strip()
        if message:
            log.warning("Screen encoder: %s", message[:2000])

    def _check_capture_limits(self):
        try:
            if self._displays is not None and windows_displays() != self._displays:
                self.abort_for_display_change()
                return
            if (shutil.disk_usage(self.directory).free < MIN_FREE_BYTES
                    or self._staging.stat().st_size >= MAX_RECORDING_BYTES):
                self.stop()
                return
        except OSError:
            self._failure = "The recordings folder is unavailable."
            self._process.kill()
            return
        self._stalled_ticks = self._stalled_ticks + 1 if self._frames == self._last_frame_count else 0
        self._last_frame_count = self._frames
        if self._stalled_ticks >= 10:
            self._failure = "The screen encoder stopped receiving new frames."
            self._process.kill()

    def abort_for_display_change(self):
        if self.state in ("starting", "recording") or (
            self.state == "saving" and self._process.state() != QProcess.ProcessState.NotRunning
        ):
            self._failure = "Display configuration changed. Select a display and restart recording."
            self._process.kill()

    def _timed_out(self):
        if self._validator.state() != QProcess.ProcessState.NotRunning:
            self._validator.kill()
            return
        self._failure = (
            "The screen encoder did not receive a desktop frame."
            if self.state == "starting" else "The screen encoder did not finish saving the video."
        )
        self._process.kill()

    def _process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._complete("Could not launch the screen encoder. Check the FFmpeg installation.")

    def _finished(self, exit_code, exit_status):
        self._read_progress()
        self._read_errors()
        failure = self._failure
        if not failure and (exit_status != QProcess.ExitStatus.NormalExit or exit_code != 0):
            failure = "The screen encoder stopped unexpectedly. Check desktop access and free disk space."
        if not failure and not self._frames:
            failure = "No video frames were captured. Start a new recording on the unlocked desktop."
        if failure:
            self._complete(failure)
            return
        if self.state != "saving":
            self._set_state("saving")
        self._deadline.start(12000)
        self._validator.start(self._program, [
            "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-i", str(self._staging),
            "-map", "0:v:0", "-frames:v", "1", "-f", "null", "-",
        ])

    def _validated(self, exit_code, exit_status):
        valid = exit_code == 0 and exit_status == QProcess.ExitStatus.NormalExit
        self._complete("" if valid else "The staged video could not be decoded.")

    def _validator_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._complete("The staged video could not be validated.")

    def _complete(self, failure):
        self._watch.stop()
        self._deadline.stop()
        if self._job is not None:
            self._job.Close()
            self._job = None
        try:
            if failure:
                self._staging.unlink(missing_ok=True)
            else:
                if self._staging.stat().st_size == 0:
                    raise OSError("The video is empty")
                self._staging.replace(self._output)
        except OSError as exc:
            log.warning("Screen recording file operation failed: %s", exc)
            failure = failure or "Could not finalize the MP4. Check free space and folder permissions."

        if failure:
            self.failed.emit(failure)
        else:
            self.saved.emit(str(self._output))
        self._set_state("idle")
