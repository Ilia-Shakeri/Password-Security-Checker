"""Colors and artwork for the desktop window."""

from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

STRENGTH_EMOJI = ("🛑", "⚠️", "🟠", "🛡️", "✅")


@dataclass(frozen=True)
class Theme:
    background: str
    surface: str
    ink: str
    muted: str
    border: str
    hover: str
    disabled: str
    accent: str
    accent_hover: str
    on_accent: str
    focus: str
    track: str
    strength: tuple[str, ...]

    def stylesheet(self):
        return f"""
            QWidget#checker {{ background: {self.background}; }}
            QLabel {{ color: {self.ink}; }}
            QLabel#subtitle, QLabel#advice {{ color: {self.muted}; }}
            QLabel#headline {{ font-size: 23px; font-weight: 700; }}
            QLabel#fieldLabel, QLabel#result {{ font-weight: 700; }}
            QLabel#result {{ font-size: 18px; }}
            QGroupBox#strengthPanel {{
                background: {self.surface}; color: {self.ink};
                border: 1px solid {self.border}; border-radius: 12px;
                margin-top: 10px; padding-top: 5px; font-weight: 600;
            }}
            QGroupBox#strengthPanel::title {{
                subcontrol-origin: margin; left: 12px; padding: 0 5px;
                background: {self.background};
            }}
            QFrame#passwordField {{
                background: {self.surface};
                border: 2px solid {self.border}; border-radius: 9px;
            }}
            QLineEdit#passwordEdit {{
                background: transparent; color: {self.ink};
                border: 2px solid transparent; border-radius: 6px;
                padding: 0 6px; min-height: 32px; font-size: 15px;
                selection-background-color: {self.accent}; selection-color: {self.on_accent};
            }}
            QScrollArea#passwordPreviewArea, QLabel#passwordPreview {{ background: transparent; }}
            QLabel#passwordPreview {{ font-size: 15px; }}
            QToolButton#passwordVisibility {{
                background: transparent; border: 2px solid transparent; border-radius: 6px;
            }}
            QToolButton#passwordVisibility:hover, QToolButton#passwordVisibility:pressed,
            QToolButton#passwordVisibility:checked {{ background: {self.hover}; }}
            QPushButton {{
                background: {self.surface}; color: {self.ink}; min-height: 35px;
                border: 2px solid {self.border}; border-radius: 9px;
                padding: 0 11px; font-weight: 600;
            }}
            QPushButton:hover, QPushButton:pressed {{ background: {self.hover}; }}
            QPushButton#checkButton {{
                background: {self.accent}; color: {self.on_accent}; border-color: {self.accent};
            }}
            QPushButton#checkButton:hover, QPushButton#checkButton:pressed {{
                background: {self.accent_hover}; border-color: {self.accent_hover};
            }}
            QPushButton:focus, QLineEdit#passwordEdit:focus, QToolButton#passwordVisibility:focus {{
                border-color: {self.focus};
            }}
            QPushButton#checkButton:focus {{ border-color: {self.on_accent}; }}
            QPushButton:disabled {{ color: {self.disabled}; }}
        """


LIGHT = Theme(
    "#edf4ef", "#ffffff", "#142f29", "#435b53", "#758a7e", "#dfede5", "#65756e",
    "#205846", "#32705a", "#ffffff", "#006e91", "#dce7df",
    ("#a8293c", "#974010", "#735207", "#16654e", "#215d30"),
)
DARK = Theme(
    "#111d19", "#1b2b25", "#eff8f0", "#b4cac0", "#80998b", "#31483c", "#98aba2",
    "#b9e98b", "#d0f5aa", "#162d21", "#6adaea", "#40574b",
    ("#ff9aa9", "#ffb383", "#f5d377", "#85e6c2", "#b9e98b"),
)


def _stroke(painter, points, *, closed=False):
    path = QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        path.lineTo(*point)
    if closed:
        path.closeSubpath()
    painter.drawPath(path)


def action_icon(action, color, disabled):
    icon = QIcon()
    for mode, ink in ((QIcon.Mode.Normal, color), (QIcon.Mode.Disabled, disabled)):
        for scale in (1, 2, 3):
            image = QPixmap(18 * scale, 18 * scale)
            image.setDevicePixelRatio(scale)
            image.fill(Qt.GlobalColor.transparent)
            with QPainter(image) as painter:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(QPen(QColor(ink), 1.55, Qt.PenStyle.SolidLine,
                                    Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                if action == "check":
                    painter.drawEllipse(QRectF(1.8, 1.8, 14.4, 14.4))
                    _stroke(painter, ((5.7, 9), (8, 11.3), (12.4, 6.8)))
                elif action == "suggest":
                    _stroke(painter, ((8.2, 1.7), (10, 6.1), (14.4, 8), (10, 9.8),
                                      (8.2, 14.2), (6.4, 9.8), (2, 8), (6.4, 6.1)), closed=True)
                    _stroke(painter, ((14.5, 12), (14.5, 16.3)))
                    _stroke(painter, ((12.3, 14.2), (16.6, 14.2)))
                elif action == "copy":
                    painter.drawRoundedRect(QRectF(6, 5, 9.5, 11), 1.5, 1.5)
                    _stroke(painter, ((10.8, 2.1), (3.5, 2.1), (3.5, 12)))
                elif action == "clear":
                    _stroke(painter, ((4, 5.5), (4.8, 15.5), (13.2, 15.5), (14, 5.5)))
                    _stroke(painter, ((2.6, 5.4), (15.4, 5.4)))
                    _stroke(painter, ((6.9, 5.4), (6.9, 2.8), (11.1, 2.8), (11.1, 5.4)))
                elif action in {"show", "hide"}:
                    eye = QPainterPath(QPointF(1.5, 9))
                    eye.quadTo(9, 0.5, 16.5, 9)
                    eye.quadTo(9, 17.5, 1.5, 9)
                    if action == "hide":
                        gap = QPainterPath()
                        gap.addPolygon([
                            QPointF(0, 3.1), QPointF(3.1, 0), QPointF(18, 14.9), QPointF(14.9, 18)
                        ])
                        outline = QPainterPath()
                        outline.addRect(QRectF(0, 0, 18, 18))
                        painter.setClipPath(outline.subtracted(gap))
                    painter.drawPath(eye)
                    painter.drawEllipse(QRectF(7, 7, 4, 4))
                    if action == "hide":
                        painter.setClipping(False)
                        _stroke(painter, ((2.6, 2.6), (15.4, 15.4)))
            icon.addPixmap(image, mode)
    return icon


class StrengthMeter(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.theme = theme
        self.score = None
        self.setFixedHeight(7)

    def set_score(self, score):
        self.score = score
        self.update()

    def paintEvent(self, _event):
        gap = 5
        width = (self.width() - 4 * gap) / 5
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            for index in range(5):
                filled = self.score is not None and index <= self.score
                color = self.theme.strength[self.score] if filled else self.theme.track
                painter.setBrush(QColor(color))
                painter.drawRoundedRect(QRectF(index * (width + gap), 0, width, self.height()), 3, 3)
