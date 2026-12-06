"""Draw the project mark and its multi-size Windows icon."""

from pathlib import Path
from struct import pack

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen

ASSETS = Path(__file__).resolve().parents[1] / "docs" / "assets"
SIZES = (16, 24, 32, 48, 64, 128, 256)


def draw(size):
    image = QImage(size * 3, size * 3, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(image.width() / 128, image.height() / 128)
        tile = QRectF(4, 4, 120, 120)
        gradient = QLinearGradient(12, 5, 115, 127)
        gradient.setColorAt(0, QColor("#214a43"))
        gradient.setColorAt(1, QColor("#0d2424"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawRoundedRect(tile, 29, 29)

        check = QPainterPath(QPointF(39, 57))
        check.lineTo(55, 73)
        check.lineTo(89, 39)
        painter.setPen(QPen(QColor("#c6f480"), 11, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(check)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#f0f8e5"))
        for center in (42, 64, 86):
            painter.drawEllipse(QPointF(center, 94), 5.6, 5.6)

    return image.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


def bitmap(image):
    # ICO stores 32-bit DIB rows bottom-up with a separate one-bit mask.
    image = image.convertToFormat(QImage.Format.Format_ARGB32)
    size = image.width()
    pixels = image.constBits().tobytes()
    rows = [pixels[start:start + image.bytesPerLine()] for start in range(0, len(pixels), image.bytesPerLine())]
    masks = []
    for row in reversed(rows):
        mask = bytearray((size + 31) // 32 * 4)
        for column in range(size):
            if row[column * 4 + 3] == 0:
                mask[column // 8] |= 128 >> (column % 8)
        masks.append(mask)
    header = pack("<IiiHHIIiiII", 40, size, 2 * size, 1, 32, 0, 0, 0, 0, 0, 0)
    return header + b"".join(reversed(rows)) + b"".join(masks)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    if not draw(256).save(str(ASSETS / "logo.png")):
        raise RuntimeError("Could not write logo.png.")

    directory = bytearray(pack("<HHH", 0, 1, len(SIZES)))
    images = []
    offset = 6 + 16 * len(SIZES)
    for size in SIZES:
        data = bitmap(draw(size))
        directory.extend(pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
        images.append(data)
        offset += len(data)
    (ASSETS / "favicon.ico").write_bytes(directory + b"".join(images))


if __name__ == "__main__":
    main()
