import os
import runpy
import subprocess
import sys
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from password_security_checker.app import MASK, PasswordSecurityChecker

SAMPLE = "password123!"
SUGGESTION = "v@5f~y1Z!4eT$6dS;mP*"


class DesktopTests(unittest.TestCase):
    def setUp(self):
        try:
            self.window = tk.Tk()
        except tk.TclError as exc:
            if "display" in str(exc) and os.environ.get("CHECKER_REQUIRE_TK") != "1":
                self.skipTest("A display is needed for Tk tests.")
            raise
        self.addCleanup(self.window.destroy)
        self.app = PasswordSecurityChecker(self.window)
        self.window.update()

    def test_enter_checks_then_edit_clears_the_result(self):
        self.app.input_area.focus_force()
        self.window.update()
        self.app.input_area.insert(0, SAMPLE)
        self.app.input_area.event_generate("<Return>")
        self.assertEqual(self.app.result.get(), "Weak")
        self.app.input_area.insert(tk.END, "x")
        self.assertEqual(self.app.result.get(), "")
        self.assertEqual(self.app.advice.get(), "Ready to check.")

    def test_check_empty_and_over_limit_text(self):
        self.app.check_button.invoke()
        self.assertIn("Enter or suggest", self.app.advice.get())
        oversized = "x" * 73
        self.app.input_area.insert(0, oversized)
        self.app.check_button.invoke()
        self.assertEqual(self.app.password.get(), oversized)
        self.assertEqual(self.app.result.get(), "")
        self.assertIn("72", self.app.advice.get())

    def test_escape_remasks_the_entry(self):
        self.app.password.set(SAMPLE)
        self.app.toggle_button.invoke()
        self.assertEqual(self.app.input_area.cget("show"), "")
        self.assertEqual(self.app.toggle_button.cget("text"), "Hide")
        self.app.input_area.focus_force()
        self.window.update()
        self.app.input_area.event_generate("<Escape>")
        self.assertEqual(self.app.input_area.cget("show"), MASK)
        self.assertEqual(self.app.toggle_button.cget("text"), "Show")
        self.assertEqual(self.app.password.get(), SAMPLE)

    def test_suggest_replaces_the_old_text_and_masks_the_new_value(self):
        self.app.password.set(SAMPLE)
        self.app.toggle_button.invoke()
        with patch("password_security_checker.app.generate_password", return_value=SUGGESTION):
            self.app.suggest_button.invoke()
        self.assertEqual(self.app.password.get(), SUGGESTION)
        self.assertEqual(self.app.input_area.cget("show"), MASK)
        self.assertEqual(self.app.result.get(), "Very strong")
        self.assertEqual(self.app.status.get(), "New password ready.")

    def test_empty_and_clear_disable_copy_and_restore_focus(self):
        self.assertTrue(self.app.copy_button.instate(("disabled",)))
        with patch.object(self.window, "clipboard_clear") as clipboard_clear:
            self.app.copy_button.invoke()
            self.app.copy_password()
        clipboard_clear.assert_not_called()
        self.app.password.set(SAMPLE)
        self.app.toggle_button.invoke()
        self.app.clear_button.focus_force()
        self.window.update()
        self.app.clear_button.invoke()
        self.assertEqual(self.app.input_area.get(), "")
        self.assertEqual(self.app.input_area.cget("show"), MASK)
        self.assertIs(self.window.focus_get(), self.app.input_area)
        self.assertTrue(self.app.copy_button.instate(("disabled",)))
        self.assertTrue(self.app.clear_button.instate(("disabled",)))

    def test_copy_uses_exact_text_and_reports_a_failed_attempt(self):
        self.app.password.set(" café شکوفه ")
        with (
            patch.object(self.window, "clipboard_clear") as clipboard_clear,
            patch.object(self.window, "clipboard_append", side_effect=[tk.TclError(), None]) as append,
        ):
            self.app.copy_button.invoke()
            self.assertIn("unavailable", self.app.status.get())
            self.app.copy_button.invoke()
            self.assertIn("copied", self.app.status.get())
        self.assertEqual(clipboard_clear.call_count, 2)
        self.assertEqual(append.call_count, 2)
        append.assert_called_with(" café شکوفه ")
        self.assertEqual(self.app.input_area.cget("show"), MASK)
        self.app.password.set(SAMPLE)
        self.assertEqual(self.app.status.get(), "")

    def test_entry_copy_and_cut_redirect_to_button(self):
        self.app.password.set(SAMPLE)
        self.app.input_area.selection_range(0, tk.END)
        self.assertFalse(self.app.input_area.cget("exportselection"))
        for event in ("<<Copy>>", "<<Cut>>"):
            self.app.input_area.event_generate(event)
            self.assertIn("Use Copy", self.app.status.get())
            self.assertEqual(self.app.password.get(), SAMPLE)

    def test_native_paste_keeps_unicode_and_surrounding_spaces(self):
        text = " café شکوفه 🌷 "
        self.app.password.set(SAMPLE)
        self.app.input_area.selection_range(0, tk.END)
        self.app.input_area.icursor(tk.END)
        tcl = self.window.tk
        tcl.call("rename", "::tk::GetSelection", "::tk::OriginalGetSelection")
        self.window.createcommand("::tk::GetSelection", lambda *_: text)
        self.app.input_area.event_generate("<<Paste>>")
        self.assertEqual(self.app.password.get(), text)
        self.assertEqual(self.app.input_area.cget("show"), MASK)

    def test_keyboard_focus_follows_action_order(self):
        self.app.password.set(SAMPLE)
        order = (
            self.app.input_area,
            self.app.toggle_button,
            self.app.check_button,
            self.app.suggest_button,
            self.app.copy_button,
            self.app.clear_button,
        )
        for current, following in zip(order, order[1:] + order[:1]):
            self.assertIs(current.tk_focusNext(), following)

    @unittest.skipUnless(os.environ.get("CHECKER_TEST_SYSTEM_CLIPBOARD") == "1", "Needs an isolated clipboard.")
    def test_copy_reaches_another_process_and_paste_reads_it_back(self):
        text = " café شکوفه 🌷 "
        self.app.password.set(text)
        self.app.copy_button.invoke()
        self.assertIn("copied", self.app.status.get())

        read_clipboard = (
            "import sys, tkinter; root = tkinter.Tk(); root.withdraw(); "
            "sys.stdout.buffer.write(root.clipboard_get().encode('utf-8')); root.destroy()"
        )
        with subprocess.Popen(
            [sys.executable, "-c", read_clipboard], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as reader:
            deadline = time.monotonic() + 10
            # X11 sends selection requests to the process that owns the clipboard.
            while reader.poll() is None and time.monotonic() < deadline:
                self.window.update()
                time.sleep(0.02)
            if reader.poll() is None:
                reader.kill()
                self.fail("Timed out reading the clipboard from a second process.")
            output, error = reader.communicate()
        self.assertEqual(reader.returncode, 0, error.decode("utf-8", errors="replace"))
        self.assertEqual(output.decode("utf-8"), text)

        self.app.clear_button.invoke()
        self.app.input_area.event_generate("<<Paste>>")
        self.assertEqual(self.app.password.get(), text)


class LauncherTests(unittest.TestCase):
    def test_both_entry_points_start_real_tk_windows(self):
        def inspect_window(window):
            try:
                self.assertEqual(window.title(), "Password Security Checker")
                self.assertTrue(window.winfo_children())
            finally:
                window.destroy()

        with patch.object(tk.Tk, "mainloop", inspect_window):
            for entry in ("module", "original script"):
                with self.subTest(entry=entry):
                    try:
                        if entry == "module":
                            runpy.run_module("password_security_checker", run_name="__main__", alter_sys=True)
                        else:
                            script = Path(__file__).resolve().parents[1] / "Password Security Checker.py"
                            runpy.run_path(str(script), run_name="__main__")
                    except tk.TclError as exc:
                        if "display" in str(exc) and os.environ.get("CHECKER_REQUIRE_TK") != "1":
                            self.skipTest("A display is needed for Tk tests.")
                        raise
