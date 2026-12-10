"""Record synthetic display content on a disposable Windows runner."""

import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QEventLoop, QTimer, Qt
from PySide6.QtWidgets import QApplication, QWidget

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.screen_recorder import ScreenRecorder, encoder_path, windows_displays

COLORS = ("#18ad53", "#c81fae", "#2058df")


def check_video(path, expected):
    result = subprocess.run(
        [encoder_path(), "-v", "error", "-xerror", "-i", path,
         "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
        capture_output=True, check=True, timeout=20,
    )
    with Image.open(io.BytesIO(result.stdout)) as image:
        rgb = image.convert("RGB")
        points = [(x * rgb.width // 4, y * rgb.height // 4) for x in (1, 2, 3) for y in (1, 2, 3)]
        for point in points:
            actual = rgb.getpixel(point)
            if max(abs(actual[i] - expected[i]) for i in range(3)) > 25:
                raise RuntimeError(f"Captured test pattern does not match the selected display at {point}")


def main():
    if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise RuntimeError("Use a disposable GitHub-hosted Windows runner for this capture test.")
    app = QApplication([])
    displays = windows_displays()
    screens = {screen.name().casefold(): screen for screen in app.screens()}
    if not displays or any(device.casefold() not in screens for device, _ in displays):
        raise RuntimeError("The Windows runner did not expose matching native and Qt displays.")
    if len(displays) > len(COLORS):
        raise RuntimeError("More displays than distinguishable test patterns.")

    panels = []
    for (device, _), color in zip(displays, COLORS):
        screen = screens[device.casefold()]
        panel = QWidget(flags=Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        panel.setStyleSheet(f"background: {color};")
        panel.setGeometry(screen.geometry())
        panel.showFullScreen()
        panels.append(panel)
    app.processEvents()

    with tempfile.TemporaryDirectory(prefix="rajon-display-qa-") as folder:
        recorder = ScreenRecorder(Path(folder))
        for index, ((device, bounds), color) in enumerate(zip(displays, COLORS), 1):
            loop = QEventLoop()
            saved, errors = [], []

            def advance(state):
                if state == "recording":
                    QTimer.singleShot(1000, recorder.stop)
                elif state == "idle":
                    loop.quit()

            recorder.state_changed.connect(advance)
            recorder.saved.connect(saved.append)
            recorder.failed.connect(errors.append)
            timeout = QTimer()
            timeout.setSingleShot(True)
            timeout.timeout.connect(loop.quit)
            timeout.start(35000)
            QTimer.singleShot(400, lambda: recorder.start(index, display=(device, bounds)))
            loop.exec()
            if errors or recorder.state != "idle" or len(saved) != 1:
                raise RuntimeError(f"Live selected-display capture failed: {errors or recorder.state}")
            check_video(saved[0], tuple(bytes.fromhex(color[1:])))
            recorder.state_changed.disconnect(advance)
            recorder.saved.disconnect(saved.append)
            recorder.failed.disconnect(errors.append)
            print(f"PASS selected display {index}: encoded and decoded the expected test pattern", flush=True)
    print(f"Verified {len(displays)} display(s) with distinct synthetic content.", flush=True)


if __name__ == "__main__":
    main()
