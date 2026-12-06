"""Desktop controls with protected input and spoken feedback."""

import os
import sys
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Thread

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QClipboard, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .core import SINGLE_LINE_MESSAGE, Assessment, assess_password, generate_password, has_unsupported_characters

APP_TITLE = "Password Security Checker"
LOGO_PATH = Path(__file__).resolve().parents[1] / "docs" / "assets" / "logo.png"
CHECK_ERROR = Assessment(None, "Could not check this text. Try Check again.")


def _assess_in_background(password: str, results: SimpleQueue[Assessment]):
    try:
        assessment = assess_password(password)
    except Exception:
        assessment = CHECK_ERROR
    results.put(assessment)


class PasswordInput(QLineEdit):
    copy_requested = Signal()
    paste_requested = Signal(object)
    hide_requested = Signal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide_requested.emit()
        elif event.matches(QKeySequence.StandardKey.Paste):
            self.paste_requested.emit(QClipboard.Mode.Clipboard)
        elif event.matches(QKeySequence.StandardKey.Copy) or event.matches(QKeySequence.StandardKey.Cut):
            self.copy_requested.emit()
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton and QApplication.clipboard().supportsSelection():
            self.paste_requested.emit(QClipboard.Mode.Selection)
            event.accept()
            return
        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        paste = menu.addAction("Paste")
        select_all = menu.addAction("Select All")
        select_all.setEnabled(bool(self.text()))
        action = menu.exec(event.globalPos())
        if action == paste:
            self.paste_requested.emit(QClipboard.Mode.Clipboard)
        elif action == select_all:
            self.selectAll()
        menu.deleteLater()


class FeedbackLabel(QLabel):
    def __init__(self):
        super().__init__()
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.PlainText)

    def _fit_height(self):
        self.setMinimumHeight(max(0, self.heightForWidth(self.width())))

    def setText(self, text):
        super().setText(text)
        self._fit_height()

    def clear(self):
        self.setText("")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_height()


class PasswordSecurityChecker(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(QIcon(str(LOGO_PATH)))
        self.setMinimumWidth(410)
        self._check_stale = False
        self._results = SimpleQueue()
        self._poll = QTimer(self, interval=20)
        self._poll.timeout.connect(self._receive_assessment)

        form = QVBoxLayout(self)
        form.setContentsMargins(18, 18, 18, 18)
        form.setSpacing(12)

        self.input_area = PasswordInput()
        self.input_area.setAccessibleName("Password")
        self.input_area.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_area.setAcceptDrops(False)
        self.input_area.textChanged.connect(self.on_password_change)
        self.input_area.returnPressed.connect(self.check_password)
        self.input_area.copy_requested.connect(self.use_copy_button)
        self.input_area.paste_requested.connect(self.paste_password)
        self.input_area.hide_requested.connect(self.hide_password)
        input_label = QLabel("&Password")
        input_label.setBuddy(self.input_area)
        field = QFormLayout()
        field.addRow(input_label, self.input_area)
        form.addLayout(field)

        self.show_password = QCheckBox("Show password")
        self.show_password.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.show_password.toggled.connect(self.toggle_password)
        form.addWidget(self.show_password)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self.hide_password)

        actions = QHBoxLayout()
        self.check_button = QPushButton("Check", clicked=self.check_password)
        self.suggest_button = QPushButton("Suggest Password", clicked=self.suggest_password)
        self.copy_button = QPushButton("Copy", clicked=self.copy_password)
        self.copy_button.setAccessibleName("Copy password")
        self.clear_button = QPushButton("Clear", clicked=self.clear_password)
        self.clear_button.setAccessibleName("Clear password")
        for button in (self.check_button, self.suggest_button, self.copy_button, self.clear_button):
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            actions.addWidget(button)
        form.addLayout(actions)

        feedback = QGroupBox("Strength estimate")
        feedback_layout = QVBoxLayout(feedback)
        self.result = FeedbackLabel()
        result_font = self.result.font()
        result_font.setBold(True)
        self.result.setFont(result_font)
        self.advice = FeedbackLabel()
        feedback_layout.addWidget(self.result)
        feedback_layout.addWidget(self.advice)
        form.addWidget(feedback)

        self.status = FeedbackLabel()
        form.addWidget(self.status)
        form.addStretch()
        self.on_password_change()
        self.input_area.setFocus()

    def _announce(self, label, message):
        QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(label, message))

    def _set_status(self, message):
        self.status.setText(message)
        self._announce(self.status, message)

    def on_password_change(self):
        self._check_stale = True
        has_password = bool(self.input_area.text())
        self.copy_button.setEnabled(has_password)
        self.clear_button.setEnabled(has_password)
        self.result.clear()
        self.advice.setText("Ready to check." if has_password else "Enter or suggest a password.")
        self.status.clear()
        if not has_password:
            self.hide_password()

    def toggle_password(self, show):
        self.input_area.setEchoMode(QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password)

    def hide_password(self):
        self.show_password.setChecked(False)

    def check_password(self):
        if self._poll.isActive():
            return
        self._check_stale = False
        self.result.clear()
        self.advice.setText("Checking…")
        self.status.clear()

        worker = Thread(target=_assess_in_background, args=(self.input_area.text(), self._results), daemon=True)
        try:
            worker.start()
        except RuntimeError:
            self._results.put(CHECK_ERROR)
        self._poll.start()

    def _receive_assessment(self):
        try:
            assessment = self._results.get_nowait()
        except Empty:
            return
        self._poll.stop()
        if self._check_stale:
            return
        self.result.setText(assessment.label)
        self.advice.setText(assessment.advice)
        message = f"Strength estimate. {assessment.label}. {assessment.advice}" if assessment.label else assessment.advice
        self._announce(self.advice, message.strip())

    def suggest_password(self):
        if self._poll.isActive():
            return
        try:
            suggestion = generate_password()
        except (OSError, NotImplementedError):
            self._set_status("Secure random source unavailable. Try again.")
            return
        self.hide_password()
        self.input_area.setText(suggestion)
        self.check_password()
        self._set_status("New password ready.")

    def use_copy_button(self):
        if self.input_area.text():
            self._set_status("Use Copy to put the password on the clipboard.")

    def _read_clipboard(self, mode):
        return QApplication.clipboard().text(mode)

    def _write_clipboard(self, text):
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        return clipboard.text() == text

    def paste_password(self, mode=QClipboard.Mode.Clipboard):
        text = self._read_clipboard(mode)
        if not text:
            self._set_status("The clipboard has no readable text.")
        elif has_unsupported_characters(text):
            self._set_status(SINGLE_LINE_MESSAGE)
        else:
            self.input_area.insert(text)

    def copy_password(self):
        password = self.input_area.text()
        if not password:
            return
        if has_unsupported_characters(password):
            self._set_status(SINGLE_LINE_MESSAGE)
        elif self._write_clipboard(password):
            self._set_status("Password copied to the system clipboard.")
        else:
            self._set_status("Clipboard unavailable. Try Copy again.")

    def clear_password(self):
        self.input_area.clear()
        self.input_area.setFocus()
        self._set_status("Password cleared.")

    def closeEvent(self, event):
        self._poll.stop()
        self.input_area.clear()
        super().closeEvent(event)


def main():
    if sys.platform.startswith("linux") and not any(
        os.environ.get(name) for name in ("DISPLAY", "WAYLAND_DISPLAY", "QT_QPA_PLATFORM")
    ):
        raise SystemExit("Could not open the desktop. Start this app from a graphical session.")
    application = QApplication.instance() or QApplication(sys.argv)
    application.setApplicationName(APP_TITLE)
    window = PasswordSecurityChecker()
    application.setWindowIcon(window.windowIcon())
    window.show()
    return application.exec()
