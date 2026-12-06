"""Tkinter controls for the password checker."""

import tkinter as tk
from queue import Empty, SimpleQueue
from threading import Thread
from tkinter import ttk

from .core import (
    SINGLE_LINE_MESSAGE,
    Assessment,
    assess_password,
    generate_password,
    has_unsupported_characters,
)

MASK = "*"
CHECK_ERROR = Assessment(None, "Could not check this text. Try Check again.")


def _assess_in_background(password: str, results: SimpleQueue[Assessment]):
    try:
        assessment = assess_password(password)
    except Exception:
        assessment = CHECK_ERROR
    results.put(assessment)


class PasswordSecurityChecker:
    def __init__(self, window: tk.Tk):
        self.window = window
        self.window.title("Password Security Checker")
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(0, weight=1)

        self.password = tk.StringVar(master=window)
        self.result = tk.StringVar(master=window)
        self.advice = tk.StringVar(master=window)
        self.status = tk.StringVar(master=window)
        self._check_stale = False
        self._check_timer = None

        form = ttk.Frame(window, padding="14p")
        self.form = form
        form.grid(sticky="nsew")
        form.columnconfigure(0, weight=1)

        ttk.Label(form, text="Password", underline=0).grid(row=0, column=0, sticky="w")
        self.input_area = ttk.Entry(form, textvariable=self.password, show=MASK, exportselection=False)
        self.input_area.grid(row=1, column=0, sticky="ew", pady=("4p", 0))
        self.toggle_button = ttk.Button(form, text="Show", width=7, command=self.toggle_password)
        self.toggle_button.grid(row=1, column=1, padx=("6p", 0), pady=("4p", 0))

        actions = ttk.Frame(form)
        actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady="10p")
        self.check_button = ttk.Button(actions, text="Check", command=self.check_password)
        self.suggest_button = ttk.Button(actions, text="Suggest Password", command=self.suggest_password)
        self.copy_button = ttk.Button(actions, text="Copy", command=self.copy_password)
        self.clear_button = ttk.Button(actions, text="Clear", command=self.clear_password)
        for column, button in enumerate((self.check_button, self.suggest_button, self.copy_button, self.clear_button)):
            actions.columnconfigure(column, weight=1)
            button.grid(row=0, column=column, sticky="ew", padx="2p")

        feedback = ttk.LabelFrame(form, text="Strength estimate", padding="8p")
        feedback.grid(row=3, column=0, columnspan=2, sticky="ew")
        feedback.columnconfigure(0, weight=1)
        ttk.Label(feedback, textvariable=self.result, font="TkHeadingFont").grid(sticky="w")
        ttk.Label(feedback, textvariable=self.advice, wraplength="230p").grid(sticky="ew")
        status_label = ttk.Label(form, textvariable=self.status, wraplength="248p")
        status_label.grid(row=4, column=0, columnspan=2, sticky="ew", pady=("6p", 0))
        feedback.bind("<Configure>", self.fit_content)
        status_label.bind("<Configure>", self.fit_content)

        self.password.trace_add("write", self.on_password_change)
        self.on_password_change()
        self.input_area.bind("<Return>", self.on_enter)
        self.input_area.bind("<KP_Enter>", self.on_enter)
        self.input_area.bind("<<Copy>>", self.use_copy_button)
        self.input_area.bind("<<Cut>>", self.use_copy_button)
        self.input_area.bind("<<Paste>>", self.paste_password)
        self.window.bind("<Alt-p>", self.focus_password)
        self.window.bind("<Escape>", self.hide_password)
        self.window.bind("<Destroy>", self._cancel_check_timer)
        self.input_area.focus_set()
        self.window.update_idletasks()
        self.update_minimum_size()

    def fit_content(self, _event):
        self.window.after_idle(self.update_minimum_size)

    def update_minimum_size(self):
        self.window.minsize(self.form.winfo_reqwidth(), self.form.winfo_reqheight())

    def on_password_change(self, *_trace_args):
        self._check_stale = True
        has_password = bool(self.password.get())
        for button in (self.copy_button, self.clear_button):
            button.state(("!disabled",) if has_password else ("disabled",))
        self.result.set("")
        self.advice.set("Ready to check." if has_password else "Enter or suggest a password.")
        self.status.set("")
        if not has_password:
            self.hide_password()

    def toggle_password(self):
        if self.input_area.cget("show"):
            self.input_area.configure(show="")
            self.toggle_button.configure(text="Hide")
        else:
            self.hide_password()

    def hide_password(self, _event=None):
        self.input_area.configure(show=MASK)
        self.toggle_button.configure(text="Show")

    def focus_password(self, _event=None):
        self.input_area.focus_set()
        return "break"

    def on_enter(self, _event):
        self.check_password()
        return "break"

    def check_password(self):
        if self.check_button.instate(("disabled",)):
            return
        self._check_stale = False
        self._set_check_buttons_enabled(False)
        self.result.set("")
        self.advice.set("Checking…")
        self.status.set("")

        results = SimpleQueue()
        worker = Thread(target=_assess_in_background, args=(self.password.get(), results), daemon=True)
        try:
            worker.start()
        except RuntimeError:
            results.put(CHECK_ERROR)
        self._receive_assessment(results)

    def _set_check_buttons_enabled(self, enabled):
        for button in (self.check_button, self.suggest_button):
            button.state(("!disabled",) if enabled else ("disabled",))

    def _receive_assessment(self, results):
        self._check_timer = None
        try:
            assessment = results.get_nowait()
        except Empty:
            self._check_timer = self.window.after(20, self._receive_assessment, results)
            return
        self._set_check_buttons_enabled(True)
        if self._check_stale:
            return
        self.result.set(assessment.label)
        self.advice.set(assessment.advice)

    def _cancel_check_timer(self, event):
        if event.widget is self.window and self._check_timer is not None:
            self.window.after_cancel(self._check_timer)

    def suggest_password(self):
        suggestion = generate_password()
        self.hide_password()
        self.password.set(suggestion)
        self.input_area.icursor(tk.END)
        self.check_password()
        self.status.set("New password ready.")

    def use_copy_button(self, _event):
        if self.password.get():
            self.status.set("Use Copy to put the password on the clipboard.")
        return "break"

    def paste_password(self, _event):
        try:
            text = self.window.clipboard_get()
        except tk.TclError:
            self.status.set("The clipboard has no readable text.")
            return "break"
        if has_unsupported_characters(text):
            self.status.set(SINGLE_LINE_MESSAGE)
            return "break"
        if text:
            if self.input_area.selection_present():
                start = self.input_area.index("sel.first")
                self.input_area.delete(start, "sel.last")
                self.input_area.icursor(start)
            self.input_area.insert(tk.INSERT, text)
            self.input_area.xview(tk.INSERT)
        return "break"

    def copy_password(self):
        password = self.password.get()
        if not password:
            return
        if has_unsupported_characters(password):
            self.status.set(SINGLE_LINE_MESSAGE)
            return
        try:
            self.window.clipboard_clear()
            self.window.clipboard_append(password)
        except tk.TclError:
            self.status.set("Clipboard unavailable. Try Copy again.")
        else:
            self.status.set("Password copied to the system clipboard.")

    def clear_password(self):
        self.password.set("")
        self.focus_password()


def main():
    try:
        window = tk.Tk()
    except tk.TclError:
        raise SystemExit("Could not open Tk. Start from a desktop session and try python -m tkinter to test Tk.") from None
    PasswordSecurityChecker(window)
    window.mainloop()
