import re
import os
import sys
import time
import ctypes
import sqlite3
import hashlib
from datetime import datetime, date, timedelta
from typing import List, Dict, Tuple, Optional

import psutil

from PySide6.QtCore import (
    Qt, QTimer, QSize, QFileInfo, QPointF, QRectF, QEvent,
    QPropertyAnimation, QEasingCurve, QRect, QObject
)
from PySide6.QtGui import (
    QIcon, QPixmap, QPainter, QColor, QFont, QAction, QPalette,
    QPen, QPainterPath, QPolygonF, QCursor
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QLabel, QPushButton, QLineEdit, QComboBox, QTabWidget, QTabBar,
    QStackedWidget, QScrollArea, QCheckBox, QToolButton, QListWidget,
    QListWidgetItem, QListView, QDialog, QDialogButtonBox, QFormLayout, QSpinBox,
    QMessageBox, QSystemTrayIcon, QMenu, QTextBrowser, QPlainTextEdit,
    QProgressBar, QSplitter, QFileIconProvider, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QRadioButton,
    QButtonGroup, QStyledItemDelegate, QStyleOptionViewItem, QStyle,
    QSizePolicy, QFileDialog
)

import matplotlib
matplotlib.use("QtAgg")
import matplotlib.patheffects as pe
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

try:
    import qtawesome as qta
except Exception:
    qta = None

APP_NAME = "WorkTracker"
APP_VERSION = "1.2.0"

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS"]
matplotlib.rcParams["axes.unicode_minus"] = False

THEME_LIGHT = {
    "bg": "#f4f9ff",
    "panel": "#f7fbff",
    "panel_border": "#cfe3ff",
    "top_bg": "#eaf3ff",
    "card_bg": "#ffffff",
    "card_border": "#b8cff5",
    "text": "#1f2937",
    "text_strong": "#101828",
    "text_muted": "#6b7280",
    "text_soft": "#8a94a6",
    "accent": "#3b5bdb",
    "accent_hover": "#2f4bc0",
    "accent_light": "#e7f5ff",
    "link": "#1c7ed6",
    "danger": "#c92a2a",
    "danger_hover": "#a61e1e",
    "danger_bg": "#fff5f5",
    "success": "#1b6e2c",
    "danger_btn": "#c92a2a",
    "danger_btn_hover": "#a61e1e",
    "warning": "#d97706",
    "imp_btn_bg": "#d97706",
    "imp_btn_hover": "#b45309",
    "imp_btn_text": "#ffffff",
    "border": "#cfe3ff",
    "input_bg": "#ffffff",
    "input_border": "#b8cff5",
    "scroll_bg": "#eef4ff",
    "scroll_handle": "#3b82f6",
    "tab_bg": "#dbe9ff",
    "tab_hover": "#c5dcff",
    "tab_text": "#1f3a68",
    "tab_selected": "#2f4bc0",
    "tab_selected_text": "#ffffff",
    "chart_bg": "#ffffff",
    "chart_text": "#334155",
    "chart_grid": "#cbd5e1",
    "chart_axis": "#64748b",
    "chart_colors": [
        "#b02a37", "#2b8a3e", "#1864ab", "#b35c00", "#862e9c",
        "#0b7285", "#5f3dc4", "#a61e4d", "#495057", "#087f5b",
        "#7a4b00", "#364fc7"
    ],
    "chart_total": "#1e40af",
    "chart_avg": "#d97706",
    "selection_bg": "#dbeafe",
    "selection_border": "#93c5fd",
    "col_title_bg": "#ffffff",
    "col_title_text": "#1e3a8a",
    "col_title_border": "#93c5fd",
    "log_proc_bg": "#ffffff",
    "log_proc_border": "#dbeafe",
}

THEME_DARK = {
    "bg": "#0f172a",
    "panel": "#111827",
    "panel_border": "#334155",
    "top_bg": "#111827",
    "card_bg": "#1e293b",
    "card_border": "#475569",
    "text": "#e5e7eb",
    "text_strong": "#f8fafc",
    "text_muted": "#94a3b8",
    "text_soft": "#64748b",
    "accent": "#4f7cff",
    "accent_hover": "#3b63d9",
    "accent_light": "#1e3a8a",
    "link": "#60a5fa",
    "danger": "#ff8787",
    "danger_hover": "#ff6b6b",
    "danger_bg": "#3b0a0a",
    "success": "#69db7c",
    "danger_btn": "#c92a2a",
    "danger_btn_hover": "#b91c1c",
    "warning": "#fbbf24",
    "imp_btn_bg": "#b45309",
    "imp_btn_hover": "#92400e",
    "imp_btn_text": "#ffffff",
    "border": "#334155",
    "input_bg": "#0b1220",
    "input_border": "#334155",
    "scroll_bg": "#0b1220",
    "scroll_handle": "#3b82f6",
    "tab_bg": "#1e293b",
    "tab_hover": "#334155",
    "tab_text": "#cbd5e1",
    "tab_selected": "#2563eb",
    "tab_selected_text": "#ffffff",
    "chart_bg": "#111827",
    "chart_text": "#e5e7eb",
    "chart_grid": "#334155",
    "chart_axis": "#94a3b8",
    "chart_colors": [
        "#f87171", "#4ade80", "#60a5fa", "#fbbf24", "#c084fc",
        "#22d3ee", "#a78bfa", "#fb7185", "#94a3b8", "#34d399",
        "#f59e0b", "#818cf8"
    ],
    "chart_total": "#60a5fa",
    "chart_avg": "#f59e0b",
    "selection_bg": "#1e3a8a",
    "selection_border": "#3b82f6",
    "col_title_bg": "#0b1220",
    "col_title_text": "#93c5fd",
    "col_title_border": "#3b82f6",
    "log_proc_bg": "#0b1220",
    "log_proc_border": "#334155",
}

_current_theme = "light"


def theme_name() -> str:
    return _current_theme


def set_theme_name(name: str):
    global _current_theme
    _current_theme = "dark" if name == "dark" else "light"


def theme() -> dict:
    return THEME_DARK if _current_theme == "dark" else THEME_LIGHT


def chart_colors():
    return theme()["chart_colors"]


def chart_total_color():
    return theme()["chart_total"]


_spin_icon_paths: Optional[Tuple[str, str, str, str]] = None


def ensure_spin_icons():
    global _spin_icon_paths
    if _spin_icon_paths is not None:
        return _spin_icon_paths

    folder = app_data_dir()
    paths = []
    specs = [
        ("spin_up_light.png", "#1f2937", True),
        ("spin_down_light.png", "#1f2937", False),
        ("spin_up_dark.png", "#e5e7eb", True),
        ("spin_down_dark.png", "#e5e7eb", False),
    ]
    for filename, color, is_up in specs:
        p = os.path.join(folder, filename)
        if not os.path.exists(p):
            pix = QPixmap(32, 32)
            pix.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            if is_up:
                poly = QPolygonF([
                    QPointF(16, 9),
                    QPointF(25, 21),
                    QPointF(7, 21),
                ])
            else:
                poly = QPolygonF([
                    QPointF(7, 11),
                    QPointF(25, 11),
                    QPointF(16, 23),
                ])
            painter.drawPolygon(poly)
            painter.end()
            pix.save(p, "PNG")
        paths.append(p.replace("\\", "/"))
    _spin_icon_paths = tuple(paths)
    return _spin_icon_paths


_combo_arrow_paths: Optional[Tuple[str, str]] = None


def ensure_combo_arrows():
    global _combo_arrow_paths
    if _combo_arrow_paths is not None:
        return _combo_arrow_paths

    folder = app_data_dir()
    paths = []
    specs = [
        ("combo_arrow_light.png", "#1f2937"),
        ("combo_arrow_dark.png", "#e5e7eb"),
    ]
    for filename, color in specs:
        p = os.path.join(folder, filename)
        if not os.path.exists(p):
            pix = QPixmap(32, 32)
            pix.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor(color))
            pen.setWidthF(3.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            path = QPainterPath()
            path.moveTo(8, 11)
            path.lineTo(16, 20)
            path.lineTo(24, 11)
            painter.drawPath(path)
            painter.end()
            pix.save(p, "PNG")
        paths.append(p.replace("\\", "/"))
    _combo_arrow_paths = (paths[0], paths[1])
    return _combo_arrow_paths


def apply_app_style(app):
    spin_up_light, spin_down_light, spin_up_dark, spin_down_dark = ensure_spin_icons()
    spin_up_icon = spin_up_dark if _current_theme == "dark" else spin_up_light
    spin_down_icon = spin_down_dark if _current_theme == "dark" else spin_down_light

    combo_arrow_light, combo_arrow_dark = ensure_combo_arrows()
    combo_arrow_icon = combo_arrow_dark if _current_theme == "dark" else combo_arrow_light
    t = theme()
    pal = app.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor(t["bg"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Base, QColor(t["input_bg"]))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(t["panel"]))
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(t["accent"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.Light, QColor(t["border"]))
    pal.setColor(QPalette.ColorRole.Midlight, QColor(t["panel_border"]))
    pal.setColor(QPalette.ColorRole.Mid, QColor(t["panel_border"]))
    pal.setColor(QPalette.ColorRole.Dark, QColor(t["panel_border"]))
    pal.setColor(QPalette.ColorRole.Shadow, QColor("#000000"))
    app.setPalette(pal)
    app.setStyleSheet(f"""
        QWidget {{
            font-family: "Microsoft YaHei";
            font-size: 13px;
            color: {t['text']};
        }}
                QMainWindow, QDialog, QMessageBox {{
            background: {t['bg']};
        }}
        QMessageBox {{
            color: {t['text']};
        }}
        QMessageBox QLabel {{
            background: transparent;
            color: {t['text']};
        }}
        QMessageBox QPushButton {{
            background: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
            border-radius: 5px;
            padding: 5px 14px;
            min-width: 64px;
        }}
        QMessageBox QPushButton:hover {{
            background: {t['tab_hover']};
        }}
        QWidget#mainCentral {{
            background: {t['bg']};
        }}
        QStackedWidget {{
            background: transparent;
        }}
        QFrame#panel {{
            background: {t['panel']};
            border: 1px solid {t['panel_border']};
            border-radius: 8px;
        }}
        QFrame#topFrame {{
            background: {t['top_bg']};
            border: 1px solid {t['border']};
            border-radius: 10px;
        }}
        QLabel {{
            background: transparent;
            color: {t['text']};
        }}
                QPushButton {{
            padding: 4px 8px;
            background: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
            border-radius: 5px;
        }}
        QPushButton:hover {{
            background: {t['tab_hover']};
        }}
        QPushButton:pressed {{
            background: {t['panel_border']};
        }}
        QPushButton:disabled {{
            background: {t['panel']};
            color: {t['text_soft']};
            border-color: {t['panel_border']};
        }}
        QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QTextBrowser,
        QListWidget, QTableWidget {{
            background: {t['input_bg']};
            color: {t['text']};
            border: 1px solid {t['input_border']};
            border-radius: 5px;
        }}
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus {{
            border: 1px solid {t['accent']};
        }}
        QScrollArea {{
            border: none;
            background: transparent;
        }}
        QScrollBar:vertical {{
            width: 10px;
            background: {t['scroll_bg']};
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background: {t['scroll_handle']};
            border-radius: 5px;
            min-height: 30px;
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0;
        }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: transparent;
        }}
        QScrollBar:horizontal {{
            height: 10px;
            background: {t['scroll_bg']};
            margin: 0;
        }}
        QScrollBar::handle:horizontal {{
            background: {t['scroll_handle']};
            border-radius: 5px;
            min-width: 30px;
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0;
        }}
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
            background: transparent;
        }}
        QTabWidget, QTabBar {{
            background: transparent;
            border: none;
        }}
        QTabWidget::pane {{
            border: 1px solid {t['border']};
            background: {t['bg']};
            border-radius: 6px;
            top: -1px;
        }}
        QTabBar::tab {{
            background: {t['tab_bg']};
            color: {t['tab_text']};
            padding: 8px 18px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            margin-right: 2px;
            min-width: 90px;
        }}
        QTabBar::tab:hover {{
            background: {t['tab_hover']};
        }}
        QTabBar::tab:selected {{
            background: {t['tab_selected']};
            color: {t['tab_selected_text']};
            font-weight: bold;
        }}
        QComboBox {{
            padding: 4px 28px 4px 8px;
            min-height: 22px;
        }}
        QComboBox:hover {{
            border-color: {t['accent']};
        }}
        QComboBox::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 26px;
            border: none;
            background: transparent;
        }}
        QComboBox::down-arrow {{
            image: url("{combo_arrow_icon}");
            width: 12px;
            height: 12px;
        }}
        QSpinBox {{
            padding: 4px 28px 4px 8px;
            min-height: 26px;
        }}
        QSpinBox::up-button {{
            subcontrol-origin: border;
            subcontrol-position: top right;
            width: 24px;
            border-left: 1px solid {t['input_border']};
            border-bottom: 1px solid {t['input_border']};
            border-top-right-radius: 5px;
            background: {t['card_bg']};
        }}
        QSpinBox::down-button {{
            subcontrol-origin: border;
            subcontrol-position: bottom right;
            width: 24px;
            border-left: 1px solid {t['input_border']};
            border-bottom-right-radius: 5px;
            background: {t['card_bg']};
        }}
        QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
            background: {t['tab_hover']};
        }}
        QSpinBox::up-arrow {{
            image: url("{spin_up_icon}");
            width: 12px;
            height: 12px;
        }}
        QSpinBox::down-arrow {{
            image: url("{spin_down_icon}");
            width: 12px;
            height: 12px;
        }}
        QComboBox QAbstractItemView {{
            background: {t['input_bg']};
            color: {t['text']};
            border: 1px solid {t['input_border']};
            outline: 0;
            selection-background-color: {t['accent']};
            selection-color: #ffffff;
        }}
        QComboBox QAbstractItemView::item {{
            padding: 6px 10px;
            min-height: 26px;
            border: none;
        }}
        QComboBox QAbstractItemView::item:hover {{
            background: {t['tab_hover']};
            color: {t['text_strong']};
        }}
        QComboBox QAbstractItemView::item:selected {{
            background: {t['accent']};
            color: #ffffff;
        }}
        QComboBox QListView {{
            background: {t['input_bg']};
            color: {t['text']};
            border: 1px solid {t['input_border']};
            outline: 0;
        }}
        QComboBox QListView::item {{
            padding: 6px 10px;
            min-height: 26px;
            border: none;
        }}
        QListWidget::item {{
            padding: 3px 4px;
        }}
        QListWidget::item:hover {{
            background: {t['tab_hover']};
            color: {t['text_strong']};
        }}
        QListWidget::item:selected {{
            background: {t['accent']};
            color: #ffffff;
        }}
        QTableWidget::item:hover {{
            background: {t['tab_hover']};
        }}
        QTableWidget::item:selected {{
            background: {t['accent']};
            color: #ffffff;
        }}
        QCheckBox, QRadioButton {{
            color: {t['text']};
            spacing: 6px;
        }}
        QCheckBox::indicator, QRadioButton::indicator {{
            width: 16px;
            height: 16px;
        }}
        QCheckBox::indicator:unchecked {{
            border: 1px solid {t['input_border']};
            background: {t['input_bg']};
            border-radius: 3px;
        }}
        QCheckBox::indicator:checked {{
            border: 1px solid {t['accent']};
            background: {t['accent']};
            border-radius: 3px;
        }}
        QRadioButton::indicator:unchecked {{
            border: 1px solid {t['input_border']};
            background: {t['input_bg']};
            border-radius: 8px;
        }}
        QRadioButton::indicator:checked {{
            border: 1px solid {t['accent']};
            background: {t['accent']};
            border-radius: 8px;
        }}
        QSplitter::handle {{
            background: transparent;
        }}
        QMenu {{
            background: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
        }}
        QMenu::item:selected {{
            background: {t['accent']};
            color: white;
        }}
        QTableWidget {{
            gridline-color: {t['border']};
            selection-background-color: {t['accent']};
            selection-color: white;
        }}
        QHeaderView::section {{
            background: {t['panel']};
            color: {t['text']};
            border: 1px solid {t['border']};
            padding: 4px;
        }}
        QToolTip {{
            background: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
        }}
    """)

ICON_ALIASES = {
    "mdi.check-bold": ["mdi.check-bold", "mdi.check", "mdi.checkbox-marked"],
    "mdi.alert-circle": ["mdi.alert-circle", "mdi.alert", "mdi.exclamation"],
    "mdi.eye": ["mdi.eye", "mdi.eye-outline"],
    "mdi.file-eye": ["mdi.file-eye", "mdi.eye"],
    "mdi.dots-horizontal": ["mdi.dots-horizontal"],
    "mdi.clock-outline": ["mdi.clock-outline", "mdi.clock"],
    "mdi.pencil": ["mdi.pencil", "mdi.pencil-outline", "mdi.edit"],
    "mdi.window-minimize": ["mdi.window-minimize", "mdi.minus"],
    "mdi.window-restore": ["mdi.window-restore"],
    "mdi.weather-sunny": ["mdi.weather-sunny", "mdi.white-balance-sunny"],
    "mdi.weather-night": ["mdi.weather-night"],
    "mdi.lock": ["mdi.lock"],
    "mdi.lock-open": ["mdi.lock-open"],
}


def norm_proc_name(name: str) -> str:
    """用于匹配的规范化进程名：去 .exe、小写。"""
    n = (name or "").strip().lower()
    if n.endswith(".exe"):
        n = n[:-4]
    return n


def display_proc_name(name: str) -> str:
    """用于界面显示的进程名：隐藏 .exe 后缀。"""
    s = (name or "").strip()
    if s.lower().endswith(".exe"):
        s = s[:-4]
    return s


def _draw_vector_icon(name: str, color: str) -> QPixmap:
    """内置矢量图标，避免 qtawesome 不可用时退化成字符。"""
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    c = QColor(color)
    p.setBrush(c)
    p.setPen(Qt.PenStyle.NoPen)

    key = name or ""
    if key.startswith("mdi."):
        key = key[4:]

    def stroke_pen(width=5.0):
        pen = QPen(c)
        pen.setWidthF(width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return pen

    def star_poly(cx, cy, r_out, r_in, points=5):
        import math
        poly = QPolygonF()
        for i in range(points * 2):
            ang = -math.pi / 2 + i * math.pi / points
            r = r_out if i % 2 == 0 else r_in
            poly.append(QPointF(cx + r * math.cos(ang), cy + r * math.sin(ang)))
        return poly

    if key == "plus":
        p.drawRoundedRect(QRectF(28, 14, 8, 36), 3, 3)
        p.drawRoundedRect(QRectF(14, 28, 36, 8), 3, 3)

    elif key == "plus-circle":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        p.drawEllipse(QRectF(8, 8, 48, 48))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(29, 18, 6, 28), 2, 2)
        p.drawRoundedRect(QRectF(18, 29, 28, 6), 2, 2)

    elif key == "delete":
        p.drawRoundedRect(QRectF(15, 20, 34, 6), 2, 2)
        p.drawRoundedRect(QRectF(24, 12, 16, 6), 2, 2)
        path = QPainterPath()
        path.moveTo(19, 28)
        path.lineTo(23, 54)
        path.lineTo(41, 54)
        path.lineTo(45, 28)
        path.closeSubpath()
        p.drawPath(path)

        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.drawRoundedRect(QRectF(27, 33, 3, 16), 1, 1)
        p.drawRoundedRect(QRectF(34, 33, 3, 16), 1, 1)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    elif key == "pencil":
        p.save()
        p.translate(32, 32)
        p.rotate(45)
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(-5, -24, 10, 36), 2, 2)
        p.drawPolygon(QPolygonF([
            QPointF(-5, 12), QPointF(5, 12), QPointF(0, 24)
        ]))
        p.restore()

    elif key == "cog":
        p.save()
        p.translate(32, 32)
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(8):
            p.save()
            p.rotate(i * 45)
            p.drawRoundedRect(QRectF(-5, -26, 10, 12), 2, 2)
            p.restore()
        p.drawEllipse(QRectF(-19, -19, 38, 38))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.drawEllipse(QRectF(-9, -9, 18, 18))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.restore()

    elif key == "star":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(star_poly(32, 34, 25, 10))

    elif key in ("star-outline", "star_border"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.0))
        p.drawPolygon(star_poly(32, 34, 25, 10))

    elif key in ("check", "check-bold", "checkbox-marked"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(8.0 if "bold" in key else 6.0))
        p.drawLine(14, 34, 27, 47)
        p.drawLine(27, 47, 50, 20)

    elif key in ("alert-circle", "alert"):
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(8, 8, 48, 48))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.drawRoundedRect(QRectF(29, 18, 6, 20), 3, 3)
        p.drawEllipse(QRectF(28.5, 42, 7, 7))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    elif key in ("clock-outline", "clock"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        p.drawEllipse(QRectF(8, 8, 48, 48))
        p.drawLine(32, 18, 32, 33)
        p.drawLine(32, 33, 44, 39)

    elif key == "window-maximize":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        p.drawRoundedRect(QRectF(12, 16, 40, 32), 3, 3)

    elif key in ("exit-to-app", "logout"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        path = QPainterPath()
        path.moveTo(34, 14)
        path.lineTo(14, 14)
        path.lineTo(14, 50)
        path.lineTo(34, 50)
        p.drawPath(path)
        p.drawLine(26, 32, 52, 32)
        p.drawLine(44, 24, 52, 32)
        p.drawLine(44, 40, 52, 32)

    elif key == "dots-horizontal":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        for cx in (18, 32, 46):
            p.drawEllipse(QPointF(cx, 32), 4.5, 4.5)

    elif key in ("eye", "file-eye", "eye-outline"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        path = QPainterPath()
        path.moveTo(8, 32)
        path.quadTo(32, 10, 56, 32)
        path.quadTo(32, 54, 8, 32)
        p.drawPath(path)
        p.setBrush(c)
        p.drawEllipse(QPointF(32, 32), 8, 8)

    elif key in ("close", "window-close"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(6.0))
        p.drawLine(16, 16, 48, 48)
        p.drawLine(48, 16, 16, 48)

    elif key in ("weather-sunny", "white-balance-sunny"):
        import math
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(32, 32), 11, 11)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        for i in range(8):
            ang = i * math.pi / 4
            x1 = int(round(32 + 18 * math.cos(ang)))
            y1 = int(round(32 + 18 * math.sin(ang)))
            x2 = int(round(32 + 27 * math.cos(ang)))
            y2 = int(round(32 + 27 * math.sin(ang)))
            p.drawLine(x1, y1, x2, y2)

    elif key == "weather-night":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(12, 12, 40, 40))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.drawEllipse(QRectF(24, 8, 36, 36))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

    elif key == "window-minimize":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawLine(16, 42, 48, 42)

    elif key == "window-restore":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.0))
        p.drawRoundedRect(QRectF(14, 14, 26, 26), 3, 3)
        p.drawRoundedRect(QRectF(24, 24, 26, 26), 3, 3)

    elif key == "lock":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(14, 28, 36, 26), 4, 4)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawArc(QRectF(20, 10, 24, 28), 0, 180 * 16)

    elif key == "lock-open":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(14, 28, 36, 26), 4, 4)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawArc(QRectF(20, 10, 24, 28), 20 * 16, 160 * 16)

    elif key == "file":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        path = QPainterPath()
        path.moveTo(16, 10)
        path.lineTo(38, 10)
        path.lineTo(48, 20)
        path.lineTo(48, 54)
        path.lineTo(16, 54)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(38, 10, 38, 20)
        p.drawLine(38, 20, 48, 20)

    else:
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(18, 18, 28, 28))

    p.end()
    return pix


_ui_icon_cache: Dict[Tuple[str, str, str], QIcon] = {}


def ic(name: str, color: str = "#333333", disabled_color: Optional[str] = None) -> QIcon:
    key_cache = (name, color, disabled_color or "")
    if key_cache in _ui_icon_cache:
        return _ui_icon_cache[key_cache]

    icon = None
    if qta is not None:
        candidates = ICON_ALIASES.get(name, [name])
        if name not in candidates:
            candidates = [name] + list(candidates)

        for cand in candidates:
            try:
                try:
                    if disabled_color:
                        icon = qta.icon(cand, color=color, color_disabled=disabled_color)
                    else:
                        icon = qta.icon(cand, color=color)
                except TypeError:
                    icon = qta.icon(cand, color=color)
                if icon is not None and not icon.isNull():
                    break
                icon = None
            except Exception:
                icon = None

    if icon is None or icon.isNull():
        icon = QIcon()
        icon.addPixmap(_draw_vector_icon(name, color), QIcon.Mode.Normal)
        icon.addPixmap(
            _draw_vector_icon(name, disabled_color or "#9ca3af"),
            QIcon.Mode.Disabled
        )

    _ui_icon_cache[key_cache] = icon
    return icon

def make_wrap_text(s: str) -> str:
    """为连续无空格的长串插入零宽空格，保证 QLabel 可在任意处换行。"""
    if not s:
        return s

    def repl(m):
        token = m.group(0)
        # 每 2 个字符放一个可断行点
        return "\u200b".join(token[i:i + 2] for i in range(0, len(token), 2))

    # 连续的非空白、非中文长串（字母数字符号等）才插入断点
    return re.sub(r"[^\s\u4e00-\u9fff]{8,}", repl, s)


def localize_dialog_buttons(btns: QDialogButtonBox):
    mapping = [
        (QDialogButtonBox.StandardButton.Ok, "确定"),
        (QDialogButtonBox.StandardButton.Cancel, "取消"),
        (QDialogButtonBox.StandardButton.Close, "关闭"),
        (QDialogButtonBox.StandardButton.Yes, "确定"),
        (QDialogButtonBox.StandardButton.No, "取消"),
    ]
    for std, text in mapping:
        b = btns.button(std)
        if b:
            b.setText(text)

def apply_theme_to_message_box(msg: QMessageBox):
    t = theme()
    pal = msg.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor(t["bg"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
    msg.setPalette(pal)
    msg.setStyleSheet(f"""
        QMessageBox {{
            background: {t['bg']};
            color: {t['text']};
        }}
        QMessageBox QLabel {{
            background: transparent;
            color: {t['text']};
        }}
        QMessageBox QPushButton {{
            background: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
            border-radius: 5px;
            padding: 5px 14px;
            min-width: 64px;
        }}
        QMessageBox QPushButton:hover {{
            background: {t['tab_hover']};
        }}
    """)


def show_message(parent, title: str, text: str, icon=QMessageBox.Icon.Information):
    msg = QMessageBox(parent)
    msg.setIcon(icon)
    msg.setWindowTitle(title)
    msg.setText(text)
    msg.addButton("确定", QMessageBox.ButtonRole.AcceptRole)
    apply_theme_to_message_box(msg)
    msg.exec()


def confirm(parent, title: str, text: str) -> bool:
    msg = QMessageBox(parent)
    msg.setIcon(QMessageBox.Icon.Question)
    msg.setWindowTitle(title)
    msg.setText(text)
    btn_yes = msg.addButton("确定", QMessageBox.ButtonRole.AcceptRole)
    btn_no = msg.addButton("取消", QMessageBox.ButtonRole.RejectRole)
    msg.setDefaultButton(btn_no)
    apply_theme_to_message_box(msg)
    msg.exec()
    return msg.clickedButton() == btn_yes


def app_data_dir() -> str:
    base = os.getenv("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "WorkTracker")
    os.makedirs(d, exist_ok=True)
    return d


def db_path() -> str:
    return os.path.join(app_data_dir(), "work_tracker_data.db")


def now_ts() -> float:
    return time.time()


def ts_to_date(ts: float) -> date:
    return datetime.fromtimestamp(ts).date()


def day_start_ts(d: date) -> float:
    return datetime(d.year, d.month, d.day, 0, 0, 0).timestamp()


def day_end_ts(d: date) -> float:
    return day_start_ts(d + timedelta(days=1))


def month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def add_months(d: date, n: int) -> date:
    y = d.year + (d.month - 1 + n) // 12
    m = (d.month - 1 + n) % 12 + 1
    return date(y, m, 1)


def fmt_hms(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m}m {s}s"


def fmt_dhms(seconds: float) -> str:
    seconds = max(0, int(seconds))
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m, _ = divmod(rem, 60)
    return f"{d}天 {h}小时 {m}分钟"


def fmt_date(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y/%m/%d")


def merge_intervals(intervals: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if not intervals:
        return []
    arr = sorted((min(a, b), max(a, b)) for a, b in intervals if b > a)
    res = []
    for s, e in arr:
        if not res or s > res[-1][1]:
            res.append([s, e])
        else:
            if e > res[-1][1]:
                res[-1][1] = e
    return [(s, e) for s, e in res]


def union_length(intervals: List[Tuple[float, float]]) -> float:
    return sum(e - s for s, e in merge_intervals(intervals))


def overlap_length(a: List[Tuple[float, float]], b: List[Tuple[float, float]]) -> float:
    a = merge_intervals(a)
    b = merge_intervals(b)
    i = j = 0
    total = 0.0
    while i < len(a) and j < len(b):
        s = max(a[i][0], b[j][0])
        e = min(a[i][1], b[j][1])
        if e > s:
            total += e - s
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return total


def subtract_idle(session_iv: List[Tuple[float, float]], idle_iv: List[Tuple[float, float]]) -> float:
    merged_s = merge_intervals(session_iv)
    merged_i = merge_intervals(idle_iv)
    total = sum(e - s for s, e in merged_s)
    return max(0.0, total - overlap_length(merged_s, merged_i))

def compute_bucket_stats(sessions, fg_sessions, idle, bs: float, be: float):
    """计算单个时间桶内的总时长、各进程时长、前台时长。"""
    by_proc: Dict[int, List[Tuple[float, float]]] = {}
    all_iv = []
    for r in sessions:
        s = max(r["start_ts"], bs)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, be)
        if e > s:
            by_proc.setdefault(r["process_id"], []).append((s, e))
            all_iv.append((s, e))

    idle_iv = []
    for r in idle:
        s = max(r["start_ts"], bs)
        e = min(r["end_ts"], be)
        if e > s:
            idle_iv.append((s, e))

    total = subtract_idle(all_iv, idle_iv)
    per = {pid: subtract_idle(iv, idle_iv) for pid, iv in by_proc.items()}

    fg_by_proc: Dict[int, List[Tuple[float, float]]] = {}
    fg_all_iv = []
    for r in fg_sessions:
        s = max(r["start_ts"], bs)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, be)
        if e > s:
            fg_by_proc.setdefault(r["process_id"], []).append((s, e))
            fg_all_iv.append((s, e))

    fg_total = subtract_idle(fg_all_iv, idle_iv)
    fg_per = {pid: subtract_idle(iv, idle_iv) for pid, iv in fg_by_proc.items()}
    return total, per, fg_total, fg_per

def week_start_date(d: date, week_start: str = "mon") -> date:
    if week_start == "sun":
        offset = (d.weekday() + 1) % 7
        return d - timedelta(days=offset)
    return d - timedelta(days=d.weekday())


def fmt_delta_compact(seconds: float) -> str:
    seconds = int(round(abs(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m}m {s}s"
    if m > 0:
        return f"{m}m {s}s"
    return f"{s}s"


def split_intervals_by_day(rows, min_day: date, max_day: date):
    buckets: Dict[date, List[Tuple[float, float]]] = {}
    if max_day < min_day:
        return buckets
    min_ts = day_start_ts(min_day)
    max_ts = day_end_ts(max_day)
    for r in rows:
        s = max(r["start_ts"], min_ts)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, max_ts)
        if e <= s:
            continue
        cur = ts_to_date(s)
        last = ts_to_date(e - 1e-6)
        while cur <= last:
            bs = day_start_ts(cur)
            be = day_end_ts(cur)
            ss = max(s, bs)
            ee = min(e, be)
            if ee > ss:
                buckets.setdefault(cur, []).append((ss, ee))
            cur += timedelta(days=1)
    return buckets


def total_in_range(sessions, idle, bs: float, be: float) -> float:
    if be <= bs:
        return 0.0
    all_iv = []
    for r in sessions:
        s = max(r["start_ts"], bs)
        raw_end = r["end_ts"] if r["end_ts"] is not None else r["start_ts"]
        e = min(raw_end, be)
        if e > s:
            all_iv.append((s, e))
    idle_iv = []
    for r in idle:
        s = max(r["start_ts"], bs)
        e = min(r["end_ts"], be)
        if e > s:
            idle_iv.append((s, e))
    return subtract_idle(all_iv, idle_iv)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_last_input_time() -> float:
    if os.name != "nt":
        return time.time()
    try:
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
            return time.time()
        millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
        return time.time() - millis / 1000.0
    except Exception:
        return time.time()

def get_foreground_process() -> Tuple[str, str]:
    """返回当前前台窗口的进程名和可执行路径，失败返回空字符串。"""
    if os.name != "nt":
        return "", ""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "", ""
        pid = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == 0:
            return "", ""
        p = psutil.Process(pid.value)
        name = p.name() or ""
        try:
            exe = p.exe() or ""
        except Exception:
            exe = ""
        return name, exe
    except Exception:
        return "", ""

def set_autostart(enabled: bool):
    if os.name != "nt":
        return
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        if enabled:
            if getattr(sys, "frozen", False):
                cmd = f'"{sys.executable}"'
            else:
                exe = sys.executable
                pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
                if os.path.exists(pythonw):
                    exe = pythonw
                script = os.path.abspath(sys.argv[0])
                cmd = f'"{exe}" "{script}"'
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except Exception:
        pass

def apply_dark_titlebar_to_window(win) -> bool:
    if os.name != "nt":
        return False
    try:
        hwnd = int(win.winId())
        if not hwnd:
            return False

        value = ctypes.c_int(1 if theme_name() == "dark" else 0)
        ok = False
        for attr in (20, 19):
            res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
            )
            if res == 0:
                ok = True
                break
        if not ok:
            return False

        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010
        SWP_FRAMECHANGED = 0x0020
        ctypes.windll.user32.SetWindowPos(
            hwnd, 0, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED
        )

        RDW_FRAME = 0x0400
        RDW_INVALIDATE = 0x0001
        RDW_UPDATENOW = 0x0100
        ctypes.windll.user32.RedrawWindow(
            hwnd, None, None, RDW_FRAME | RDW_INVALIDATE | RDW_UPDATENOW
        )
        return True
    except Exception:
        return False

CURRENT_SCHEMA_VERSION = 3
REQUIRED_TABLES = {
    "settings", "tasks", "processes", "sessions",
    "idle_intervals", "todos", "diary", "fg_sessions", "system_logs"
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS settings(
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS tasks(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at REAL NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS processes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    match_type TEXT NOT NULL DEFAULT 'name',
    path TEXT DEFAULT '',
    deleted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    process_id INTEGER NOT NULL,
    start_ts REAL NOT NULL,
    end_ts REAL
);
CREATE TABLE IF NOT EXISTS idle_intervals(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_ts REAL NOT NULL,
    end_ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS todos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    important INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    completed_at REAL,
    done INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS diary(
    task_id INTEGER NOT NULL,
    process_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    content TEXT NOT NULL DEFAULT '',
    PRIMARY KEY(task_id, process_id, date)
);
CREATE INDEX IF NOT EXISTS idx_sessions_task_time
    ON sessions(task_id, start_ts, end_ts);
CREATE INDEX IF NOT EXISTS idx_processes_task
    ON processes(task_id, deleted);
CREATE INDEX IF NOT EXISTS idx_todos_task
    ON todos(task_id, done);
CREATE TABLE IF NOT EXISTS fg_sessions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    process_id INTEGER NOT NULL,
    start_ts REAL NOT NULL,
    end_ts REAL
);
CREATE INDEX IF NOT EXISTS idx_fg_sessions_task_time
    ON fg_sessions(task_id, start_ts, end_ts);
CREATE TABLE IF NOT EXISTS system_logs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER,
    ts REAL NOT NULL,
    event_type TEXT NOT NULL,
    process_id INTEGER,
    detail TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_system_logs_task_ts
    ON system_logs(task_id, ts);
"""


class DB:
    def __init__(self, path: str):
        self.path = path
        self.first_run = False
        self.recovered = False
        self.recovered_backup = ""

        folder = os.path.dirname(os.path.abspath(path))
        if folder:
            os.makedirs(folder, exist_ok=True)

        file_existed = os.path.exists(path) and os.path.getsize(path) > 0
        if not file_existed:
            self.first_run = True

        try:
            self.conn = sqlite3.connect(path)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys=ON")
            self.init()
        except sqlite3.DatabaseError as e:
            self._recover_corrupt_db(e)

    def _recover_corrupt_db(self, error):
        try:
            if getattr(self, "conn", None):
                self.conn.close()
        except Exception:
            pass
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = f"{self.path}.corrupt_{ts}.bak"
        try:
            if os.path.exists(self.path):
                os.replace(self.path, backup)
                self.recovered_backup = backup
        except Exception:
            self.recovered_backup = ""
        self.recovered = True
        self.first_run = True
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.init()

    def _existing_tables(self):
        rows = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        return {r["name"] for r in rows}

    def init(self):
        before = self._existing_tables()
        was_new_or_missing = (not before) or bool(REQUIRED_TABLES - before)

        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

        after = self._existing_tables()
        missing = REQUIRED_TABLES - after
        if missing:
            raise RuntimeError(f"数据库初始化失败，缺少表：{sorted(missing)}")

        if was_new_or_missing or self.first_run:
            self._init_default_settings()
            self.set_setting("first_run_done", "1")
            self.set_setting("schema_version", str(CURRENT_SCHEMA_VERSION))
        else:
            ver = int(self.get_setting("schema_version", "0") or 0)
            if ver < CURRENT_SCHEMA_VERSION:
                self._migrate(ver)
                self.set_setting("schema_version", str(CURRENT_SCHEMA_VERSION))

    def _init_default_settings(self):
        defaults = {
            "idle_threshold_min": "5",
            "close_behavior": "ask",
            "autostart": "0",
            "week_start": "mon",
            "card_scroll_interval": "3",
            "avg_prorate": "1",
        }
        for k, v in defaults.items():
            self.conn.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",
                (k, v)
            )
        self.conn.commit()

    def _migrate(self, old_version: int):
        if old_version < 1:
            self._init_default_settings()
        self.conn.commit()

    def get_setting(self, key: str, default: str = "") -> str:
        r = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

    def set_setting(self, key: str, value: str):
        self.conn.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value))
        )
        self.conn.commit()

    def get_tasks(self):
        return self.conn.execute(
            "SELECT * FROM tasks ORDER BY sort_order ASC, id ASC"
        ).fetchall()

    def get_task(self, task_id: int):
        return self.conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()

    def create_task(self, name: str) -> int:
        mx = self.conn.execute("SELECT COALESCE(MAX(sort_order),0) FROM tasks").fetchone()[0]
        cur = self.conn.execute(
            "INSERT INTO tasks(name,created_at,sort_order) VALUES(?,?,?)",
            (name, now_ts(), mx + 1)
        )
        self.conn.commit()
        return cur.lastrowid

    def update_task_name(self, task_id: int, name: str):
        self.conn.execute("UPDATE tasks SET name=? WHERE id=?", (name, task_id))
        self.conn.commit()

    def delete_task(self, task_id: int):
        self.conn.execute("DELETE FROM diary WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM todos WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM sessions WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM fg_sessions WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM system_logs WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM processes WHERE task_id=?", (task_id,))
        self.conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        self.conn.commit()

    def move_task(self, task_id: int, action: str):
        tasks = list(self.get_tasks())
        ids = [t["id"] for t in tasks]
        if task_id not in ids:
            return
        idx = ids.index(task_id)
        if action == "top":
            new_ids = [task_id] + [i for i in ids if i != task_id]
        elif action == "bottom":
            new_ids = [i for i in ids if i != task_id] + [task_id]
        elif action == "left":
            if idx == 0:
                return
            ids[idx - 1], ids[idx] = ids[idx], ids[idx - 1]
            new_ids = ids
        elif action == "right":
            if idx == len(ids) - 1:
                return
            ids[idx + 1], ids[idx] = ids[idx], ids[idx + 1]
            new_ids = ids
        else:
            return
        for i, tid in enumerate(new_ids):
            self.conn.execute("UPDATE tasks SET sort_order=? WHERE id=?", (i, tid))
        self.conn.commit()

    def get_processes(self, task_id: int, include_deleted: bool = False):
        if include_deleted:
            return self.conn.execute(
                "SELECT * FROM processes WHERE task_id=? ORDER BY id ASC", (task_id,)
            ).fetchall()
        return self.conn.execute(
            "SELECT * FROM processes WHERE task_id=? AND deleted=0 ORDER BY id ASC", (task_id,)
        ).fetchall()

    def add_process(self, task_id: int, name: str, match_type: str, path: str = "") -> int:
        cur = self.conn.execute(
            "INSERT INTO processes(task_id,name,match_type,path,deleted) VALUES(?,?,?,?,0)",
            (task_id, name, match_type, path or "")
        )
        self.conn.commit()
        return cur.lastrowid

    def update_process_deleted(self, process_id: int, deleted: int):
        self.conn.execute("UPDATE processes SET deleted=? WHERE id=?", (deleted, process_id))
        self.conn.commit()

    def get_all_active_processes(self):
        return self.conn.execute("""
            SELECT p.* FROM processes p
            JOIN tasks t ON t.id=p.task_id
            WHERE p.deleted=0
            ORDER BY p.id ASC
        """).fetchall()

    def create_session(self, task_id: int, process_id: int, start_ts: float) -> int:
        cur = self.conn.execute(
            "INSERT INTO sessions(task_id,process_id,start_ts,end_ts) VALUES(?,?,?,?)",
            (task_id, process_id, start_ts, start_ts)
        )
        self.conn.commit()
        return cur.lastrowid

    def update_session_end(self, session_id: int, end_ts: float):
        self.conn.execute(
            "UPDATE sessions SET end_ts=? WHERE id=?",
            (end_ts, session_id)
        )
        self.conn.commit()

    def fix_orphan_sessions(self, now: float):
        """关闭上次异常退出遗留的未闭合 session，避免统计无限延伸到当前时间。"""
        rows = self.conn.execute(
            "SELECT id, start_ts FROM sessions WHERE end_ts IS NULL"
        ).fetchall()
        if not rows:
            return
        for r in rows:
            # 旧版本没有心跳，无法得知真实结束时间，最多保留一个轮询周期
            end = min(now, r["start_ts"] + 2.0)
            self.conn.execute(
                "UPDATE sessions SET end_ts=? WHERE id=?",
                (end, r["id"])
            )
        self.conn.commit()

    def create_fg_session(self, task_id: int, process_id: int, start_ts: float) -> int:
        cur = self.conn.execute(
            "INSERT INTO fg_sessions(task_id,process_id,start_ts,end_ts) VALUES(?,?,?,?)",
            (task_id, process_id, start_ts, start_ts)
        )
        self.conn.commit()
        return cur.lastrowid

    def update_fg_session_end(self, session_id: int, end_ts: float):
        self.conn.execute(
            "UPDATE fg_sessions SET end_ts=? WHERE id=?",
            (end_ts, session_id)
        )
        self.conn.commit()

    def end_fg_session(self, session_id: int, end_ts: float):
        self.update_fg_session_end(session_id, end_ts)

    def fix_orphan_fg_sessions(self, now: float):
        rows = self.conn.execute(
            "SELECT id, start_ts FROM fg_sessions WHERE end_ts IS NULL"
        ).fetchall()
        for r in rows:
            end = min(now, r["start_ts"] + 2.0)
            self.conn.execute(
                "UPDATE fg_sessions SET end_ts=? WHERE id=?",
                (end, r["id"])
            )
        self.conn.commit()

    def end_session(self, session_id: int, end_ts: float):
        self.conn.execute("UPDATE sessions SET end_ts=? WHERE id=?", (end_ts, session_id))
        self.conn.commit()

    def add_idle(self, start_ts: float, end_ts: float):
        if end_ts > start_ts:
            self.conn.execute(
                "INSERT INTO idle_intervals(start_ts,end_ts) VALUES(?,?)",
                (start_ts, end_ts)
            )
            self.conn.commit()

    def stats_for_range(self, task_id: int, start_ts: float, end_ts: float):
        if end_ts <= start_ts:
            return 0.0, {}, 0.0, {}

        rows = self.conn.execute("""
                                 SELECT process_id, start_ts, end_ts
                                 FROM sessions
                                 WHERE task_id = ?
                                   AND start_ts < ?
                                   AND (end_ts IS NULL OR end_ts > ?)
                                 """, (task_id, end_ts, start_ts)).fetchall()

        by_proc: Dict[int, List[Tuple[float, float]]] = {}
        all_iv = []
        for r in rows:
            s = max(r["start_ts"], start_ts)
            raw_end = r["end_ts"]
            if raw_end is None:
                raw_end = r["start_ts"]
            e = min(raw_end, end_ts)
            if e > s:
                by_proc.setdefault(r["process_id"], []).append((s, e))
                all_iv.append((s, e))

        idle_rows = self.conn.execute("""
                                      SELECT start_ts, end_ts
                                      FROM idle_intervals
                                      WHERE start_ts < ?
                                        AND end_ts > ?
                                      """, (end_ts, start_ts)).fetchall()
        idle_iv = []
        for r in idle_rows:
            s = max(r["start_ts"], start_ts)
            e = min(r["end_ts"], end_ts)
            if e > s:
                idle_iv.append((s, e))

        total = subtract_idle(all_iv, idle_iv)
        per = {pid: subtract_idle(iv, idle_iv) for pid, iv in by_proc.items()}

        fg_rows = self.conn.execute("""
                                    SELECT process_id, start_ts, end_ts
                                    FROM fg_sessions
                                    WHERE task_id = ?
                                      AND start_ts < ?
                                      AND (end_ts IS NULL OR end_ts > ?)
                                    """, (task_id, end_ts, start_ts)).fetchall()

        fg_by_proc: Dict[int, List[Tuple[float, float]]] = {}
        fg_all_iv = []
        for r in fg_rows:
            s = max(r["start_ts"], start_ts)
            raw_end = r["end_ts"]
            if raw_end is None:
                raw_end = r["start_ts"]
            e = min(raw_end, end_ts)
            if e > s:
                fg_by_proc.setdefault(r["process_id"], []).append((s, e))
                fg_all_iv.append((s, e))

        fg_total = subtract_idle(fg_all_iv, idle_iv)
        fg_per = {pid: subtract_idle(iv, idle_iv) for pid, iv in fg_by_proc.items()}

        return total, per, fg_total, fg_per

    def get_todos(self, task_id: int):
        return self.conn.execute(
            "SELECT * FROM todos WHERE task_id=? ORDER BY created_at ASC, id ASC", (task_id,)
        ).fetchall()

    def add_todo(self, task_id: int, content: str, important: bool):
        self.conn.execute(
            "INSERT INTO todos(task_id,content,important,created_at,done) VALUES(?,?,?,?,0)",
            (task_id, content, 1 if important else 0, now_ts())
        )
        self.conn.commit()

    def toggle_todo_done(self, todo_id: int, done: bool):
        if done:
            self.conn.execute(
                "UPDATE todos SET done=1, completed_at=? WHERE id=?",
                (now_ts(), todo_id)
            )
        else:
            self.conn.execute(
                "UPDATE todos SET done=0, completed_at=NULL WHERE id=?",
                (todo_id,)
            )
        self.conn.commit()

    def toggle_todo_important(self, todo_id: int, important: bool):
        self.conn.execute(
            "UPDATE todos SET important=? WHERE id=?",
            (1 if important else 0, todo_id)
        )
        self.conn.commit()

    def delete_todo(self, todo_id: int):
        self.conn.execute("DELETE FROM todos WHERE id=?", (todo_id,))
        self.conn.commit()

    def get_diary(self, task_id: int, process_id: int, d: str):
        r = self.conn.execute(
            "SELECT content FROM diary WHERE task_id=? AND process_id=? AND date=?",
            (task_id, process_id, d)
        ).fetchone()
        return r["content"] if r else None

    def set_diary(self, task_id: int, process_id: int, d: str, content: str):
        self.conn.execute("""
            INSERT INTO diary(task_id,process_id,date,content) VALUES(?,?,?,?)
            ON CONFLICT(task_id,process_id,date) DO UPDATE SET content=excluded.content
        """, (task_id, process_id, d, content))
        self.conn.commit()

    def delete_diary(self, task_id: int, process_id: int, d: str):
        self.conn.execute(
            "DELETE FROM diary WHERE task_id=? AND process_id=? AND date=?",
            (task_id, process_id, d)
        )
        self.conn.commit()

    def add_log(self, task_id, event_type: str, process_id=None, detail: str = ""):
        self.conn.execute(
            "INSERT INTO system_logs(task_id, ts, event_type, process_id, detail) "
            "VALUES(?,?,?,?,?)",
            (task_id, now_ts(), event_type, process_id, detail)
        )
        self.conn.commit()

    def get_logs(self, task_id: int, limit: int = 200):
        rows = self.conn.execute("""
            SELECT * FROM system_logs
            WHERE task_id=? OR task_id IS NULL
            ORDER BY ts DESC, id DESC
            LIMIT ?
        """, (task_id, limit)).fetchall()
        return rows

    def fetch_stats_rows(self, task_id: int, start_ts: float, end_ts: float):
        """一次性取出区间内所有原始区间，供图表聚合使用。"""
        sessions = self.conn.execute("""
            SELECT process_id, start_ts, end_ts FROM sessions
            WHERE task_id=? AND start_ts < ? AND (end_ts IS NULL OR end_ts > ?)
        """, (task_id, end_ts, start_ts)).fetchall()

        fg_sessions = self.conn.execute("""
            SELECT process_id, start_ts, end_ts FROM fg_sessions
            WHERE task_id=? AND start_ts < ? AND (end_ts IS NULL OR end_ts > ?)
        """, (task_id, end_ts, start_ts)).fetchall()

        idle = self.conn.execute("""
            SELECT start_ts, end_ts FROM idle_intervals
            WHERE start_ts < ? AND end_ts > ?
        """, (end_ts, start_ts)).fetchall()
        return sessions, fg_sessions, idle


_icon_cache: Dict[Tuple[str, str], QIcon] = {}
_icon_provider = QFileIconProvider()


def process_icon(name: str, path: str = "") -> QIcon:
    key = (name or "", path or "")
    if key in _icon_cache:
        return _icon_cache[key]

    icon = None
    if path and os.path.exists(path):
        try:
            info = QFileInfo(path)
            if info.exists():
                icon = _icon_provider.icon(info)
        except Exception:
            icon = None

    if icon is None or icon.isNull():
        pix = QPixmap(64, 64)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        h = int(hashlib.md5((name or "?").encode("utf-8", "ignore")).hexdigest()[:6], 16)
        color = QColor.fromHsv(h % 360, 150, 210)
        p.setBrush(color)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, 60, 60)
        p.setPen(Qt.GlobalColor.white)
        f = QFont("Microsoft YaHei", 26)
        f.setBold(True)
        p.setFont(f)
        letter = (name or "?").strip()[:1].upper() or "?"
        p.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, letter)
        p.end()
        icon = QIcon(pix)

    _icon_cache[key] = icon
    return icon

def resolve_shortcut_or_exe(path: str) -> str:
    """解析 .exe 或 .lnk，返回真实可执行文件路径；失败返回空字符串。"""
    path = os.path.abspath(path)
    if not os.path.exists(path):
        return ""
    if not path.lower().endswith(".lnk"):
        return path

    try:
        import subprocess
        escaped = path.replace("'", "''")
        ps = (
            "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
            "$s.TargetPath"
        ) % escaped
        kwargs = dict(
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=8,
        )
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive",
             "-ExecutionPolicy", "Bypass", "-Command", ps],
            **kwargs
        )
        target = (res.stdout or "").strip().strip('"')
        if target and os.path.exists(target):
            return target
    except Exception:
        pass
    return ""


class ElideDelegate(QStyledItemDelegate):
    """任意字符处截断显示省略号；直接读取 DecorationRole 绘制图标。"""
    ICON_SIZE = 22

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)

        text = opt.text or ""
        opt.text = ""
        opt.icon = QIcon()

        if opt.state & QStyle.StateFlag.State_MouseOver and not (opt.state & QStyle.StateFlag.State_Selected):
            painter.fillRect(opt.rect, QColor(theme()["tab_hover"]))

        style = opt.widget.style() if opt.widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        rect = opt.rect
        x = rect.left() + 8

        icon = index.data(Qt.ItemDataRole.DecorationRole)
        pix = QPixmap()
        if isinstance(icon, QIcon) and not icon.isNull():
            pix = icon.pixmap(QSize(self.ICON_SIZE, self.ICON_SIZE))
        elif isinstance(icon, QPixmap) and not icon.isNull():
            pix = icon.scaled(
                self.ICON_SIZE, self.ICON_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

        if not pix.isNull():
            y = rect.top() + (rect.height() - pix.height()) // 2
            painter.drawPixmap(x, y, pix)
            x += pix.width() + 8

        avail = rect.right() - 8 - x
        fm = painter.fontMetrics()
        if avail > 0:
            ell = "…"
            ell_w = fm.horizontalAdvance(ell)
            if fm.horizontalAdvance(text) <= avail:
                elided = text
            else:
                res = ""
                for ch in text:
                    if fm.horizontalAdvance(res + ch) + ell_w > avail:
                        break
                    res += ch
                elided = res + ell

            t = theme()
            if opt.state & QStyle.StateFlag.State_Selected:
                painter.setPen(QColor("#ffffff"))
            else:
                painter.setPen(QColor(t["text"]))

            painter.drawText(
                x, rect.top(), avail, rect.height(),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                elided
            )

        painter.restore()


class Tracker:
    def __init__(self, db: DB):
        self.db = db
        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.active: Dict[Tuple[int, int], int] = {}
        self.fg_active: Dict[Tuple[int, int], int] = {}
        self.active_names: Dict[Tuple[int, int], str] = {}
        self.fg_names: Dict[Tuple[int, int], str] = {}
        self.idle_start: Optional[float] = None

    def start(self):
        self.db.fix_orphan_sessions(now_ts())
        self.db.fix_orphan_fg_sessions(now_ts())
        self.db.add_log(None, "app_start", None, "程序启动")
        self.timer.start(2000)

    def stop(self):
        self.timer.stop()
        now = now_ts()
        for key, sid in list(self.active.items()):
            self.db.end_session(sid, now)

        self.active.clear()
        self.active_names.clear()
        for key, sid in list(self.fg_active.items()):
            self.db.end_fg_session(sid, now)

        self.fg_active.clear()
        self.fg_names.clear()
        if self.idle_start is not None:
            self.db.add_idle(self.idle_start, now)
            self.db.add_log(
                None, "idle_end", None,
                f"结束闲置（持续 {fmt_hms(max(0.0, now - self.idle_start))}）"
            )
            self.idle_start = None

        self.db.add_log(None, "app_stop", None, "程序退出")

    def tick(self):
        try:
            now = now_ts()
            procs = self.db.get_all_active_processes()
            running_names = set()
            running_paths = set()
            for p in psutil.process_iter(["name", "exe"]):
                try:
                    name = p.info.get("name") or ""
                    if name:
                        running_names.add(norm_proc_name(name))
                    exe = p.info.get("exe") or ""
                    if exe:
                        running_paths.add(os.path.normcase(exe).lower())
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue

            active_keys = set()
            for proc in procs:
                key = (proc["task_id"], proc["id"])
                if proc["match_type"] == "path":
                    target = os.path.normcase(proc["path"] or "").lower()
                    matched = bool(target) and target in running_paths
                else:
                    target = norm_proc_name(proc["name"] or "")
                    matched = bool(target) and target in running_names
                if matched:
                    active_keys.add(key)
                    if key not in self.active:
                        sid = self.db.create_session(proc["task_id"], proc["id"], now)
                        self.active[key] = sid
                        pname = display_proc_name(proc["name"])
                        self.active_names[key] = pname
                        self.db.add_log(
                            proc["task_id"], "process_start", proc["id"],
                            f"进程 {pname} 打开"
                        )
                    else:
                        self.db.update_session_end(self.active[key], now)

            for key, sid in list(self.active.items()):
                if key not in active_keys:
                    self.db.end_session(sid, now)
                    del self.active[key]
                    pname = self.active_names.pop(key, "")
                    self.db.add_log(
                        key[0], "process_end", key[1],
                        f"进程 {pname} 关闭" if pname else "进程关闭"
                    )

            # 前台窗口时间统计
            fg_name, fg_exe = get_foreground_process()
            fg_name_norm = norm_proc_name(fg_name) if fg_name else ""
            fg_exe_norm = os.path.normcase(fg_exe or "").lower()

            fg_active_keys = set()
            if fg_name_norm or fg_exe_norm:
                for proc in procs:
                    key = (proc["task_id"], proc["id"])
                    if key not in active_keys:
                        continue
                    if proc["match_type"] == "path":
                        target = os.path.normcase(proc["path"] or "").lower()
                        matched_fg = bool(target) and target == fg_exe_norm
                    else:
                        target = norm_proc_name(proc["name"] or "")
                        matched_fg = bool(target) and target == fg_name_norm
                    if matched_fg:
                        fg_active_keys.add(key)

            for key in fg_active_keys:
                if key not in self.fg_active:
                    sid = self.db.create_fg_session(key[0], key[1], now)
                    self.fg_active[key] = sid
                    pname = self.active_names.get(key, "")
                    if not pname:
                        p = next((x for x in procs if (x["task_id"], x["id"]) == key), None)
                        pname = display_proc_name(p["name"]) if p else ""
                    self.fg_names[key] = pname
                    self.db.add_log(
                        key[0], "fg_start", key[1],
                        f"进程 {pname} 进入前台" if pname else "进程进入前台"
                    )
                else:
                    self.db.update_fg_session_end(self.fg_active[key], now)

            for key, sid in list(self.fg_active.items()):
                if key not in fg_active_keys:
                    self.db.end_fg_session(sid, now)
                    del self.fg_active[key]
                    pname = self.fg_names.pop(key, "")
                    self.db.add_log(
                        key[0], "fg_end", key[1],
                        f"进程 {pname} 离开前台" if pname else "进程离开前台"
                    )

            threshold = int(self.db.get_setting("idle_threshold_min", "5")) * 60
            last = get_last_input_time()
            idle_elapsed = now - last
            if idle_elapsed >= threshold:
                if self.idle_start is None:
                    self.idle_start = last + threshold
                    self.db.add_log(
                        None, "idle_start", None,
                        f"进入闲置（{threshold // 60} 分钟无操作）"
                    )
            else:
                if self.idle_start is not None:
                    self.db.add_idle(self.idle_start, now)
                    idle_duration = max(0.0, now - self.idle_start)
                    self.idle_start = None
                    self.db.add_log(
                        None, "idle_end", None,
                        f"结束闲置（持续 {fmt_hms(idle_duration)}）"
                    )
        except Exception:
            pass


class ProcessSelectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加追踪进程")
        self.resize(860, 580)
        self.result_data = None

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索正在运行的进程名或路径...")
        top.addWidget(QLabel("搜索："))
        top.addWidget(self.search, 1)

        th = theme()
        self.file_btn = QPushButton(ic("mdi.file", "#ffffff"), "从文件选择...")
        self.file_btn.setIconSize(QSize(16, 16))
        self.file_btn.setStyleSheet(f"""
            QPushButton {{
                background: {th['accent']};
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {th['accent_hover']}; }}
        """)
        self.file_btn.clicked.connect(self.choose_file)
        top.addWidget(self.file_btn)
        layout.addLayout(top)

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["进程名", "地址"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.table.setIconSize(QSize(22, 22))
        self.table.setItemDelegate(ElideDelegate(self.table))

        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 280)
        self.table.setSortingEnabled(True)
        header.setSortIndicatorShown(True)
        header.setSortIndicator(0, Qt.SortOrder.AscendingOrder)
        layout.addWidget(self.table)

        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如 blender")
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("按路径匹配时填写完整可执行文件路径，可留空")
        form.addRow("进程名：", self.name_edit)
        form.addRow("进程路径：", self.path_edit)

        match_widget = QWidget()
        ml = QHBoxLayout(match_widget)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(12)
        self.radio_name = QRadioButton("按进程名（不区分大小写）")
        self.radio_path = QRadioButton("按完整路径")
        self.radio_name.setChecked(True)
        self.match_group = QButtonGroup(self)
        self.match_group.addButton(self.radio_name, 0)
        self.match_group.addButton(self.radio_path, 1)
        ml.addWidget(self.radio_name)
        ml.addWidget(self.radio_path)
        ml.addStretch()
        form.addRow("匹配方式：", match_widget)
        layout.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        localize_dialog_buttons(btns)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.items = []
        self.load_processes()
        self.search.textChanged.connect(self.filter_list)
        self.table.itemSelectionChanged.connect(self.on_select)

    def choose_file(self):
        start_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(start_dir):
            start_dir = os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择可执行文件或快捷方式",
            start_dir,
            "可执行文件或快捷方式 (*.exe *.lnk);;可执行文件 (*.exe);;快捷方式 (*.lnk);;所有文件 (*)"
        )
        if not path:
            return

        target = resolve_shortcut_or_exe(path)
        if not target:
            if path.lower().endswith(".lnk"):
                show_message(
                    self, "提示",
                    "无法解析该快捷方式的目标路径，请直接选择目标 .exe 文件。",
                    QMessageBox.Icon.Warning
                )
            else:
                show_message(self, "提示", "所选文件不存在或无法读取。", QMessageBox.Icon.Warning)
            return

        if not target.lower().endswith(".exe"):
            show_message(
                self, "提示",
                f"目标不是 .exe 可执行文件：\n{target}",
                QMessageBox.Icon.Warning
            )
            return

        name = display_proc_name(os.path.basename(target))
        self.name_edit.setText(name)
        self.path_edit.setText(target)
        self.radio_path.setChecked(True)

        # 如果该 exe 当前正在运行，在表格中选中对应行方便确认
        norm = os.path.normcase(target).lower()
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if not item:
                continue
            data = item.data(Qt.ItemDataRole.UserRole)
            if data and os.path.normcase(data[1] or "").lower() == norm:
                self.table.selectRow(row)
                break

    def load_processes(self):
        seen = set()
        arr = []
        for p in psutil.process_iter(["name", "exe"]):
            try:
                name = p.info.get("name") or ""
                exe = p.info.get("exe") or ""
                if not name:
                    continue
                key = (name.lower(), os.path.normcase(exe).lower())
                if key in seen:
                    continue
                seen.add(key)
                arr.append((name, exe))
            except Exception:
                continue
        arr.sort(key=lambda x: x[0].lower())
        self.items = arr
        self.filter_list("")

    def filter_list(self, text: str = ""):
        text = (text or "").strip().lower()
        header = self.table.horizontalHeader()
        sort_col = header.sortIndicatorSection()
        sort_order = header.sortIndicatorOrder()

        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for name, exe in self.items:
            disp = display_proc_name(name)
            if (text
                    and text not in disp.lower()
                    and text not in name.lower()
                    and text not in (exe or "").lower()):
                continue
            row = self.table.rowCount()
            self.table.insertRow(row)
            item0 = QTableWidgetItem(disp)
            item0.setIcon(process_icon(name, exe))
            item0.setData(Qt.ItemDataRole.UserRole, (name, exe))
            item1 = QTableWidgetItem(exe or "")
            self.table.setItem(row, 0, item0)
            self.table.setItem(row, 1, item1)
        self.table.setSortingEnabled(True)
        if sort_col >= 0:
            self.table.sortByColumn(sort_col, sort_order)

    def on_select(self):
        row = self.table.currentRow()
        if row < 0:
            return
        item = self.table.item(row, 0)
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        name, exe = data
        self.name_edit.setText(display_proc_name(name))
        self.path_edit.setText(exe or "")

    def accept(self):
        name = display_proc_name(self.name_edit.text())
        path = self.path_edit.text().strip()
        match_type = "name" if self.radio_name.isChecked() else "path"
        if not name:
            show_message(self, "提示", "进程名不能为空", QMessageBox.Icon.Warning)
            return
        if match_type == "path" and not path:
            show_message(self, "提示", "按路径匹配时必须填写进程路径", QMessageBox.Icon.Warning)
            return
        self.result_data = (name, match_type, path)
        super().accept()


class TaskDialog(QDialog):
    def __init__(self, db: DB, task=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.task = task
        self.task_id = task["id"] if task else None
        self.processes: List[dict] = []
        self.setWindowTitle("修改任务" if task else "新建任务")
        self.resize(700, 520)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setText(task["name"] if task else "")
        self.name_edit.setPlaceholderText("任务名称")
        form.addRow("任务名称：", self.name_edit)
        layout.addLayout(form)

        layout.addWidget(QLabel("追踪进程："))
        self.listw = QListWidget()
        self.listw.setIconSize(QSize(20, 20))
        self.listw.setSpacing(3)
        layout.addWidget(self.listw)

        row = QHBoxLayout()
        th = theme()
        self.add_btn = QPushButton(ic("mdi.plus", "#ffffff"), "添加进程")
        self.del_btn = QPushButton(ic("mdi.delete", "#ffffff"), "删除选中进程")
        self.add_btn.setStyleSheet(f"""
            QPushButton{{background:{th['accent']};color:white;border:none;border-radius:6px;padding:5px 10px;}}
            QPushButton:hover{{background:{th['accent_hover']};}}
        """)
        self.del_btn.setStyleSheet(f"""
            QPushButton{{background:{th['danger_btn']};color:white;border:none;border-radius:6px;padding:5px 10px;}}
            QPushButton:hover{{background:{th['danger_btn_hover']};}}
        """)
        row.addWidget(self.add_btn)
        row.addWidget(self.del_btn)
        row.addStretch()
        layout.addLayout(row)

        self.add_btn.clicked.connect(self.add_process)
        self.del_btn.clicked.connect(self.del_process)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        localize_dialog_buttons(btns)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        if task:
            for r in self.db.get_processes(self.task_id, include_deleted=True):
                self.processes.append({
                    "id": r["id"],
                    "name": r["name"],
                    "match_type": r["match_type"],
                    "path": r["path"] or "",
                    "deleted": bool(r["deleted"])
                })
        self.refresh_list()

    def refresh_list(self):
        self.listw.clear()
        for i, p in enumerate(self.processes):
            if p["deleted"]:
                continue
            mt = "按名称" if p["match_type"] == "name" else "按路径"
            text = f"{display_proc_name(p['name'])}  [{mt}]"
            item = QListWidgetItem(text)
            item.setIcon(process_icon(p["name"], p["path"]))
            item.setData(Qt.ItemDataRole.UserRole, i)
            if p["path"]:
                item.setToolTip(f"匹配路径：{p['path']}")
            self.listw.addItem(item)

    def add_process(self):
        dlg = ProcessSelectDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        name, match_type, path = dlg.result_data
        name = display_proc_name(name)

        for p in self.processes:
            same_name = norm_proc_name(p["name"]) == norm_proc_name(name)
            same_type = p["match_type"] == match_type
            same_path = (
                    os.path.normcase(p["path"] or "").lower()
                    == os.path.normcase(path or "").lower()
            )
            if same_name and same_type and (match_type == "name" or same_path):
                if p["deleted"]:
                    p["deleted"] = False
                    self.refresh_list()
                    return
                show_message(self, "提示", "该进程已在追踪列表中")
                return

        self.processes.append({
            "id": None,
            "name": name,
            "match_type": match_type,
            "path": path,
            "deleted": False
        })
        self.refresh_list()

    def del_process(self):
        item = self.listw.currentItem()
        if not item:
            show_message(self, "提示", "请先选择要删除的进程")
            return
        idx = item.data(Qt.ItemDataRole.UserRole)
        p = self.processes[idx]
        if not confirm(self, "删除追踪进程", f"确定删除追踪进程“{p['name']}”吗？\n历史数据会保留，可再次添加恢复。"):
            return
        p["deleted"] = True
        self.refresh_list()

    def accept(self):
        name = self.name_edit.text().strip()
        if not name:
            show_message(self, "提示", "任务名称不能为空", QMessageBox.Icon.Warning)
            return
        if self.task_id is None:
            self.task_id = self.db.create_task(name)
        else:
            self.db.update_task_name(self.task_id, name)
        for p in self.processes:
            if p["id"] is None:
                if not p["deleted"]:
                    self.db.add_process(self.task_id, p["name"], p["match_type"], p["path"])
            else:
                self.db.update_process_deleted(p["id"], 1 if p["deleted"] else 0)
        super().accept()


class MarkdownEditorDialog(QDialog):
    def __init__(self, title: str, initial: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(900, 650)
        layout = QVBoxLayout(self)

        split = QSplitter(Qt.Orientation.Horizontal)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("支持 Markdown 语法...")
        self.editor.setPlainText(initial or "")
        self.preview = QTextBrowser()
        self.preview.setOpenExternalLinks(True)
        self.preview.setMarkdown(initial or "")
        self.preview.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        split.addWidget(self.editor)
        split.addWidget(self.preview)
        split.setSizes([450, 450])
        layout.addWidget(split)

        self.editor.textChanged.connect(lambda: self.preview.setMarkdown(self.editor.toPlainText()))

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        localize_dialog_buttons(btns)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def text(self) -> str:
        return self.editor.toPlainText()


class ViewRecordDialog(QDialog):
    def __init__(self, title: str, content: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(850, 650)
        layout = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setMarkdown(content or "")
        browser.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        browser.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        layout.addWidget(browser)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        localize_dialog_buttons(btns)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)


class SettingsDialog(QDialog):
    def __init__(self, db: DB, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("设置")
        self.resize(600, 480)

        t = theme()
        self.setStyleSheet(f"""
            QDialog {{
                background: {t['bg']};
            }}
            QLabel {{
                font-size: 15px;
                color: {t['text']};
            }}
            QComboBox {{
                font-size: 15px;
                min-height: 38px;
                padding: 4px 30px 4px 10px;
            }}
            QCheckBox {{
                font-size: 15px;
                spacing: 10px;
            }}
            QCheckBox::indicator {{
                width: 20px;
                height: 20px;
            }}
            QPushButton {{
                font-size: 15px;
                min-height: 38px;
                padding: 6px 18px;
                min-width: 86px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(16)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.idle_spin = QSpinBox()
        self.idle_spin.setRange(1, 120)
        self.idle_spin.setSuffix(" 分钟")
        self.idle_spin.setValue(int(self.db.get_setting("idle_threshold_min", "5")))
        self.idle_spin.setMinimumHeight(40)
        self.idle_spin.setStyleSheet("QSpinBox{font-size:15px;}")
        form.addRow("闲置判定阈值：", self.idle_spin)

        self.close_combo = QComboBox()
        self.close_combo.addItem("每次询问", "ask")
        self.close_combo.addItem("最小化到托盘", "tray")
        self.close_combo.addItem("直接退出", "quit")
        val = self.db.get_setting("close_behavior", "ask")
        idx = self.close_combo.findData(val)
        if idx >= 0:
            self.close_combo.setCurrentIndex(idx)
        self.close_combo.setMinimumHeight(40)
        form.addRow("关闭主窗口时：", self.close_combo)

        self.week_combo = QComboBox()
        self.week_combo.addItem("周一为一周开始", "mon")
        self.week_combo.addItem("周日为一周开始", "sun")
        idx = self.week_combo.findData(self.db.get_setting("week_start", "mon"))
        if idx >= 0:
            self.week_combo.setCurrentIndex(idx)
        self.week_combo.setMinimumHeight(40)
        form.addRow("每周开始日：", self.week_combo)

        self.scroll_spin = QSpinBox()
        self.scroll_spin.setRange(1, 60)
        self.scroll_spin.setSuffix(" 秒")
        self.scroll_spin.setValue(
            max(1, min(60, int(self.db.get_setting("card_scroll_interval", "3") or 3)))
        )
        self.scroll_spin.setMinimumHeight(40)
        self.scroll_spin.setStyleSheet("QSpinBox{font-size:15px;}")
        form.addRow("卡片自动滚动间隔：", self.scroll_spin)

        self.prorate_cb = QCheckBox("平均时长按任务实际存在时段折算")
        self.prorate_cb.setChecked(self.db.get_setting("avg_prorate", "1") == "1")
        self.prorate_cb.setMinimumHeight(32)
        form.addRow("", self.prorate_cb)

        self.autostart_cb = QCheckBox("开机自启动")
        self.autostart_cb.setChecked(self.db.get_setting("autostart", "0") == "1")
        self.autostart_cb.setMinimumHeight(32)
        form.addRow("", self.autostart_cb)

        layout.addLayout(form)
        layout.addStretch(1)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        localize_dialog_buttons(btns)
        for b in btns.buttons():
            b.setMinimumHeight(40)
            b.setMinimumWidth(92)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def accept(self):
        self.db.set_setting("idle_threshold_min", str(self.idle_spin.value()))
        self.db.set_setting("close_behavior", self.close_combo.currentData())
        enabled = self.autostart_cb.isChecked()
        self.db.set_setting("autostart", "1" if enabled else "0")
        set_autostart(enabled)

        self.db.set_setting("week_start", self.week_combo.currentData())
        self.db.set_setting("card_scroll_interval", str(self.scroll_spin.value()))
        self.db.set_setting("avg_prorate", "1" if self.prorate_cb.isChecked() else "0")
        super().accept()

class TodoRowWidget(QWidget):
    CONTROL_SIZE = 34

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background:transparent;")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(0, 4, 0, 4)
        self.row.setSpacing(8)

        self._controls = []
        self._text_widgets = []
        self._content_label = None
        self._last_multi = None

    def finalize(self):
        QTimer.singleShot(0, self.adjust_alignment)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.adjust_alignment()

    def adjust_alignment(self):
        if self._content_label is None:
            return
        fm = self._content_label.fontMetrics()
        single_h = fm.height()
        w = self._content_label.width()
        need_h = self._content_label.heightForWidth(w) if w > 0 else single_h
        is_multi = (
            self._content_label.height() > single_h + 6
            or need_h > single_h + 6
        )

        if is_multi == self._last_multi:
            return
        self._last_multi = is_multi

        size = self.CONTROL_SIZE
        if is_multi:
            for wgt in self._controls:
                self.row.setAlignment(wgt, Qt.AlignmentFlag.AlignTop)
            offset = max(0, (size - single_h) // 2)
            for wgt in self._text_widgets:
                wgt.setContentsMargins(0, offset, 0, 0)
        else:
            for wgt in self._controls:
                self.row.setAlignment(wgt, Qt.AlignmentFlag.AlignVCenter)
            for wgt in self._text_widgets:
                wgt.setContentsMargins(0, 0, 0, 0)

class LogWidget(QFrame):
    def __init__(self, db: DB, task_id: int, parent=None):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        self.setObjectName("panel")

        t = theme()
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        self.title_lbl = QLabel("系统日志")
        self.title_lbl.setStyleSheet(
            f"font-weight:bold; font-size:15px; border:none; color:{t['text_strong']};"
        )
        root.addWidget(self.title_lbl)

        self.proc_scroll = QScrollArea()
        self.proc_scroll.setWidgetResizable(True)
        self.proc_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.proc_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.proc_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.proc_scroll.setFixedHeight(46)
        self.proc_scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")

        self.proc_widget = QWidget()
        self.proc_widget.setStyleSheet("background:transparent;")
        self.proc_layout = QHBoxLayout(self.proc_widget)
        self.proc_layout.setContentsMargins(2, 0, 2, 0)
        self.proc_layout.setSpacing(8)
        self.proc_scroll.setWidget(self.proc_widget)
        root.addWidget(self.proc_scroll)

        self.list = QListWidget()
        self.list.setStyleSheet(f"""
            QListWidget {{
                background: transparent;
                border: none;
                color: {t['text']};
            }}
            QListWidget::item {{
                padding: 3px 0;
            }}
            QListWidget::item:hover {{
                background: {t['tab_hover']};
            }}
            QListWidget::item:selected {{
                background: {t['accent']};
                color: #ffffff;
            }}
        """)
        self.list.setWordWrap(True)
        self.list.setIconSize(QSize(18, 18))
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(self.list, 1)

        self._last_sig = None
        self._last_proc_sig = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._auto_refresh)
        self.timer.start(3000)

        self.refresh_proc_list()
        self.refresh()

    def _auto_refresh(self):
        if self.isVisible():
            self.refresh_proc_list()
            self.refresh()

    def refresh_proc_list(self):
        procs = list(self.db.get_processes(self.task_id, include_deleted=False))
        sig = [(p["id"], p["name"], p["path"]) for p in procs]
        if sig == self._last_proc_sig:
            return
        self._last_proc_sig = sig

        while self.proc_layout.count():
            item = self.proc_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        t = theme()
        if not procs:
            lbl = QLabel("暂无追踪进程")
            lbl.setStyleSheet(f"color:{t['text_muted']}; border:none;")
            self.proc_layout.addWidget(lbl)
            self.proc_layout.addStretch()
            return

        for p in procs:
            box = QFrame()
            box.setStyleSheet(f"""
                QFrame {{
                    background: {t['log_proc_bg']};
                    border: 1px solid {t['log_proc_border']};
                    border-radius: 12px;
                }}
            """)
            h = QHBoxLayout(box)
            h.setContentsMargins(6, 2, 8, 2)
            h.setSpacing(4)

            icon_lbl = QLabel()
            icon_lbl.setFixedSize(20, 20)
            icon_lbl.setPixmap(process_icon(p["name"], p["path"]).pixmap(18, 18))
            icon_lbl.setStyleSheet("border:none; background:transparent;")
            h.addWidget(icon_lbl)

            name_lbl = QLabel(display_proc_name(p["name"]))
            name_lbl.setStyleSheet(
                f"color:{t['text']}; border:none; background:transparent; font-weight:600;"
            )
            h.addWidget(name_lbl)
            self.proc_layout.addWidget(box)

        self.proc_layout.addStretch()
        self.proc_widget.adjustSize()
        self.proc_widget.updateGeometry()

    def refresh(self):
        rows = self.db.get_logs(self.task_id, 200)
        sig = [(r["id"], r["ts"], r["event_type"], r["process_id"], r["detail"]) for r in rows]
        if sig == self._last_sig:
            return
        self._last_sig = sig

        procs = {p["id"]: p for p in self.db.get_processes(self.task_id, include_deleted=True)}
        t = theme()
        self.list.clear()

        for r in rows:
            dt = datetime.fromtimestamp(r["ts"]).strftime("%m-%d %H:%M:%S")
            et = r["event_type"]
            if et == "process_start":
                icon_char = "▶"
            elif et == "process_end":
                icon_char = "■"
            elif et == "fg_start":
                icon_char = "↑"
            elif et == "fg_end":
                icon_char = "↓"
            elif et == "idle_start":
                icon_char = "⏸"
            elif et == "idle_end":
                icon_char = "▶"
            elif et == "app_start":
                icon_char = "⏻"
            elif et == "app_stop":
                icon_char = "⏻"
            else:
                icon_char = "•"

            text = f"[{dt}] {icon_char} {r['detail']}"
            item = QListWidgetItem(text)
            item.setToolTip(text)

            pid = r["process_id"]
            p = procs.get(pid) if pid is not None else None
            if p is not None:
                item.setIcon(process_icon(p["name"], p["path"]))
            else:
                item.setIcon(ic("mdi.dots-horizontal", t["text_muted"]))

            if et in ("process_start", "fg_start", "app_start"):
                item.setForeground(QColor(t["success"]))
            elif et in ("process_end", "fg_end", "app_stop"):
                item.setForeground(QColor(t["danger"]))
            elif et in ("idle_start", "idle_end"):
                item.setForeground(QColor(t["warning"]))
            else:
                item.setForeground(QColor(t["text"]))

            self.list.addItem(item)

    def apply_theme(self):
        t = theme()
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; "
            f"border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )
        self.title_lbl.setStyleSheet(
            f"font-weight:bold; font-size:15px; border:none; color:{t['text_strong']};"
        )
        self.list.setStyleSheet(f"""
            QListWidget {{
                background: transparent;
                border: none;
                color: {t['text']};
            }}
            QListWidget::item {{
                padding: 3px 0;
            }}
            QListWidget::item:hover {{
                background: {t['tab_hover']};
            }}
            QListWidget::item:selected {{
                background: {t['accent']};
                color: #ffffff;
            }}
        """)
        self._last_proc_sig = None
        self.refresh_proc_list()
        self._last_sig = None
        self.refresh()


class TodoWidget(QFrame):
    def __init__(self, db: DB, task_id: int, parent=None):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        t = theme()
        self.setObjectName("panel")
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; "
            f"border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")

        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background:transparent;")
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_layout.setSpacing(4)
        self.scroll_layout.addStretch()

        self.unfinished_toggle = QToolButton()
        self.unfinished_toggle.setText("未完成待办  ▼")
        self.unfinished_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.unfinished_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.unfinished_toggle.clicked.connect(self.toggle_unfinished)
        self.scroll_layout.insertWidget(0, self.unfinished_toggle)

        self.unfinished_container = QWidget()
        self.unfinished_container.setStyleSheet("background:transparent;")
        self.unfinished_layout = QVBoxLayout(self.unfinished_container)
        self.unfinished_layout.setContentsMargins(8, 0, 8, 0)
        self.unfinished_layout.setSpacing(6)
        self.scroll_layout.insertWidget(1, self.unfinished_container)

        self.completed_toggle = QToolButton()
        self.completed_toggle.setText("已完成待办  ▶")
        self.completed_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.completed_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.completed_toggle.clicked.connect(self.toggle_completed)
        self.scroll_layout.insertWidget(2, self.completed_toggle)

        self.completed_container = QWidget()
        self.completed_container.setStyleSheet("background:transparent;")
        self.completed_layout = QVBoxLayout(self.completed_container)
        self.completed_layout.setContentsMargins(8, 0, 8, 0)
        self.completed_layout.setSpacing(6)
        self.completed_container.setVisible(False)
        self.scroll_layout.insertWidget(3, self.completed_container)

        self.scroll.setWidget(self.scroll_content)
        root.addWidget(self.scroll, 1)

        bottom = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("输入待办事项...")
        self.submit_btn = QPushButton(ic("mdi.plus", "#ffffff", "#9ca3af"), "提交")
        self.submit_imp_btn = QPushButton(ic("mdi.star", "#ffffff", "#9ca3af"), "提交为重点")
        self.submit_btn.setIconSize(QSize(16, 16))
        self.submit_imp_btn.setIconSize(QSize(16, 16))

        self.submit_btn.setStyleSheet(f"""
            QPushButton {{
                background: {t['accent']};
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {t['accent_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
        """)
        self.submit_imp_btn.setStyleSheet(f"""
            QPushButton {{
                background: {t['imp_btn_bg']};
                color: {t['imp_btn_text']};
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {t['imp_btn_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
        """)
        bottom.addWidget(self.input, 1)
        bottom.addWidget(self.submit_btn)
        bottom.addWidget(self.submit_imp_btn)
        root.addLayout(bottom)

        self.input.textChanged.connect(self.update_submit_state)
        self.submit_btn.clicked.connect(lambda: self.submit(False))
        self.submit_imp_btn.clicked.connect(lambda: self.submit(True))
        self.update_submit_state()
        self.refresh()

    def update_submit_state(self):
        ok = bool(self.input.text().strip())
        self.submit_btn.setEnabled(ok)
        self.submit_imp_btn.setEnabled(ok)

    def toggle_unfinished(self):
        vis = not self.unfinished_container.isVisible()
        self.unfinished_container.setVisible(vis)
        self.unfinished_toggle.setText("未完成待办  " + ("▼" if vis else "▶"))

    def toggle_completed(self):
        vis = not self.completed_container.isVisible()
        self.completed_container.setVisible(vis)
        self.completed_toggle.setText("已完成待办  " + ("▼" if vis else "▶"))

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def refresh(self):
        t = theme()
        self.clear_layout(self.unfinished_layout)
        self.clear_layout(self.completed_layout)

        todos = list(self.db.get_todos(self.task_id))
        unfinished = [todo for todo in todos if not todo["done"]]
        completed = [todo for todo in todos if todo["done"]]
        unfinished.sort(key=lambda todo: (0 if todo["important"] else 1, todo["created_at"], todo["id"]))
        completed.sort(key=lambda todo: (todo["created_at"], todo["id"]))

        for todo in unfinished:
            self.unfinished_layout.addWidget(self.make_item(todo, False))
        for todo in completed:
            self.completed_layout.addWidget(self.make_item(todo, True))

        if not unfinished:
            lbl = QLabel("暂无未完成待办")
            lbl.setStyleSheet(f"color:{t['text_muted']};")
            self.unfinished_layout.addWidget(lbl)
        if not completed:
            lbl = QLabel("暂无已完成待办")
            lbl.setStyleSheet(f"color:{t['text_muted']};")
            self.completed_layout.addWidget(lbl)

        self.scroll_content.adjustSize()
        self.scroll_content.updateGeometry()

    def make_check_button(self, checked: bool) -> QPushButton:
        t = theme()
        cb = QPushButton()
        cb.setCheckable(True)
        cb.setChecked(checked)
        cb.setFixedSize(TodoRowWidget.CONTROL_SIZE, TodoRowWidget.CONTROL_SIZE)
        cb.setIconSize(QSize(24, 24))
        cb.setCursor(Qt.CursorShape.PointingHandCursor)
        cb.setStyleSheet(f"""
            QPushButton {{
                border: 3px solid {t['accent']};
                border-radius: 8px;
                background: {t['input_bg']};
                padding: 0;
            }}
            QPushButton:hover {{ border-color: {t['accent_hover']}; }}
            QPushButton:checked {{
                background: {t['accent']};
                border-color: {t['accent']};
            }}
        """)

        def update_icon(state: bool):
            if state:
                cb.setIcon(ic("mdi.check-bold", "#ffffff"))
            else:
                cb.setIcon(QIcon())

        update_icon(checked)
        cb.toggled.connect(update_icon)
        return cb

    def make_star_widget(self, important: bool, done: bool, todo_id: int):
        t = theme()
        icon_name = "mdi.star" if important else "mdi.star-outline"
        color = "#f5a623"
        size = TodoRowWidget.CONTROL_SIZE
        icon_size = QSize(30, 30)

        if done:
            lbl = QLabel()
            lbl.setFixedSize(size, size)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setPixmap(ic(icon_name, color).pixmap(30, 30))
            lbl.setStyleSheet("border:none;background:transparent;")
            return lbl

        btn = QPushButton()
        btn.setFixedSize(size, size)
        btn.setIcon(ic(icon_name, color))
        btn.setIconSize(icon_size)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton{{border:none;background:transparent;padding:0;}}
            QPushButton:hover{{background:{t['accent_light']};border-radius:8px;}}
        """)
        btn.clicked.connect(
            lambda checked=False, tid=todo_id, imp=important:
            self.toggle_important(tid, imp)
        )
        return btn

    def make_item(self, todo, done: bool):
        t = theme()
        w = TodoRowWidget()
        row = w.row
        size = TodoRowWidget.CONTROL_SIZE

        cb = self.make_check_button(done)
        cb.toggled.connect(
            lambda checked, tid=todo["id"]: self.todo_checked(tid, checked)
        )
        row.addWidget(cb)
        w._controls.append(cb)

        star = self.make_star_widget(bool(todo["important"]), done, todo["id"])
        row.addWidget(star)
        w._controls.append(star)

        content = QLabel(make_wrap_text(todo["content"]))
        content.setWordWrap(True)
        content.setMinimumWidth(0)
        content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        content.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if done:
            f = content.font()
            f.setStrikeOut(True)
            content.setFont(f)
            content.setStyleSheet(f"color:{t['text_soft']};background:transparent;")
        else:
            content.setStyleSheet(f"color:{t['text']};background:transparent;")
        row.addWidget(content, 1)
        w._content_label = content
        w._text_widgets.append(content)

        if done:
            ct = todo["completed_at"] or todo["created_at"]
            dur = fmt_dhms(ct - todo["created_at"])
            dur_lbl = QLabel(f"[{dur}]")
            dur_lbl.setStyleSheet(f"color:{t['text_muted']};background:transparent;")
            dur_lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            dur_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(dur_lbl)
            w._text_widgets.append(dur_lbl)

            date_lbl = QLabel(f"{fmt_date(todo['created_at'])} - {fmt_date(ct)}")
            date_lbl.setStyleSheet(f"color:{t['text_soft']};background:transparent;")
            date_lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            date_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(date_lbl)
            w._text_widgets.append(date_lbl)
        else:
            date_lbl = QLabel(fmt_date(todo["created_at"]))
            date_lbl.setStyleSheet(f"color:{t['text_soft']};background:transparent;")
            date_lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            date_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(date_lbl)
            w._text_widgets.append(date_lbl)

        del_btn = QPushButton()
        del_btn.setIcon(ic("mdi.delete", t["danger"]))
        del_btn.setIconSize(QSize(26, 26))
        del_btn.setFixedSize(size, size)
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.setToolTip("删除待办")
        del_btn.setStyleSheet(f"""
            QPushButton{{border:none;background:transparent;padding:0;}}
            QPushButton:hover{{background:{t['danger_bg']};border-radius:8px;}}
        """)
        del_btn.clicked.connect(
            lambda checked=False, tid=todo["id"], text=todo["content"]:
            self.delete_todo(tid, text)
        )
        row.addWidget(del_btn)
        w._controls.append(del_btn)

        w.finalize()
        return w

    def todo_checked(self, todo_id: int, checked: bool):
        self.db.toggle_todo_done(todo_id, checked)
        self.refresh()

    def toggle_important(self, todo_id: int, old_imp: bool):
        self.db.toggle_todo_important(todo_id, not old_imp)
        self.refresh()

    def delete_todo(self, todo_id: int, content: str):
        if not confirm(self, "删除待办", f"确定删除待办“{content}”吗？"):
            return
        self.db.delete_todo(todo_id)
        self.refresh()

    def submit(self, important: bool):
        text = self.input.text().strip()
        if not text:
            return
        self.db.add_todo(self.task_id, text, important)
        self.input.clear()
        self.refresh()

    def apply_theme(self):
        t = theme()
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; "
            f"border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )
        self.unfinished_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.completed_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.submit_btn.setStyleSheet(f"""
            QPushButton {{
                background: {t['accent']};
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {t['accent_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
        """)
        self.submit_imp_btn.setStyleSheet(f"""
            QPushButton {{
                background: {t['imp_btn_bg']};
                color: {t['imp_btn_text']};
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {t['imp_btn_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
        """)
        self.refresh()

class DualProgressBar(QWidget):
    def __init__(self, total_sec: float, fg_sec: float, parent=None):
        super().__init__(parent)
        self.total_sec = max(0.0, float(total_sec))
        self.fg_sec = max(0.0, min(float(fg_sec), self.total_sec))
        self.setFixedHeight(10)
        self.setMinimumWidth(40)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect()
        p.setPen(Qt.PenStyle.NoPen)

        p.setBrush(QColor(t["panel_border"]))
        p.drawRoundedRect(r, 5, 5)

        full_w = max(1, r.width())
        h = r.height()

        clip = QPainterPath()
        clip.addRoundedRect(QRectF(r), 5, 5)

        def draw_bar(sec: float, color: str):
            w = int(round(full_w * min(1.0, max(0.0, sec) / 86400.0)))
            if w <= 0:
                return
            p.save()
            p.setClipPath(clip)
            p.setBrush(QColor(color))
            p.drawRect(0, 0, w, h)
            p.restore()

        draw_bar(self.total_sec, t["accent"])
        draw_bar(self.fg_sec, t["chart_total"])
        p.end()


class DiaryWidget(QFrame):
    def __init__(self, db: DB, task_id: int, parent=None):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        self.setObjectName("panel")
        t = theme()
        self.setStyleSheet(f"""
            QFrame#panel {{ background: {t['panel']}; border: 1px solid {t['panel_border']}; border-radius: 8px; }}
            QTextBrowser {{ background: transparent; border: none; color: {t['text']}; }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.container = QWidget()
        self.container.setStyleSheet("background:transparent;")
        self.vbox = QVBoxLayout(self.container)
        self.vbox.setContentsMargins(12, 12, 12, 12)
        self.vbox.setSpacing(12)
        self.vbox.addStretch()
        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll)

        task = self.db.get_task(task_id)
        self.task_created_date = ts_to_date(task["created_at"]) if task else date.today()
        self.next_date = date.today()
        self.loaded_dates: List[date] = []
        self.day_widgets: Dict[date, QWidget] = {}

        self.scroll.verticalScrollBar().valueChanged.connect(self.on_scroll)
        self.load_more()

    def on_scroll(self, value):
        sb = self.scroll.verticalScrollBar()
        if value >= sb.maximum() - 20:
            self.load_more()

    def load_more(self):
        if self.next_date < self.task_created_date:
            return
        added = 0
        while added < 10 and self.next_date >= self.task_created_date:
            d = self.next_date
            w = self.build_day(d)
            self.day_widgets[d] = w
            self.vbox.insertWidget(self.vbox.count() - 1, w)
            self.loaded_dates.append(d)
            self.next_date -= timedelta(days=1)
            added += 1

    def refresh_loaded(self):
        while self.vbox.count():
            item = self.vbox.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.day_widgets = {}
        self.loaded_dates = []
        self.next_date = date.today()
        self.vbox.addStretch()
        self.load_more()

    def refresh_today(self):
        today = date.today()
        old = self.day_widgets.get(today)
        if old is None:
            return
        idx = self.vbox.indexOf(old)
        if idx < 0:
            return
        new = self.build_day(today)
        self.vbox.insertWidget(idx, new)
        self.day_widgets[today] = new
        old.deleteLater()

    def build_day(self, d: date):
        t = theme()
        frame = QFrame()
        frame.setStyleSheet(
            f"QFrame{{background: {t['card_bg']}; border: 1px solid {t['panel_border']}; border-radius: 8px;}}"
        )
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(6)

        title = QLabel(d.strftime("%Y年%m月%d日"))
        title.setStyleSheet(
            f"font-weight:bold; font-size:15px; color:{t['text_strong']}; border:none;"
        )
        lay.addWidget(title)

        start = day_start_ts(d)
        end = min(day_end_ts(d), now_ts()) if d == date.today() else day_end_ts(d)
        _, per, _, fg_per = self.db.stats_for_range(self.task_id, start, end)
        proc_map = {
            p["id"]: p
            for p in self.db.get_processes(self.task_id, include_deleted=False)
        }

        shown = 0
        for pid, dur in sorted(per.items(), key=lambda x: -x[1]):
            if dur <= 0.5:
                continue
            p = proc_map.get(pid)
            if not p:
                continue
            shown += 1
            fg_dur = fg_per.get(pid, 0.0)
            lay.addWidget(self.make_process_row(d, p, dur, fg_dur))

        if shown == 0:
            lbl = QLabel("当日无追踪进程运行记录")
            lbl.setStyleSheet(f"color:{t['text_muted']}; border:none;")
            lay.addWidget(lbl)

        return frame

    def make_process_row(self, d: date, proc, dur: float, fg_dur: float = 0.0):
        t = theme()
        box = QWidget()
        box.setStyleSheet("QWidget{border:none;background:transparent;}")
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 2, 0, 2)
        v.setSpacing(3)

        line = QHBoxLayout()
        line.setSpacing(6)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(process_icon(proc["name"], proc["path"]).pixmap(18, 18))
        icon_lbl.setStyleSheet("border:none;")
        line.addWidget(icon_lbl)

        name_lbl = QLabel(display_proc_name(proc["name"]))
        name_lbl.setStyleSheet(f"font-weight:bold; border:none; color:{t['text']};")
        line.addWidget(name_lbl)

        dur_lbl = QLabel(f"运行时长 {fmt_hms(dur)} ({fmt_hms(fg_dur)})")
        dur_lbl.setStyleSheet(f"color:{t['success']}; border:none;")
        line.addWidget(dur_lbl)

        def style_text_btn(btn: QPushButton, color: str, hover_color: str, hover_bg: str):
            btn.setFlat(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    border: none;
                    background: transparent;
                    color: {color};
                    padding: 2px 6px;
                    border-radius: 4px;
                }}
                QPushButton:hover {{
                    background: {hover_bg};
                    color: {hover_color};
                }}
                QPushButton:pressed {{
                    background: {hover_bg};
                }}
            """)

        ds = d.strftime("%Y-%m-%d")
        content = self.db.get_diary(self.task_id, proc["id"], ds)

        if content is None or content.strip() == "":
            alert = QLabel()
            alert.setPixmap(ic("mdi.alert-circle", t["danger"]).pixmap(18, 18))
            alert.setStyleSheet("border:none;")
            line.addWidget(alert)

            tip = QLabel("尚未记录，立即")
            tip.setStyleSheet(f"border:none; color:{t['text_muted']};")
            line.addWidget(tip)

            add_btn = QPushButton("添加记录")
            style_text_btn(add_btn, t["link"], t["accent_hover"], t["accent_light"])
            add_btn.setStyleSheet(add_btn.styleSheet() + """
                QPushButton { text-decoration: underline; }
            """)
            add_btn.setIcon(ic("mdi.plus-circle", t["link"]))
            add_btn.setIconSize(QSize(16, 16))
            add_btn.clicked.connect(
                lambda checked=False, p=proc, dd=ds, c=None:
                self.edit_record(p, dd, c)
            )
            line.addWidget(add_btn)
        else:
            view_btn = QPushButton("查看完整记录")
            style_text_btn(view_btn, t["link"], t["accent_hover"], t["accent_light"])
            view_btn.setIcon(ic("mdi.eye", t["link"]))
            view_btn.setIconSize(QSize(16, 16))
            view_btn.clicked.connect(
                lambda checked=False, c=content, title=f"{display_proc_name(proc['name'])} - {ds}":
                self.view_record(c, title)
            )
            line.addWidget(view_btn)

            edit_btn = QPushButton("修改记录")
            style_text_btn(edit_btn, t["link"], t["accent_hover"], t["accent_light"])
            edit_btn.setIcon(ic("mdi.pencil", t["link"]))
            edit_btn.setIconSize(QSize(16, 16))
            edit_btn.clicked.connect(
                lambda checked=False, p=proc, dd=ds, c=content:
                self.edit_record(p, dd, c)
            )
            line.addWidget(edit_btn)

            del_btn = QPushButton("删除记录")
            style_text_btn(del_btn, t["danger"], t["danger_hover"], t["danger_bg"])
            del_btn.setIcon(ic("mdi.delete", t["danger"]))
            del_btn.setIconSize(QSize(16, 16))
            del_btn.clicked.connect(
                lambda checked=False, p=proc, dd=ds:
                self.delete_record(p, dd)
            )
            line.addWidget(del_btn)

        line.addStretch()
        v.addLayout(line)

        bar = DualProgressBar(dur, fg_dur)
        v.addWidget(bar)

        if content and content.strip():
            md = QTextBrowser()
            md.setMarkdown(content)
            md.setOpenExternalLinks(True)
            md.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            md.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            md.setStyleSheet(
                f"QTextBrowser{{background:transparent;border:none;color:{t['text']};}}"
            )
            lines = max(1, content.count("\n") + 1)
            visible_lines = min(10, lines)
            h = visible_lines * 20 + 14
            md.setFixedHeight(h)
            v.addWidget(md)

        return box

    def view_record(self, content, title):
        dlg = ViewRecordDialog(title, content, self)
        dlg.exec()

    def edit_record(self, proc, date_str: str, content: Optional[str]):
        dlg = MarkdownEditorDialog(f"记录 - {proc['name']} - {date_str}", content or "", self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.db.set_diary(self.task_id, proc["id"], date_str, dlg.text())
            self.refresh_loaded()

    def delete_record(self, proc, date_str: str):
        if not confirm(self, "删除记录", f"确定删除 {proc['name']} 在 {date_str} 的记录吗？"):
            return
        self.db.delete_diary(self.task_id, proc["id"], date_str)
        self.refresh_loaded()

    def apply_theme(self):
        t = theme()
        self.setStyleSheet(f"""
            QFrame#panel {{ background: {t['panel']}; border: 1px solid {t['panel_border']}; border-radius: 8px; }}
            QTextBrowser {{ background: transparent; border: none; color: {t['text']}; }}
        """)
        for d in list(self.loaded_dates):
            old = self.day_widgets.get(d)
            if old is None:
                continue
            idx = self.vbox.indexOf(old)
            if idx < 0:
                continue
            self.vbox.removeWidget(old)
            new = self.build_day(d)
            self.vbox.insertWidget(idx, new)
            self.day_widgets[d] = new
            old.deleteLater()

def lighten_color(color, amount: float = 0.35):
    from matplotlib.colors import to_rgb
    r, g, b = to_rgb(color)
    return (
        min(1.0, r + (1.0 - r) * amount),
        min(1.0, g + (1.0 - g) * amount),
        min(1.0, b + (1.0 - b) * amount),
    )

def darken_color(color, amount: float = 0.35):
    from matplotlib.colors import to_rgb
    r, g, b = to_rgb(color)
    return (
        max(0.0, r * (1.0 - amount)),
        max(0.0, g * (1.0 - amount)),
        max(0.0, b * (1.0 - amount)),
    )

class LegendButton(QPushButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFlat(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(
            "QPushButton{border:none;background:transparent;padding:0;margin:0;}"
        )

    def sizeHint(self):
        if self.layout() is not None:
            s = self.layout().sizeHint()
            return QSize(s.width() + 6, max(36, s.height() + 4))
        return super().sizeHint()

    def minimumSizeHint(self):
        if self.layout() is not None:
            s = self.layout().minimumSize()
            return QSize(s.width() + 6, max(36, s.height() + 4))
        return super().minimumSizeHint()

class TaskPage(QWidget):
    def __init__(self, db: DB, task_id: int, main_window, parent=None):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        self.main_window = main_window

        self.chart_mode = "day"
        self.range_count = 30

        self._card_page_index = 0
        self._card_auto_scroll = True
        self._card_scroll_interval = 3
        self._stats_cache = None
        self._stats_cache_ts = 0.0

        self._chart_data = None
        self._hidden_series = set()
        self._chart_ax = None
        self._bar_records = []
        self._hover_index = -1
        self._hover_col = -1
        self._hover_rec = None
        self._col_highlight = None
        self._col_title_text = None
        self._hover_text = None
        self._legend_items: Dict[str, dict] = {}
        self._legend_proc_ids: List[int] = []
        self._last_sig = None

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        self.top_frame = QFrame()
        self.top_frame.setObjectName("topFrame")
        top_lay = QVBoxLayout(self.top_frame)
        top_lay.setContentsMargins(12, 12, 12, 8)
        top_lay.setSpacing(6)

        card_row = QHBoxLayout()
        cards_box = QHBoxLayout()
        cards_box.setSpacing(8)

        self.card1_title, self.card1_val, self.card1_comp, self.card1 = self.make_card("任务已运行")
        self.card2_title, self.card2_val, self.card2_comp, self.card2 = self.make_card("昨日运行时长")
        self.card3_title, self.card3_val, self.card3_comp, self.card3 = self.make_card("今日已运行")
        cards_box.addWidget(self.card1, 1)
        cards_box.addWidget(self.card2, 1)
        cards_box.addWidget(self.card3, 1)
        card_row.addLayout(cards_box, 1)

        dots_col = QVBoxLayout()
        dots_col.setContentsMargins(0, 0, 0, 0)
        dots_col.setSpacing(4)
        dots_col.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.lock_btn = QPushButton()
        self.lock_btn.setFixedSize(24, 24)
        self.lock_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lock_btn.setStyleSheet(
            "QPushButton{border:none;background:transparent;padding:0;}"
        )
        self.lock_btn.clicked.connect(self.toggle_card_scroll)
        dots_col.addWidget(self.lock_btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.dot_btns = []
        for i in range(4):
            btn = QPushButton()
            btn.setFixedSize(16, 16)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, idx=i: self.set_card_page(idx))
            self.dot_btns.append(btn)
            dots_col.addWidget(btn, alignment=Qt.AlignmentFlag.AlignHCenter)
        dots_col.addStretch()
        card_row.addLayout(dots_col)

        top_lay.addLayout(card_row)

        ctrl = QHBoxLayout()
        ctrl.addStretch()
        ctrl.addWidget(QLabel("图表范围："))

        self.range_combo = QComboBox()
        self.range_combo.addItems(["7天", "15天", "30天", "60天", "120天"])
        self.range_combo.setCurrentText("30天")
        self.range_combo.setMinimumWidth(110)
        self.range_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.range_combo.view().setMinimumWidth(120)
        self.range_combo.currentTextChanged.connect(self.on_range_changed)
        ctrl.addWidget(self.range_combo)

        self.chart_mode_group = QButtonGroup(self)
        self.chart_mode_group.setExclusive(True)
        self.chart_mode_btns = {}
        for text, mode in (("日数据", "day"), ("周数据", "week"), ("月数据", "month")):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, m=mode: self.set_chart_mode(m))
            self.chart_mode_group.addButton(btn)
            self.chart_mode_btns[mode] = btn
            ctrl.addWidget(btn)
        self.chart_mode_btns["day"].setChecked(True)

        top_lay.addLayout(ctrl)

        self.figure = Figure(figsize=(8, 2.8), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setMinimumHeight(230)
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)
        self.canvas.mpl_connect("axes_leave_event", self.on_leave_axes)
        self.canvas.mpl_connect("resize_event", self.on_canvas_resize)
        top_lay.addWidget(self.canvas)

        self.legend_scroll = QScrollArea()
        self.legend_scroll.setWidgetResizable(True)
        self.legend_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.legend_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.legend_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.legend_scroll.setFixedHeight(48)
        self.legend_scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")

        self.legend_widget = QWidget()
        self.legend_widget.setStyleSheet("background:transparent;")
        self.legend_layout = QHBoxLayout(self.legend_widget)
        self.legend_layout.setContentsMargins(8, 0, 8, 0)
        self.legend_layout.setSpacing(18)
        self.legend_scroll.setWidget(self.legend_widget)
        top_lay.addWidget(self.legend_scroll)

        root.addWidget(self.top_frame)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.log = LogWidget(db, task_id)
        self.todo = TodoWidget(db, task_id)
        self.diary = DiaryWidget(db, task_id)
        splitter.addWidget(self.log)
        splitter.addWidget(self.todo)
        splitter.addWidget(self.diary)
        splitter.setSizes([260, 480, 700])
        root.addWidget(splitter, 1)

        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(200)
        self._resize_timer.timeout.connect(self._redraw_after_resize)

        self._card_timer = QTimer(self)
        self._card_timer.timeout.connect(self._auto_scroll_cards)
        self._setup_card_timer()

        self.update_chart_mode_styles()
        self.update_dot_styles()
        self.update_lock_btn()

        if self._card_auto_scroll:
            self._card_timer.start()

        self.refresh_top(force=True)
        self.update_chart()

    def make_card(self, title: str):
        t = theme()
        frame = QFrame()
        frame.setMinimumHeight(104)
        frame.setStyleSheet(
            f"QFrame{{background:{t['card_bg']};border:1px solid {t['card_border']};border-radius:10px;}}"
        )
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(4)

        tl = QLabel(title)
        tl.setStyleSheet(
            f"color:{t['text_muted']};font-size:13px;border:none;background:transparent;"
        )
        lay.addWidget(tl)

        val_row = QHBoxLayout()
        val_row.setContentsMargins(0, 0, 0, 0)
        val_row.setSpacing(12)

        vl = QLabel("0h 0m 0s")
        vl.setStyleSheet(
            f"color:{t['text_strong']};font-weight:900;font-size:26px;border:none;background:transparent;"
        )
        val_row.addWidget(vl, 0, Qt.AlignmentFlag.AlignVCenter)

        cl = QLabel("")
        cl.setTextFormat(Qt.TextFormat.RichText)
        cl.setStyleSheet(
            f"font-size:13px; font-weight:bold; color:{t['text_muted']}; "
            f"border:none; background:transparent;"
        )
        cl.setWordWrap(False)
        cl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        val_row.addWidget(cl, 0, Qt.AlignmentFlag.AlignVCenter)
        val_row.addStretch(1)

        lay.addLayout(val_row)
        return tl, vl, cl, frame

    def _note_html(self, text: str) -> str:
        t = theme()
        return (
            f'<span style="color:{t["text_muted"]}; '
            f'font-size:12px; font-weight:600;">{text}</span>'
        )

    def _cmp_html(self, cur: float, base: float, label: str, zero_ok: bool = False) -> str:
        t = theme()
        if base <= 0.5:
            if zero_ok and cur > 0.5:
                return (
                    f'<span style="color:{t["success"]}; '
                    f'font-size:13px; font-weight:bold;">'
                    f'▲ {fmt_delta_compact(cur)} {label}</span>'
                )
            return (
                f'<span style="color:{t["text_muted"]}; '
                f'font-size:12px; font-weight:600;">— {label}</span>'
            )

        diff = cur - base
        if abs(diff) < 1.0:
            arrow = "●"
            color = t["text_muted"]
            val = "0s"
        elif diff > 0:
            arrow = "▲"
            color = t["success"]
            val = fmt_delta_compact(diff)
        else:
            arrow = "▼"
            color = t["danger"]
            val = fmt_delta_compact(-diff)
        return (
            f'<span style="color:{color}; '
            f'font-size:13px; font-weight:bold;">'
            f'{arrow} {val} {label}</span>'
        )

    def _setup_card_timer(self):
        try:
            interval = int(self.db.get_setting("card_scroll_interval", "3"))
        except Exception:
            interval = 3
        interval = max(1, min(60, interval))
        self._card_scroll_interval = interval
        self._card_timer.setInterval(interval * 1000)

    def _auto_scroll_cards(self):
        if not self._card_auto_scroll:
            return
        if not self.isVisible():
            return
        self.set_card_page((self._card_page_index + 1) % 4, reset_timer=True)

    def toggle_card_scroll(self):
        self._card_auto_scroll = not self._card_auto_scroll
        if self._card_auto_scroll:
            self._card_timer.start()
        else:
            self._card_timer.stop()
        self.update_lock_btn()

    def set_card_page(self, index: int, reset_timer: bool = True):
        if index < 0 or index > 3:
            return
        self._card_page_index = index
        self.refresh_top()
        self.update_dot_styles()
        if reset_timer and self._card_auto_scroll:
            self._card_timer.start()

    def update_dot_styles(self):
        t = theme()
        for i, btn in enumerate(self.dot_btns):
            if i == self._card_page_index:
                btn.setStyleSheet(
                    f"QPushButton{{background:{t['accent']};border:2px solid {t['accent']};border-radius:8px;}}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton{{background:transparent;border:2px solid {t['panel_border']};border-radius:8px;}}"
                    f"QPushButton:hover{{border-color:{t['accent']};}}"
                )

    def update_lock_btn(self):
        t = theme()
        name = "mdi.lock-open" if self._card_auto_scroll else "mdi.lock"
        self.lock_btn.setIcon(ic(name, t["text_muted"]))
        self.lock_btn.setToolTip("暂停自动滚动" if self._card_auto_scroll else "恢复自动滚动")

    def update_chart_mode_styles(self):
        t = theme()
        for mode, btn in self.chart_mode_btns.items():
            if mode == self.chart_mode:
                btn.setStyleSheet(
                    f"QPushButton{{background:{t['accent']};color:#ffffff;"
                    f"border:1px solid {t['accent']};border-radius:5px;padding:4px 10px;font-weight:bold;}}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton{{background:{t['card_bg']};color:{t['text']};"
                    f"border:1px solid {t['border']};border-radius:5px;padding:4px 10px;}}"
                    f"QPushButton:hover{{background:{t['tab_hover']};}}"
                )

    def set_chart_mode(self, mode: str):
        if mode not in ("day", "week", "month"):
            return
        if self.chart_mode == mode:
            self.chart_mode_btns[mode].setChecked(True)
            return
        self.chart_mode = mode
        self.chart_mode_btns[mode].setChecked(True)

        self.range_combo.blockSignals(True)
        self.range_combo.clear()
        if mode == "day":
            self.range_combo.addItems(["7天", "15天", "30天", "60天", "120天"])
            self.range_combo.setCurrentText("30天")
            self.range_count = 30
        elif mode == "week":
            self.range_combo.addItems(["5周", "10周", "15周", "20周"])
            self.range_combo.setCurrentText("10周")
            self.range_count = 10
        else:
            self.range_combo.addItems(["6个月", "12个月", "24个月"])
            self.range_combo.setCurrentText("6个月")
            self.range_count = 6
        self.range_combo.blockSignals(False)
        self.range_combo.setMinimumWidth(110)
        self.range_combo.view().setMinimumWidth(120)

        self.update_chart_mode_styles()
        self.update_chart()

    def on_range_changed(self, text: str):
        digits = "".join(ch for ch in (text or "") if ch.isdigit())
        if not digits:
            return
        self.range_count = int(digits)
        self.update_chart()

    def get_period_stats(self, force: bool = False):
        now = now_ts()
        if (
            not force
            and self._stats_cache is not None
            and now - self._stats_cache_ts < 10
        ):
            return self._stats_cache

        task = self.db.get_task(self.task_id)
        if not task:
            return None

        created_ts = task["created_at"]
        created_d = ts_to_date(created_ts)
        today = date.today()
        yesterday = today - timedelta(days=1)
        week_setting = self.db.get_setting("week_start", "mon")
        prorate = self.db.get_setting("avg_prorate", "1") == "1"

        sessions, fg_sessions, idle = self.db.fetch_stats_rows(
            self.task_id, created_ts, now
        )

        daily_totals: Dict[date, float] = {}
        if created_d <= yesterday:
            sess_by_day = split_intervals_by_day(sessions, created_d, yesterday)
            idle_by_day = split_intervals_by_day(idle, created_d, yesterday)
            all_days = set(sess_by_day.keys()) | set(idle_by_day.keys())
            for d in all_days:
                daily_totals[d] = subtract_idle(
                    sess_by_day.get(d, []), idle_by_day.get(d, [])
                )

        day_count = 0
        day_weight = 0.0
        avg_daily = 0.0
        if created_d <= yesterday:
            day_count = (yesterday - created_d).days + 1
            daily_sum = sum(daily_totals.values())
            if prorate:
                first_w = max(
                    0.0,
                    min(1.0, (day_end_ts(created_d) - created_ts) / 86400.0),
                )
                day_weight = first_w + (day_count - 1)
            else:
                day_weight = float(day_count)
            if day_weight > 0:
                avg_daily = daily_sum / day_weight

        this_week_start = week_start_date(today, week_setting)
        last_week_start = this_week_start - timedelta(days=7)
        first_week_start = week_start_date(created_d, week_setting)

        week_count = 0
        week_weight = 0.0
        avg_weekly = 0.0
        if first_week_start <= last_week_start:
            week_count = ((last_week_start - first_week_start).days // 7) + 1
            weekly_sum = sum(
                v for d, v in daily_totals.items()
                if first_week_start <= d < this_week_start
            )
            if prorate:
                first_week_end_ts = day_start_ts(first_week_start + timedelta(days=7))
                first_w = max(
                    0.0,
                    min(1.0, (first_week_end_ts - created_ts) / (7 * 86400.0)),
                )
                week_weight = first_w + (week_count - 1)
            else:
                week_weight = float(week_count)
            if week_weight > 0:
                avg_weekly = weekly_sum / week_weight

        this_month_start = month_start(today)
        last_month_start = add_months(this_month_start, -1)
        first_month_start = month_start(created_d)

        month_count = 0
        month_weight = 0.0
        avg_monthly = 0.0
        if first_month_start <= last_month_start:
            month_count = (
                (last_month_start.year - first_month_start.year) * 12
                + (last_month_start.month - first_month_start.month)
                + 1
            )
            monthly_sum = sum(
                v for d, v in daily_totals.items()
                if first_month_start <= d < this_month_start
            )
            if prorate:
                next_first_month = add_months(first_month_start, 1)
                first_month_start_ts = day_start_ts(first_month_start)
                next_first_month_ts = day_start_ts(next_first_month)
                month_len = next_first_month_ts - first_month_start_ts
                first_w = (
                    max(
                        0.0,
                        min(1.0, (next_first_month_ts - created_ts) / month_len),
                    )
                    if month_len > 0
                    else 0.0
                )
                month_weight = first_w + (month_count - 1)
            else:
                month_weight = float(month_count)
            if month_weight > 0:
                avg_monthly = monthly_sum / month_weight

        yesterday_total = daily_totals.get(yesterday, 0.0)
        last_week_total = sum(
            v for d, v in daily_totals.items()
            if last_week_start <= d < this_week_start
        )
        last_month_total = sum(
            v for d, v in daily_totals.items()
            if last_month_start <= d < this_month_start
        )

        today_total = total_in_range(
            sessions, idle, day_start_ts(today), now
        )
        this_week_total = total_in_range(
            sessions, idle, day_start_ts(this_week_start), now
        )
        this_month_total = total_in_range(
            sessions, idle, day_start_ts(this_month_start), now
        )

        stats = {
            "created_ts": created_ts,
            "daily_totals": daily_totals,
            "avg_daily": avg_daily,
            "avg_weekly": avg_weekly,
            "avg_monthly": avg_monthly,
            "yesterday_total": yesterday_total,
            "today_total": today_total,
            "last_week_total": last_week_total,
            "this_week_total": this_week_total,
            "last_month_total": last_month_total,
            "this_month_total": this_month_total,
            "day_count": day_count,
            "week_count": week_count,
            "month_count": month_count,
            "day_weight": day_weight,
            "week_weight": week_weight,
            "month_weight": month_weight,
            "prorate": prorate,
            "week_start": week_setting,
            "this_week_start": this_week_start,
            "last_week_start": last_week_start,
            "this_month_start": this_month_start,
            "last_month_start": last_month_start,
        }
        self._stats_cache = stats
        self._stats_cache_ts = now
        return stats

    def refresh_top(self, force: bool = False):
        task = self.db.get_task(self.task_id)
        if not task:
            return
        now = now_ts()
        stats = self.get_period_stats(force=force)
        if not stats:
            return

        total_elapsed = now - task["created_at"]
        idx = self._card_page_index

        if idx == 0:
            self.card1_title.setText("任务已运行")
            self.card1_val.setText(fmt_dhms(total_elapsed))
            self.card1_comp.setText("")

            self.card2_title.setText("昨日运行时长")
            self.card2_val.setText(fmt_hms(stats["yesterday_total"]))
            self.card2_comp.setText(
                self._cmp_html(stats["yesterday_total"], stats["avg_daily"], "日平均")
            )

            self.card3_title.setText("今日已运行")
            self.card3_val.setText(fmt_hms(stats["today_total"]))
            self.card3_comp.setText("<br>".join([
                self._cmp_html(
                    stats["today_total"], stats["yesterday_total"], "较昨日", zero_ok=True
                ),
                self._cmp_html(stats["today_total"], stats["avg_daily"], "日平均"),
            ]))

        elif idx == 1:
            self.card1_title.setText("任务已运行")
            self.card1_val.setText(fmt_dhms(total_elapsed))
            self.card1_comp.setText("")

            self.card2_title.setText("上周运行时长")
            self.card2_val.setText(fmt_hms(stats["last_week_total"]))
            self.card2_comp.setText(
                self._cmp_html(stats["last_week_total"], stats["avg_weekly"], "周平均")
            )

            self.card3_title.setText("本周已运行")
            self.card3_val.setText(fmt_hms(stats["this_week_total"]))
            self.card3_comp.setText("<br>".join([
                self._cmp_html(
                    stats["this_week_total"], stats["last_week_total"], "较上周", zero_ok=True
                ),
                self._cmp_html(stats["this_week_total"], stats["avg_weekly"], "周平均"),
            ]))

        elif idx == 2:
            self.card1_title.setText("任务已运行")
            self.card1_val.setText(fmt_dhms(total_elapsed))
            self.card1_comp.setText("")

            self.card2_title.setText("上月运行时长")
            self.card2_val.setText(fmt_hms(stats["last_month_total"]))
            self.card2_comp.setText(
                self._cmp_html(stats["last_month_total"], stats["avg_monthly"], "月平均")
            )

            self.card3_title.setText("本月已运行")
            self.card3_val.setText(fmt_hms(stats["this_month_total"]))
            self.card3_comp.setText("<br>".join([
                self._cmp_html(
                    stats["this_month_total"], stats["last_month_total"], "较上月", zero_ok=True
                ),
                self._cmp_html(stats["this_month_total"], stats["avg_monthly"], "月平均"),
            ]))

        else:
            prorate_text = "按实际存在时段折算" if stats["prorate"] else "按已结束周期数计算"
            self.card1_title.setText("日平均运行时长")
            self.card1_val.setText(fmt_hms(stats["avg_daily"]))
            self.card1_comp.setText(
                self._note_html(f"已结束 {stats['day_count']} 天，{prorate_text}")
            )

            self.card2_title.setText("周平均运行时长")
            self.card2_val.setText(fmt_hms(stats["avg_weekly"]))
            self.card2_comp.setText(
                self._note_html(f"已结束 {stats['week_count']} 周，{prorate_text}")
            )

            self.card3_title.setText("月平均运行时长")
            self.card3_val.setText(fmt_hms(stats["avg_monthly"]))
            self.card3_comp.setText(
                self._note_html(f"已结束 {stats['month_count']} 月，{prorate_text}")
            )

    def update_chart(self):
        procs_all = list(self.db.get_processes(self.task_id, include_deleted=True))
        now = now_ts()
        mode = self.chart_mode

        if mode == "day":
            n = self.range_count
            dates = [date.today() - timedelta(days=i) for i in range(n - 1, -1, -1)]
            labels = [d.strftime("%m-%d") for d in dates]
            full_labels = [d.strftime("%Y-%m-%d") for d in dates]
            buckets = []
            for d in dates:
                bs = day_start_ts(d)
                be = min(day_end_ts(d), now) if d == date.today() else day_end_ts(d)
                buckets.append((bs, be))
        elif mode == "week":
            ws_setting = self.db.get_setting("week_start", "mon")
            this_ws = week_start_date(date.today(), ws_setting)
            n = self.range_count
            week_starts = [this_ws - timedelta(days=7 * i) for i in range(n - 1, -1, -1)]
            labels = [s.strftime("%m-%d") for s in week_starts]
            full_labels = []
            for s in week_starts:
                e = s + timedelta(days=6)
                full_labels.append(
                    f"{s.strftime('%Y-%m-%d')} ~ {e.strftime('%Y-%m-%d')} 周"
                )
            buckets = []
            for s in week_starts:
                bs = day_start_ts(s)
                week_end = s + timedelta(days=7)
                be = min(day_start_ts(week_end), now)
                buckets.append((bs, be))
        else:
            n = self.range_count
            cur = month_start(date.today())
            months = [add_months(cur, -i) for i in range(n - 1, -1, -1)]
            labels = [m.strftime("%Y-%m") for m in months]
            full_labels = [m.strftime("%Y-%m") for m in months]
            buckets = []
            for m in months:
                bs = day_start_ts(m)
                be = min(day_start_ts(add_months(m, 1)), now)
                buckets.append((bs, be))

        if buckets:
            min_start = buckets[0][0]
            max_end = buckets[-1][1]
        else:
            min_start = max_end = now

        sessions, fg_sessions, idle = self.db.fetch_stats_rows(
            self.task_id, min_start, max_end
        )

        totals = []
        per_lists = {p["id"]: [] for p in procs_all}
        fg_per_lists = {p["id"]: [] for p in procs_all}

        for bs, be in buckets:
            total, per, fg_total, fg_per = compute_bucket_stats(
                sessions, fg_sessions, idle, bs, be
            )
            totals.append(total / 3600)
            for pid in per_lists:
                per_lists[pid].append(per.get(pid, 0) / 3600)
                fg_per_lists[pid].append(fg_per.get(pid, 0) / 3600)

        proc_list = [p for p in procs_all if not p["deleted"]]

        stats = self.get_period_stats()
        avg_sec = 0.0
        if stats:
            if mode == "day":
                avg_sec = stats["avg_daily"]
            elif mode == "week":
                avg_sec = stats["avg_weekly"]
            else:
                avg_sec = stats["avg_monthly"]
        avg_hours = avg_sec / 3600.0 if avg_sec > 0 else 0.0

        sig = (
            mode,
            tuple(labels),
            tuple(totals),
            tuple(
                (p["id"], tuple(per_lists[p["id"]]), tuple(fg_per_lists[p["id"]]))
                for p in proc_list
            ),
            round(avg_hours, 4),
        )

        new_proc_ids = [p["id"] for p in proc_list]
        if new_proc_ids != self._legend_proc_ids:
            self._chart_data = {
                "labels": labels,
                "full_labels": full_labels,
                "totals": totals,
                "per_lists": per_lists,
                "fg_per_lists": fg_per_lists,
                "proc_list": proc_list,
                "avg_hours": avg_hours,
                "mode": mode,
            }
            self.rebuild_legend()
            self._last_sig = sig
            self.draw_chart()
            return

        if sig == self._last_sig and self._chart_data is not None:
            self.update_legend_styles()
            return

        self._chart_data = {
            "labels": labels,
            "full_labels": full_labels,
            "totals": totals,
            "per_lists": per_lists,
            "fg_per_lists": fg_per_lists,
            "proc_list": proc_list,
            "avg_hours": avg_hours,
            "mode": mode,
        }
        self._last_sig = sig
        self.update_legend_styles()
        self.draw_chart()

    def draw_chart(self):
        from matplotlib.transforms import ScaledTranslation
        from matplotlib.patches import Rectangle

        data = self._chart_data
        if not data:
            return

        t = theme()
        colors = chart_colors()
        total_color = chart_total_color()

        self.figure.clear()
        self.figure.patch.set_facecolor(t["chart_bg"])
        ax = self.figure.add_subplot(111)
        ax.set_facecolor(t["chart_bg"])
        self._chart_ax = ax
        self._bar_records = []
        self._hover_index = -1
        self._hover_col = -1
        self._hover_rec = None

        labels = data["labels"]
        totals = data["totals"]
        per_lists = data["per_lists"]
        fg_per_lists = data.get("fg_per_lists", {})
        proc_list = data["proc_list"]
        avg_hours = data.get("avg_hours", 0.0)

        x = list(range(len(labels)))
        n_proc = len(proc_list)

        all_vals = list(totals)
        for p in proc_list:
            all_vals.extend(per_lists.get(p["id"], []))
        if avg_hours > 0:
            all_vals.append(avg_hours)
        max_val = max(all_vals) if all_vals else 0.0

        if max_val <= 0:
            ylim_top = 1.0
        else:
            ylim_top = max_val * 1.5
        ax.set_ylim(0, ylim_top)

        fig_w_px = self.figure.get_figwidth() * self.figure.dpi
        avail_w_px = max(120.0, fig_w_px * 0.80)
        col_px = avail_w_px / max(1, len(labels))
        axes_h_px = max(80.0, self.canvas.height() * 0.65)

        n_cols = len(labels)
        group_width = 0.78
        slot = group_width / max(1, n_proc)
        bar_width = slot * 0.68
        bar_px = col_px * bar_width
        min_visible = ylim_top * 0.02

        if n_proc > 0:
            for idx, p in enumerate(proc_list):
                key = f"proc_{p['id']}"
                if key in self._hidden_series:
                    continue

                vals = per_lists.get(p["id"], [0] * len(labels))
                fg_vals = fg_per_lists.get(p["id"], [0] * len(labels))
                offset = (idx - (n_proc - 1) / 2) * slot
                pos = [i + offset for i in x]
                color = colors[idx % len(colors)]
                dark_color = darken_color(color, 0.35)

                draw_heights = [
                    max(v, min_visible) if v > 0.0001 else 0.0
                    for v in vals
                ]

                fg_heights = []
                for dh, v, fgv in zip(draw_heights, vals, fg_vals):
                    if v > 0.0001 and fgv > 0.0001:
                        ratio = min(1.0, fgv / v)
                        fg_heights.append(dh * ratio)
                    else:
                        fg_heights.append(0.0)

                bars = ax.bar(pos, draw_heights, width=bar_width, color=color, zorder=3)

                if any(h > 0.0000001 for h in fg_heights):
                    fg_bars = ax.bar(pos, fg_heights, width=bar_width, color=dark_color, zorder=4)
                else:
                    fg_bars = []

                for i, (rect, v, fgv, fgh, dh) in enumerate(
                        zip(bars, vals, fg_vals, fg_heights, draw_heights)):
                    if v <= 0.0001:
                        continue

                    visual_h = rect.get_height()
                    height_px = (dh / ylim_top) * axes_h_px

                    text_obj = None
                    if bar_px >= 22 and height_px >= 20 and n_cols <= 60:
                        text_obj = ax.text(
                            rect.get_x() + rect.get_width() / 2,
                            visual_h,
                            f"{v:.1f}",
                            ha="center",
                            va="top",
                            fontsize=10,
                            fontweight="bold",
                            color="white",
                            zorder=6,
                            transform=ax.transData + ScaledTranslation(
                                0, -4.5 / 72, self.figure.dpi_scale_trans
                            ),
                        )

                    rec = {
                        "rect": rect,
                        "value": v,
                        "fg_value": fgv,
                        "color": color,
                        "fg_color": dark_color,
                        "text": text_obj,
                        "needs_hover": text_obj is None,
                    }
                    if fg_bars and fgh > 0.0000001:
                        rec["fg_rect"] = fg_bars[i]
                    self._bar_records.append(rec)

        if "__total__" not in self._hidden_series and x and any(v > 0.0001 for v in totals):
            ax.plot(
                x,
                totals,
                color=total_color,
                linewidth=2.2,
                marker="o",
                markersize=5,
                markerfacecolor=t["chart_bg"],
                markeredgecolor=total_color,
                markeredgewidth=1.8,
                zorder=5,
            )

            if len(x) <= 15:
                for xi, v in zip(x, totals):
                    if v <= 0.0001:
                        continue
                    ax.text(
                        xi,
                        v + ylim_top * 0.025,
                        f"{v:.2f}" if v < 0.1 else f"{v:.1f}",
                        ha="center",
                        va="bottom",
                        fontsize=9,
                        fontweight="bold",
                        color=total_color,
                        zorder=8,
                    )

        if avg_hours > 0.0001:
            avg_color = t.get("chart_avg", t["chart_axis"])
            ax.axhline(
                avg_hours,
                color=avg_color,
                linestyle="--",
                linewidth=1.6,
                alpha=0.9,
                zorder=7,
            )
            avg_label = f"平均 {avg_hours:.2f}h" if avg_hours < 1 else f"平均 {avg_hours:.1f}h"
            ax.text(
                0.995,
                avg_hours,
                avg_label,
                transform=ax.get_yaxis_transform(),
                ha="right",
                va="bottom",
                fontsize=8,
                fontweight="bold",
                color=avg_color,
                zorder=9,
                bbox=dict(
                    boxstyle="round,pad=0.22",
                    fc=t["chart_bg"],
                    ec=avg_color,
                    alpha=0.9,
                    lw=0.8,
                ),
            )

        ylabel = ax.set_ylabel(
            "运\n行\n时\n长\n(h)",
            rotation=0,
            labelpad=22,
            va="center",
            ha="center",
            linespacing=1.15,
            fontsize=9,
            color=t["chart_axis"],
        )
        ylabel.set_multialignment("center")

        ax.grid(axis="y", linestyle="--", color=t["chart_grid"], alpha=0.6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(t["chart_axis"])
        ax.spines["bottom"].set_color(t["chart_axis"])
        ax.tick_params(axis="x", colors=t["chart_axis"], labelsize=8)
        ax.tick_params(axis="y", colors=t["chart_axis"], labelsize=8)

        if labels:
            ax.set_xlim(-0.6, len(labels) - 0.4)
            step = max(1, len(labels) // 12)
            ax.set_xticks(x[::step])
            ax.set_xticklabels(labels[::step], rotation=0, ha="center", fontsize=8)

        ax.ticklabel_format(axis="y", style="plain", useOffset=False)

        self._col_highlight = Rectangle(
            (0, 0), 1.0, 1.0,
            facecolor=t["selection_bg"],
            edgecolor=t["selection_border"],
            linewidth=1.0,
            alpha=0.55,
            zorder=1,
            visible=False,
        )
        ax.add_patch(self._col_highlight)

        self._col_title_text = ax.text(
            0, 0.985, "",
            transform=ax.get_xaxis_transform(),
            ha="center", va="top",
            multialignment="center",
            linespacing=1.25,
            fontsize=10,
            fontweight="bold",
            color=t["col_title_text"],
            zorder=25,
            clip_on=False,
            visible=False,
            bbox=dict(
                boxstyle="round,pad=0.3",
                fc=t["col_title_bg"],
                ec=t["col_title_border"],
                alpha=0.95,
                lw=1,
            ),
        )

        self._hover_text = ax.text(
            0, 0, "",
            ha="center", va="bottom",
            fontsize=10, fontweight="bold",
            color="white",
            zorder=20,
            visible=False,
            bbox=dict(boxstyle="round,pad=0.25", fc="#000", ec="white", lw=0.8),
        )

        self.figure.tight_layout()
        self.canvas.draw()
        self._finalize_label_visibility()

    def _finalize_label_visibility(self):
        if not self._bar_records:
            return
        try:
            renderer = self.canvas.get_renderer()
        except Exception:
            return

        any_hidden = False
        for rec in self._bar_records:
            text = rec.get("text")
            if text is None:
                continue
            try:
                rect_bbox = rec["rect"].get_window_extent(renderer)
                txt_bbox = text.get_window_extent(renderer)
            except Exception:
                text.set_visible(False)
                rec["needs_hover"] = True
                any_hidden = True
                continue

            too_narrow = txt_bbox.width + 5 > rect_bbox.width
            too_short = txt_bbox.height + 7 > rect_bbox.height
            outside_vert = (txt_bbox.y1 > rect_bbox.y1 - 1.0) or (txt_bbox.y0 < rect_bbox.y0 + 1.5)

            if too_narrow or too_short or outside_vert:
                text.set_visible(False)
                rec["needs_hover"] = True
                any_hidden = True
            else:
                text.set_visible(True)
                rec["needs_hover"] = False

        if any_hidden:
            self.canvas.draw_idle()

    def _show_hover_text(self, ax, rec):
        if self._hover_text is None:
            return
        rect = rec["rect"]
        x0, y0 = rect.get_xy()
        w, h = rect.get_width(), rect.get_height()
        cx = x0 + w / 2
        ylim = ax.get_ylim()
        span = ylim[1] - ylim[0]
        y = y0 + h + span * 0.02
        va = "bottom"
        if y > ylim[1] - span * 0.06:
            y = y0 + h - span * 0.02
            va = "top"

        v = rec["value"]
        txt_val = f"{v:.2f}" if v < 0.1 else f"{v:.1f}"
        fgv = rec.get("fg_value", 0)
        if fgv > 0.0001:
            fg_txt = f"{fgv:.2f}" if fgv < 0.1 else f"{fgv:.1f}"
            label = f"{txt_val}h\n前台 {fg_txt}h"
        else:
            label = f"{txt_val}h"

        self._hover_text.set_text(label)
        self._hover_text.set_position((cx, y))
        self._hover_text.set_va(va)
        self._hover_text.set_visible(True)
        bbox = self._hover_text.get_bbox_patch()
        if bbox is not None:
            bbox.set_facecolor(rec["color"])
            bbox.set_edgecolor("white")

    def _hide_hover_text(self):
        if self._hover_text is not None:
            self._hover_text.set_visible(False)

    def _update_bar_highlight(self, ax, hit_bar):
        if self._hover_rec is not None:
            rec = self._hover_rec
            rec["rect"].set_facecolor(rec["color"])
            rec["rect"].set_edgecolor("none")
            rec["rect"].set_linewidth(0)
            fg_rect = rec.get("fg_rect")
            if fg_rect is not None:
                fg_rect.set_facecolor(rec.get("fg_color", rec["color"]))
                fg_rect.set_edgecolor("none")
                fg_rect.set_linewidth(0)
            self._hover_rec = None

        self._hide_hover_text()

        if hit_bar >= 0:
            rec = self._bar_records[hit_bar]
            rec["rect"].set_facecolor(lighten_color(rec["color"]))
            rec["rect"].set_edgecolor("#1a1a1a")
            rec["rect"].set_linewidth(1.0)
            fg_rect = rec.get("fg_rect")
            if fg_rect is not None:
                fg_rect.set_facecolor(lighten_color(rec.get("fg_color", rec["color"]), 0.25))
                fg_rect.set_edgecolor("#1a1a1a")
                fg_rect.set_linewidth(1.0)
            self._hover_rec = rec
            if rec.get("needs_hover"):
                self._show_hover_text(ax, rec)

    def _update_column_highlight(self, ax, hit_col):
        if self._col_highlight is None or self._col_title_text is None:
            return

        if hit_col < 0 or not self._chart_data:
            self._col_highlight.set_visible(False)
            self._col_title_text.set_visible(False)
            return

        ylim = ax.get_ylim()
        self._col_highlight.set_xy((hit_col - 0.5, 0))
        self._col_highlight.set_width(1.0)
        self._col_highlight.set_height(ylim[1])
        self._col_highlight.set_visible(True)

        full_labels = self._chart_data["full_labels"]
        full_text = full_labels[hit_col] if hit_col < len(full_labels) else str(hit_col)

        totals = self._chart_data.get("totals", [])
        if hit_col < len(totals):
            tv = totals[hit_col]
            if tv > 0.0001:
                val_txt = f"{tv:.2f}" if tv < 0.1 else f"{tv:.1f}"
                full_text += f"\n总时长 {val_txt}h"

        n_cols = len(self._chart_data["labels"])
        text_x = hit_col
        if hit_col == 0:
            text_x = hit_col + 0.15
        elif hit_col == n_cols - 1:
            text_x = hit_col - 0.15

        self._col_title_text.set_position((text_x, 0.985))
        self._col_title_text.set_text(full_text)
        self._col_title_text.set_ha("center")
        self._col_title_text.set_multialignment("center")
        self._col_title_text.set_visible(True)

    def on_hover(self, event):
        if self._chart_ax is None or not self._chart_data:
            return

        ax = self._chart_ax
        labels = self._chart_data["labels"]
        n_cols = len(labels)

        hit_bar = -1
        hit_col = -1

        if event.inaxes == ax and event.xdata is not None and event.ydata is not None:
            ex, ey = event.xdata, event.ydata
            col = int(round(ex))
            if 0 <= col < n_cols and abs(ex - col) <= 0.5:
                hit_col = col

            for i, rec in enumerate(self._bar_records):
                rect = rec["rect"]
                x0, y0 = rect.get_xy()
                w, h = rect.get_width(), rect.get_height()
                if x0 <= ex <= x0 + w and y0 <= ey <= y0 + h:
                    hit_bar = i
                    break

        if hit_col == self._hover_col and hit_bar == self._hover_index:
            return

        self._hover_col = hit_col
        self._hover_index = hit_bar

        self._update_column_highlight(ax, hit_col)
        self._update_bar_highlight(ax, hit_bar)
        self.canvas.draw_idle()

    def on_leave_axes(self, event):
        if self._hover_col == -1 and self._hover_index == -1:
            return
        self._hover_col = -1
        self._hover_index = -1
        if self._chart_ax is not None:
            self._update_column_highlight(self._chart_ax, -1)
            self._update_bar_highlight(self._chart_ax, -1)
        self.canvas.draw_idle()

    def on_canvas_resize(self, event):
        if self._chart_data is None:
            return
        self._resize_timer.start()

    def _redraw_after_resize(self):
        if self._chart_data is None:
            return
        if self.canvas.width() < 60 or self.canvas.height() < 60:
            return
        self.draw_chart()

    def rebuild_legend(self):
        while self.legend_layout.count():
            item = self.legend_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._legend_items.clear()

        data = self._chart_data
        if not data:
            self._legend_proc_ids = []
            return

        colors = chart_colors()
        self.add_legend_item("__total__", "总时长", chart_total_color(), None)
        for idx, p in enumerate(data["proc_list"]):
            self.add_legend_item(
                f"proc_{p['id']}",
                display_proc_name(p["name"]),
                colors[idx % len(colors)],
                p,
            )

        self._legend_proc_ids = [p["id"] for p in data["proc_list"]]
        self.legend_layout.addStretch()
        self.legend_layout.activate()
        self.legend_widget.updateGeometry()
        self.update_legend_styles()

    def update_legend_styles(self):
        t = theme()
        for key, info in self._legend_items.items():
            hidden = key in self._hidden_series
            color = info["color"]
            sw = info["sw"]
            lbl = info["lbl"]
            sw.setStyleSheet(
                f"background:{'#cccccc' if hidden else color};"
                "border-radius:4px;border:none;"
            )
            lbl.setStyleSheet(
                f"font-size:15px;font-weight:600;"
                f"color:{t['text_soft'] if hidden else t['text']};"
                "border:none;background:transparent;"
            )

    def add_legend_item(self, key: str, name: str, color: str, proc):
        t = theme()
        hidden = key in self._hidden_series
        btn = LegendButton()
        h = QHBoxLayout(btn)
        h.setContentsMargins(3, 2, 3, 2)
        h.setSpacing(7)

        if key == "__total__":
            sw = QLabel()
            sw.setFixedSize(34, 20)
            pix = QPixmap(34, 20)
            pix.fill(Qt.GlobalColor.transparent)
            p = QPainter(pix)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            c = QColor("#cccccc" if hidden else color)
            pen = QPen(c)
            pen.setWidth(3)
            p.setPen(pen)
            p.drawLine(2, 10, 32, 10)
            p.setBrush(QColor(t["chart_bg"]))
            p.setPen(QPen(c, 2))
            p.drawEllipse(14, 6, 6, 6)
            p.end()
            sw.setPixmap(pix)
            sw.setStyleSheet("border:none;background:transparent;")
        else:
            sw = QLabel()
            sw.setFixedSize(18, 18)
            sw.setStyleSheet(
                f"background:{color if not hidden else '#cccccc'};"
                "border-radius:4px;border:none;"
            )

        h.addWidget(sw)
        children = [sw]

        if proc:
            icon_lbl = QLabel()
            icon_lbl.setFixedSize(26, 26)
            icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_lbl.setPixmap(
                process_icon(proc["name"], proc["path"]).pixmap(24, 24)
            )
            icon_lbl.setStyleSheet("border:none;background:transparent;")
            h.addWidget(icon_lbl)
            children.append(icon_lbl)

        lbl = QLabel(name)
        lbl.setStyleSheet(
            f"font-size:15px;font-weight:600;"
            f"color:{t['text_soft'] if hidden else t['text']};"
            "border:none;background:transparent;"
        )
        h.addWidget(lbl)
        children.append(lbl)

        for child in children:
            child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        btn.clicked.connect(lambda checked=False, k=key: self.toggle_series(k))
        self.legend_layout.addWidget(btn)
        self._legend_items[key] = {
            "btn": btn,
            "sw": sw,
            "lbl": lbl,
            "color": color,
        }

    def toggle_series(self, key: str):
        if key in self._hidden_series:
            self._hidden_series.remove(key)
        else:
            self._hidden_series.add(key)
        self.update_legend_styles()
        self.draw_chart()

    def apply_theme(self):
        t = theme()
        for frame, tl, vl, cl in (
                (self.card1, self.card1_title, self.card1_val, self.card1_comp),
                (self.card2, self.card2_title, self.card2_val, self.card2_comp),
                (self.card3, self.card3_title, self.card3_val, self.card3_comp),
        ):
            frame.setStyleSheet(
                f"QFrame{{background:{t['card_bg']};border:1px solid {t['card_border']};border-radius:10px;}}"
            )
            tl.setStyleSheet(
                f"color:{t['text_muted']};font-size:13px;border:none;background:transparent;"
            )
            vl.setStyleSheet(
                f"color:{t['text_strong']};font-weight:900;font-size:26px;border:none;background:transparent;"
            )
            cl.setStyleSheet(
                f"font-size:13px; font-weight:bold; color:{t['text_muted']}; "
                f"border:none; background:transparent;"
            )

        self.update_chart_mode_styles()
        self.update_dot_styles()
        self.update_lock_btn()
        self.refresh_top()

        self.rebuild_legend()
        self.draw_chart()
        self.log.apply_theme()
        self.todo.apply_theme()
        self.diary.apply_theme()

    def reload_settings(self):
        self._setup_card_timer()
        if self._card_auto_scroll:
            self._card_timer.start()
        else:
            self._card_timer.stop()
        self._stats_cache = None
        self.refresh_top(force=True)
        self.update_chart()
        self.update_dot_styles()
        self.update_lock_btn()
        self.update_chart_mode_styles()

class TitleBarButton(QPushButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._icon_name = ""
        self._normal_color = "#333333"
        self._hover_color = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(16, 16))

    def apply_icon(self, icon_name: str, normal_color: str, hover_color: Optional[str] = None):
        self._icon_name = icon_name
        self._normal_color = normal_color
        self._hover_color = hover_color
        self.setIcon(ic(icon_name, normal_color))

    def enterEvent(self, event):
        if self._hover_color:
            self.setIcon(ic(self._icon_name, self._hover_color))
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._icon_name:
            self.setIcon(ic(self._icon_name, self._normal_color))
        super().leaveEvent(event)


class CustomTitleBar(QFrame):
    def __init__(self, main_window):
        super().__init__(main_window)
        self.mw = main_window
        self.setObjectName("customTitleBar")
        self.setFixedHeight(42)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 6, 0)
        layout.setSpacing(6)

        # 左侧：程序图标 + 程序名 | 设置 | 新建任务
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(22, 22)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.icon_lbl)

        self.title_lbl = QLabel(f"{APP_NAME} - 工作/学习记录")
        self.title_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.title_lbl)

        self.sep = QFrame()
        self.sep.setFixedSize(1, 18)
        self.sep.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.sep)

        self.settings_btn = QPushButton(" 设置")
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.setIconSize(QSize(16, 16))
        self.settings_btn.setToolTip("设置")
        self.settings_btn.clicked.connect(self.mw.open_settings)
        layout.addWidget(self.settings_btn)

        self.new_task_btn = QPushButton(" 新建任务")
        self.new_task_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_task_btn.setIconSize(QSize(16, 16))
        self.new_task_btn.setToolTip("新建任务")
        self.new_task_btn.clicked.connect(self.mw.new_task)
        layout.addWidget(self.new_task_btn)

        layout.addStretch()

        # 右侧：白天/黑夜 | 最小化 | 最大化 | 关闭
        self.theme_btn = TitleBarButton()
        self.theme_btn.setFixedSize(34, 28)
        self.theme_btn.setToolTip("切换白天/黑夜模式")
        self.theme_btn.clicked.connect(self.mw.toggle_theme)
        layout.addWidget(self.theme_btn)

        self.min_btn = TitleBarButton()
        self.min_btn.setFixedSize(34, 28)
        self.min_btn.setToolTip("最小化")
        self.min_btn.clicked.connect(self.mw.showMinimized)
        layout.addWidget(self.min_btn)

        self.max_btn = TitleBarButton()
        self.max_btn.setFixedSize(34, 28)
        self.max_btn.setToolTip("最大化")
        self.max_btn.clicked.connect(self.mw.toggle_maximize)
        layout.addWidget(self.max_btn)

        self.close_btn = TitleBarButton()
        self.close_btn.setFixedSize(40, 28)
        self.close_btn.setToolTip("关闭")
        self.close_btn.clicked.connect(self.mw.close)
        layout.addWidget(self.close_btn)

        self.apply_theme()

    def apply_theme(self):
        t = theme()
        self.setStyleSheet("QFrame#customTitleBar { background: transparent; border: none; }")
        self.icon_lbl.setPixmap(ic("mdi.clock-outline", t["accent"]).pixmap(20, 20))
        self.title_lbl.setStyleSheet(
            f"color:{t['text_strong']}; font-weight:bold; font-size:13px; border:none; background:transparent;"
        )
        self.sep.setStyleSheet(f"background:{t['border']}; border:none;")

        left_btn_style = f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {t['text']};
                padding: 4px 10px;
                border-radius: 6px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background: {t['tab_hover']};
            }}
            QPushButton:pressed {{
                background: {t['panel_border']};
            }}
        """
        self.settings_btn.setStyleSheet(left_btn_style)
        self.new_task_btn.setStyleSheet(left_btn_style)
        self.settings_btn.setIcon(ic("mdi.cog", t["text"]))
        self.new_task_btn.setIcon(ic("mdi.plus", t["text"]))

        win_btn_style = f"""
            QPushButton {{
                background: transparent;
                border: none;
                border-radius: 4px;
                padding: 0;
            }}
            QPushButton:hover {{
                background: {t['tab_hover']};
            }}
            QPushButton:pressed {{
                background: {t['panel_border']};
            }}
        """
        self.theme_btn.setStyleSheet(win_btn_style)
        self.min_btn.setStyleSheet(win_btn_style)
        self.max_btn.setStyleSheet(win_btn_style)
        self.close_btn.setStyleSheet(
            win_btn_style + """
            QPushButton:hover {
                background: #e03131;
            }
        """
        )

        theme_icon = "mdi.weather-night" if theme_name() == "light" else "mdi.weather-sunny"
        self.theme_btn.apply_icon(theme_icon, t["text"])
        self.min_btn.apply_icon("mdi.window-minimize", t["text"])
        maximized = self.mw.isMaximized() or getattr(self.mw, "_is_custom_maximized", False)
        self.max_btn.apply_icon(
            "mdi.window-restore" if maximized else "mdi.window-maximize",
            t["text"]
        )
        self.close_btn.apply_icon("mdi.close", t["text"], "#ffffff")
        self.update()

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(t["panel"]))
        p.fillRect(0, self.height() - 1, self.width(), 1, QColor(t["border"]))
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.mw.isMaximized() or getattr(self.mw, "_is_custom_maximized", False):
                self.mw.restore_from_maximized_with_drag(event.globalPosition().toPoint())
                event.accept()
                return
            wh = self.window().windowHandle()
            if wh is not None:
                wh.startSystemMove()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.mw.toggle_maximize()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

class ComboItemDelegate(QStyledItemDelegate):
    def __init__(self, view, parent=None):
        super().__init__(parent)
        self.view = view

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)

        t = theme()
        is_hover = (
            self.view._hover_row >= 0
            and index.row() == self.view._hover_row
            and not (opt.state & QStyle.StateFlag.State_Selected)
        )

        if is_hover:
            painter.fillRect(opt.rect, QColor(t["tab_hover"]))
            opt.palette.setColor(QPalette.ColorRole.Text, QColor(t["text_strong"]))
            opt.palette.setColor(QPalette.ColorRole.WindowText, QColor(t["text_strong"]))

        super().paint(painter, opt, index)


class ComboHoverListView(QListView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._hover_row = -1
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.viewport().setMouseTracking(True)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setItemDelegate(ComboItemDelegate(self, self))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)

    def _update_hover(self, pos):
        idx = self.indexAt(pos)
        row = idx.row() if idx.isValid() else -1
        if row != self._hover_row:
            self._hover_row = row
            self.viewport().update()

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
        self._update_hover(pos)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        super().mouseMoveEvent(event)

    def enterEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._hover_row != -1:
            self._hover_row = -1
            self.viewport().update()
        super().leaveEvent(event)

class HoverCursorFilter(QObject):
    def eventFilter(self, obj, event):
        et = event.type()
        if et in (QEvent.Type.Polish, QEvent.Type.Show):
            try:
                if isinstance(obj, QComboBox):
                    obj.setCursor(Qt.CursorShape.PointingHandCursor)
                    if not isinstance(obj.view(), ComboHoverListView):
                        obj.setView(ComboHoverListView(obj))
                    obj.view().setCursor(Qt.CursorShape.PointingHandCursor)
                    if obj.view().viewport() is not None:
                        obj.view().viewport().setCursor(Qt.CursorShape.PointingHandCursor)
                elif isinstance(obj, QAbstractItemView):
                    obj.setMouseTracking(True)
                    obj.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                    vp = obj.viewport()
                    if vp is not None:
                        vp.setMouseTracking(True)
                        vp.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                        vp.setCursor(Qt.CursorShape.PointingHandCursor)
                    obj.setCursor(Qt.CursorShape.PointingHandCursor)
                elif isinstance(obj, QTabBar):
                    obj.setMouseTracking(True)
                    obj.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                elif isinstance(obj, (QCheckBox, QRadioButton, QToolButton)):
                    obj.setCursor(Qt.CursorShape.PointingHandCursor)
            except Exception:
                pass

        elif isinstance(obj, QTabBar) and et in (QEvent.Type.MouseMove, QEvent.Type.HoverMove):
            try:
                pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
                if obj.tabAt(pos) >= 0:
                    obj.setCursor(Qt.CursorShape.PointingHandCursor)
                else:
                    obj.unsetCursor()
            except Exception:
                pass

        elif isinstance(obj, QTabBar) and et == QEvent.Type.Leave:
            try:
                obj.unsetCursor()
            except Exception:
                pass

        return super().eventFilter(obj, event)

class DialogTitleBarFilter(QObject):
    def eventFilter(self, obj, event):
        et = event.type()
        if et in (QEvent.Type.Show, QEvent.Type.Polish, QEvent.Type.WinIdChange):
            try:
                if isinstance(obj, QDialog):
                    apply_dark_titlebar_to_window(obj)
                    # 弹窗刚创建时窗口句柄可能尚未完全就绪，延迟再刷一次
                    QTimer.singleShot(30, lambda w=obj: apply_dark_titlebar_to_window(w))
            except Exception:
                pass
        return super().eventFilter(obj, event)

class MainWindow(QMainWindow):
    def __init__(self, db: DB, tracker: Tracker):
        super().__init__()
        self.db = db
        self.tracker = tracker
        self.pages: Dict[int, TaskPage] = {}
        self.tab_menu_buttons: Dict[int, QPushButton] = {}
        self._resize_cursor_widget = None
        self._is_custom_maximized = False
        self._normal_geometry = QRect()

        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowMinMaxButtonsHint
        )
        self.setWindowTitle(f"{APP_NAME} - 工作/学习记录")
        self.resize(1450, 920)
        self.setWindowIcon(ic("mdi.clock-outline", "#3b5bdb"))
        self.setMouseTracking(True)

        QApplication.instance().installEventFilter(self)

        central = QWidget()
        central.setObjectName("mainCentral")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.title_bar = CustomTitleBar(self)
        root.addWidget(self.title_bar)

        # 兼容旧引用
        self.settings_btn = self.title_bar.settings_btn
        self.plus_btn = self.title_bar.new_task_btn
        self.theme_btn = self.title_bar.theme_btn
        self.min_btn = self.title_bar.min_btn
        self.max_btn = self.title_bar.max_btn
        self.close_btn = self.title_bar.close_btn

        body = QWidget()
        body.setStyleSheet("background:transparent;")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(8, 8, 8, 8)
        body_lay.setSpacing(0)
        root.addWidget(body, 1)

        self.stack = QStackedWidget()
        body_lay.addWidget(self.stack)

        self.welcome = QWidget()
        self.welcome.setStyleSheet("background:transparent;")
        wl = QVBoxLayout(self.welcome)
        wl.addStretch()
        self.welcome_btn = QPushButton(ic("mdi.plus", "#ffffff"), "新建任务")
        self.welcome_btn.setIconSize(QSize(26, 26))
        self.welcome_btn.setFixedSize(260, 70)
        self.apply_welcome_btn_style()
        self.welcome_btn.clicked.connect(self.new_task)
        wl.addWidget(self.welcome_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        wl.addStretch()
        self.stack.addWidget(self.welcome)

        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(False)
        self.tab_widget.setMovable(False)
        self.tab_widget.setDocumentMode(True)
        self.stack.addWidget(self.tab_widget)
        self.tab_widget.currentChanged.connect(self.on_tab_changed)

        t = theme()
        self.tray = QSystemTrayIcon(ic("mdi.clock-outline", t["accent"]), self)
        menu = QMenu()
        self.act_show = QAction(ic("mdi.window-maximize", t["text"]), "显示主窗口", self)
        self.act_show.triggered.connect(self.show_normal)
        self.act_set = QAction(ic("mdi.cog", t["text"]), "设置", self)
        self.act_set.triggered.connect(self.open_settings)
        self.act_quit = QAction(ic("mdi.exit-to-app", t["text"]), "退出", self)
        self.act_quit.triggered.connect(self.quit_app)
        menu.addAction(self.act_show)
        menu.addAction(self.act_set)
        menu.addSeparator()
        menu.addAction(self.act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

        self.load_tasks()

        self.ui_timer = QTimer()
        self.ui_timer.timeout.connect(self.refresh_current)
        self.ui_timer.start(10000)

        self.title_bar.apply_theme()

    def apply_welcome_btn_style(self):
        th = theme()
        self.welcome_btn.setStyleSheet(f"""
            QPushButton{{font-size:20px;font-weight:bold;background:{th['accent']};color:white;
                        border:none;border-radius:12px;}}
            QPushButton:hover{{background:{th['accent_hover']};}}
        """)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            QTimer.singleShot(0, self.update_max_button)
            return

        screen = self.screen() or QApplication.primaryScreen()
        avail = screen.availableGeometry()

        if self._is_custom_maximized:
            target = self._normal_geometry if self._normal_geometry.isValid() else QRect(
                avail.center().x() - 720, avail.center().y() - 460, 1440, 920
            )
            self._is_custom_maximized = False
        else:
            self._normal_geometry = self.geometry()
            target = avail
            self._is_custom_maximized = True

        self.setGeometry(target)
        self.update_max_button()

    def restore_from_maximized_with_drag(self, global_pos):
        if self.isMaximized():
            self.showNormal()
            return
        if not self._is_custom_maximized:
            return
        self._is_custom_maximized = False
        target = self._normal_geometry if self._normal_geometry.isValid() else QRect(0, 0, 1200, 800)
        self.setGeometry(target)
        self.update_max_button()
        ratio = (global_pos.x() - self.x()) / max(1, self.width())
        new_x = int(global_pos.x() - target.width() * ratio)
        new_y = int(global_pos.y() - 21)
        self.move(new_x, new_y)
        wh = self.windowHandle()
        if wh is not None:
            wh.startSystemMove()

    def update_max_button(self):
        if not hasattr(self, "max_btn"):
            return
        t = theme()
        maximized = self.isMaximized() or self._is_custom_maximized
        self.max_btn.apply_icon(
            "mdi.window-restore" if maximized else "mdi.window-maximize",
            t["text"]
        )
        self.max_btn.setToolTip("还原" if maximized else "最大化")

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            self._is_custom_maximized = False
            QTimer.singleShot(0, self.update_max_button)
        super().changeEvent(event)

    def _hit_edges(self, pos):
        m = 6
        w = self.width()
        h = self.height()
        edges = Qt.Edge(0)
        if pos.x() <= m:
            edges |= Qt.Edge.LeftEdge
        if pos.x() >= w - m:
            edges |= Qt.Edge.RightEdge
        if pos.y() <= m:
            edges |= Qt.Edge.TopEdge
        if pos.y() >= h - m:
            edges |= Qt.Edge.BottomEdge
        return edges

    def _cursor_for_edges(self, edges):
        if (edges & Qt.Edge.LeftEdge and edges & Qt.Edge.TopEdge) or \
           (edges & Qt.Edge.RightEdge and edges & Qt.Edge.BottomEdge):
            return Qt.CursorShape.SizeFDiagCursor
        if (edges & Qt.Edge.RightEdge and edges & Qt.Edge.TopEdge) or \
           (edges & Qt.Edge.LeftEdge and edges & Qt.Edge.BottomEdge):
            return Qt.CursorShape.SizeBDiagCursor
        if edges & Qt.Edge.LeftEdge or edges & Qt.Edge.RightEdge:
            return Qt.CursorShape.SizeHorCursor
        return Qt.CursorShape.SizeVerCursor

    def eventFilter(self, obj, event):
        if not self.isVisible():
            return False
        if not isinstance(obj, QWidget):
            return False
        if obj.window() is not self:
            return False
        if QApplication.activeModalWidget() is not None:
            return False
        if self.isMaximized() or self.isFullScreen() or self._is_custom_maximized:
            if self._resize_cursor_widget is not None:
                try:
                    self._resize_cursor_widget.unsetCursor()
                except Exception:
                    pass
                self._resize_cursor_widget = None
            return False

        et = event.type()
        if et == QEvent.Type.MouseMove:
            p = self.mapFromGlobal(QCursor.pos())
            edges = self._hit_edges(p)
            if edges:
                shape = self._cursor_for_edges(edges)
                if self._resize_cursor_widget is not obj:
                    if self._resize_cursor_widget is not None:
                        try:
                            self._resize_cursor_widget.unsetCursor()
                        except Exception:
                            pass
                    self._resize_cursor_widget = obj
                obj.setCursor(shape)
            else:
                if self._resize_cursor_widget is not None:
                    try:
                        self._resize_cursor_widget.unsetCursor()
                    except Exception:
                        pass
                    self._resize_cursor_widget = None
        elif et == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                p = self.mapFromGlobal(QCursor.pos())
                edges = self._hit_edges(p)
                if edges:
                    wh = self.windowHandle()
                    if wh is not None:
                        wh.startSystemResize(edges)
                        return True
        return False

    def show_normal(self):
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_normal()

    def on_tab_changed(self, index):
        self.update_tab_button_colors()
        w = self.tab_widget.widget(index)
        if isinstance(w, TaskPage) and getattr(w, "_theme_dirty", False):
            w.apply_theme()
            w._theme_dirty = False

    def load_tasks(self, select_id: Optional[int] = None):
        tasks = list(self.db.get_tasks())
        while self.tab_widget.count() > 0:
            w = self.tab_widget.widget(0)
            self.tab_widget.removeTab(0)
            if w is not None:
                w.deleteLater()
        self.pages.clear()
        self.tab_menu_buttons.clear()
        if not tasks:
            self.stack.setCurrentWidget(self.welcome)
            return

        self.stack.setCurrentWidget(self.tab_widget)
        for task in tasks:
            page = TaskPage(self.db, task["id"], self)
            self.pages[task["id"]] = page
            idx = self.tab_widget.addTab(page, task["name"])
            btn = QPushButton("...")
            btn.setFixedSize(30, 22)
            btn.setStyleSheet(
                "QPushButton{border:none;background:transparent;font-weight:bold;color:#1f3a68;}"
            )
            btn.clicked.connect(lambda checked=False, tid=task["id"]: self.show_tab_menu(tid))
            self.tab_widget.tabBar().setTabButton(idx, QTabBar.ButtonPosition.RightSide, btn)
            self.tab_menu_buttons[task["id"]] = btn
        if select_id and select_id in self.pages:
            self.tab_widget.setCurrentWidget(self.pages[select_id])
        self.update_tab_button_colors()
        self.refresh_current()

    def update_tab_button_colors(self):
        t = theme()
        current = self.tab_widget.currentWidget()
        cur_id = current.task_id if isinstance(current, TaskPage) else None
        for tid, btn in self.tab_menu_buttons.items():
            color = t["tab_selected_text"] if tid == cur_id else t["tab_text"]
            btn.setStyleSheet(
                f"QPushButton{{border:none;background:transparent;font-weight:bold;color:{color};}}"
            )

    def show_tab_menu(self, task_id: int):
        t = theme()
        menu = QMenu(self)
        act_edit = QAction(ic("mdi.pencil", t["text"]), "修改任务", self)
        act_edit.triggered.connect(lambda: self.edit_task(task_id))
        act_del = QAction(ic("mdi.delete", t["danger"]), "删除任务", self)
        act_del.triggered.connect(lambda: self.delete_task(task_id))
        menu.addAction(act_edit)
        menu.addAction(act_del)
        move_menu = menu.addMenu(ic("mdi.dots-horizontal", t["text"]), "移动任务")
        for text, act in [("置顶", "top"), ("左移", "left"), ("右移", "right"), ("置底", "bottom")]:
            a = QAction(text, self)
            a.triggered.connect(lambda checked=False, tid=task_id, ac=act: self.move_task(tid, ac))
            move_menu.addAction(a)
        menu.exec(self.cursor().pos())

    def new_task(self):
        dlg = TaskDialog(self.db, None, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.load_tasks(select_id=dlg.task_id)

    def edit_task(self, task_id: int):
        task = self.db.get_task(task_id)
        if not task:
            return
        dlg = TaskDialog(self.db, task, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.load_tasks(select_id=task_id)

    def delete_task(self, task_id: int):
        task = self.db.get_task(task_id)
        if not task:
            return
        if not confirm(self, "删除任务", f"确定删除任务“{task['name']}”吗？\n该任务的追踪记录、待办和日记都会被删除，且不可恢复。"):
            return
        self.db.delete_task(task_id)
        self.load_tasks()

    def move_task(self, task_id: int, action: str):
        self.db.move_task(task_id, action)
        self.load_tasks(select_id=task_id)

    def open_settings(self):
        dlg = SettingsDialog(self.db, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            for page in self.pages.values():
                page.reload_settings()

    def refresh_current(self):
        w = self.tab_widget.currentWidget()
        if isinstance(w, TaskPage):
            w.refresh_top()
            w.update_chart()
            w.diary.refresh_today()
            w.log.refresh_proc_list()
            w.log.refresh()

    def quit_app(self):
        self.tracker.stop()
        self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        behavior = self.db.get_setting("close_behavior", "ask")
        if behavior == "tray":
            event.ignore()
            self.hide()
            self.tray.showMessage(
                APP_NAME, "程序已最小化到托盘，继续记录中。",
                QSystemTrayIcon.MessageIcon.Information, 2000
            )
            return
        if behavior == "quit":
            self.tracker.stop()
            event.accept()
            QApplication.quit()
            return

        msg = QMessageBox(self)
        msg.setWindowTitle("关闭主窗口")
        msg.setText("是否最小化到托盘继续记录？")
        btn_tray = msg.addButton("最小化到托盘", QMessageBox.ButtonRole.AcceptRole)
        btn_quit = msg.addButton("退出程序", QMessageBox.ButtonRole.RejectRole)
        cb = QCheckBox("不再提示")
        msg.setCheckBox(cb)
        apply_theme_to_message_box(msg)
        msg.exec()
        if msg.clickedButton() == btn_tray:
            if cb.isChecked():
                self.db.set_setting("close_behavior", "tray")
            event.ignore()
            self.hide()
            self.tray.showMessage(
                APP_NAME, "程序已最小化到托盘，继续记录中。",
                QSystemTrayIcon.MessageIcon.Information, 2000
            )
        else:
            if cb.isChecked():
                self.db.set_setting("close_behavior", "quit")
            self.tracker.stop()
            event.accept()
            QApplication.quit()

    def toggle_theme(self):
        new = "dark" if theme_name() == "light" else "light"
        set_theme_name(new)
        self.db.set_setting("theme", new)
        apply_app_style(QApplication.instance())

        cur = self.tab_widget.currentWidget()
        for page in self.pages.values():
            if page is cur:
                page.apply_theme()
                page._theme_dirty = False
            else:
                page._theme_dirty = True

        self.title_bar.apply_theme()
        self.apply_welcome_btn_style()
        self.update_tab_button_colors()

        t = theme()
        self.act_show.setIcon(ic("mdi.window-maximize", t["text"]))
        self.act_set.setIcon(ic("mdi.cog", t["text"]))
        self.act_quit.setIcon(ic("mdi.exit-to-app", t["text"]))
        self.tray.setIcon(ic("mdi.clock-outline", t["accent"]))


def main():
    db = DB(db_path())
    set_theme_name(db.get_setting("theme", "light"))

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    apply_app_style(app)
    hover_filter = HoverCursorFilter(app)
    app.installEventFilter(hover_filter)
    dialog_title_filter = DialogTitleBarFilter(app)
    app.installEventFilter(dialog_title_filter)

    if db.recovered:
        show_message(
            None,
            "数据库恢复",
            "检测到数据库文件损坏，已备份并重新初始化。\n"
            f"备份文件：{db.recovered_backup or '（备份失败）'}",
            QMessageBox.Icon.Warning
        )

    tracker = Tracker(db)
    tracker.start()

    win = MainWindow(db, tracker)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()