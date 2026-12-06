"""Tkinter controls for the password checker."""

import tkinter as tk
from tkinter import ttk

from .core import assess_password, generate_password

MASK = "*"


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

        form = ttk.Frame(window, padding="14p")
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
        ttk.Label(form, textvariable=self.status, wraplength="248p").grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=("6p", 0),
        )

        self.password.trace_add("write", self.on_password_change)
        self.on_password_change()
        self.input_area.bind("<Return>", self.on_enter)
        self.input_area.bind("<KP_Enter>", self.on_enter)
        self.input_area.bind("<<Copy>>", self.use_copy_button)
        self.input_area.bind("<<Cut>>", self.use_copy_button)
        self.window.bind("<Alt-p>", self.focus_password)
        self.window.bind("<Escape>", self.hide_password)
        self.input_area.focus_set()
        self.window.update_idletasks()
        self.window.minsize(self.window.winfo_reqwidth(), self.window.winfo_reqheight())

    def on_password_change(self, *_trace_args):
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
        assessment = assess_password(self.password.get())
        self.result.set(assessment.label)
        self.advice.set(assessment.advice)
        self.status.set("")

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

    def copy_password(self):
        password = self.password.get()
        if not password:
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
    window = tk.Tk()
    PasswordSecurityChecker(window)
    window.mainloop()
