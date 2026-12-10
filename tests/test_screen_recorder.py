import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import imageio_ffmpeg
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from services.screen_recorder import ScreenRecorder, selected_display_input

SYNTHETIC = ["-re", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=15"]


class ScreenRecorderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.recorder = ScreenRecorder(self.root)
        self.states = []
        self.errors = []
        self.outputs = []
        self.recorder.state_changed.connect(self.states.append)
        self.recorder.failed.connect(self.errors.append)
        self.recorder.saved.connect(self.outputs.append)

    def run_capture(self, input_args, *, stop=None):
        loop = QEventLoop()
        timeout = QTimer()
        timeout.setSingleShot(True)
        timeout.timeout.connect(loop.quit)

        def on_state(state):
            if state == "recording":
                QTimer.singleShot(500, stop or self.recorder.stop)
            elif state == "idle":
                loop.quit()

        self.recorder.state_changed.connect(on_state)
        try:
            self.recorder.start(17, input_args=input_args)
            if self.recorder.state != "idle":
                timeout.start(20000)
                loop.exec()
            self.assertEqual(self.recorder.state, "idle", self.errors)
        finally:
            self.recorder.state_changed.disconnect(on_state)

    def test_secondary_display_arguments_keep_signed_offsets_and_display_bounds(self):
        args = selected_display_input((-2560, -240, 0, 1200))
        self.assertEqual(args[args.index("-offset_x") + 1], "-2560")
        self.assertEqual(args[args.index("-offset_y") + 1], "-240")
        self.assertEqual(args[args.index("-video_size") + 1], "2560x1440")

    def test_mp4_is_saved_and_decodes_after_graceful_stop(self):
        self.run_capture(SYNTHETIC)
        self.assertEqual(self.states, ["starting", "recording", "saving", "idle"])
        self.assertEqual(self.errors, [])
        path, = map(Path, self.outputs)
        self.assertGreater(path.stat().st_size, 1024)
        self.assertEqual(path.suffix, ".mp4")
        self.assertEqual(list(self.root.glob("*.part")), [])
        result = subprocess.run(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-v", "info", "-xerror",
             "-i", str(path), "-map", "0:v:0", "-f", "null", "-"],
            check=True, capture_output=True, text=True, timeout=15,
        )
        self.assertIn("Video: h264", result.stderr)
        self.assertIn("yuv420p", result.stderr)

    def test_bad_capture_reports_error_and_can_retry(self):
        self.run_capture(["-f", "nonexistent-input", "-i", "synthetic"])
        self.assertEqual(self.states, ["starting", "idle"])
        self.assertEqual(len(self.errors), 1)
        self.assertEqual(list(self.root.iterdir()), [])
        self.run_capture(SYNTHETIC)
        self.assertEqual(len(self.outputs), 1)
        self.assertEqual(len(self.errors), 1)

    def test_encoder_termination_discards_partial_video_and_allows_retry(self):
        self.run_capture(SYNTHETIC, stop=self.recorder._process.kill)
        self.assertEqual(len(self.errors), 1)
        self.assertEqual(list(self.root.iterdir()), [])
        self.run_capture(SYNTHETIC)
        self.assertEqual(len(self.outputs), 1)

    def test_failed_encoder_launch_returns_to_idle(self):
        with patch("services.screen_recorder.imageio_ffmpeg.get_ffmpeg_exe",
                   return_value=str(self.root / "does-not-exist")):
            self.run_capture(SYNTHETIC)
        self.assertEqual(self.states, ["starting", "idle"])
        self.assertIn("Could not launch", self.errors[0])
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
