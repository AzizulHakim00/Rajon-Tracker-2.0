"""Record synthetic display content on a disposable Windows runner."""

import argparse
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-display", action="store_true",
                        help="Temporarily cover physical displays with synthetic patterns for the test")
    args = parser.parse_args()
    hosted = os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
    if not hosted and not args.local_display:
        raise RuntimeError("Use a disposable runner or explicitly request the local synthetic display test.")
    app = QApplication([])
    displays = windows_displays()
    qt_screens = app.screens()
    screens = {}
    for device, bounds in displays:
        match = [screen for screen in qt_screens if screen.name().casefold() == device.casefold()]
        if not match:
            # Some Hyper-V drivers expose a different friendly name to Qt.
            left, top, right, bottom = bounds
            match = [
                screen for screen in qt_screens
                if (screen.geometry().x(), screen.geometry().y(),
                    round(screen.geometry().width() * screen.devicePixelRatio()),
                    round(screen.geometry().height() * screen.devicePixelRatio()))
                == (left, top, right - left, bottom - top)
            ]
        if len(match) == 1:
            screens[device] = match[0]

    if not displays or len(screens) != len(displays) or len(set(screens.values())) != len(displays):
        message = f"No unambiguous native and Qt display mapping. Native={displays!r}, Qt={[s.name() for s in qt_screens]!r}"
        if hosted:
            print(f"::notice::{message}. Live capture not tested.", flush=True)
            return
        raise RuntimeError(message)
    if len(displays) > len(COLORS):
        raise RuntimeError("More displays than distinguishable test patterns.")

    panels = []
    for (device, _), color in zip(displays, COLORS):
        screen = screens[device]
        panel = QWidget(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        panel.winId()
        panel.windowHandle().setScreen(screen)
        panel.setStyleSheet(f"background: {color};")
        panel.setGeometry(screen.geometry())
        panel.showFullScreen()
        panels.append(panel)
    panels[0].raise_()
    panels[0].activateWindow()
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
            def start_if_pattern_visible():
                screen = screens[device]
                rendered = screen.grabWindow(0).toImage()
                if rendered.isNull():
                    errors.append("Windows did not provide a desktop image.")
                    loop.quit()
                    return
                expected = tuple(bytes.fromhex(color[1:]))
                points = [(x * rendered.width() // 4, y * rendered.height() // 4)
                          for x in (1, 2, 3) for y in (1, 2, 3)]
                for x, y in points:
                    pixel = rendered.pixelColor(x, y)
                    actual = (pixel.red(), pixel.green(), pixel.blue())
                    if any(abs(value - reference) > 10 for value, reference in zip(actual, expected)):
                        errors.append("The synthetic pattern was not covering the selected display.")
                        loop.quit()
                        return
                recorder.start(index, display=(device, bounds))

            QTimer.singleShot(400, start_if_pattern_visible)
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
