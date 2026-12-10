import sys
import unittest
from unittest.mock import Mock, patch

from services import window_monitor


class WindowMonitorTests(unittest.TestCase):
    def test_keeps_tab_separators_and_distinguishes_browsers(self):
        cases = (
            ("chrome.exe", "Claude - notes — Google Chrome", "Claude - notes — Google Chrome"),
            ("msedge.exe", "Project A | Microsoft Edge", "Project A — Microsoft Edge"),
            ("firefox.exe", "Grok — Mozilla Firefox", "Grok — Mozilla Firefox"),
            ("brave.exe", "Gemini - Brave", "Gemini — Brave"),
            ("opera.exe", "Follow-up - ChatGPT - Opera GX", "Follow-up - ChatGPT — Opera"),
            ("arc.exe", "Inbox - work", "Inbox - work — Arc"),
            ("comet.exe", "New Tab", "New Tab — Perplexity Comet"),
        )
        for process, title, label in cases:
            with self.subTest(process=process):
                self.assertEqual(window_monitor.describe_window(process, title)[3], label)

    def test_title_survives_unreadable_process_and_native_names_are_recognized(self):
        self.assertEqual(window_monitor.describe_window("", "ChatGPT - Google Chrome")[:2],
                         ("Google Chrome", "Google Chrome"))
        self.assertEqual(window_monitor.describe_window("", "Private document")[1:], (
            "Unknown", "Private document", "Private document",
        ))
        self.assertEqual(window_monitor.describe_window("Claude.EXE", "Conversation")[0], "Claude")

    def test_uses_consistent_ai_title_hints(self):
        for title in ("ChatGPT conversation", "Claude — Google Chrome", "NotebookLM",
                      "New Tab — Perplexity Comet", "Gemini — Microsoft Edge", "Claude Code"):
            with self.subTest(title=title):
                self.assertTrue(window_monitor.ai_match(title))
        for title in ("Claude Monet paintings", "Open AI Policy", "Claudeville", "Inbox — Brave"):
            with self.subTest(title=title):
                self.assertFalse(window_monitor.ai_match(title))

    @unittest.skipUnless(sys.platform == "win32", "Native Windows window test")
    def test_win32_reader_sees_a_window_title_change(self):
        import win32con
        import win32gui

        hwnd = win32gui.CreateWindow("STATIC", "ChatGPT - Google Chrome", win32con.WS_OVERLAPPED,
                                     0, 0, 150, 100, 0, 0, 0, None)
        self.addCleanup(win32gui.DestroyWindow, hwnd)
        process = Mock()
        process.name.return_value = "chrome.exe"
        with patch.object(win32gui, "GetForegroundWindow", return_value=hwnd), patch.object(
            window_monitor.psutil, "Process", return_value=process
        ):
            self.assertEqual(window_monitor.get_active_window_info()[3], "ChatGPT — Google Chrome")
            win32gui.SetWindowText(hwnd, "Research — Google Chrome")
            self.assertEqual(window_monitor.get_active_window_info()[3], "Research — Google Chrome")


if __name__ == "__main__":
    unittest.main()
