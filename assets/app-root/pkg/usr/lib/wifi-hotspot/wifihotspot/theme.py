"""配色、字体和绘图工具。"""
from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import (QColor, QFont, QPainter, QPainterPath, QPen, QBrush,
                         QPixmap, QIcon, QPolygonF)

GREEN = QColor(92, 184, 92)
GREEN_DARK = QColor(74, 154, 74)
GREEN_LINK = QColor(70, 150, 70)
GREEN_PILL = QColor(34, 190, 110)
ORANGE = QColor(240, 112, 52)
GRAY_TEXT = QColor(68, 68, 68)
GRAY_SUB = QColor(140, 140, 140)
SIDE_GRAY = QColor(247, 247, 247)
LINE_GRAY = QColor(232, 232, 232)
RED_RISK = QColor(220, 80, 80)
BLUE_LINK = QColor(126, 158, 200)
WHITE = QColor(255, 255, 255)

FONT_FAMILIES = [
    "Microsoft YaHei UI",
    "Source Han Sans CN",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]


def qfont(size=9, bold=False):
    f = QFont()
    try:
        f.setFamilies(FONT_FAMILIES)
    except AttributeError:
        f.setFamily(FONT_FAMILIES[1])
    f.setPointSizeF(float(size))
    f.setBold(bool(bold))
    return f


def round_path(rect, radius):
    p = QPainterPath()
    p.addRoundedRect(QRectF(rect), radius, radius)
    return p


def draw_wifi_glyph(painter, rect, color=WHITE, width_scale=0.055):
    """在 rect 内画三段信号弧 + 圆点。"""
    painter.save()
    pen = QPen(color)
    pen.setWidthF(max(1.2, rect.width() * width_scale))
    pen.setCapStyle(Qt.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    cx = rect.center().x()
    base = rect.bottom() - rect.height() * 0.10
    for ratio in (0.20, 0.34, 0.48):
        rr = rect.width() * ratio
        arc = QRectF(cx - rr, base - rr, rr * 2, rr * 2)
        painter.drawArc(arc, 40 * 16, 100 * 16)
    dot_r = max(2.0, rect.width() * 0.055)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(color))
    painter.drawEllipse(QPointF(cx, base - rect.width() * 0.015), dot_r, dot_r)
    painter.restore()


def draw_icon(painter, rect, kind, color):
    """导航栏图标：wifi / plane / shield / gear。"""
    painter.save()
    if kind == "wifi":
        draw_wifi_glyph(painter, rect.adjusted(0, rect.height() * 0.12, 0, -rect.height() * 0.12), color)
    elif kind == "plane":
        pen = QPen(color)
        pen.setWidthF(max(1.2, rect.width() * 0.06))
        painter.setPen(pen)
        path = QPainterPath()
        r = rect
        path.moveTo(r.left() + r.width() * 0.10, r.top() + r.height() * 0.60)
        path.lineTo(r.right() - r.width() * 0.05, r.top() + r.height() * 0.18)
        path.lineTo(r.left() + r.width() * 0.62, r.bottom() - r.height() * 0.10)
        path.lineTo(r.left() + r.width() * 0.52, r.top() + r.height() * 0.52)
        path.closeSubpath()
        painter.drawPath(path)
    elif kind == "shield":
        pen = QPen(color)
        pen.setWidthF(max(1.2, rect.width() * 0.06))
        painter.setPen(pen)
        path = QPainterPath()
        r = rect.adjusted(rect.width() * 0.14, 0, -rect.width() * 0.14, 0)
        path.moveTo(r.center().x(), r.top())
        path.lineTo(r.right(), r.top() + r.height() * 0.26)
        path.lineTo(r.right(), r.top() + r.height() * 0.62)
        path.cubicTo(r.right(), r.bottom() - r.height() * 0.08,
                     r.center().x() + r.width() * 0.10, r.bottom(),
                     r.center().x(), r.bottom())
        path.cubicTo(r.center().x() - r.width() * 0.10, r.bottom(),
                     r.left(), r.bottom() - r.height() * 0.08,
                     r.left(), r.top() + r.height() * 0.62)
        path.lineTo(r.left(), r.top() + r.height() * 0.26)
        path.closeSubpath()
        painter.drawPath(path)
        # 闪电
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)
        bolt = QPolygonF([
            QPointF(r.center().x() + r.width() * 0.06, r.top() + r.height() * 0.34),
            QPointF(r.center().x() - r.width() * 0.10, r.top() + r.height() * 0.58),
            QPointF(r.center().x() + r.width() * 0.02, r.top() + r.height() * 0.58),
            QPointF(r.center().x() - r.width() * 0.05, r.bottom() - r.height() * 0.18),
            QPointF(r.center().x() + r.width() * 0.12, r.top() + r.height() * 0.50),
            QPointF(r.center().x() - r.width() * 0.00, r.top() + r.height() * 0.50),
        ])
        painter.drawPolygon(bolt)
    elif kind == "gear":
        pen = QPen(color)
        pen.setWidthF(max(1.2, rect.width() * 0.06))
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        center = rect.center()
        radius = rect.width() * 0.30
        painter.drawEllipse(center, radius, radius)
        painter.drawEllipse(center, radius * 0.45, radius * 0.45)
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)
        import math
        for i in range(8):
            ang = math.radians(i * 45)
            px = center.x() + math.cos(ang) * radius * 1.18
            py = center.y() + math.sin(ang) * radius * 1.18
            painter.drawEllipse(QPointF(px, py), rect.width() * 0.055, rect.width() * 0.055)
    painter.restore()


def app_icon_pixmap(size=256):
    """绿色圆 + 白色 WiFi，用作窗口/托盘图标。"""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(GREEN_PILL))
    p.drawEllipse(QRectF(size * 0.06, size * 0.06, size * 0.88, size * 0.88))
    draw_wifi_glyph(p, QRectF(size * 0.24, size * 0.24, size * 0.52, size * 0.52), WHITE, 0.06)
    p.end()
    return pm


def app_icon():
    return QIcon(app_icon_pixmap(64))
