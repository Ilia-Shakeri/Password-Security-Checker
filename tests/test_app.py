import os
import runpy
import subprocess
import sys
import time
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible, QClipboard
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from password_security_checker.app import APP_TITLE, PasswordSecurityChecker
from password_security_checker.core import Assessment
from password_security_checker.launcher import main

SAMPLE = "password123!"
SUGGESTION = "v@5f~y1Z!4eT$6dS;mP*"
PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "Password Security Checker.py"


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.app = PasswordSecurityChecker()
        self.addCleanup(self.app.close)
        self.app.show()
        self.app.activateWindow()
        self.application.processEvents()
        if sys.platform == "darwin":
            # Hosted macOS can deny foreground activation. Set Qt's focus for synthetic events.
            self.application.setActiveWindow(self.app)
        self.app.input_area.setFocus()

    def wait_for_check(self):
        deadline = time.monotonic() + 10
        while self.app._poll.isActive() and time.monotonic() < deadline:
            QTest.qWait(20)
        self.assertFalse(self.app._poll.isActive(), "Password check timed out.")

    def test_enter_checks_then_edit_clears_the_result(self):
        self.app.input_area.setText(SAMPLE)
        QTest.keyClick(self.app.input_area, Qt.Key.Key_Return)
        self.wait_for_check()
        self.assertEqual(self.app.result.text(), "Weak")
        self.assertEqual(self.app.meter.score, 1)
        self.app.input_area.insert("x")
        self.assertEqual(self.app.result.text(), "")
        self.assertIsNone(self.app.meter.score)
        self.assertEqual(self.app.advice.text(), "Ready to check.")

    def test_check_empty_and_over_limit_text(self):
        self.app.check_button.click()
        self.wait_for_check()
        self.assertIn("Enter or suggest", self.app.advice.text())
        oversized = "x" * 73
        self.app.input_area.setText(oversized)
        self.app.check_button.click()
        self.wait_for_check()
        self.assertEqual(self.app.input_area.text(), oversized)
        self.assertEqual(self.app.result.text(), "")
        self.assertIn("72", self.app.advice.text())

    def test_escape_remasks_the_entry_and_accessibility_value(self):
        self.app.input_area.setText(SAMPLE)
        self.app.show_password.click()
        interface = QAccessible.queryAccessibleInterface(self.app.input_area)
        self.assertEqual(interface.text(QAccessible.Text.Name), "Password")
        self.assertTrue(interface.state().passwordEdit)
        self.assertNotIn(SAMPLE, interface.text(QAccessible.Text.Value))
        self.assertNotIn(SAMPLE, interface.textInterface().text(0, len(SAMPLE)))
        QTest.keyClick(self.app.focusWidget(), Qt.Key.Key_Escape)
        self.assertEqual(self.app.input_area.echoMode(), QLineEdit.EchoMode.Password)
        self.assertTrue(interface.state().passwordEdit)
        self.assertNotIn(SAMPLE, interface.text(QAccessible.Text.Value))
        self.assertFalse(self.app.show_password.isChecked())
        self.assertEqual(self.app.input_area.text(), SAMPLE)

    def test_eye_is_an_icon_only_keyboard_toggle_inside_the_password_row(self):
        self.app.input_area.setText(SAMPLE)
        eye = self.app.show_password
        interface = QAccessible.queryAccessibleInterface(eye)
        self.assertIs(eye.parentWidget(), self.app.input_area.parentWidget())
        self.assertEqual(eye.text(), "")
        self.assertEqual(interface.text(QAccessible.Text.Name), "Show password")
        self.assertTrue(interface.state().checkable)
        self.assertFalse(interface.state().checked)
        self.assertEqual(eye.toolTip(), "Show password")
        hidden_icon = eye.icon().cacheKey()

        QTest.keyClick(self.app.input_area, Qt.Key.Key_Tab)
        self.assertTrue(eye.hasFocus())
        QTest.keyClick(eye, Qt.Key.Key_Space)
        self.assertTrue(interface.state().checked)
        self.assertTrue(self.app._preview.isVisible())
        self.assertEqual(self.app._preview.text(), SAMPLE)
        self.assertFalse(self.app.input_area.isVisible())
        self.assertEqual(eye.toolTip(), "Hide password")
        self.assertNotEqual(eye.icon().cacheKey(), hidden_icon)
        QTest.keyClick(eye, Qt.Key.Key_Escape)
        self.assertFalse(interface.state().checked)
        self.assertEqual(self.app._preview.text(), "")
        self.assertTrue(self.app.input_area.isVisible())
        self.assertEqual(eye.icon().cacheKey(), hidden_icon)

    def test_long_reveal_fits_above_the_horizontal_scrollbar(self):
        self.app.resize(self.app.minimumSizeHint())
        self.app.input_area.setText("gypjqW" * 12)
        self.app.show_password.click()
        QTest.qWait(20)

        area = self.app._preview_area
        self.assertGreater(area.horizontalScrollBar().maximum(), 0)
        self.assertGreaterEqual(area.viewport().height(), self.app._preview.sizeHint().height())

    def test_suggest_replaces_the_old_text_and_masks_the_new_value(self):
        self.app.input_area.setText(SAMPLE)
        self.app.show_password.click()
        with patch("password_security_checker.app.generate_password", return_value=SUGGESTION):
            self.app.suggest_button.click()
            self.wait_for_check()
        self.assertEqual(self.app.input_area.text(), SUGGESTION)
        self.assertEqual(self.app.input_area.echoMode(), QLineEdit.EchoMode.Password)
        self.assertEqual(self.app.result.text(), "Very strong")
        self.assertEqual(self.app.status.text(), "New password ready.")

    def test_empty_and_clear_disable_copy_and_restore_focus(self):
        self.assertFalse(self.app.copy_button.isEnabled())
        with patch.object(self.app, "_write_clipboard") as clipboard_write:
            self.app.copy_button.click()
            self.app.copy_password()
        clipboard_write.assert_not_called()
        self.app.input_area.setText(SAMPLE)
        self.app.show_password.click()
        self.app.clear_button.setFocus()
        self.app.clear_button.click()
        self.assertEqual(self.app.input_area.text(), "")
        self.assertEqual(self.app.input_area.echoMode(), QLineEdit.EchoMode.Password)
        self.assertIs(self.app.focusWidget(), self.app.input_area)
        self.assertFalse(self.app.copy_button.isEnabled())
        self.assertFalse(self.app.clear_button.isEnabled())
        self.assertEqual(self.app.status.text(), "Password cleared.")

    def test_window_loads_the_project_icon(self):
        self.assertFalse(self.app.windowIcon().isNull())
        self.assertFalse(self.app.windowIcon().pixmap(32, 32).isNull())

    def test_action_icons_keep_text_labels(self):
        for label, button in (("Check", self.app.check_button), ("Suggest Password", self.app.suggest_button),
                              ("Copy password", self.app.copy_button), ("Clear password", self.app.clear_button)):
            with self.subTest(button=label):
                self.assertFalse(button.icon().pixmap(button.iconSize()).isNull())
                interface = QAccessible.queryAccessibleInterface(button)
                self.assertEqual(interface.text(QAccessible.Text.Name), label)

    def test_copy_uses_exact_text_and_reports_a_failed_attempt(self):
        self.app.input_area.setText(" café شکوفه ")
        with patch.object(self.app, "_write_clipboard", side_effect=[False, True]) as clipboard_write:
            self.app.copy_button.click()
            self.assertIn("unavailable", self.app.status.text())
            self.app.copy_button.click()
            self.assertIn("copied", self.app.status.text())
        self.assertEqual(clipboard_write.call_count, 2)
        clipboard_write.assert_called_with(" café شکوفه ")
        self.assertEqual(self.app.input_area.echoMode(), QLineEdit.EchoMode.Password)
        self.app.input_area.setText(SAMPLE)
        self.assertEqual(self.app.status.text(), "")

    def test_copy_rejects_line_breaks_without_touching_the_clipboard(self):
        with patch.object(self.app, "_write_clipboard") as clipboard_write:
            for password in ("left\r\nright", "left\x00right", "left\u2028right"):
                with self.subTest(password=password):
                    self.app.input_area.setText(password)
                    self.app.copy_button.click()
                    self.assertIn("single line", self.app.status.text())
            clipboard_write.assert_not_called()

    def test_entry_copy_and_cut_redirect_to_button(self):
        self.app.input_area.setText(SAMPLE)
        self.app.input_area.selectAll()
        for key in (Qt.Key.Key_C, Qt.Key.Key_X):
            QTest.keyClick(self.app.input_area, key, Qt.KeyboardModifier.ControlModifier)
            self.assertIn("Use Copy", self.app.status.text())
            self.assertEqual(self.app.input_area.text(), SAMPLE)

    def test_paste_keeps_unicode_and_surrounding_spaces(self):
        text = " café شکوفه 🌷 "
        self.app.input_area.setText(SAMPLE)
        self.app.input_area.selectAll()
        with patch.object(self.app, "_read_clipboard", return_value=text):
            QTest.keyClick(self.app.input_area, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.app.input_area.text(), text)
        self.assertEqual(self.app.input_area.echoMode(), QLineEdit.EchoMode.Password)

    def test_paste_rejects_control_characters_before_replacing_the_selection(self):
        self.app.input_area.setText(SAMPLE)
        self.app.input_area.selectAll()
        for text in ("left\r\nright", "left\x00right", "left\u2028right"):
            with self.subTest(text=text), patch.object(self.app, "_read_clipboard", return_value=text):
                self.app.paste_password()
                self.assertIn("single line", self.app.status.text())
                self.assertEqual(self.app.input_area.text(), SAMPLE)
                self.assertTrue(self.app.input_area.hasSelectedText())

    def test_paste_counts_unicode_units_and_preserves_text_on_overflow(self):
        field = self.app.input_area
        field.setMaxLength(10)
        original = "A🌷oldTAIL"
        field.setText(original)
        field.setSelection(3, 3)
        with patch.object(self.app, "_read_clipboard", return_value=" 🌷 "):
            QTest.keyClick(field, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
        self.assertIn("too long", self.app.status.text())
        self.assertEqual(field.text(), original)
        self.assertEqual(field.selectedText(), "old")

        with patch.object(self.app, "_read_clipboard", return_value="🌷é"):
            self.app.paste_password()
        self.assertEqual(field.text(), "A🌷🌷éTAIL")

    @unittest.skipUnless(os.environ.get("CHECKER_TEST_SYSTEM_CLIPBOARD") == "1", "Needs an isolated clipboard.")
    def test_middle_click_validates_the_primary_selection_once(self):
        clipboard = self.application.clipboard()
        if not clipboard.supportsSelection():
            self.skipTest("Needs a display with a primary selection.")

        field = self.app.input_area
        field.setMaxLength(9)
        field.setText("abcd")
        clipboard.setText("too-long", QClipboard.Mode.Selection)
        QTest.mouseClick(field, Qt.MouseButton.MiddleButton)
        self.assertIn("too long", self.app.status.text())
        self.assertEqual(field.text(), "abcd")

        clipboard.setText("é", QClipboard.Mode.Selection)
        QTest.mouseClick(field, Qt.MouseButton.MiddleButton)
        self.assertEqual(field.text(), "abcdé")

    def test_keyboard_focus_follows_action_order(self):
        self.app.input_area.setText(SAMPLE)
        order = (
            self.app.show_password,
            self.app.check_button,
            self.app.suggest_button,
            self.app.copy_button,
            self.app.clear_button,
            self.app.input_area,
        )
        for expected in order:
            QTest.keyClick(self.app.focusWidget(), Qt.Key.Key_Tab)
            self.assertIs(self.app.focusWidget(), expected)

    def test_feedback_fits_after_a_user_resizes_the_window(self):
        self.app.resize(self.app.minimumSizeHint())
        self.app.input_area.setText(SAMPLE)
        self.app.check_button.click()
        self.wait_for_check()
        QTest.qWait(30)
        self.assertGreaterEqual(self.app.advice.height(), self.app.advice.heightForWidth(self.app.advice.width()))

    def test_slow_check_keeps_edits_active_and_discards_a_stale_result(self):
        started = Event()
        release = Event()

        def slow_check(_password):
            started.set()
            release.wait(10)
            return Assessment(1, "Old result")

        self.app.input_area.setText(SAMPLE)
        with patch("password_security_checker.app.assess_password", side_effect=slow_check) as estimator:
            self.app.check_button.click()
            try:
                self.assertTrue(started.wait(2))
                self.assertTrue(self.app._poll.isActive())
                self.app.input_area.insert("x")
                self.app.check_password()
            finally:
                release.set()
            self.wait_for_check()
            estimator.assert_called_once_with(SAMPLE)
        self.assertEqual(self.app.result.text(), "")
        self.assertEqual(self.app.advice.text(), "Ready to check.")

    def test_worker_error_leaves_the_check_button_usable(self):
        self.app.input_area.setText(SAMPLE)
        with patch("password_security_checker.app.assess_password", side_effect=ValueError(SAMPLE)):
            self.app.check_button.click()
            self.wait_for_check()
        self.assertIn("Try Check again", self.app.advice.text())
        self.assertNotIn(SAMPLE, self.app.advice.text())
        self.app.check_button.click()
        self.wait_for_check()
        self.assertEqual(self.app.result.text(), "Weak")

    @unittest.skipUnless(os.environ.get("CHECKER_TEST_SYSTEM_CLIPBOARD") == "1", "Needs an isolated clipboard.")
    def test_revealing_and_selecting_does_not_replace_primary_selection(self):
        clipboard = self.application.clipboard()
        if not clipboard.supportsSelection():
            self.skipTest("Needs a display with a primary selection.")

        fixture = "primary selection fixture"
        clipboard.setText(fixture, QClipboard.Mode.Selection)
        self.app.input_area.setText(SAMPLE)
        self.app.show_password.click()
        self.assertTrue(self.app._preview.isVisible())
        self.assertEqual(self.app._preview.text(), SAMPLE)
        self.assertFalse(self.app.input_area.isVisible())

        field_position = self.app.input_area.mapTo(self.app, self.app.input_area.rect().center())
        self.assertIsNotNone(self.app.focusWidget())
        QTest.keyClick(self.app.focusWidget(), Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(clipboard.text(QClipboard.Mode.Selection), fixture)

        target = self.app.childAt(field_position)
        self.assertIsNotNone(target)
        center = target.mapFrom(self.app, field_position)
        QTest.mouseDClick(target, Qt.MouseButton.LeftButton, pos=center)
        QTest.mouseRelease(target, Qt.MouseButton.LeftButton, pos=center)
        self.assertEqual(clipboard.text(QClipboard.Mode.Selection), fixture)

        self.app.hide_password()
        self.assertEqual(clipboard.text(QClipboard.Mode.Selection), fixture)
        self.assertEqual(self.app._preview.text(), "")
        self.assertTrue(self.app.input_area.isVisible())
        self.app.clear_password()
        self.assertEqual(clipboard.text(QClipboard.Mode.Selection), fixture)

    @unittest.skipUnless(os.environ.get("CHECKER_TEST_SYSTEM_CLIPBOARD") == "1", "Needs an isolated clipboard.")
    def test_copy_reaches_another_process_and_paste_reads_it_back(self):
        text = " café شکوفه 🌷 "
        self.app.input_area.setText(text)
        self.app.copy_button.click()
        self.assertIn("copied", self.app.status.text())

        read_clipboard = (
            "import sys; from PySide6.QtWidgets import QApplication; app = QApplication([]); "
            "sys.stdout.buffer.write(app.clipboard().text().encode('utf-8'))"
        )
        with subprocess.Popen(
            [sys.executable, "-c", read_clipboard], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as reader:
            deadline = time.monotonic() + 10
            while reader.poll() is None and time.monotonic() < deadline:
                QTest.qWait(20)
            if reader.poll() is None:
                reader.kill()
                self.fail("Timed out reading the clipboard from a second process.")
            output, error = reader.communicate()
        self.assertEqual(reader.returncode, 0, error.decode("utf-8", errors="replace"))
        self.assertEqual(output.decode("utf-8"), text)

        self.app.clear_button.click()
        self.app.paste_password()
        self.assertEqual(self.app.input_area.text(), text)

    def test_both_entry_points_start_real_qt_windows(self):
        def inspect_window(application):
            self.assertTrue(any(window.isVisible() and window.windowTitle() == APP_TITLE
                                for window in application.topLevelWidgets()))
            return 0

        def launch_module():
            runpy.run_module("password_security_checker", run_name="__main__", alter_sys=True)

        self.app.close()
        with patch.object(QApplication, "exec", inspect_window):
            for launch in (launch_module, lambda: runpy.run_path(str(SCRIPT), run_name="__main__")):
                with self.assertRaises(SystemExit) as result:
                    launch()
                self.assertEqual(result.exception.code, 0)


class LauncherTests(unittest.TestCase):
    def test_missing_dependency_reports_install_command_in_both_launchers(self):
        for entry in (("-m", "password_security_checker"), (str(SCRIPT),)):
            with self.subTest(entry=entry):
                process = subprocess.run(
                    [sys.executable, "-S", *entry], cwd=PROJECT, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(process.returncode, 1)
                self.assertIn("pip install --require-hashes -r requirements.txt", process.stderr)
                self.assertNotIn("Traceback", process.stderr)

    def test_unavailable_linux_display_reports_how_to_start(self):
        with patch("sys.platform", "linux"), patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(SystemExit, "graphical session"):
                main()
