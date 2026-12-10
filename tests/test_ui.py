import os
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox

import database
from ui.dialogs import OnboardingDialog
from ui.main_window import MainWindow


class UiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        patcher = mock.patch.object(database, "DB_PATH", os.path.join(self.folder.name, "ui.db"))
        patcher.start()
        self.addCleanup(patcher.stop)
        database.init_db()

    def test_cancelled_onboarding_leaves_settings_unchanged(self):
        dialog = OnboardingDialog()
        dialog.university_input.setText("Dhaka University")
        dialog.name_input.setText("Amina")
        dialog.consent_checkbox.setChecked(True)
        dialog.reject()

        self.assertEqual(database.get_setting("onboarding_complete", "0"), "0")
        self.assertEqual(database.get_setting("university_name", ""), "")

    def test_onboarding_saves_trimmed_profile_after_consent(self):
        dialog = OnboardingDialog()
        dialog.university_input.setText("  Dhaka University  ")
        dialog.name_input.setText("  Amina  ")
        dialog.activity_checkbox.setChecked(True)
        dialog.consent_checkbox.setChecked(True)
        dialog.accept()

        self.assertEqual(database.get_setting("university_name"), "Dhaka University")
        self.assertEqual(database.get_setting("display_name"), "Amina")
        self.assertEqual(database.get_setting("onboarding_complete"), "1")
        self.assertEqual(database.get_setting("record_activity"), "1")

    def test_first_run_acknowledgment_does_not_enable_foreground_tracking(self):
        dialog = OnboardingDialog()
        dialog.university_input.setText("Independent")
        self.assertFalse(dialog.activity_checkbox.isChecked())
        dialog.consent_checkbox.setChecked(True)
        dialog.accept()

        self.assertEqual(database.get_setting("onboarding_complete"), "1")
        self.assertEqual(database.get_setting("record_activity"), "0")

    def test_refresh_preserves_selected_project_and_displays_batched_total(self):
        database.add_project("Alpha")
        database.add_project("Beta")
        projects = {project["name"]: project["id"] for project in database.get_projects()}
        session = database.create_session(projects["Beta"])
        database.update_session_status(session, "Completed", duration_seconds=90)

        window = MainWindow()
        self.addCleanup(window.deleteLater)
        beta_row = next(
            row for row in range(window.projects_table.rowCount())
            if window.projects_table.item(row, 0).data(Qt.UserRole) == projects["Beta"]
        )
        window.projects_table.selectRow(beta_row)
        window.refresh_projects_table()

        self.assertEqual(window.selected_project_id, projects["Beta"])
        self.assertEqual(window.projects_table.currentRow(), beta_row)
        self.assertEqual(window.projects_table.item(beta_row, 1).text(), "00:01:30")


    def test_live_label_reflects_activity_preference_and_current_tab(self):
        database.add_project("Activity test")
        project_id = database.get_projects()[0]["id"]
        window = MainWindow()
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.tracker.stop_session)
        self.assertIn("off", window.activity_label.text())

        database.set_setting("record_activity", "1")
        with mock.patch("services.tracker.get_active_window_info", return_value=(
            "Google Chrome", "chrome.exe", "ChatGPT - Google Chrome", "ChatGPT — Google Chrome"
        )):
            window.tracker.start_session(project_id)
            self.assertIn("ChatGPT", window.activity_label.text())
            self.assertIn("AI-related", window.activity_label.text())
            database.set_setting("record_activity", "0")
            window.tracker.refresh_activity()
            self.assertIn("off", window.activity_label.text())

    def test_export_failure_is_shown_and_filename_gets_extension(self):
        database.add_project("A running project")
        database.add_project("Report test")
        window = MainWindow()
        self.addCleanup(window.deleteLater)
        running_id = database.get_projects()[0]["id"]
        window.tracker.start_session(running_id)
        self.addCleanup(window.tracker.stop_session)
        window.projects_table.selectRow(1)
        selected_id = window.selected_project_id
        self.assertNotEqual(selected_id, running_id)
        save_path = os.path.join(self.folder.name, "report")
        with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(save_path, "")), \
             mock.patch.object(QMessageBox, "question", return_value=QMessageBox.No), \
             mock.patch("ui.main_window.export_to_excel", side_effect=PermissionError("File is open")) as export, \
             mock.patch.object(QMessageBox, "warning") as warning:
            window.export_report()
            deadline = time.monotonic() + 5
            while window.export_thread is not None and time.monotonic() < deadline:
                self.app.processEvents()
                time.sleep(0.01)
            self.assertIsNone(window.export_thread)
        self.assertEqual(export.call_args.args, (selected_id, save_path + ".xlsx"))
        self.assertEqual(export.call_args.kwargs["snapshot"][2], [])
        warning.assert_called_once_with(window, "Report could not be saved", "File is open")

    def test_recording_requires_confirmation_and_stops_when_timer_pauses(self):
        database.add_project("Screen test")
        project_id = database.get_projects()[0]["id"]
        window = MainWindow()
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.tracker.stop_session)
        display = ("Test", (0, 0, 800, 600))
        with mock.patch.object(window.recorder, "start") as start, \
             mock.patch("ui.main_window.windows_displays", return_value=[display]), \
             mock.patch.object(QInputDialog, "getItem", return_value=("Display 1 (Test)", True)):
            window.toggle_recording()
            start.assert_not_called()

            window.tracker.start_session(project_id)
            with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.No):
                window.toggle_recording()
                start.assert_not_called()
            with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
                window.toggle_recording()
                start.assert_called_once_with(window.tracker.session_id, display=display)

        with mock.patch.object(window.recorder, "stop") as stop:
            window.tracker.pause_session()
            stop.assert_called_once()


if __name__ == "__main__":
    unittest.main()
