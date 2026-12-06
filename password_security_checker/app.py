"""Desktop controls with protected input and spoken feedback."""

import os
import sys
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Thread

from PySide6.QtCore import QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAccessible,
    QAccessibleAnnouncementEvent,
    QClipboard,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPalette,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QStackedLayout,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .appearance import DARK, LIGHT, STRENGTH_EMOJI, StrengthMeter, action_icon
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


def _utf16_length(text: str) -> int:
    return len(text) + sum(ord(character) > 0xFFFF for character in text)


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
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton and QApplication.clipboard().supportsSelection():
            self.paste_requested.emit(QClipboard.Mode.Selection)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def has_room_for_paste(self, text):
        # Qt counts UTF-16 units, and pasting replaces the selected portion.
        retained = _utf16_length(self.text()) - _utf16_length(self.selectedText())
        available = self.maxLength() - retained
        return len(text) <= available and _utf16_length(text) <= available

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
        self._emoji = ""
        self.setWordWrap(True)
        self.setTextFormat(Qt.TextFormat.PlainText)

    def _fit_height(self):
        self.setMinimumHeight(max(20 if self._emoji else 0, self.heightForWidth(self.width())))

    def setText(self, text):
        super().setText(text)
        self._fit_height()

    def clear(self):
        if self._emoji:
            self.decorate()
        self.setText("")

    def decorate(self, emoji="", color=None):
        self._emoji = emoji
        self.setContentsMargins(26 if emoji else 0, 0, 0, 0)
        self.setStyleSheet(f"color: {color};" if color else "")
        self._fit_height()
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_height()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._emoji:
            font = QFont()
            font.setFamilies(["Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji"])
            font.setPixelSize(16)
            with QPainter(self) as painter:
                painter.setFont(font)
                painter.setPen(self.palette().color(QPalette.ColorRole.WindowText))
                painter.drawText(QRect(0, 0, 22, max(20, self.fontMetrics().height())),
                                 Qt.AlignmentFlag.AlignCenter, self._emoji)


class PasswordSecurityChecker(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(QIcon(str(LOGO_PATH)))
        self.setObjectName("checker")
        self.setMinimumWidth(490)
        dark_palette = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        self.theme = DARK if dark_palette else LIGHT
        self._check_stale = False
        self._results = SimpleQueue()
        self._poll = QTimer(self, interval=20)
        self._poll.timeout.connect(self._receive_assessment)

        form = QVBoxLayout(self)
        form.setContentsMargins(22, 20, 22, 18)
        form.setSpacing(11)

        header = QHBoxLayout()
        header.setSpacing(11)
        brand = QLabel()
        brand.setPixmap(self.windowIcon().pixmap(QSize(46, 46), self.devicePixelRatioF()))
        heading = QVBoxLayout()
        heading.setSpacing(1)
        heading.addWidget(QLabel("Check a password", objectName="headline"))
        heading.addWidget(QLabel("Checks stay on this device.", objectName="subtitle"))
        header.addWidget(brand)
        header.addLayout(heading, stretch=1)
        form.addLayout(header)
        form.addSpacing(5)

        self.input_area = PasswordInput(objectName="passwordEdit")
        self.input_area.setAccessibleName("Password")
        self.input_area.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_area.setAcceptDrops(False)
        self.input_area.textChanged.connect(self.on_password_change)
        self.input_area.returnPressed.connect(self.check_password)
        self.input_area.copy_requested.connect(self.use_copy_button)
        self.input_area.paste_requested.connect(self.paste_password)
        self.input_area.hide_requested.connect(self.hide_password)
        input_label = QLabel("&Password", objectName="fieldLabel")
        input_label.setBuddy(self.input_area)
        field = QVBoxLayout()
        field.setSpacing(5)
        field.addWidget(input_label)
        input_row = QFrame(objectName="passwordField")
        row = QHBoxLayout(input_row)
        row.setContentsMargins(2, 2, 2, 2)
        row.setSpacing(2)
        self._field_pages = QStackedLayout()
        self._field_pages.addWidget(self.input_area)
        self._preview = None
        if QApplication.clipboard().supportsSelection():
            # Keep the editable field masked where Qt copies visible selections automatically.
            self._preview = QLabel()
            self._preview.setTextFormat(Qt.TextFormat.PlainText)
            self._preview.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            self._preview.setMargin(6)
            preview_area = QScrollArea()
            preview_area.setFrameShape(QFrame.Shape.NoFrame)
            preview_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            preview_area.setWidgetResizable(True)
            preview_area.setWidget(self._preview)
            preview_area.setFixedHeight(
                self.input_area.sizeHint().height() + preview_area.horizontalScrollBar().sizeHint().height()
            )
            self._field_pages.addWidget(preview_area)
        row.addLayout(self._field_pages, stretch=1)
        self.show_password = QToolButton(objectName="passwordVisibility")
        self.show_password.setCheckable(True)
        self.show_password.setAccessibleName("Show password")
        self.show_password.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.show_password.setIconSize(QSize(20, 20))
        self.show_password.setFixedSize(QSize(38, 36))
        self.show_password.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._visibility_icons = {
            visible: action_icon(icon, self.theme.ink, self.theme.disabled)
            for visible, icon in ((False, "show"), (True, "hide"))
        }
        self.show_password.toggled.connect(self.toggle_password)
        self.toggle_password(False)
        row.addWidget(self.show_password)
        field.addWidget(input_row)
        form.addLayout(field)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self.hide_password)

        actions = QHBoxLayout()
        actions.setSpacing(7)
        self.check_button = QPushButton("Check", objectName="checkButton", clicked=self.check_password)
        self.suggest_button = QPushButton("Suggest Password", clicked=self.suggest_password)
        self.copy_button = QPushButton("Copy", clicked=self.copy_password)
        self.copy_button.setAccessibleName("Copy password")
        self.clear_button = QPushButton("Clear", clicked=self.clear_password)
        self.clear_button.setAccessibleName("Clear password")
        for action, button in (("check", self.check_button), ("suggest", self.suggest_button),
                               ("copy", self.copy_button), ("clear", self.clear_button)):
            icon_color = self.theme.on_accent if action == "check" else self.theme.ink
            button.setIcon(action_icon(action, icon_color, self.theme.disabled))
            button.setIconSize(QSize(18, 18))
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            actions.addWidget(button)
        form.addLayout(actions)

        feedback = QGroupBox("Strength estimate", objectName="strengthPanel")
        feedback_layout = QVBoxLayout(feedback)
        feedback_layout.setContentsMargins(15, 11, 15, 12)
        feedback_layout.setSpacing(7)
        self.result = FeedbackLabel()
        self.result.setObjectName("result")
        self.meter = StrengthMeter(self.theme)
        self.advice = FeedbackLabel()
        self.advice.setObjectName("advice")
        feedback_layout.addWidget(self.result)
        feedback_layout.addWidget(self.meter)
        feedback_layout.addWidget(self.advice)
        form.addWidget(feedback)

        self.status = FeedbackLabel()
        form.addWidget(self.status)
        form.addStretch()
        self.setStyleSheet(self.theme.stylesheet())
        self.on_password_change()
        self.input_area.setFocus()

    def _announce(self, label, message):
        QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(label, message))

    def _set_status(self, message, *, kind="info"):
        emoji, color = {
            "info": ("💡", self.theme.muted),
            "success": ("✅", self.theme.strength[4]),
            "warning": ("⚠️", self.theme.strength[1]),
        }[kind]
        self.status.decorate(emoji, color)
        self.status.setText(message)
        self._announce(self.status, message)

    def on_password_change(self):
        self._check_stale = True
        has_password = bool(self.input_area.text())
        self.copy_button.setEnabled(has_password)
        self.clear_button.setEnabled(has_password)
        self.result.clear()
        self.meter.set_score(None)
        self.advice.setText("Ready to check." if has_password else "Enter or suggest a password.")
        self.status.clear()
        if not has_password:
            self.hide_password()
        elif self._preview is not None and self.show_password.isChecked():
            self._preview.setText(self.input_area.text())

    def toggle_password(self, show):
        self.show_password.setIcon(self._visibility_icons[show])
        self.show_password.setToolTip("Hide password" if show else "Show password")
        if self._preview is None:
            self.input_area.setEchoMode(QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password)
            return

        if show:
            self._preview.setText(self.input_area.text())
            if self.input_area.hasFocus():
                self.show_password.setFocus()
            self._field_pages.setCurrentIndex(1)
        else:
            preview_area = self._field_pages.currentWidget()
            restore_focus = preview_area.hasFocus() or preview_area.isAncestorOf(self.focusWidget())
            self._preview.clear()
            self._field_pages.setCurrentWidget(self.input_area)
            if restore_focus:
                self.input_area.setFocus()

    def hide_password(self):
        self.show_password.setChecked(False)

    def check_password(self):
        if self._poll.isActive():
            return
        self._check_stale = False
        self.result.clear()
        self.meter.set_score(None)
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
        self.meter.set_score(assessment.score)
        self.result.setText(assessment.label)
        if assessment.score is not None:
            self.result.decorate(STRENGTH_EMOJI[assessment.score], self.theme.strength[assessment.score])
        self.advice.setText(assessment.advice)
        message = f"Strength estimate. {assessment.label}. {assessment.advice}" if assessment.label else assessment.advice
        self._announce(self.advice, message.strip())

    def suggest_password(self):
        if self._poll.isActive():
            return
        try:
            suggestion = generate_password()
        except (OSError, NotImplementedError):
            self._set_status("Secure random source unavailable. Try again.", kind="warning")
            return
        self.hide_password()
        self.input_area.setText(suggestion)
        self.check_password()
        self._set_status("New password ready.", kind="success")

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
            self._set_status("The clipboard has no readable text.", kind="warning")
        elif not self.input_area.has_room_for_paste(text):
            self._set_status("Clipboard text is too long for the password field.", kind="warning")
        elif has_unsupported_characters(text):
            self._set_status(SINGLE_LINE_MESSAGE, kind="warning")
        else:
            self.input_area.insert(text)

    def copy_password(self):
        password = self.input_area.text()
        if not password:
            return
        if has_unsupported_characters(password):
            self._set_status(SINGLE_LINE_MESSAGE, kind="warning")
        elif self._write_clipboard(password):
            self._set_status("Password copied to the system clipboard.", kind="success")
        else:
            self._set_status("Clipboard unavailable. Try Copy again.", kind="warning")

    def clear_password(self):
        self.input_area.clear()
        self.input_area.setFocus()
        self._set_status("Password cleared.", kind="success")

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
