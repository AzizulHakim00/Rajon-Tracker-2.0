import os
import datetime
import sqlite3
from html import escape
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QHeaderView,
    QWidget,
)

import database
from config import APP_DATA_DIR, APP_NAME, APP_REPORT_PREFIX, APP_WINDOW_TITLE, DEVELOPED_BY_TEXT
from services.exporter import export_to_excel, export_to_pdf, report_snapshot
from services.export_worker import ExportWorker
from services.screen_recorder import ScreenRecorder, windows_displays
from services.tracker import TrackerService
from services.window_monitor import ai_match
from ui.dialogs import ManageProjectsDialog, SettingsDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_WINDOW_TITLE)
        self.resize(1280, 800)
        self.setMinimumSize(1100, 700)

        self.tracker = TrackerService()
        self.tracker.time_updated.connect(self.update_timer_display)
        self.tracker.status_updated.connect(self.update_status_display)
        self.tracker.focus_updated.connect(self.on_activity_changed)
        self.tracker.idle_threshold_reached.connect(self.handle_idle_threshold)

        self.recorder = ScreenRecorder(Path(APP_DATA_DIR) / "recordings", self)
        self.recorder.state_changed.connect(self.update_recording_controls)
        self.recorder.saved.connect(self.recording_saved)
        self.recorder.failed.connect(self.recording_failed)
        app = QGuiApplication.instance()
        app.screenAdded.connect(self._watch_screen)
        app.screenRemoved.connect(self.recorder.abort_for_display_change)
        for screen in app.screens():
            self._watch_screen(screen)
        self.closing_after_recording = False
        self.export_thread = None
        self.export_worker = None
        self.selected_project_id = None
        self.setup_ui()
        self.update_recording_controls(self.recorder.state)
        self.refresh_projects_table()

        self.ui_refresh_timer = QTimer(self)
        self.ui_refresh_timer.timeout.connect(self.refresh_usage_table)
        self.ui_refresh_timer.timeout.connect(self.refresh_projects_table_times)
        self.ui_refresh_timer.start(5000)

        self.update_activity_display()
        self.refresh_usage_table()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(16)
        main_layout.setContentsMargins(20, 20, 20, 20)

        top_frame = QFrame()
        top_frame.setProperty("class", "TopControl")
        top_frame.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        top_frame.setMaximumHeight(242)

        top_layout = QHBoxLayout(top_frame)
        top_layout.setContentsMargins(14, 14, 14, 14)
        top_layout.setSpacing(14)
        top_layout.setAlignment(Qt.AlignTop)

        left_panel = QFrame()
        left_panel.setProperty("class", "TopCard")
        left_top = QVBoxLayout(left_panel)
        left_top.setContentsMargins(14, 14, 14, 14)
        left_top.setSpacing(8)
        left_top.setAlignment(Qt.AlignTop)

        workspace_title = QLabel("Project Workspace")
        workspace_title.setProperty("class", "SectionTitle")
        workspace_note = QLabel("Manage projects and prepare tracking.")
        workspace_note.setProperty("class", "MetaText")
        workspace_note.setWordWrap(True)

        manage_proj_btn = QPushButton("Manage Projects")
        manage_proj_btn.setProperty("class", "ActionBtn")
        manage_proj_btn.clicked.connect(self.open_manage_projects)

        left_top.addWidget(workspace_title)
        left_top.addWidget(workspace_note)
        left_top.addStretch()
        left_top.addWidget(manage_proj_btn)

        center_panel = QFrame()
        center_panel.setProperty("class", "HeroCard")
        center_top = QVBoxLayout(center_panel)
        center_top.setContentsMargins(16, 14, 16, 14)
        center_top.setSpacing(8)
        center_top.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        timer_title = QLabel("Live Session Timer")
        timer_title.setProperty("class", "SectionTitle")
        timer_title.setAlignment(Qt.AlignCenter)

        self.timer_label = QLabel("00:00:00")
        self.timer_label.setProperty("class", "TimerDigit")
        self.timer_label.setAlignment(Qt.AlignCenter)

        self.status_label = QLabel("<font color='#A9B3C8'>&#9679;</font> Ready")
        self.status_label.setProperty("class", "StatusBadge")
        self.status_label.setAlignment(Qt.AlignCenter)

        self.start_time_label = QLabel("Session Started: -")
        self.start_time_label.setProperty("class", "TimeMeta")
        self.start_time_label.setAlignment(Qt.AlignCenter)

        center_top.addWidget(timer_title)
        center_top.addWidget(self.timer_label)
        center_top.addWidget(self.status_label)
        center_top.addWidget(self.start_time_label)

        right_panel = QFrame()
        right_panel.setProperty("class", "TopCard")
        right_top = QVBoxLayout(right_panel)
        right_top.setContentsMargins(14, 14, 14, 14)
        right_top.setSpacing(8)
        right_top.setAlignment(Qt.AlignTop)

        status_header = QHBoxLayout()
        status_header.setContentsMargins(0, 0, 0, 0)
        status_header.setSpacing(8)

        status_title = QLabel("Current Status")
        status_title.setProperty("class", "SectionTitle")
        status_header.addWidget(status_title)
        status_header.addStretch()

        right_top.addLayout(status_header)

        name_row, self.project_name_lbl = self.create_info_row("Project Name: -")
        start_row, self.project_start_lbl = self.create_info_row("Project Starting time: -")
        current_start_row, self.project_cur_start_lbl = self.create_info_row("Project Current Starting time: -")
        total_row, self.project_total_time_lbl = self.create_info_row("Total time: -")

        right_top.addWidget(name_row)
        right_top.addWidget(start_row)
        right_top.addWidget(current_start_row)
        right_top.addWidget(total_row)

        top_layout.addWidget(left_panel, 1)
        top_layout.addWidget(center_panel, 2)
        top_layout.addWidget(right_panel, 1)
        main_layout.addWidget(top_frame)

        mid_layout = QHBoxLayout()
        mid_layout.setSpacing(16)

        projects_frame = QFrame()
        projects_frame.setProperty("class", "Card")
        projects_layout = QVBoxLayout(projects_frame)
        projects_layout.setContentsMargins(16, 16, 16, 16)
        projects_layout.setSpacing(12)

        projects_header = QLabel("Projects (Select to view breakdown)")
        projects_header.setProperty("class", "Header")
        projects_layout.addWidget(projects_header)

        self.projects_table = QTableWidget(0, 3)
        self.projects_table.setHorizontalHeaderLabels(["Name", "Total Time", "Action"])
        self.projects_table.setAlternatingRowColors(True)
        self.projects_table.setShowGrid(False)
        self.projects_table.verticalHeader().setVisible(False)
        self.projects_table.verticalHeader().setDefaultSectionSize(50)
        self.projects_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.projects_table.setFocusPolicy(Qt.NoFocus)
        self.projects_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.projects_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.projects_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Fixed)
        self.projects_table.setColumnWidth(2, 126)
        self.projects_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.projects_table.setSelectionMode(QTableWidget.SingleSelection)
        self.projects_table.itemSelectionChanged.connect(self.on_project_selected)
        projects_layout.addWidget(self.projects_table)

        table_frame = QFrame()
        table_frame.setProperty("class", "Card")
        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(16, 16, 16, 16)
        table_layout.setSpacing(12)

        self.table_header = QLabel("Project Usage Breakdown")
        self.table_header.setProperty("class", "Header")
        table_layout.addWidget(self.table_header)
        self.activity_label = QLabel()
        self.activity_label.setTextFormat(Qt.PlainText)
        self.activity_label.setWordWrap(True)
        self.activity_label.setProperty("class", "MetaText")
        table_layout.addWidget(self.activity_label)

        self.usage_table = QTableWidget(0, 3)
        self.usage_table.setHorizontalHeaderLabels(["Foreground app / browser tab", "Time Spent", "% of Total"])
        self.usage_table.setAlternatingRowColors(True)
        self.usage_table.setShowGrid(False)
        self.usage_table.verticalHeader().setVisible(False)
        self.usage_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.usage_table.setFocusPolicy(Qt.NoFocus)
        self.usage_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table_layout.addWidget(self.usage_table)

        mid_layout.addWidget(projects_frame, 1)
        mid_layout.addWidget(table_frame, 1)
        main_layout.addLayout(mid_layout)

        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(12)

        settings_btn = QPushButton("Settings & Preferences")
        settings_btn.setProperty("class", "ActionBtn")
        settings_btn.clicked.connect(self.open_settings)

        export_btn = QPushButton("Download Excel Report (.xlsx)")
        export_btn.setProperty("class", "ActionBtn")
        export_btn.clicked.connect(self.export_report)

        export_pdf_btn = QPushButton("Download PDF Report (.pdf)")
        export_pdf_btn.setProperty("class", "ActionBtn")
        export_pdf_btn.clicked.connect(self.export_report_pdf)

        self.record_button = QPushButton("Record screen")
        self.record_button.clicked.connect(self.toggle_recording)
        recordings_button = QPushButton("Recordings folder")
        recordings_button.clicked.connect(self.open_recordings_folder)

        self.recording_indicator = QLabel()
        self.statusBar().addPermanentWidget(self.recording_indicator)
        bottom_layout.addWidget(settings_btn)
        bottom_layout.addWidget(self.record_button)
        bottom_layout.addWidget(recordings_button)
        bottom_layout.addStretch()
        bottom_layout.addWidget(export_pdf_btn)
        bottom_layout.addWidget(export_btn)
        main_layout.addLayout(bottom_layout)

        footer_label = QLabel(DEVELOPED_BY_TEXT)
        footer_label.setProperty("class", "Watermark")
        footer_label.setAlignment(Qt.AlignCenter)
        footer_label.setWordWrap(True)
        main_layout.addWidget(footer_label)

    def create_info_row(self, text):
        row_frame = QFrame()
        row_frame.setProperty("class", "InfoRow")

        row_layout = QHBoxLayout(row_frame)
        row_layout.setContentsMargins(12, 7, 12, 7)
        row_layout.setSpacing(0)

        label = QLabel(text)
        label.setProperty("class", "InfoText")
        label.setWordWrap(True)
        row_layout.addWidget(label)
        return row_frame, label

    def create_action_cell(self, button):
        cell = QWidget()
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(button)
        return cell

    def format_time(self, secs):
        h, rem = divmod(secs, 3600)
        m, s = divmod(rem, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d}"

    def is_exam_project(self, project):
        return bool(project and project.get("mode") == "exam")

    def reset_project_status_panel(self):
        self.project_name_lbl.setText("Project Name: -")
        self.project_start_lbl.setText("Project Starting time: -")
        self.project_cur_start_lbl.setText("Project Current Starting time: -")
        self.project_total_time_lbl.setText("Total time: -")
        self.start_time_label.setText("Session Started: -")

    def refresh_projects_table(self):
        selected_id = self.selected_project_id
        projects = database.get_projects(active_only=True)
        self.projects_table.setRowCount(len(projects))

        for row, p in enumerate(projects):
            pid = p["id"]
            name_item = QTableWidgetItem(p["name"])
            name_item.setData(Qt.UserRole, pid)
            if self.is_exam_project(p):
                mode_text = "Exam Mode"
                if p.get("exam_completed"):
                    mode_text = "Exam Mode | Finished"
                name_item.setToolTip(mode_text)
            self.projects_table.setItem(row, 0, name_item)

            action_btn = QPushButton()
            action_btn.setProperty("compact", True)
            action_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

            if self.is_exam_project(p) and p.get("exam_completed"):
                action_btn.setText("Finished")
                action_btn.setProperty("class", "PauseBtn")
                action_btn.setEnabled(False)
                action_btn.setToolTip("This exam is already finished and cannot be started again.")
            elif self.tracker.is_running and self.tracker.project_id == pid:
                is_paused = self.tracker.is_paused
                if self.is_exam_project(p) and not is_paused:
                    action_btn.setText("Finished")
                else:
                    action_btn.setText("Resume" if is_paused else "Stop")
                action_btn.setProperty("class", "PauseBtn" if is_paused else "StopBtn")
                action_btn.clicked.connect(lambda _, p_id=pid: self.toggle_project_state(p_id))
            else:
                action_btn.setText("Start")
                action_btn.setProperty("class", "StartBtn")
                action_btn.clicked.connect(lambda _, p_id=pid: self.toggle_project_state(p_id))
                if self.tracker.is_running:
                    action_btn.setEnabled(False)

            self.projects_table.setCellWidget(row, 2, self.create_action_cell(action_btn))

        for row, project in enumerate(projects):
            if project["id"] == selected_id:
                self.projects_table.selectRow(row)
                break
        self.on_project_selected()
        self.refresh_projects_table_times()

    def refresh_projects_table_times(self):
        totals = database.get_project_totals()
        if self.tracker.is_running:
            project_id = self.tracker.project_id
            totals[project_id] = self.tracker.project_total_seconds(project_id)
        for row in range(self.projects_table.rowCount()):
            item = self.projects_table.item(row, 0)
            if item:
                total = totals.get(item.data(Qt.UserRole), 0)
                self.projects_table.setItem(row, 1, QTableWidgetItem(self.format_time(total)))

    def on_project_selected(self):
        selected_items = self.projects_table.selectedItems()
        if not selected_items:
            self.selected_project_id = None
        else:
            row = selected_items[0].row()
            item = self.projects_table.item(row, 0)
            self.selected_project_id = item.data(Qt.UserRole)
            self.table_header.setText(f"Usage Breakdown: {item.text()}")

        self.refresh_usage_table()

    def toggle_project_state(self, project_id):
        proj = database.get_project_by_id(project_id)
        if not proj:
            return

        if self.is_exam_project(proj) and proj.get("exam_completed"):
            QMessageBox.information(
                self,
                "Exam Completed",
                "This exam is already finished. You cannot start another session for it.",
            )
            return

        if self.tracker.is_running:
            if self.tracker.project_id == project_id:
                if self.tracker.is_paused:
                    self.tracker.resume_session()
                else:
                    if self.is_exam_project(proj):
                        self.finish_exam(project_id)
                    else:
                        self.stop_timer()
            else:
                QMessageBox.warning(self, "Warning", "Another project is already running!")
        else:
            if not self.tracker.start_session(project_id):
                return

            now = datetime.datetime.now()
            start_str = now.strftime("%Y-%m-%d %H:%M:%S")
            self.start_time_label.setText(f"Session Started: {start_str}")

            if proj:
                self.project_name_lbl.setText(f"Project Name: {proj['name']}")
                self.project_start_lbl.setText(
                    f"Project Starting time: {str(proj['created_at'])[:19].replace('T', ' ')}"
                )
                self.project_cur_start_lbl.setText(f"Project Current Starting time: {start_str}")
                self.project_total_time_lbl.setText("Total time: 00:00:00")

            for row in range(self.projects_table.rowCount()):
                item = self.projects_table.item(row, 0)
                if item and item.data(Qt.UserRole) == project_id:
                    self.projects_table.selectRow(row)
                    break

        self.refresh_projects_table()

    def stop_timer(self):
        note, ok = QInputDialog.getText(
            self,
            "Stop Session",
            "Add optional note for this session (leave blank to skip):",
        )
        if not ok:
            return

        self.tracker.stop_session(note.strip())
        self.reset_project_status_panel()

        self.refresh_projects_table()
        self.refresh_usage_table()

    def finish_exam(self, project_id):
        project = database.get_project_by_id(project_id)
        if not self.is_exam_project(project):
            return

        reply = QMessageBox.question(
            self,
            "Finish Exam",
            (
                f"You will not be able to start another session for the exam '{project['name']}'.\n\n"
                "Are you sure you want to finish this exam?"
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        self.tracker.stop_session("Exam finished", finish_exam=True)
        self.reset_project_status_panel()
        self.refresh_projects_table()
        self.refresh_usage_table()

    def update_timer_display(self, text):
        self.timer_label.setText(text)

        if self.tracker.is_running:
            total_seconds = self.tracker.project_total_seconds(self.tracker.project_id)
            self.project_total_time_lbl.setText(f"Total time: {self.format_time(total_seconds)}")

    def update_status_display(self, text):
        color = "#9E9E9E"
        if text == "Active":
            color = "#4CAF50"
        elif text == "Paused":
            color = "#FFC107"
        elif "Idle" in text:
            color = "#F44336"

        self.status_label.setText(f"<font color='{color}'>&#9679;</font> {text}")

        if text != "Active":
            self.recorder.stop()
        self.update_recording_controls(self.recorder.state)
        self.update_activity_display()
        if "Idle" in text:
            self.refresh_projects_table()

    def on_activity_changed(self, *_):
        self.update_activity_display()
        self.refresh_usage_table()

    def update_activity_display(self):
        if database.get_setting("record_activity", "0") != "1":
            text = "Activity tracking is off. Enable it in Settings → Activity."
        elif not self.tracker.is_running:
            text = "Activity tracking is ready. Start a project timer."
        elif self.tracker.is_paused:
            text = "Activity tracking is paused."
        elif self.tracker.current_activity is None:
            text = "Waiting for a foreground window."
        else:
            app, _, title, tab = self.tracker.current_activity
            label = tab or title or app
            status = " • AI-related title or app" if ai_match(tab or f"{label} — {app}") else ""
            text = f"Current{status}: {label}"
        self.activity_label.setText(text if len(text) <= 105 else text[:102] + "…")
        self.activity_label.setToolTip(f"<span>{escape(text)}</span>")

    def refresh_usage_table(self):
        if not self.selected_project_id:
            self.usage_table.setRowCount(0)
            return

        data = self.tracker.get_project_usage(self.selected_project_id)
        total_seconds = sum(item["total_seconds"] for item in data)

        self.usage_table.setRowCount(len(data))
        for row, item in enumerate(data):
            name = item["name"] or "Unknown"
            secs = item["total_seconds"]

            time_str = self.format_time(secs)
            pct = (secs / total_seconds * 100) if total_seconds > 0 else 0
            pct_str = f"{pct:.1f}%"

            name_item = QTableWidgetItem(name)
            time_item = QTableWidgetItem(time_str)
            pct_item = QTableWidgetItem(pct_str)

            if ai_match(name):
                name_item.setToolTip("AI-related title or app name")
                for cell in (name_item, time_item, pct_item):
                    cell.setForeground(QColor("#ff9b70"))

            self.usage_table.setItem(row, 0, name_item)
            self.usage_table.setItem(row, 1, time_item)
            self.usage_table.setItem(row, 2, pct_item)

    def handle_idle_threshold(self, minutes):
        reply = QMessageBox.question(
            self,
            "Idle Detected",
            f"You were inactive for {minutes} minutes.\nResume timer or keep paused?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )

        if reply == QMessageBox.Yes and self.tracker.is_running:
            self.tracker.resume_session()

        self.refresh_projects_table()

    def open_manage_projects(self):
        d = ManageProjectsDialog(self)
        d.exec()
        self.refresh_projects_table()

    def _watch_screen(self, screen):
        screen.geometryChanged.connect(self.recorder.abort_for_display_change)
        screen.logicalDotsPerInchChanged.connect(self.recorder.abort_for_display_change)
        self.recorder.abort_for_display_change()

    def toggle_recording(self):
        if self.recorder.state in ("starting", "recording"):
            self.recorder.stop()
            return
        if self.recorder.state != "idle" or not self.tracker.is_running or self.tracker.is_paused:
            return
        session_id = self.tracker.session_id
        try:
            displays = windows_displays()
        except (OSError, ImportError) as exc:
            self.recording_failed(str(exc))
            return
        choices = [f"Display {index} ({name.rsplit(chr(92), 1)[-1]})"
                   for index, (name, _) in enumerate(displays, 1)]
        if not choices:
            self.recording_failed("Windows did not report any displays.")
            return
        choice, accepted = QInputDialog.getItem(
            self, "Choose a display", "Display to record", choices, editable=False
        )
        if not accepted:
            return
        consent = QMessageBox.question(
            self, "Record selected display", f"Record {choice} for this session? "
            "Visible content on this display will be saved locally without audio. "
            "You can stop recording at any time.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if (consent == QMessageBox.Yes and self.tracker.is_running and not self.tracker.is_paused
                and self.tracker.session_id == session_id):
            self.recorder.start(session_id, display=displays[choices.index(choice)])

    def update_recording_controls(self, state):
        can_start = sys.platform == "win32" and self.tracker.is_running and not self.tracker.is_paused
        self.record_button.setEnabled(state in ("starting", "recording") or (state == "idle" and can_start))
        self.record_button.setText({
            "idle": "Record screen", "starting": "Cancel recording",
            "recording": "Stop recording", "saving": "Saving video…",
        }[state])
        indicator = {
            "idle": "", "starting": "Starting screen recording…",
            "recording": "● Screen recording active", "saving": "Saving screen recording…",
        }[state]
        self.recording_indicator.setText(indicator)
        self.recording_indicator.setStyleSheet("color: #ff6565;" if state == "recording" else "")
        self.setWindowTitle(f"{indicator} | {APP_WINDOW_TITLE}" if indicator else APP_WINDOW_TITLE)
        self.record_button.setToolTip("Start a session, then choose a display to record.")
        if state == "idle" and self.closing_after_recording:
            QTimer.singleShot(0, self.close)

    def recording_saved(self, path):
        self.statusBar().showMessage(f"Video saved: {Path(path).name}", 10000)

    def recording_failed(self, message):
        self.statusBar().showMessage(message, 15000)

    def open_recordings_folder(self):
        try:
            self.recorder.directory.mkdir(parents=True, exist_ok=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.recorder.directory))):
                raise OSError("Could not open the folder")
        except OSError:
            self.statusBar().showMessage("Could not open the recordings folder.", 10000)

    def open_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec():
            self.tracker.refresh_activity()
            self.update_activity_display()
            self.refresh_usage_table()

    def delete_project_direct(self, project_id):
        if self.tracker.is_running and self.tracker.project_id == project_id:
            QMessageBox.warning(self, "Warning", "Stop the tracker before archiving this project.")
            return

        proj = database.get_project_by_id(project_id)
        if not proj:
            return

        reply = QMessageBox.question(
            self,
            "Archive project",
            f"Archive '{proj['name']}'? Sessions and associated files are preserved.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            database.delete_project(project_id)
            if self.selected_project_id == project_id:
                self.selected_project_id = None
                self.table_header.setText("Project Usage Breakdown")
                self.usage_table.setRowCount(0)
            self.refresh_projects_table()

    def export_report(self):
        self.save_report("Excel", "xlsx", export_to_excel)

    def export_report_pdf(self):
        self.save_report("PDF", "pdf", export_to_pdf)

    def save_report(self, label, extension, exporter):
        if self.export_thread is not None:
            self.statusBar().showMessage("A report is already being generated.")
            return
        target = self.selected_project_id
        if target is None and self.tracker.is_running:
            target = self.tracker.project_id
        if not target:
            QMessageBox.warning(self, "Select a project", "Choose a project before exporting a report.")
            return

        project = database.get_project_by_id(target)
        name = project["name"] if project else "Project"
        safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in name).strip().replace(" ", "_")
        filename = f"{APP_REPORT_PREFIX}_{safe_name[:64]}_{datetime.datetime.now():%Y%m%d}.{extension}"
        folder = Path(database.get_setting("export_folder", "") or APP_DATA_DIR)
        if not folder.is_dir():
            folder = Path(APP_DATA_DIR)
        filepath, _ = QFileDialog.getSaveFileName(
            self, f"Save {label} report", str(folder / filename), f"{label} Files (*.{extension})",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if not filepath:
            return
        if Path(filepath).suffix.lower() != f".{extension}":
            filepath += f".{extension}"
        overwrite = Path(filepath).exists()
        if overwrite and QMessageBox.question(
            self, "Replace report", "A file already exists at this location. Replace it?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        include_activity = QMessageBox.question(
            self, "Report privacy", "Include foreground activity and window titles in this report?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) == QMessageBox.Yes
        try:
            if self.tracker.is_running and self.tracker.project_id == target:
                self.tracker.checkpoint()
            snapshot = report_snapshot(target, self.tracker.live_activity(target), include_activity=include_activity)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            self._report_completed("", str(exc))
            return

        thread = QThread(self)
        worker = ExportWorker(exporter, target, filepath, snapshot, overwrite)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.completed.connect(self._report_completed)
        worker.completed.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(self._report_thread_finished)
        thread.finished.connect(thread.deleteLater)
        self.export_thread = thread
        self.export_worker = worker
        self.statusBar().showMessage(f"Generating {label} report...")
        thread.start()

    def _report_completed(self, path, error):
        if error:
            self.statusBar().showMessage("Report export failed.", 10000)
            QMessageBox.warning(self, "Report could not be saved", error)
        else:
            self.statusBar().showMessage(f"Report saved to {path}", 15000)

    def _report_thread_finished(self):
        self.export_thread = None
        self.export_worker = None

    def closeEvent(self, event):
        if self.export_thread is not None:
            self.statusBar().showMessage("Wait for the report to finish saving before closing.")
            event.ignore()
            return

        if self.closing_after_recording:
            if self.recorder.state == "idle":
                event.accept()
            else:
                event.ignore()
            return

        reply = QMessageBox.question(
            self,
            f"Quit {APP_NAME}",
            "Are you sure you want to fully close the application?\nAny currently running session will be stopped and saved permanently.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            if self.tracker.is_running:
                self.tracker.stop_session("Auto-saved on exit")
            if self.recorder.state != "idle":
                self.closing_after_recording = True
                self.recorder.stop()
                event.ignore()
                return
            event.accept()
        else:
            event.ignore()
