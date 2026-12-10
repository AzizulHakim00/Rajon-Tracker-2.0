"""Render report files outside the GUI thread."""

from PySide6.QtCore import QObject, Signal, Slot


class ExportWorker(QObject):
    completed = Signal(str, str)

    def __init__(self, writer, project_id, filepath, snapshot, overwrite):
        super().__init__()
        self.writer = writer
        self.project_id = project_id
        self.filepath = filepath
        self.snapshot = snapshot
        self.overwrite = overwrite

    @Slot()
    def run(self):
        try:
            result = self.writer(
                self.project_id, self.filepath, snapshot=self.snapshot, overwrite=self.overwrite
            )
        except Exception as exc:
            self.completed.emit("", str(exc))
        else:
            self.completed.emit(str(result), "")
