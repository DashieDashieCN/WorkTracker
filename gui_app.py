import shutil
import json
import re
import os
import sys
import time
import ctypes
import sqlite3
import hashlib
from datetime import datetime, date, timedelta
from typing import List, Dict, Tuple, Optional
import subprocess

import psutil

from PySide6.QtCore import (
    Qt, QTimer, QSize, QFileInfo, QPoint, QPointF, QRectF, QEvent,
    QPropertyAnimation, QVariantAnimation, QEasingCurve, QRect, QObject,
    QAbstractNativeEventFilter,
    Signal, QProcess, QUrl, QStandardPaths, QDate
)
from PySide6.QtGui import (
    QIcon, QPixmap, QPainter, QColor, QFont, QAction, QPalette,
    QPen, QPainterPath, QPolygonF, QCursor, QDesktopServices, QBrush,
    QTextCharFormat, QLinearGradient,
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QLabel, QPushButton, QLineEdit, QComboBox, QTabWidget, QTabBar,
    QStackedWidget, QScrollArea, QCheckBox, QToolButton, QListWidget,
    QListWidgetItem, QListView, QDialog, QDialogButtonBox, QFormLayout, QSpinBox,
    QMessageBox, QSystemTrayIcon, QMenu, QTextBrowser, QPlainTextEdit,
    QProgressBar, QSplitter, QFileIconProvider, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QRadioButton,
    QButtonGroup, QTableView, QStyledItemDelegate, QStyleOptionViewItem, QStyle,
    QSizePolicy, QFileDialog, QGridLayout, QBoxLayout, QSpacerItem,
    QInputDialog, QCalendarWidget, QGraphicsOpacityEffect,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket

import matplotlib
matplotlib.use("QtAgg")
import matplotlib.patheffects as pe
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from tracker_core import (
    APP_NAME, APP_VERSION, DB, db_path, app_data_dir,
    now_ts, ts_to_date, day_start_ts, day_end_ts,
    month_start, add_months,
    fmt_hms, fmt_dhms, fmt_date,
    merge_intervals, union_length, overlap_length, subtract_idle,
    compute_bucket_stats,
    get_last_input_time, get_foreground_process,
    set_autostart,
    norm_proc_name, display_proc_name,
    resolve_shortcut_or_exe,
    week_start_date, fmt_delta_compact,
    split_intervals_by_day, total_in_range,
    CURRENT_SCHEMA_VERSION,
    set_db_path, log_main_event, main_log_path,
    log_main_event, main_log_path, logs_dir, cleanup_old_logs,
    norm_proc_name, display_proc_name, proc_display_name,
)

try:
    import qtawesome as qta
except Exception:
    qta = None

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
    "link_hover_text": "#1864ab",
    "danger": "#c92a2a",
    "danger_hover": "#a61e1e",
    "danger_bg": "#fff5f5",
    "danger_hover_text": "#a61e1e",
    "success": "#1b6e2c",
    "danger_btn": "#c92a2a",
    "danger_btn_hover": "#a61e1e",
    "warning": "#d97706",
    "imp_btn_bg": "#d97706",
    "imp_btn_hover": "#b45309",
    "imp_btn_text": "#ffffff",
    "calendar_weekend": "#b45309",
    "border": "#cfe3ff",
    "input_bg": "#ffffff",
    "input_border": "#b8cff5",
    "combo_bg": "#ffffff",
    "combo_border": "#b8cff5",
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
    "link_hover_text": "#dbeafe",
    "danger": "#ff8787",
    "danger_hover": "#ff6b6b",
    "danger_bg": "#3b0a0a",
    "danger_hover_text": "#ffc9c9",
    "success": "#69db7c",
    "danger_btn": "#c92a2a",
    "danger_btn_hover": "#b91c1c",
    "warning": "#fbbf24",
    "imp_btn_bg": "#b45309",
    "imp_btn_hover": "#92400e",
    "imp_btn_text": "#ffffff",
    "calendar_weekend": "#93c5fd",
    "border": "#334155",
    "input_bg": "#0b1220",
    "input_border": "#334155",
    "combo_bg": "#1e293b",
    "combo_border": "#475569",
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
        "#e03131", "#2f9e44", "#1971c2", "#d9480f", "#9c36b5",
        "#0c8599", "#6741d9", "#c2255c", "#868e96", "#099268",
        "#a96000", "#3b5bdb"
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


def ui_cache_dir() -> str:
    d = os.path.join(app_data_dir(), "ui_cache")
    os.makedirs(d, exist_ok=True)
    return d


def cleanup_legacy_ui_cache_files():
    base = app_data_dir()
    legacy = [
        "spin_up_light.png", "spin_down_light.png",
        "spin_up_dark.png", "spin_down_dark.png",
        "combo_arrow_light.png", "combo_arrow_dark.png",
        "checkbox_check_white.png",
        "checkbox_check_hover_dark.png", "checkbox_check_hover_light.png",
        "checkbox_check_hover_dark_v2.png", "checkbox_check_hover_light_v2.png",
    ]
    for fn in legacy:
        p = os.path.join(base, fn)
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass


def ensure_spin_icons():
    global _spin_icon_paths
    if _spin_icon_paths is not None:
        return _spin_icon_paths

    folder = ui_cache_dir()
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

    folder = ui_cache_dir()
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


_check_icon_path: Optional[str] = None
_check_hover_icon_paths: Dict[str, str] = {}


def _make_check_pix(color: QColor, width: float = 8.0) -> QPixmap:
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(color)
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    path = QPainterPath()
    path.moveTo(14, 34)
    path.lineTo(27, 47)
    path.lineTo(50, 20)
    painter.drawPath(path)
    painter.end()
    return pix


def ensure_check_icon() -> str:
    global _check_icon_path
    if _check_icon_path is not None:
        return _check_icon_path

    folder = ui_cache_dir()
    p = os.path.join(folder, "checkbox_check_white.png")
    if not os.path.exists(p):
        _make_check_pix(QColor("#ffffff"), 8.0).save(p, "PNG")

    _check_icon_path = p.replace("\\", "/")
    return _check_icon_path


def ensure_check_hover_icon() -> str:
    mode = "dark" if _current_theme == "dark" else "light"
    if mode in _check_hover_icon_paths:
        return _check_hover_icon_paths[mode]

    folder = ui_cache_dir()
    name = f"checkbox_check_hover_{mode}_v2.png"
    p = os.path.join(folder, name)
    if not os.path.exists(p):
        t = theme()
        if mode == "dark":
            col = QColor("#93c5fd")
            col.setAlpha(135)
        else:
            col = QColor(t["accent"])
            col.setAlpha(90)
        _make_check_pix(col, 8.0).save(p, "PNG")

    _check_hover_icon_paths[mode] = p.replace("\\", "/")
    return _check_hover_icon_paths[mode]

def theme_qss() -> str:
    t = theme()

    spin_up_light, spin_down_light, spin_up_dark, spin_down_dark = ensure_spin_icons()
    spin_up_icon = spin_up_dark if _current_theme == "dark" else spin_up_light
    spin_down_icon = spin_down_dark if _current_theme == "dark" else spin_down_light

    combo_arrow_light, combo_arrow_dark = ensure_combo_arrows()
    combo_arrow_icon = combo_arrow_dark if _current_theme == "dark" else combo_arrow_light

    check_icon = ensure_check_icon()
    check_hover_icon = ensure_check_hover_icon()

    return f"""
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
            outline: none;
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
            outline: none;
        }}
        QPushButton:hover {{
            background: {t['tab_hover']};
        }}
        QPushButton:pressed {{
            background: {t['panel_border']};
        }}
        QPushButton:focus {{
            outline: none;
        }}
        QPushButton:disabled {{
            background: {t['panel']};
            color: {t['text_soft']};
            border-color: {t['panel_border']};
        }}
        QLineEdit, QComboBox, QSpinBox, QDateEdit, QDateTimeEdit, QPlainTextEdit, QTextBrowser,
        QListWidget, QTableWidget {{
            background: {t['input_bg']};
            color: {t['text']};
            border: 1px solid {t['input_border']};
            border-radius: 5px;
        }}
        QLineEdit {{
            padding: 4px 8px;
        }}
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus, QDateTimeEdit:focus, QPlainTextEdit:focus {{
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
            outline: none;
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
        QDateEdit, QDateTimeEdit {{
            padding: 6px 32px 6px 10px;
            min-height: 26px;
            font-size: 14px;
            outline: none;
        }}
        QDateEdit:hover, QDateTimeEdit:hover {{
            border-color: {t['accent']};
        }}
        QDateEdit::drop-down, QDateTimeEdit::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 26px;
            border: none;
            background: transparent;
        }}
        QDateEdit::down-arrow, QDateTimeEdit::down-arrow {{
            image: url("{combo_arrow_icon}");
            width: 12px;
            height: 12px;
        }}
                QCalendarWidget {{
            background: {t['card_bg']};
            color: {t['text']};
        }}
        QCalendarWidget QWidget#qt_calendar_navigationbar {{
            background: {t['panel']};
            border-bottom: 1px solid {t['border']};
        }}
        QCalendarWidget QToolButton {{
            color: {t['text_strong']};
            background: transparent;
            border: none;
            border-radius: 4px;
            padding: 4px 6px;
            font-weight: bold;
        }}
        QCalendarWidget QToolButton:hover {{
            background: {t['tab_hover']};
        }}
        QCalendarWidget QAbstractItemView {{
            background: {t['card_bg']};
            color: {t['text']};
            selection-background-color: {t['accent']};
            selection-color: #ffffff;
            outline: none;
        }}
        QCalendarWidget QAbstractItemView:disabled {{
            color: {t['text_soft']};
        }}
        QSpinBox {{
            padding: 4px 28px 4px 8px;
            min-height: 26px;
            outline: none;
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
            background: {t['combo_bg']};
            color: {t['text']};
            border: 1px solid {t['combo_border']};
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
            background: {t['combo_bg']};
            color: {t['text']};
            border: 1px solid {t['combo_border']};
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
        QCheckBox::indicator:unchecked:hover {{
            border-color: {t['accent']};
            background: {t['input_bg']};
            image: url("{check_hover_icon}");
        }}
        QCheckBox::indicator:checked {{
            border: 1px solid {t['accent']};
            background: {t['accent']};
            border-radius: 3px;
            image: url("{check_icon}");
        }}
        QCheckBox::indicator:checked:hover {{
            background: {t['accent_hover']};
            border-color: {t['accent_hover']};
        }}
        QCheckBox::indicator:checked:disabled {{
            background: {t['panel_border']};
            border-color: {t['panel_border']};
            image: url("{check_icon}");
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
        QToolTip, QTipLabel {{
            background-color: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
            padding: 4px 6px;
        }}
        QTipLabel QLabel {{
            background-color: transparent;
            color: {t['text']};
        }}
    """

def apply_app_style(app):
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
    pal.setColor(QPalette.ColorRole.Link, QColor(t["link"]))
    pal.setColor(QPalette.ColorRole.LinkVisited, QColor(t["link"]))
    pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(t["text_soft"]))
    app.setPalette(pal)
    font = QFont("Microsoft YaHei")
    font.setPixelSize(13)
    app.setFont(font)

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
    "mdi.folder-open": ["mdi.folder-open", "mdi.folder"],
    "mdi.chevron-down": ["mdi.chevron-down", "mdi.menu-down"],
    "mdi.chevron-right": ["mdi.chevron-right", "mdi.menu-right"],
    "mdi.play": ["mdi.play"],
    "mdi.stop": ["mdi.stop"],
    "mdi.pause": ["mdi.pause"],
    "mdi.arrow-up": ["mdi.arrow-up", "mdi.arrow-up-bold"],
    "mdi.arrow-down": ["mdi.arrow-down", "mdi.arrow-down-bold"],
    "mdi.power": ["mdi.power", "mdi.power-cycle"],
    "mdi.desktop-classic": ["mdi.desktop-classic", "mdi.monitor"],
    "mdi.chevron-left": ["mdi.chevron-left", "mdi.menu-left"],
    "mdi.chevron-up": ["mdi.chevron-up", "mdi.menu-up"],
    "mdi.refresh": ["mdi.refresh", "mdi.reload"],
    "mdi.magnify": ["mdi.magnify", "mdi.magnify-scan", "mdi.magnify-close"],
    "mdi.calendar": ["mdi.calendar", "mdi.calendar-month", "mdi.calendar-outline"],
}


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

    elif key in ("folder-open", "folder"):
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        path = QPainterPath()
        path.moveTo(10, 18)
        path.lineTo(26, 18)
        path.lineTo(32, 24)
        path.lineTo(54, 24)
        path.lineTo(54, 50)
        path.lineTo(10, 50)
        path.closeSubpath()
        p.drawPath(path)

    elif key in ("chevron-up", "menu-up"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawLine(16, 40, 32, 24)
        p.drawLine(32, 24, 48, 40)

    elif key in ("chevron-down", "menu-down"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawLine(16, 24, 32, 40)
        p.drawLine(32, 40, 48, 24)

    elif key in ("chevron-right", "menu-right"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawLine(24, 16, 40, 32)
        p.drawLine(40, 32, 24, 48)

    elif key in ("chevron-left", "menu-left"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawLine(40, 16, 24, 32)
        p.drawLine(24, 32, 40, 48)

    elif key == "play":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygonF([
            QPointF(20, 14), QPointF(48, 32), QPointF(20, 50)
        ]))

    elif key == "stop":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(16, 16, 32, 32), 4, 4)

    elif key == "pause":
        p.setBrush(c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(18, 14, 10, 36), 3, 3)
        p.drawRoundedRect(QRectF(36, 14, 10, 36), 3, 3)

    elif key == "arrow-up":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawLine(32, 48, 32, 16)
        p.drawLine(32, 16, 18, 30)
        p.drawLine(32, 16, 46, 30)

    elif key == "arrow-down":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawLine(32, 16, 32, 48)
        p.drawLine(32, 48, 18, 34)
        p.drawLine(32, 48, 46, 34)

    elif key == "power":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        p.drawArc(QRectF(12, 16, 40, 40), 90 * 16, 270 * 16)
        p.drawLine(32, 10, 32, 30)

    elif key in ("desktop-classic", "monitor"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        p.drawRoundedRect(QRectF(8, 12, 48, 30), 3, 3)
        p.drawLine(24, 48, 40, 48)
        p.drawLine(32, 42, 32, 48)

    elif key in ("refresh", "reload"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.0))
        p.drawArc(QRectF(10, 10, 44, 44), 40 * 16, 280 * 16)
        p.drawLine(44, 12, 54, 22)
        p.drawLine(54, 22, 44, 30)

    elif key in ("magnify", "magnify-scan", "magnify-close"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(5.5))
        p.drawEllipse(QRectF(10, 10, 34, 34))
        p.drawLine(40, 42, 54, 56)

    elif key in ("calendar", "calendar-month", "calendar-outline"):
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(stroke_pen(4.5))
        p.drawRoundedRect(QRectF(10, 14, 44, 40), 4, 4)
        p.drawLine(10, 26, 54, 26)
        p.drawLine(22, 9, 22, 19)
        p.drawLine(42, 9, 42, 19)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        for x in (22, 32, 42):
            p.drawEllipse(QPointF(x, 36), 2.3, 2.3)
            p.drawEllipse(QPointF(x, 45), 2.3, 2.3)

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


def resource_path(rel: str) -> str:
    bases = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bases.append(meipass)
    bases.append(os.path.dirname(os.path.abspath(__file__)))
    bases.append(os.path.dirname(sys.executable))
    for base in bases:
        p = os.path.join(base, rel)
        if os.path.exists(p):
            return p
    return os.path.join(bases[0], rel)


def app_icon() -> QIcon:
    p = resource_path("icon.ico")
    if os.path.exists(p):
        icon = QIcon(p)
        if not icon.isNull():
            return icon
    return ic("mdi.clock-outline", theme()["accent"])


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

def apply_dialog_primary_button_style(btn: QPushButton):
    t = theme()
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFixedSize(100, 36)
    btn.setStyleSheet(f"""
        QPushButton {{
            background: {t['accent']};
            color: #ffffff;
            border: 1px solid {t['accent']};
            border-radius: 6px;
            padding: 0 16px;
            font-size: 13px;
            font-weight: bold;
            outline: none;
        }}
        QPushButton:hover {{
            background: {t['accent_hover']};
            border-color: {t['accent_hover']};
        }}
        QPushButton:pressed {{
            background: {t['accent_hover']};
        }}
        QPushButton:disabled {{
            background: {t['panel']};
            color: {t['text_soft']};
            border-color: {t['panel_border']};
        }}
    """)


def apply_dialog_secondary_button_style(btn: QPushButton):
    t = theme()
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFixedSize(100, 36)
    btn.setStyleSheet(f"""
        QPushButton {{
            background: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
            border-radius: 6px;
            padding: 0 16px;
            font-size: 13px;
            outline: none;
        }}
        QPushButton:hover {{
            background: {t['tab_hover']};
            border-color: {t['accent']};
        }}
        QPushButton:pressed {{
            background: {t['panel_border']};
        }}
    """)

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
        if not b:
            continue
        b.setText(text)
        if std in (
            QDialogButtonBox.StandardButton.Ok,
            QDialogButtonBox.StandardButton.Yes,
        ):
            apply_dialog_primary_button_style(b)
        else:
            apply_dialog_secondary_button_style(b)
            b.ensurePolished()
            fm = b.fontMetrics()
            b.setMinimumWidth(max(72, fm.horizontalAdvance(text) + 36))
            b.setMinimumHeight(max(30, fm.height() + 10))
            b.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        b.setFixedSize(100, 36)

def align_message_box_checkbox_right(msg: QMessageBox, right_padding: int = 18):
    cb = msg.checkBox()
    if cb is None:
        return

    lay = msg.layout()
    if lay is None:
        return

    if isinstance(lay, QGridLayout):
        idx = lay.indexOf(cb)
        if idx >= 0:
            row, col, rs, cs = lay.getItemPosition(idx)
            lay.takeAt(idx)
            lay.addWidget(
                cb, row, col, rs, cs,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            lay.setColumnStretch(col, 1)

            spacer_col = col + cs
            if lay.itemAtPosition(row, spacer_col) is None:
                spacer = QSpacerItem(
                    right_padding, 0,
                    QSizePolicy.Policy.Fixed,
                    QSizePolicy.Policy.Minimum
                )
                lay.addItem(spacer, row, spacer_col, 1, 1)
    elif isinstance(lay, QBoxLayout):
        idx = lay.indexOf(cb)
        if idx >= 0:
            wrapper = QWidget(msg)
            wrapper.setStyleSheet("background: transparent;")
            h = QHBoxLayout(wrapper)
            h.setContentsMargins(0, 0, right_padding, 0)
            h.setSpacing(0)
            h.addStretch(1)
            h.addWidget(cb)
            lay.insertWidget(idx, wrapper, 1, Qt.AlignmentFlag.AlignRight)

def apply_theme_to_message_box(msg: QMessageBox):
    t = theme()
    pal = msg.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor(t["bg"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
    msg.setPalette(pal)

    check_icon = ensure_check_icon()
    check_hover_icon = ensure_check_hover_icon()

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
            padding: 5px 12px;
            min-width: 0px;
            min-height: 0px;
        }}
        QMessageBox QPushButton:hover {{
            background: {t['tab_hover']};
        }}
        QMessageBox QCheckBox {{
            color: {t['text']};
            spacing: 8px;
        }}
        QMessageBox QCheckBox::indicator {{
            width: 18px;
            height: 18px;
        }}
        QMessageBox QCheckBox::indicator:unchecked {{
            border: 1px solid {t['input_border']};
            background: {t['input_bg']};
            border-radius: 3px;
        }}
        QMessageBox QCheckBox::indicator:unchecked:hover {{
            border-color: {t['accent']};
            background: {t['input_bg']};
            image: url("{check_hover_icon}");
        }}
        QMessageBox QCheckBox::indicator:checked {{
            border: 1px solid {t['accent']};
            background: {t['accent']};
            border-radius: 3px;
            image: url("{check_icon}");
        }}
    """)

    msg.ensurePolished()

    buttons = msg.buttons()
    total_w = 0
    for b in buttons:
        b.ensurePolished()
        fm = b.fontMetrics()
        text_w = fm.horizontalAdvance(b.text())
        icon_w = 0
        if not b.icon().isNull():
            icon_w = b.iconSize().width() + 6
        min_w = max(72, text_w + icon_w + 30)
        min_h = max(32, fm.height() + 12)
        b.setMinimumWidth(min_w)
        b.setMinimumHeight(min_h)
        b.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        total_w += min_w

    if len(buttons) > 1:
        total_w += 12 * (len(buttons) - 1)

    min_dialog_w = max(340, total_w + 72)

    for lbl in msg.findChildren(QLabel):
        try:
            lbl.ensurePolished()
            w = lbl.sizeHint().width() + 72
            if w > min_dialog_w:
                min_dialog_w = w
        except Exception:
            pass

    cb = msg.checkBox()
    if cb is not None:
        try:
            cb.ensurePolished()
            align_message_box_checkbox_right(msg)
            QTimer.singleShot(0, lambda m=msg: align_message_box_checkbox_right(m))
            w = cb.sizeHint().width() + 96
            if w > min_dialog_w:
                min_dialog_w = w
        except Exception:
            pass

    msg.setMinimumWidth(min_dialog_w)
    msg.adjustSize()
    align_message_box_checkbox_right(msg)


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
                outline: none;
            }}
            QPushButton:hover {{ background: {th['accent_hover']}; }}
            QPushButton:pressed {{ background: {th['accent_hover']}; }}
            QPushButton:focus {{ outline: none; }}
        """)

        self.file_btn.ensurePolished()
        fm = self.file_btn.fontMetrics()
        icon_w = self.file_btn.iconSize().width() + 6 if not self.file_btn.icon().isNull() else 0
        self.file_btn.setMinimumWidth(
            max(96, fm.horizontalAdvance(self.file_btn.text()) + icon_w + 32)
        )
        self.file_btn.setMinimumHeight(max(30, fm.height() + 12))
        self.file_btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.file_btn.clicked.connect(self.choose_file)
        top.addWidget(self.file_btn)
        layout.addLayout(top)

        self.refresh_btn = QPushButton(ic("mdi.refresh", th["text"]), "刷新")
        self.refresh_btn.setIconSize(QSize(16, 16))
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setStyleSheet(f"""
            QPushButton {{
                background: {th['card_bg']};
                color: {th['text']};
                border: 1px solid {th['border']};
                border-radius: 6px;
                padding: 5px 12px;
                outline: none;
            }}
            QPushButton:hover {{ background: {th['tab_hover']}; }}
        """)
        self.refresh_btn.clicked.connect(self.reload_processes)
        top.addWidget(self.refresh_btn)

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
        self.alias_edit = QLineEdit()
        self.alias_edit.setPlaceholderText("可选，留空则显示原名")
        form.addRow("进程名：", self.name_edit)
        form.addRow("进程路径：", self.path_edit)
        form.addRow("显示别名：", self.alias_edit)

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

        QTimer.singleShot(0, lambda box=btns: [
            b.setFixedSize(100, 36) for b in box.buttons()
        ])

        self.items = []
        self.load_processes()
        self.search.textChanged.connect(self.filter_list)
        self.table.itemSelectionChanged.connect(self.on_select)

        self.setStyleSheet(theme_qss())

    def reload_processes(self):
        self.load_processes()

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
        self.filter_list(self.search.text())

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
        alias = self.alias_edit.text().strip()
        self.result_data = (name, match_type, path, alias)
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
        self.alias_btn = QPushButton(ic("mdi.pencil", th["text"]), "设置别名")
        self.del_btn = QPushButton(ic("mdi.delete", "#ffffff"), "删除选中进程")
        self.add_btn.setIconSize(QSize(16, 16))
        self.alias_btn.setIconSize(QSize(16, 16))
        self.del_btn.setIconSize(QSize(16, 16))

        self.add_btn.setStyleSheet(f"""
            QPushButton{{
                background:{th['accent']};
                color:white;
                border:none;
                border-radius:6px;
                padding:5px 12px;
                outline:none;
            }}
            QPushButton:hover{{background:{th['accent_hover']};}}
            QPushButton:pressed{{background:{th['accent_hover']};}}
            QPushButton:focus{{outline:none;}}
        """)
        self.alias_btn.setStyleSheet(f"""
            QPushButton{{
                background:{th['card_bg']};
                color:{th['text']};
                border:1px solid {th['border']};
                border-radius:6px;
                padding:5px 12px;
                outline:none;
            }}
            QPushButton:hover{{background:{th['tab_hover']};}}
            QPushButton:pressed{{background:{th['panel_border']};}}
            QPushButton:focus{{outline:none;}}
        """)
        self.del_btn.setStyleSheet(f"""
            QPushButton{{
                background:{th['danger_btn']};
                color:white;
                border:none;
                border-radius:6px;
                padding:5px 12px;
                outline:none;
            }}
            QPushButton:hover{{background:{th['danger_btn_hover']};}}
            QPushButton:pressed{{background:{th['danger_btn_hover']};}}
            QPushButton:focus{{outline:none;}}
        """)

        for b in (self.add_btn, self.alias_btn, self.del_btn):
            b.ensurePolished()
            fm = b.fontMetrics()
            icon_w = b.iconSize().width() + 6 if not b.icon().isNull() else 0
            b.setMinimumWidth(max(86, fm.horizontalAdvance(b.text()) + icon_w + 32))
            b.setMinimumHeight(max(30, fm.height() + 12))
            b.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        row.addWidget(self.add_btn)
        row.addWidget(self.alias_btn)
        row.addWidget(self.del_btn)
        row.addStretch()
        layout.addLayout(row)

        self.add_btn.clicked.connect(self.add_process)
        self.alias_btn.clicked.connect(self.set_process_alias)
        self.del_btn.clicked.connect(self.del_process)

        self.on_after_save = None
        self._pending_accept = False

        btns = QDialogButtonBox()
        self.cancel_btn = btns.addButton("取消", QDialogButtonBox.ButtonRole.RejectRole)
        self.ok_btn = LoadingButton("确定")
        btns.addButton(self.ok_btn, QDialogButtonBox.ButtonRole.AcceptRole)

        apply_dialog_primary_button_style(self.ok_btn)
        apply_dialog_secondary_button_style(self.cancel_btn)

        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        layout.addWidget(btns)

        if task:
            for r in self.db.get_processes(self.task_id, include_deleted=True):
                self.processes.append({
                    "id": r["id"],
                    "name": r["name"],
                    "match_type": r["match_type"],
                    "path": r["path"] or "",
                    "alias": r["alias"] or "",
                    "deleted": bool(r["deleted"])
                })
        self.refresh_list()

        self.setStyleSheet(theme_qss())

    def refresh_list(self):
        self.listw.clear()
        for i, p in enumerate(self.processes):
            if p["deleted"]:
                continue
            mt = "按名称" if p["match_type"] == "name" else "按路径"
            disp = proc_display_name(p)
            text = f"{disp}  [{mt}]"
            item = QListWidgetItem(text)
            item.setIcon(process_icon(p["name"], p["path"]))
            item.setData(Qt.ItemDataRole.UserRole, i)
            tips = []
            if (p.get("alias") or "").strip():
                tips.append(display_proc_name(p["name"]))
            if p.get("path"):
                tips.append(p["path"])
            if tips:
                item.setToolTip("\n".join(tips))
            self.listw.addItem(item)

    def add_process(self):
        dlg = ProcessSelectDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        name, match_type, path, alias = dlg.result_data
        name = display_proc_name(name)
        alias = (alias or "").strip()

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
                    p["alias"] = alias
                    self.refresh_list()
                    return
                if alias != (p.get("alias") or "").strip():
                    p["alias"] = alias
                    self.refresh_list()
                    show_message(self, "提示", "该进程已在追踪列表中，已更新别名")
                else:
                    show_message(self, "提示", "该进程已在追踪列表中")
                return

        self.processes.append({
            "id": None,
            "name": name,
            "match_type": match_type,
            "path": path,
            "alias": alias,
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

    def set_process_alias(self):
        item = self.listw.currentItem()
        if not item:
            show_message(self, "提示", "请先选择要设置别名的进程")
            return
        idx = item.data(Qt.ItemDataRole.UserRole)
        p = self.processes[idx]
        current = p.get("alias", "") or ""
        text, ok = QInputDialog.getText(
            self,
            "设置进程别名",
            f"为 {display_proc_name(p['name'])} 设置显示别名（留空则显示原名）：",
            QLineEdit.EchoMode.Normal,
            current
        )
        if not ok:
            return
        p["alias"] = text.strip()
        self.refresh_list()

    def accept(self):
        if self._pending_accept:
            return
        self._pending_accept = True
        self.ok_btn.set_loading(True)
        self.cancel_btn.setEnabled(False)
        QApplication.processEvents()
        QTimer.singleShot(0, self._do_accept)

    def _do_accept(self):
        try:
            name = self.name_edit.text().strip()
            if not name:
                raise ValueError("任务名称不能为空")

            if self.task_id is None:
                self.task_id = self.db.create_task(name)
            else:
                self.db.update_task_name(self.task_id, name)

            for p in self.processes:
                if p["id"] is None:
                    if not p["deleted"]:
                        self.db.add_process(
                            self.task_id, p["name"], p["match_type"],
                            p["path"], p.get("alias", "")
                        )
                else:
                    self.db.update_process_deleted(p["id"], 1 if p["deleted"] else 0)
                    self.db.update_process_alias(p["id"], p.get("alias", ""))
        except Exception as e:
            self._pending_accept = False
            self.ok_btn.set_loading(False)
            self.cancel_btn.setEnabled(True)
            show_message(self, "错误", f"保存失败：{e}", QMessageBox.Icon.Critical)
            return

        if self.on_after_save is not None:
            try:
                self.on_after_save(self.task_id)
            except Exception as e:
                print(f"after_save error: {e}")

        self._pending_accept = False
        self.ok_btn.set_loading(False)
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

        self.setStyleSheet(theme_qss())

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

        self.setStyleSheet(theme_qss())


def _format_runtime_timestamp(ts) -> str:
    if ts is None:
        return "—"
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError, OverflowError):
        return str(ts)


def _runtime_session_state(row: dict, now: Optional[float] = None) -> str:
    """区分已结束、尚未结束，以及后台仍在持续更新的记录。"""
    if row.get("end_ts") is None:
        return "open"
    if now is None:
        now = now_ts()
    try:
        if now - float(row["end_ts"]) <= 15.0:
            return "live"
    except (TypeError, ValueError):
        pass
    return "done"


def _set_calendar_navigation_icons(cal: QCalendarWidget, t: Optional[dict] = None):
    """用主题化的箭头替换日历自带的黑色导航箭头。"""
    if t is None:
        t = theme()
    try:
        for btn in cal.findChildren(QToolButton):
            name = (btn.objectName() or "").lower()
            if "prev" in name:
                btn.setArrowType(Qt.ArrowType.NoArrow)
                btn.setIcon(ic("mdi.chevron-left", t["text_strong"]))
                btn.setIconSize(QSize(18, 18))
                btn.setText("")
            elif "next" in name:
                btn.setArrowType(Qt.ArrowType.NoArrow)
                btn.setIcon(ic("mdi.chevron-right", t["text_strong"]))
                btn.setIconSize(QSize(18, 18))
                btn.setText("")
    except RuntimeError:
        pass


class _CalendarHoverDelegate(QStyledItemDelegate):
    """让 hover 只作用于日期格，不作用于顶部的星期表头。"""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if index.row() == 0:
            option.state &= ~QStyle.StateFlag.State_MouseOver


def _style_calendar_widget(cal: QCalendarWidget, first_day_weekday=None):
    """统一放大并美化日期选择器，周末使用主题化的柔和强调色。"""
    t = theme()
    if first_day_weekday is None:
        first_day_weekday = Qt.DayOfWeek.Monday
    cal.setGridVisible(False)
    cal.setVerticalHeaderFormat(
        QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader
    )
    cal.setFirstDayOfWeek(first_day_weekday)
    cal.setMinimumSize(392, 316)
    font = QFont("Microsoft YaHei")
    font.setPixelSize(14)
    cal.setFont(font)
    try:
        cal.verticalHeader().setMinimumSectionSize(30)
        cal.verticalHeader().setDefaultSectionSize(34)
    except Exception:
        pass

    pal = cal.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Base, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(t["accent"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    cal.setPalette(pal)

    header_fmt = QTextCharFormat()
    header_fmt.setForeground(QColor(t["text_muted"]))
    header_fmt.setFontWeight(QFont.Weight.DemiBold)
    cal.setHeaderTextFormat(header_fmt)

    weekday_fmt = QTextCharFormat()
    weekday_fmt.setForeground(QColor(t["text"]))
    weekday_fmt.setFontWeight(QFont.Weight.Medium)
    for day in (
            Qt.DayOfWeek.Monday,
            Qt.DayOfWeek.Tuesday,
            Qt.DayOfWeek.Wednesday,
            Qt.DayOfWeek.Thursday,
            Qt.DayOfWeek.Friday,
    ):
        cal.setWeekdayTextFormat(day, weekday_fmt)

    weekend_fmt = QTextCharFormat()
    weekend_fmt.setForeground(QColor(t["calendar_weekend"]))
    weekend_fmt.setFontWeight(QFont.Weight.Medium)
    cal.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend_fmt)
    cal.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend_fmt)

    cal.setStyleSheet(f"""
        QCalendarWidget {{
            background: {t['card_bg']};
            border: 1px solid {t['border']};
            border-radius: 10px;
        }}
        QCalendarWidget QWidget#qt_calendar_navigationbar {{
            background: {t['panel']};
            border-bottom: 1px solid {t['border']};
            border-top-left-radius: 10px;
            border-top-right-radius: 10px;
            min-height: 44px;
        }}
        QCalendarWidget QToolButton {{
            color: {t['text_strong']};
            background: transparent;
            border: none;
            border-radius: 6px;
            padding: 6px 9px;
            font-size: 14px;
            font-weight: 600;
        }}
        QCalendarWidget QToolButton:hover {{
            background: {t['tab_hover']};
        }}
        QCalendarWidget QToolButton:pressed {{
            background: {t['panel_border']};
        }}
        QCalendarWidget QMenu {{
            background: {t['card_bg']};
            color: {t['text']};
            border: 1px solid {t['border']};
        }}
        QCalendarWidget QTableView {{
            background: {t['card_bg']};
            alternate-background-color: {t['card_bg']};
            color: {t['text']};
            selection-background-color: {t['accent']};
            selection-color: #ffffff;
            border: none;
            outline: none;
            font-size: 14px;
        }}
        QCalendarWidget QHeaderView::section {{
            background: {t['card_bg']};
            color: {t['text_muted']};
            border: none;
            padding: 7px 0px;
            font-size: 12px;
            font-weight: 600;
        }}
        QCalendarWidget QAbstractItemView:disabled {{
            color: {t['text_soft']};
        }}
        QCalendarWidget QAbstractItemView::item:hover {{
            background: {t['tab_hover']};
            border-radius: 6px;
        }}
        QCalendarWidget QAbstractItemView::item:selected {{
            background: {t['accent']};
            color: #ffffff;
            border-radius: 6px;
        }}
        QCalendarWidget QAbstractItemView::item:selected:hover {{
            background: {t['accent_hover']};
            color: #ffffff;
            border-radius: 6px;
        }}
    """)
    view = cal.findChild(QTableView)
    if view is not None:
        delegate = _CalendarHoverDelegate(view)
        view.setItemDelegate(delegate)
        # 视图不接管委托对象，保留 Python 引用直到日历销毁。
        cal._calendar_hover_delegate = delegate
    _set_calendar_navigation_icons(cal, t)
    QTimer.singleShot(0, lambda c=cal, th=t: _set_calendar_navigation_icons(c, th))


class DateTimePopup(QFrame):
    """紧贴日期时间输入框下方弹出的无边框日期时间面板。"""

    accepted = Signal(object)

    def __init__(self, initial: datetime, parent=None, include_time: bool = True):
        super().__init__(
            parent,
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._include_time = include_time
        t = theme()
        self.setStyleSheet(theme_qss() + f"""
            QFrame#dateTimePopupPanel {{
                background: {t['card_bg']};
                border: 1px solid {t['border']};
                border-radius: 12px;
            }}
        """)
        # 顶层窗口保持透明以显示圆角，实际背景由内层 QFrame 绘制。
        # 直接把背景画在 WA_TranslucentBackground 的顶层窗口上时，
        # 深色主题下会出现透明区域被系统浅色窗口背景填充的问题。
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        self.panel = QFrame()
        self.panel.setObjectName("dateTimePopupPanel")
        outer_layout.addWidget(self.panel)
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        self.calendar = QCalendarWidget()
        self.calendar.setSelectedDate(
            QDate(initial.year, initial.month, initial.day)
        )
        _style_calendar_widget(self.calendar)
        layout.addWidget(self.calendar, 1)

        self.hour_spin = None
        self.minute_spin = None
        self.second_spin = None
        if include_time:
            separator = QFrame()
            separator.setFixedHeight(1)
            separator.setStyleSheet(f"background: {t['border']}; border: none;")
            layout.addWidget(separator)

            time_row = QHBoxLayout()
            time_row.setSpacing(6)
            time_row.addStretch(1)
            time_row.addWidget(QLabel("时间："))
            self.hour_spin = self._make_time_spin(23, initial.hour)
            self.minute_spin = self._make_time_spin(59, initial.minute)
            self.second_spin = self._make_time_spin(59, initial.second)
            for spin, unit in (
                    (self.hour_spin, "时"),
                    (self.minute_spin, "分"),
                    (self.second_spin, "秒"),
            ):
                time_row.addWidget(spin)
                time_row.addWidget(QLabel(unit))
                time_row.addSpacing(4)
            time_row.addStretch(1)
            layout.addLayout(time_row)

        self.preview_lbl = QLabel()
        self.preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_lbl.setStyleSheet(
            f"color:{t['text_muted']}; font-size:13px; "
            "border:none; background:transparent;"
        )
        layout.addWidget(self.preview_lbl)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self.now_btn = QPushButton("此刻" if include_time else "今天")
        self.now_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.now_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {t['link']};
                padding: 4px 6px;
                font-weight: 600;
                outline: none;
            }}
            QPushButton:hover {{
                color: {t['link_hover_text']};
            }}
        """)
        self.now_btn.clicked.connect(self._set_now)
        bottom.addWidget(self.now_btn)
        bottom.addStretch(1)
        self.cancel_btn = QPushButton("取消")
        self.ok_btn = QPushButton("确定")
        apply_dialog_secondary_button_style(self.cancel_btn)
        apply_dialog_primary_button_style(self.ok_btn)
        self.cancel_btn.clicked.connect(self.close)
        self.ok_btn.clicked.connect(self._accept)
        bottom.addWidget(self.cancel_btn)
        bottom.addWidget(self.ok_btn)
        layout.addLayout(bottom)

        self.calendar.selectionChanged.connect(self._update_preview)
        self.calendar.currentPageChanged.connect(self._update_preview)
        if include_time:
            for spin in (self.hour_spin, self.minute_spin, self.second_spin):
                spin.valueChanged.connect(self._update_preview)
        self._update_preview()

    def _make_time_spin(self, maximum: int, value: int) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(0, maximum)
        spin.setValue(value)
        spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spin.setFixedWidth(74)
        spin.setAccelerated(True)
        return spin

    def selected_datetime(self) -> datetime:
        d = self.calendar.selectedDate()
        if not self._include_time:
            return datetime(d.year(), d.month(), d.day())
        return datetime(
            d.year(), d.month(), d.day(),
            self.hour_spin.value(), self.minute_spin.value(),
            self.second_spin.value(),
        )

    def _update_preview(self, *_args):
        fmt = "%Y-%m-%d %H:%M:%S" if self._include_time else "%Y-%m-%d"
        value = self.selected_datetime().strftime(fmt)
        self.preview_lbl.setText(f"将设置为：{value}")

    def _set_now(self):
        current = datetime.now()
        self.calendar.setSelectedDate(
            QDate(current.year, current.month, current.day)
        )
        if self._include_time:
            self.hour_spin.setValue(current.hour)
            self.minute_spin.setValue(current.minute)
            self.second_spin.setValue(current.second)
        self._update_preview()

    def _accept(self):
        self.accepted.emit(self.selected_datetime())
        self.close()

    def show_under(self, anchor: QWidget):
        """把无边框浮层放在输入控件正下方，空间不足时自动翻转/贴边。"""
        self.ensurePolished()
        self.setFixedWidth(max(424, anchor.width()))
        self.adjustSize()
        width = self.width()
        height = self.sizeHint().height()
        pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 4))
        screen = anchor.screen() or QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            if pos.x() + width > avail.right() + 1:
                pos.setX(max(avail.left(), avail.right() - width + 1))
            if pos.y() + height > avail.bottom() + 1:
                above = anchor.mapToGlobal(QPoint(0, -height - 4))
                if above.y() >= avail.top():
                    pos = above
                else:
                    pos.setY(max(avail.top(), avail.bottom() - height + 1))
        self.setGeometry(pos.x(), pos.y(), width, height)
        self.show()
        self.raise_()
        self.calendar.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        super().keyPressEvent(event)


class DateTimeField(QWidget):
    """可直接输入、也可通过日历按钮选择日期或日期时间的组合控件。"""

    FORMATS = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
    )
    DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d")

    def __init__(self, parent=None, *, date_only: bool = False):
        super().__init__(parent)
        t = theme()
        self.date_only = bool(date_only)
        self._formats = self.DATE_FORMATS if self.date_only else self.FORMATS
        self._value: Optional[datetime] = None
        self._popup = None
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(
            "YYYY-MM-DD" if self.date_only else "YYYY-MM-DD HH:MM:SS"
        )
        self.edit.setMinimumHeight(36)
        self.button = QPushButton()
        self.button.setIcon(ic("mdi.calendar", t["text"]))
        self.button.setIconSize(QSize(19, 19))
        self.button.setFixedSize(40, 36)
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.button.setToolTip("选择日期" if self.date_only else "选择日期和时间")
        self.button.setAutoDefault(False)
        self.button.setStyleSheet(f"""
            QPushButton {{
                background: {t['card_bg']};
                border: 1px solid {t['input_border']};
                border-radius: 6px;
                padding: 0;
                outline: none;
            }}
            QPushButton:hover {{
                background: {t['tab_hover']};
                border-color: {t['accent']};
            }}
            QPushButton:pressed {{
                background: {t['panel_border']};
            }}
        """)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(self.edit, 1)
        row.addWidget(self.button)
        self.error_lbl = QLabel()
        self.error_lbl.setWordWrap(True)
        self.error_lbl.setStyleSheet(
            f"color:{t['danger']}; font-size:12px; "
            "border:none; background:transparent;"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        layout.addLayout(row)
        layout.addWidget(self.error_lbl)
        self.edit.textChanged.connect(self._refresh_state)
        self.button.clicked.connect(self._open_picker)
        self.error_lbl.hide()

    def _parse(self, text: str) -> Optional[datetime]:
        raw = (text or "").strip()
        if not raw:
            return None
        for fmt in self._formats:
            try:
                return datetime.strptime(raw, fmt)
            except ValueError:
                continue
        return None

    def _refresh_state(self, *_args):
        raw = self.edit.text().strip()
        parsed = self._parse(raw)
        self._value = parsed
        t = theme()
        if parsed is not None:
            self.error_lbl.hide()
            self.edit.setStyleSheet("")
            return True
        if self.date_only:
            if not raw:
                message = "请输入日期，格式：YYYY-MM-DD"
            else:
                message = "日期无效，请检查后按 YYYY-MM-DD 输入"
        elif not raw:
            message = "请输入日期时间，格式：YYYY-MM-DD HH:MM:SS"
        else:
            message = "日期时间无效，请检查后按 YYYY-MM-DD HH:MM:SS 输入"
        self.error_lbl.setText(message)
        self.error_lbl.show()
        self.edit.setStyleSheet(f"""
            QLineEdit {{
                background: {t['input_bg']};
                color: {t['text']};
                border: 1px solid {t['danger']};
                border-radius: 6px;
                padding: 4px 8px;
            }}
        """)
        return False

    def _open_picker(self):
        if self._popup is not None:
            try:
                self._popup.close()
                self._popup.deleteLater()
            except RuntimeError:
                pass
        initial = self._value or datetime.now()
        popup = DateTimePopup(initial, self, include_time=not self.date_only)
        self._popup = popup
        popup.accepted.connect(self.set_datetime)
        popup.show_under(self.edit)

    def set_timestamp(self, ts: float):
        try:
            self.set_datetime(datetime.fromtimestamp(float(ts)))
        except (TypeError, ValueError, OSError, OverflowError):
            self.edit.clear()

    def set_datetime(self, value: datetime):
        fmt = "%Y-%m-%d" if self.date_only else "%Y-%m-%d %H:%M:%S"
        self.edit.setText(value.strftime(fmt))
        self.edit.setCursorPosition(0)

    def set_date(self, value: date):
        self.set_datetime(datetime(value.year, value.month, value.day))

    def value(self) -> Optional[datetime]:
        return self._value

    def date_value(self) -> Optional[date]:
        return self._value.date() if self._value is not None else None

    def is_valid(self) -> bool:
        return self._value is not None

    def timestamp(self) -> Optional[float]:
        return self._value.timestamp() if self._value is not None else None


class ClearableLineEdit(QLineEdit):
    """带独立清除按钮的输入框，确保指针与悬停高亮由应用完全控制。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        t = theme()
        self._clear_button = QToolButton(self)
        self._clear_button.setObjectName("lineEditClearButton")
        self._clear_button.setIcon(ic("mdi.close", "#ffffff"))
        self._clear_button.setIconSize(QSize(13, 13))
        self._clear_button.setFixedSize(24, 24)
        self._clear_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._clear_button.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._clear_button.setToolTip("清除输入内容")
        self._clear_button.setAccessibleName("清除搜索内容")
        self._clear_button.setStyleSheet(f"""
            QToolButton#lineEditClearButton {{
                background: {t['text_soft']};
                border: none;
                border-radius: 12px;
                padding: 0;
            }}
            QToolButton#lineEditClearButton:hover {{
                background: {t['accent']};
            }}
            QToolButton#lineEditClearButton:pressed {{
                background: {t['accent_hover']};
            }}
        """)
        self._clear_button.clicked.connect(self._clear_input)
        self.textChanged.connect(self._sync_clear_button)
        self._sync_clear_button()

    def _clear_input(self):
        self.clear()
        self.setFocus()

    def _sync_clear_button(self, *_args):
        has_text = bool(self.text())
        self._clear_button.setVisible(has_text)
        self.setTextMargins(0, 0, self._clear_button.width() + 10 if has_text else 0, 0)
        self._position_clear_button()

    def _position_clear_button(self):
        x = self.width() - self._clear_button.width() - 6
        y = (self.height() - self._clear_button.height()) // 2
        self._clear_button.move(max(0, x), max(0, y))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_clear_button()


class RuntimeSessionEditDialog(QDialog):
    """新增或编辑一条 sessions 运行时段记录。"""

    def __init__(self, db: DB, session=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.session = dict(session) if session is not None else None
        self.session_id = int(self.session["id"]) if self.session is not None else None
        editing = self.session is not None
        self.setWindowTitle("编辑运行记录" if editing else "新增运行记录")
        self.resize(560, 520)
        self.setMinimumWidth(520)

        t = theme()
        self.setStyleSheet(theme_qss())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 18)
        layout.setSpacing(12)

        title = QLabel("编辑运行记录" if editing else "新增运行记录")
        title.setStyleSheet(
            f"font-size:18px; font-weight:bold; color:{t['text_strong']}; "
            "border:none; background:transparent;"
        )
        layout.addWidget(title)

        if editing:
            hint_text = (
                "任务和监控进程为只读，仅可修改开始和结束时间。时间使用本机时间，"
                "精确到秒，可直接输入（YYYY-MM-DD HH:MM:SS）或点击日历按钮选择。"
            )
        else:
            hint_text = (
                "请选择任务和监控进程。时间使用本机时间，精确到秒，可直接输入"
                "（YYYY-MM-DD HH:MM:SS）或点击右侧日历按钮选择日期和时间。"
            )
        hint = QLabel(hint_text)
        hint.setStyleSheet(
            f"font-size:12px; color:{t['text_muted']}; "
            "border:none; background:transparent;"
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        if editing and _runtime_session_state(self.session) == "live":
            warn = QLabel(
                "此记录仍在由后台监控进程更新，修改后的结束时间可能会被自动覆盖。"
            )
            warn.setWordWrap(True)
            warn.setStyleSheet(
                f"color:{t['warning']}; border:none; background:transparent; "
                "padding:2px 0;"
            )
            layout.addWidget(warn)

        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.task_combo = HoverComboBox()
        self.task_combo.setMinimumWidth(280)
        tasks = list(self.db.get_tasks())
        for task in tasks:
            self.task_combo.addItem(task["name"], int(task["id"]))
        if editing:
            idx = self.task_combo.findData(int(self.session["task_id"]))
            if idx >= 0:
                self.task_combo.setCurrentIndex(idx)
        readonly_suffix = "（只读）" if editing else ""
        form.addRow(f"任务{readonly_suffix}：", self.task_combo)

        self.process_combo = HoverComboBox()
        self.process_combo.setMinimumWidth(280)
        form.addRow(f"监控进程{readonly_suffix}：", self.process_combo)
        if editing:
            readonly_tip = "任务和监控进程在记录创建后固定，不可修改。"
            self.task_combo.setEnabled(False)
            self.process_combo.setEnabled(False)
            self.task_combo.setToolTip(readonly_tip)
            self.process_combo.setToolTip(readonly_tip)
            readonly_combo_qss = """
                QComboBox::drop-down {
                    border: none;
                    width: 0px;
                }
                QComboBox::down-arrow {
                    image: none;
                    width: 0px;
                    height: 0px;
                }
            """
            self.task_combo.setStyleSheet(readonly_combo_qss)
            self.process_combo.setStyleSheet(readonly_combo_qss)

        self.start_field = DateTimeField()
        form.addRow("开始时间：", self.start_field)

        self.end_field = DateTimeField()
        form.addRow("结束时间：", self.end_field)

        self.duration_lbl = QLabel()
        self.duration_lbl.setMinimumWidth(220)
        form.addRow("运行时长：", self.duration_lbl)
        layout.addLayout(form)
        layout.addStretch(1)

        if editing:
            start_ts = float(self.session["start_ts"])
            end_ts = self.session["end_ts"]
            if end_ts is None or float(end_ts) < start_ts:
                end_ts = now_ts()
            selected_pid = int(self.session["process_id"])
        else:
            end_ts = now_ts()
            start_ts = end_ts - 3600.0
            selected_pid = None

        self.start_field.set_timestamp(start_ts)
        self.end_field.set_timestamp(end_ts)
        self._fill_processes(selected_pid)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        localize_dialog_buttons(btns)
        self.ok_btn = btns.button(QDialogButtonBox.StandardButton.Ok)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.task_combo.currentIndexChanged.connect(self._on_task_changed)
        self.start_field.edit.textChanged.connect(self._validate_form)
        self.end_field.edit.textChanged.connect(self._validate_form)
        self._validate_form()

    def _fill_processes(self, selected_pid: Optional[int] = None):
        task_id = self.task_combo.currentData()
        self.process_combo.blockSignals(True)
        self.process_combo.clear()
        if task_id is not None:
            for proc in self.db.get_processes(int(task_id), include_deleted=True):
                label = proc_display_name(proc)
                if proc["deleted"]:
                    label += "（已删除）"
                self.process_combo.addItem(label, int(proc["id"]))
                idx = self.process_combo.count() - 1
                self.process_combo.setItemData(
                    idx,
                    f"原名：{display_proc_name(proc['name'])}",
                    Qt.ItemDataRole.ToolTipRole,
                )
        if selected_pid is not None:
            idx = self.process_combo.findData(int(selected_pid))
            if idx >= 0:
                self.process_combo.setCurrentIndex(idx)
        elif self.process_combo.count() > 0:
            self.process_combo.setCurrentIndex(0)
        self.process_combo.blockSignals(False)

    def _on_task_changed(self, *_args):
        self._fill_processes()
        self._validate_form()

    def _validate_form(self, *_args):
        t = theme()
        start = self.start_field.value()
        end = self.end_field.value()
        valid = start is not None and end is not None
        seconds = None
        if valid:
            seconds = int((end - start).total_seconds())
            if seconds <= 0:
                valid = False
                message = "结束时间必须晚于开始时间"
                color = t["danger"]
            else:
                message = f"{fmt_hms(seconds)}（{seconds} 秒）"
                color = t["success"]
        else:
            message = "请先修正上方的时间输入"
            color = t["danger"]
        self.duration_lbl.setText(message)
        self.duration_lbl.setStyleSheet(
            f"color:{color}; border:none; background:transparent;"
        )
        if hasattr(self, "ok_btn") and self.ok_btn is not None:
            has_process = self.process_combo.currentData() is not None
            self.ok_btn.setEnabled(bool(valid and has_process))

    def accept(self):
        if self.session is not None:
            # 任务与进程是记录的固定归属，保存时始终使用原始值。
            task_id = int(self.session["task_id"])
            process_id = int(self.session["process_id"])
        else:
            task_id = self.task_combo.currentData()
            process_id = self.process_combo.currentData()
        if task_id is None:
            show_message(self, "提示", "请先新建任务。", QMessageBox.Icon.Warning)
            return
        if process_id is None:
            show_message(
                self, "提示", "当前任务没有可用的追踪进程，请先添加进程。",
                QMessageBox.Icon.Warning,
            )
            return
        if not self.start_field.is_valid() or not self.end_field.is_valid():
            self._validate_form()
            return
        start_ts = float(self.start_field.timestamp())
        end_ts = float(self.end_field.timestamp())
        if end_ts <= start_ts:
            self._validate_form()
            self.end_field.edit.setFocus()
            return
        try:
            if self.session_id is None:
                self.session_id = self.db.add_runtime_session(
                    int(task_id), int(process_id), start_ts, end_ts
                )
            else:
                self.db.update_runtime_session(
                    self.session_id, int(task_id), int(process_id),
                    start_ts, end_ts
                )
        except Exception as e:
            show_message(self, "保存失败", str(e), QMessageBox.Icon.Critical)
            return
        super().accept()


class RuntimeDataDialog(QDialog):
    """管理所有任务的进程运行时间明细（sessions 表）。"""

    STATE_TEXT = {
        "live": "● 监控中",
        "open": "缺少结束时间",
        "done": "已结束",
    }

    def __init__(self, db: DB, parent=None):
        super().__init__(parent)
        self.db = db
        self.data_changed = False
        self._rows: List[dict] = []
        self._filtered_rows: List[dict] = []
        self._applied_query = ""
        self._page = 0
        self._page_size = 50
        self.setWindowTitle("修改数据")
        self.resize(1220, 740)
        self.setMinimumSize(1020, 580)

        t = theme()
        self.setStyleSheet(theme_qss() + """
            QTableWidget::item { padding: 6px 8px; }
            QHeaderView::section { padding: 7px 8px; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(10)
        head_icon = QLabel()
        head_icon.setPixmap(ic("mdi.pencil", t["accent"]).pixmap(28, 28))
        head_icon.setFixedSize(28, 28)
        header.addWidget(head_icon)
        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel("运行时间明细")
        title.setStyleSheet(
            f"font-size:18px; font-weight:bold; color:{t['text_strong']}; "
            "border:none; background:transparent;"
        )
        desc = QLabel("管理所有任务下监控进程的运行时段；修改会立即影响统计、图表与日记中的时长。")
        desc.setStyleSheet(
            f"font-size:12px; color:{t['text_muted']}; "
            "border:none; background:transparent;"
        )
        title_box.addWidget(title)
        title_box.addWidget(desc)
        header.addLayout(title_box)
        header.addStretch(1)
        root.addLayout(header)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.add_btn = self._make_toolbar_button("新增记录", "mdi.plus", "primary")
        self.edit_btn = self._make_toolbar_button("编辑选中", "mdi.pencil", "normal")
        self.delete_btn = self._make_toolbar_button("删除选中", "mdi.delete", "danger")
        self.refresh_btn = self._make_toolbar_button("刷新", "mdi.refresh", "normal")
        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.delete_btn)
        toolbar.addStretch(1)
        toolbar.addWidget(self.refresh_btn)
        root.addLayout(toolbar)

        content = QHBoxLayout()
        content.setSpacing(12)

        sidebar = QVBoxLayout()
        sidebar.setSpacing(6)
        task_title = QLabel("任务分类")
        task_title.setStyleSheet(
            f"font-size:13px; font-weight:bold; color:{t['text']}; "
            "border:none; background:transparent;"
        )
        sidebar.addWidget(task_title)
        self.task_list = QListWidget()
        self.task_list.setObjectName("runtimeTaskList")
        self.task_list.setFixedWidth(210)
        self.task_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.task_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.task_list.setStyleSheet(f"""
            QListWidget#runtimeTaskList {{
                background: {t['panel']};
                border: 1px solid {t['border']};
                border-radius: 8px;
                padding: 6px;
                outline: none;
            }}
            QListWidget#runtimeTaskList::item {{
                padding: 9px 8px;
                margin: 2px 0;
                border-radius: 6px;
                color: {t['text']};
            }}
            QListWidget#runtimeTaskList::item:hover {{
                background: {t['tab_hover']};
                color: {t['text_strong']};
            }}
            QListWidget#runtimeTaskList::item:selected {{
                background: {t['tab_selected']};
                color: {t['tab_selected_text']};
            }}
        """)
        sidebar.addWidget(self.task_list, 1)
        content.addLayout(sidebar, 0)

        right = QVBoxLayout()
        right.setSpacing(8)
        filters = QHBoxLayout()
        filters.setSpacing(6)
        filters.addWidget(QLabel("搜索："))
        self.search_edit = ClearableLineEdit()
        self.search_edit.setPlaceholderText("任务、进程、别名或日期，按 Enter 或点击“查询”")
        self.search_edit.setMinimumWidth(220)
        filters.addWidget(self.search_edit, 1)
        self.query_btn = self._make_toolbar_button("查询", "mdi.magnify", "normal")
        self.query_btn.setToolTip("按输入内容查询（无需实时刷新）")
        filters.addWidget(self.query_btn)
        filters.addSpacing(4)
        filters.addWidget(QLabel("进程："))
        self.proc_filter = HoverComboBox()
        self.proc_filter.setMinimumWidth(180)
        filters.addWidget(self.proc_filter)
        filters.addWidget(QLabel("状态："))
        self.status_filter = HoverComboBox()
        self.status_filter.setMinimumWidth(110)
        self.status_filter.addItem("全部状态", "all")
        self.status_filter.addItem("监控中", "live")
        self.status_filter.addItem("已结束", "done")
        self.status_filter.addItem("缺少结束时间", "open")
        filters.addWidget(self.status_filter)
        right.addLayout(filters)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["开始时间", "结束时间", "时长", "任务", "进程", "状态"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSortIndicator(0, Qt.SortOrder.DescendingOrder)
        header_view = self.table.horizontalHeader()
        header_view.setHighlightSections(False)
        header_view.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header_view.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header_view.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header_view.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header_view.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        header_view.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        right.addWidget(self.table, 1)

        footer = QHBoxLayout()
        self.summary_lbl = QLabel("")
        self.summary_lbl.setStyleSheet(
            f"color:{t['text_muted']}; border:none; background:transparent;"
        )
        self.selection_lbl = QLabel("")
        self.selection_lbl.setStyleSheet(
            f"color:{t['text_muted']}; border:none; background:transparent;"
        )
        footer.addWidget(self.summary_lbl)
        footer.addStretch(1)
        footer.addWidget(self.selection_lbl)
        footer.addSpacing(8)
        footer.addWidget(QLabel("每页："))
        self.page_size_combo = HoverComboBox()
        for size in (20, 50, 100, 200):
            self.page_size_combo.addItem(f"{size} 条", size)
        self.page_size_combo.setCurrentIndex(
            max(0, self.page_size_combo.findData(self._page_size))
        )
        self.page_size_combo.setMinimumWidth(82)
        footer.addWidget(self.page_size_combo)
        self.prev_page_btn = self._make_toolbar_button(
            "上一页", "mdi.chevron-left", "normal"
        )
        self.next_page_btn = self._make_toolbar_button(
            "下一页", "mdi.chevron-right", "normal"
        )
        for btn in (self.prev_page_btn, self.next_page_btn):
            btn.setMinimumHeight(30)
        footer.addWidget(self.prev_page_btn)
        self.page_lbl = QLabel("第 1 / 1 页")
        self.page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_lbl.setMinimumWidth(88)
        self.page_lbl.setStyleSheet(
            f"color:{t['text_muted']}; border:none; background:transparent;"
        )
        footer.addWidget(self.page_lbl)
        footer.addWidget(self.next_page_btn)
        footer.addSpacing(6)
        footer.addWidget(QLabel("跳至"))
        self.goto_spin = QSpinBox()
        self.goto_spin.setRange(1, 1)
        self.goto_spin.setValue(1)
        self.goto_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.goto_spin.setFixedWidth(58)
        self.goto_spin.setKeyboardTracking(False)
        self.goto_spin.setAccelerated(True)
        self.goto_spin.setToolTip("输入页码后按 Enter，或点击“跳转”")
        self.goto_spin.setAccessibleName("跳转页码")
        footer.addWidget(self.goto_spin)
        footer.addWidget(QLabel("页"))
        self.goto_btn = QPushButton("跳转")
        self.goto_btn.setAutoDefault(False)
        self.goto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.goto_btn.setMinimumHeight(30)
        self.goto_btn.setToolTip("跳转到指定页面")
        self.goto_btn.setAccessibleName("跳转到指定页面")
        footer.addWidget(self.goto_btn)
        right.addLayout(footer)
        tip = QLabel(
            "提示：● 监控中表示后台仍在更新；缺少结束时间表示记录没有 end_ts。"
            "双击一行可快速编辑。"
        )
        tip.setStyleSheet(
            f"font-size:12px; color:{t['text_muted']}; "
            "border:none; background:transparent;"
        )
        right.addWidget(tip)
        content.addLayout(right, 1)
        root.addLayout(content, 1)

        self.add_btn.clicked.connect(self.add_record)
        self.edit_btn.clicked.connect(self.edit_selected)
        self.delete_btn.clicked.connect(self.delete_selected)
        self.refresh_btn.clicked.connect(self.refresh_rows)
        self.query_btn.clicked.connect(self.submit_query)
        self.search_edit.returnPressed.connect(self.submit_query)
        self.search_edit.textChanged.connect(self._on_search_text_changed)
        self.task_list.currentItemChanged.connect(self._on_task_selected)
        self.proc_filter.currentIndexChanged.connect(self._on_filter_changed)
        self.status_filter.currentIndexChanged.connect(self._on_filter_changed)
        self.page_size_combo.currentIndexChanged.connect(self._on_page_size_changed)
        self.prev_page_btn.clicked.connect(self.prev_page)
        self.next_page_btn.clicked.connect(self.next_page)
        self.goto_spin.valueChanged.connect(self.goto_page)
        self.goto_spin.lineEdit().returnPressed.connect(self.goto_page)
        self.goto_btn.clicked.connect(self.goto_page)
        self.table.itemSelectionChanged.connect(self._update_action_state)
        self.table.cellDoubleClicked.connect(lambda row, col: self.edit_selected())

        self._init_task_list()
        self.reload_data(select_ids=[])

    def _make_toolbar_button(self, text, icon_name, kind):
        t = theme()
        if kind == "primary":
            fg, bg, hover, border = "#ffffff", t["accent"], t["accent_hover"], "none"
        elif kind == "danger":
            fg, bg, hover, border = "#ffffff", t["danger_btn"], t["danger_btn_hover"], "none"
        else:
            fg, bg, hover, border = t["text"], t["card_bg"], t["tab_hover"], t["border"]
        btn = QPushButton(ic(icon_name, fg), text)
        btn.setIconSize(QSize(16, 16))
        # 避免在搜索框按 Enter 时误触发“新增记录”等自动默认按钮。
        btn.setAutoDefault(False)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(32)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: {bg};
                color: {fg};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                outline: none;
            }}
            QPushButton:hover {{ background: {hover}; }}
            QPushButton:pressed {{ background: {hover}; }}
            QPushButton:disabled {{
                background: {t['panel']};
                color: {t['text_soft']};
                border-color: {t['panel_border']};
            }}
        """)
        return btn

    def _init_task_list(self):
        self.task_list.blockSignals(True)
        self.task_list.clear()
        all_item = QListWidgetItem("全部任务")
        all_item.setData(Qt.ItemDataRole.UserRole, None)
        all_item.setData(Qt.ItemDataRole.UserRole + 1, "全部任务")
        self.task_list.addItem(all_item)
        for task in self.db.get_tasks():
            item = QListWidgetItem(task["name"])
            item.setData(Qt.ItemDataRole.UserRole, int(task["id"]))
            item.setData(Qt.ItemDataRole.UserRole + 1, task["name"])
            self.task_list.addItem(item)
        self.task_list.setCurrentRow(0)
        self.task_list.blockSignals(False)
        self._rebuild_process_filter()

    def _current_task_id(self):
        item = self.task_list.currentItem()
        if item is None:
            return None
        value = item.data(Qt.ItemDataRole.UserRole)
        return None if value is None else int(value)

    def _update_task_counts(self):
        counts = {}
        for row in self._rows:
            tid = int(row["task_id"])
            counts[tid] = counts.get(tid, 0) + 1
        for i in range(self.task_list.count()):
            item = self.task_list.item(i)
            tid = item.data(Qt.ItemDataRole.UserRole)
            base = item.data(Qt.ItemDataRole.UserRole + 1) or item.text()
            count = len(self._rows) if tid is None else counts.get(int(tid), 0)
            item.setText(f"{base}（{count}）")
            item.setToolTip(f"{base}：{count} 条运行记录")

    def _select_task_item(self, task_id):
        wanted = None if task_id is None else int(task_id)
        for i in range(self.task_list.count()):
            if self.task_list.item(i).data(Qt.ItemDataRole.UserRole) == wanted:
                if self.task_list.currentRow() != i:
                    self.task_list.setCurrentRow(i)
                return

    def _rebuild_process_filter(self):
        current_proc = self.proc_filter.currentData()
        task_id = self._current_task_id()
        self.proc_filter.blockSignals(True)
        self.proc_filter.clear()
        self.proc_filter.addItem("全部进程", None)
        tasks = list(self.db.get_tasks())
        for task in tasks:
            if task_id is not None and int(task["id"]) != int(task_id):
                continue
            for proc in self.db.get_processes(task["id"], include_deleted=True):
                label = proc_display_name(proc)
                if task_id is None:
                    label = f"{task['name']} / {label}"
                if proc["deleted"]:
                    label += "（已删除）"
                self.proc_filter.addItem(label, int(proc["id"]))
        if current_proc is not None:
            idx = self.proc_filter.findData(current_proc)
            if idx >= 0:
                self.proc_filter.setCurrentIndex(idx)
        self.proc_filter.blockSignals(False)

    def _on_task_selected(self, current=None, previous=None):
        self._rebuild_process_filter()
        self._apply_filters(select_ids=[], reset_page=True)

    def _on_filter_changed(self, *_args):
        self._apply_filters(select_ids=[], reset_page=True)

    def _on_page_size_changed(self, *_args):
        size = self.page_size_combo.currentData()
        if not isinstance(size, int) or size <= 0:
            return
        if size != self._page_size:
            self._page_size = size
            self._page = 0
            self._apply_filters(select_ids=[])

    def prev_page(self):
        if self._page <= 0:
            return
        self._page -= 1
        self._apply_filters(select_ids=[])

    def next_page(self):
        total_pages = max(
            1, (len(self._filtered_rows) + self._page_size - 1) // self._page_size
        )
        if self._page + 1 >= total_pages:
            return
        self._page += 1
        self._apply_filters(select_ids=[])

    def _sync_page_jump(self, total_pages):
        """同步可跳转页码范围，只有多页时才允许输入和跳转。"""
        enabled = total_pages > 1
        self.goto_spin.blockSignals(True)
        self.goto_spin.setRange(1, total_pages)
        self.goto_spin.setValue(self._page + 1)
        self.goto_spin.blockSignals(False)
        self.goto_spin.setEnabled(enabled)
        self.goto_btn.setEnabled(enabled)
        self.goto_spin.setToolTip(
            f"输入 1–{total_pages} 的页码后按 Enter，或点击“跳转”"
            if enabled else "当前只有一页"
        )

    def goto_page(self, *_args):
        self.goto_spin.interpretText()
        total_pages = max(
            1, (len(self._filtered_rows) + self._page_size - 1) // self._page_size
        )
        target = max(1, min(self.goto_spin.value(), total_pages))
        self.goto_spin.blockSignals(True)
        self.goto_spin.setValue(target)
        self.goto_spin.blockSignals(False)
        if target - 1 == self._page:
            return
        self._page = target - 1
        self._apply_filters(select_ids=[])

    def _on_search_text_changed(self, text):
        # 输入过程中不查询；只有清空已经生效的搜索条件时才自动恢复列表。
        if not text.strip() and self._applied_query:
            self.submit_query()

    def submit_query(self):
        self._applied_query = self.search_edit.text().strip().lower()
        self._apply_filters(select_ids=[], reset_page=True)

    def reload_data(self, select_ids=None):
        if select_ids is None:
            select_ids = self.selected_ids()
        try:
            rows = self.db.list_runtime_sessions()
        except Exception as e:
            show_message(self, "读取失败", f"无法读取运行时间明细：{e}", QMessageBox.Icon.Critical)
            return
        self._rows = [dict(r) for r in rows]
        self._update_task_counts()
        self._apply_filters(select_ids=select_ids)

    def refresh_rows(self):
        self.reload_data()

    def _row_proc_display(self, row: dict) -> str:
        alias = (row.get("process_alias") or "").strip()
        return alias if alias else display_proc_name(row.get("process_name") or "")

    def _apply_filters(self, select_ids=None, reset_page=False):
        task_id = self._current_task_id()
        proc_id = self.proc_filter.currentData()
        status = self.status_filter.currentData()
        query = self._applied_query
        now = now_ts()
        filtered = []
        filtered_seconds = 0.0
        for row in self._rows:
            if task_id is not None and int(row["task_id"]) != int(task_id):
                continue
            if proc_id is not None and int(row["process_id"]) != int(proc_id):
                continue
            state = _runtime_session_state(row, now)
            if status and status != "all" and state != status:
                continue
            searchable = " ".join([
                str(row.get("task_name") or ""),
                str(row.get("process_name") or ""),
                str(row.get("process_alias") or ""),
                self._row_proc_display(row),
                _format_runtime_timestamp(row.get("start_ts")),
                _format_runtime_timestamp(row.get("end_ts")),
            ]).lower()
            if query and query not in searchable:
                continue
            filtered.append(row)
            if row.get("end_ts") is not None:
                try:
                    filtered_seconds += max(
                        0.0, float(row["end_ts"]) - float(row["start_ts"])
                    )
                except (TypeError, ValueError):
                    pass
        self._filtered_rows = filtered
        total_pages = max(
            1, (len(filtered) + self._page_size - 1) // self._page_size
        )
        if reset_page:
            self._page = 0
        self._page = max(0, min(self._page, total_pages - 1))
        start = self._page * self._page_size
        page_rows = filtered[start:start + self._page_size]
        self._populate_table(
            page_rows, select_ids or [], filtered_seconds, total_pages
        )

    def _populate_table(self, rows, select_ids, filtered_seconds, total_pages):
        t = theme()
        now = now_ts()
        self.table.setSortingEnabled(False)
        self.table.clearContents()
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            start_text = _format_runtime_timestamp(row.get("start_ts"))
            end_text = _format_runtime_timestamp(row.get("end_ts"))
            end_ts = row.get("end_ts")
            duration = None
            if end_ts is not None:
                try:
                    duration = max(0.0, float(end_ts) - float(row["start_ts"]))
                except (TypeError, ValueError):
                    duration = None
            duration_text = fmt_hms(duration) if duration is not None else "—"
            state = _runtime_session_state(row, now)
            state_text = self.STATE_TEXT.get(state, "已结束")
            task_text = row.get("task_name") or f"任务 #{row['task_id']}"
            proc_text = self._row_proc_display(row)
            orig_name = display_proc_name(row.get("process_name") or "")
            if orig_name and orig_name != proc_text:
                proc_text = f"{proc_text}（{orig_name}）"
            if row.get("process_deleted"):
                proc_text += "（已删除）"

            start_item = QTableWidgetItem(start_text)
            start_item.setData(Qt.ItemDataRole.UserRole, int(row["id"]))
            end_item = QTableWidgetItem(end_text)
            duration_item = QTableWidgetItem(duration_text)
            duration_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            task_item = QTableWidgetItem(task_text)
            proc_item = QTableWidgetItem(proc_text)
            state_item = QTableWidgetItem(state_text)
            state_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if state == "live":
                state_item.setForeground(QBrush(QColor(t["success"])))
                state_item.setToolTip("后台监控进程仍在更新这条记录")
            elif state == "open":
                state_item.setForeground(QBrush(QColor(t["warning"])))
                state_item.setToolTip("这条记录缺少结束时间（end_ts 为空）")
            else:
                state_item.setForeground(QBrush(QColor(t["text_muted"])))

            tip = "\n".join([
                f"记录 ID：{row['id']}",
                f"任务：{task_text}",
                f"进程：{orig_name or proc_text}",
                f"开始：{start_text}",
                f"结束：{end_text}",
                f"时长：{duration_text}",
            ])
            for col, item in enumerate((
                    start_item, end_item, duration_item,
                    task_item, proc_item, state_item,
            )):
                item.setToolTip(tip)
                self.table.setItem(i, col, item)

        self.table.setSortingEnabled(True)
        if select_ids:
            wanted = set(int(x) for x in select_ids)
            for r in range(self.table.rowCount()):
                item = self.table.item(r, 0)
                if item is not None and item.data(Qt.ItemDataRole.UserRole) in wanted:
                    self.table.selectRow(r)
                    self.table.scrollToItem(item)
                    break
        else:
            self.table.clearSelection()

        self.summary_lbl.setText(
            f"共 {len(self._rows)} 条 · 筛选后 {len(self._filtered_rows)} 条 · "
            f"筛选总时长 {fmt_hms(filtered_seconds)}"
        )
        self.page_lbl.setText(f"第 {self._page + 1} / {total_pages} 页")
        self.prev_page_btn.setEnabled(self._page > 0)
        self.next_page_btn.setEnabled(self._page + 1 < total_pages)
        self._sync_page_jump(total_pages)
        self._update_action_state()

    def selected_ids(self) -> List[int]:
        try:
            indexes = sorted(
                {index.row() for index in self.table.selectionModel().selectedRows()}
            )
        except AttributeError:
            return []
        result = []
        for row in indexes:
            item = self.table.item(row, 0)
            if item is not None:
                value = item.data(Qt.ItemDataRole.UserRole)
                if isinstance(value, int):
                    result.append(value)
        return result

    def _update_action_state(self):
        ids = self.selected_ids()
        self.edit_btn.setEnabled(len(ids) == 1)
        self.delete_btn.setEnabled(len(ids) > 0)
        if not ids:
            self.selection_lbl.setText("")
            return
        total = 0.0
        wanted = set(ids)
        for row in self._rows:
            if int(row["id"]) not in wanted or row.get("end_ts") is None:
                continue
            try:
                total += max(0.0, float(row["end_ts"]) - float(row["start_ts"]))
            except (TypeError, ValueError):
                pass
        self.selection_lbl.setText(f"已选 {len(ids)} 条，合计 {fmt_hms(total)}")

    def _focus_session_after_save(self, session_id):
        """保存后切到记录所属任务并选中它，避免新增/改任务后记录被当前分类隐藏。"""
        self.reload_data(select_ids=[])
        row = next(
            (r for r in self._rows if int(r["id"]) == int(session_id)),
            None,
        )
        if row is None:
            return
        self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(False)
        self._applied_query = ""
        self.proc_filter.blockSignals(True)
        self.proc_filter.setCurrentIndex(0)
        self.proc_filter.blockSignals(False)
        self.status_filter.blockSignals(True)
        self.status_filter.setCurrentIndex(0)
        self.status_filter.blockSignals(False)
        self._select_task_item(int(row["task_id"]))
        self._rebuild_process_filter()
        self.proc_filter.blockSignals(True)
        self.proc_filter.setCurrentIndex(0)
        self.proc_filter.blockSignals(False)
        self._apply_filters(select_ids=[], reset_page=True)
        index = next(
            (
                i for i, item in enumerate(self._filtered_rows)
                if int(item["id"]) == int(session_id)
            ),
            None,
        )
        if index is None:
            return
        self._page = index // self._page_size
        self._apply_filters(select_ids=[int(session_id)])

    def add_record(self):
        if not self.db.get_tasks():
            show_message(
                self, "提示", "当前没有任务，请先新建任务并添加追踪进程。",
                QMessageBox.Icon.Information,
            )
            return
        dlg = RuntimeSessionEditDialog(self.db, None, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.data_changed = True
            self._focus_session_after_save(dlg.session_id)

    def edit_selected(self):
        ids = self.selected_ids()
        if len(ids) != 1:
            return
        row = next((r for r in self._rows if int(r["id"]) == ids[0]), None)
        if row is None:
            self.reload_data(select_ids=[])
            return
        dlg = RuntimeSessionEditDialog(self.db, row, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.data_changed = True
            self._focus_session_after_save(dlg.session_id)

    def delete_selected(self):
        ids = self.selected_ids()
        if not ids:
            return
        rows = [r for r in self._rows if int(r["id"]) in set(ids)]
        now = now_ts()
        active_count = sum(
            1 for r in rows
            if _runtime_session_state(r, now) in ("live", "open")
        )
        if len(ids) == 1 and rows:
            row = rows[0]
            detail = (
                f"{row.get('task_name') or ''} / {self._row_proc_display(row)}\n"
                f"{_format_runtime_timestamp(row.get('start_ts'))} ～ "
                f"{_format_runtime_timestamp(row.get('end_ts'))}"
            )
            text = f"确定删除这条运行时间记录吗？\n\n{detail}"
        else:
            text = f"确定删除选中的 {len(ids)} 条运行时间记录吗？"
        if active_count:
            text += (
                f"\n\n其中有 {active_count} 条仍处于监控记录状态，"
                "删除后当前监控时段将不再计入运行时间。"
            )
        text += "\n\n删除后无法撤销，相关统计、图表和日记中的时长会立即更新。"
        if not confirm(self, "删除运行记录", text):
            return
        try:
            deleted = self.db.delete_runtime_sessions(ids)
        except Exception as e:
            show_message(
                self, "删除失败", f"无法删除运行时间记录：{e}",
                QMessageBox.Icon.Critical,
            )
            return
        if deleted:
            self.data_changed = True
        self.reload_data(select_ids=[])


class SettingsDialog(QDialog):
    def __init__(self, db: DB, parent=None):
        super().__init__(parent)
        self.db = db
        self.selected_db_dir = None
        self.setWindowTitle("设置")
        self.resize(620, 760)

        t = theme()
        self.setStyleSheet(f"""
            QDialog {{
                background: {t['bg']};
            }}
            QLabel {{
                font-size: 14px;
                color: {t['text']};
            }}
            QLineEdit, QSpinBox {{
                font-size: 14px;
                min-height: 30px;
                padding: 4px 8px;
            }}
            QComboBox {{
                font-size: 14px;
                min-height: 30px;
                padding: 2px 28px 2px 8px;
            }}
            QCheckBox {{
                font-size: 14px;
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
            }}
            QPushButton {{
                font-size: 14px;
                padding: 0 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        button_height = 40

        # 简介
        header_box = QVBoxLayout()
        header_box.setSpacing(2)
        app_title = QLabel(APP_NAME)
        app_title.setStyleSheet(
            f"font-size: 18px; font-weight: bold; color: {t['text_strong']}; border: none;"
        )
        app_ver = QLabel(f"版本 {APP_VERSION} · 工作/学习记录与进程监控")
        app_ver.setStyleSheet(
            f"font-size: 12px; color: {t['text_muted']}; border: none;"
        )
        header_box.addWidget(app_title)
        header_box.addWidget(app_ver)
        layout.addLayout(header_box)

        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.idle_spin = QSpinBox()
        self.idle_spin.setRange(1, 120)
        self.idle_spin.setSuffix(" 分钟")
        self.idle_spin.setValue(int(self.db.get_setting("idle_threshold_min", "5")))
        form.addRow("闲置判定阈值：", self.idle_spin)

        self.close_combo = HoverComboBox()
        self.close_combo.addItem("每次询问", "ask")
        self.close_combo.addItem("最小化到托盘", "tray")
        self.close_combo.addItem("直接退出", "quit")
        val = self.db.get_setting("close_behavior", "ask")
        idx = self.close_combo.findData(val)
        if idx >= 0:
            self.close_combo.setCurrentIndex(idx)
        form.addRow("关闭主窗口时：", self.close_combo)

        self.week_combo = HoverComboBox()
        self.week_combo.addItem("周一为一周开始", "mon")
        self.week_combo.addItem("周日为一周开始", "sun")
        idx = self.week_combo.findData(self.db.get_setting("week_start", "mon"))
        if idx >= 0:
            self.week_combo.setCurrentIndex(idx)
        form.addRow("每周开始日：", self.week_combo)

        self.scroll_spin = QSpinBox()
        self.scroll_spin.setRange(1, 60)
        self.scroll_spin.setSuffix(" 秒")
        self.scroll_spin.setValue(
            max(1, min(60, int(self.db.get_setting("card_scroll_interval", "3") or 3)))
        )
        form.addRow("卡片自动滚动间隔：", self.scroll_spin)

        self.log_days_spin = QSpinBox()
        self.log_days_spin.setRange(1, 365)
        self.log_days_spin.setSuffix(" 天")
        self.log_days_spin.setValue(
            max(1, min(365, int(self.db.get_setting("log_retention_days", "7") or 7)))
        )
        form.addRow("系统日志存放期限：", self.log_days_spin)

        current_db_dir = os.path.dirname(os.path.abspath(self.db.path))
        self.db_dir_edit = QLineEdit(current_db_dir)
        self.db_dir_edit.setFixedHeight(40)

        browse_btn = QPushButton(ic("mdi.folder-open", t["text"]), "浏览...")
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.clicked.connect(self.browse_db_dir)

        open_dir_btn = QPushButton(ic("mdi.folder-open", t["text"]), "打开目录")
        open_dir_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_dir_btn.clicked.connect(self.open_db_dir)

        for b in (browse_btn, open_dir_btn):
            b.ensurePolished()
            fm = b.fontMetrics()
            icon_w = 0
            if not b.icon().isNull():
                icon_w = b.icon().actualSize(b.iconSize()).width() + 6
            b.setMinimumWidth(max(76, fm.horizontalAdvance(b.text()) + icon_w + 28))
            b.setFixedHeight(button_height)
            b.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        db_dir_widget = QWidget()
        db_dir_layout = QHBoxLayout(db_dir_widget)
        db_dir_layout.setContentsMargins(0, 0, 0, 0)
        db_dir_layout.setSpacing(6)
        db_dir_layout.addWidget(self.db_dir_edit, 1, Qt.AlignmentFlag.AlignVCenter)
        db_dir_layout.addWidget(browse_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        db_dir_layout.addWidget(open_dir_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        form.addRow("数据存放路径：", db_dir_widget)

        self.prorate_cb = QCheckBox("平均时长按任务实际存在时段折算")
        self.prorate_cb.setChecked(self.db.get_setting("avg_prorate", "1") == "1")
        form.addRow("", self.prorate_cb)

        self.autostart_cb = QCheckBox("开机自启动")
        self.autostart_cb.setChecked(self.db.get_setting("autostart", "0") == "1")
        form.addRow("", self.autostart_cb)

        self.edit_data_btn = QPushButton(ic("mdi.pencil", t["text"]), "修改数据")
        self.edit_data_btn.setIconSize(QSize(16, 16))
        self.edit_data_btn.setFixedHeight(button_height)
        self.edit_data_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.edit_data_btn.setToolTip("查看、新增、编辑或删除监控进程的运行时间明细")
        self.edit_data_btn.clicked.connect(self.edit_runtime_data)
        self.edit_data_btn.ensurePolished()
        fm = self.edit_data_btn.fontMetrics()
        icon_w = self.edit_data_btn.iconSize().width() + 6 if not self.edit_data_btn.icon().isNull() else 0
        self.edit_data_btn.setMinimumWidth(
            max(130, fm.horizontalAdvance(self.edit_data_btn.text()) + icon_w + 32)
        )
        self.edit_data_btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        form.addRow("", self.edit_data_btn)

        self.shortcut_btn = QPushButton(
            ic("mdi.desktop-classic", t["text"]),
            "添加桌面快捷方式"
        )
        self.shortcut_btn.setIconSize(QSize(16, 16))
        self.shortcut_btn.setFixedHeight(button_height)
        self.shortcut_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.shortcut_btn.clicked.connect(self.create_desktop_shortcut)

        self.shortcut_btn.ensurePolished()
        fm = self.shortcut_btn.fontMetrics()
        icon_w = self.shortcut_btn.iconSize().width() + 6 if not self.shortcut_btn.icon().isNull() else 0
        self.shortcut_btn.setMinimumWidth(
            max(150, fm.horizontalAdvance(self.shortcut_btn.text()) + icon_w + 32)
        )
        self.shortcut_btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        form.addRow("", self.shortcut_btn)

        self.tray_notify_cb = QCheckBox("最小化到托盘时显示提示")
        self.tray_notify_cb.setChecked(self.db.get_setting("tray_notify", "1") == "1")
        form.addRow("", self.tray_notify_cb)

        layout.addLayout(form)
        layout.addStretch(1)

        self._pending_accept = False
        self._runtime_data_changed = False

        btns = QDialogButtonBox()
        self.cancel_btn = btns.addButton("取消", QDialogButtonBox.ButtonRole.RejectRole)
        self.ok_btn = LoadingButton("确定")
        btns.addButton(self.ok_btn, QDialogButtonBox.ButtonRole.AcceptRole)

        apply_dialog_primary_button_style(self.ok_btn)
        apply_dialog_secondary_button_style(self.cancel_btn)
        self.ok_btn.setFixedHeight(button_height)
        self.cancel_btn.setFixedHeight(button_height)

        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        layout.addWidget(btns)

        self.setStyleSheet(theme_qss())

    def browse_db_dir(self):
        start = self.db_dir_edit.text().strip() or os.path.dirname(os.path.abspath(self.db.path))
        d = QFileDialog.getExistingDirectory(self, "选择数据存放路径", start)
        if d:
            self.db_dir_edit.setText(d)

    def open_db_dir(self):
        p = self.db_dir_edit.text().strip() or os.path.dirname(os.path.abspath(self.db.path))
        if not os.path.isdir(p):
            show_message(self, "提示", "该目录不存在。", QMessageBox.Icon.Warning)
            return
        try:
            os.startfile(p)
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(p))

    def edit_runtime_data(self):
        dlg = RuntimeDataDialog(self.db, self)
        dlg.exec()
        if dlg.data_changed:
            self._runtime_data_changed = True

    def create_desktop_shortcut(self):
        try:
            desktop = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.DesktopLocation
            )
        except Exception:
            desktop = ""
        if not desktop:
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")

        if not os.path.isdir(desktop):
            show_message(
                self,
                "添加桌面快捷方式",
                f"未找到桌面目录：\n{desktop}",
                QMessageBox.Icon.Warning
            )
            return

        lnk_name = f"WorkTracker {APP_VERSION}.lnk"
        lnk_path = os.path.join(desktop, lnk_name)

        if os.path.exists(lnk_path):
            if not confirm(
                self,
                "添加桌面快捷方式",
                f"桌面快捷方式已存在：\n{lnk_name}\n是否覆盖？"
            ):
                show_message(
                    self,
                    "添加桌面快捷方式",
                    "快捷方式已存在，未修改。",
                    QMessageBox.Icon.Information
                )
                return

        is_packaged = (
            getattr(sys, "frozen", False)
            or "__compiled__" in globals()
            or getattr(sys, "compiled", False)
            or (sys.argv and os.path.abspath(sys.argv[0]).lower().endswith(".exe"))
        )

        if is_packaged:
            exe_path = _get_real_exe_path()
            target = exe_path
            args = ""
            workdir = os.path.dirname(exe_path)
            icon = exe_path
        else:
            exe = sys.executable
            pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
            if os.path.exists(pythonw):
                exe = pythonw
            script = os.path.abspath(sys.argv[0])
            target = exe
            args = f'"{script}"'
            workdir = os.path.dirname(script)
            icon_path = resource_path("icon.ico")
            icon = icon_path if os.path.exists(icon_path) else exe

        try:
            import subprocess

            def esc(s: str) -> str:
                return str(s).replace("'", "''")

            ps = (
                "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
                "$ws = New-Object -ComObject WScript.Shell;"
                f"$sc = $ws.CreateShortcut('{esc(lnk_path)}');"
                f"$sc.TargetPath = '{esc(target)}';"
                f"$sc.WorkingDirectory = '{esc(workdir)}';"
                f"$sc.Arguments = '{esc(args)}';"
                f"$sc.IconLocation = '{esc(icon)}';"
                "$sc.Save();"
            )

            kwargs = dict(
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=15,
            )
            if os.name == "nt":
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)

            res = subprocess.run(
                [
                    "powershell", "-NoProfile", "-NonInteractive",
                    "-ExecutionPolicy", "Bypass", "-Command", ps
                ],
                **kwargs
            )

            if res.returncode != 0 or not os.path.exists(lnk_path):
                err = (res.stderr or res.stdout or "").strip()
                show_message(
                    self,
                    "添加桌面快捷方式",
                    f"创建失败：\n{err or '未知错误'}",
                    QMessageBox.Icon.Critical
                )
                return

            show_message(
                self,
                "添加桌面快捷方式",
                f"创建成功：\n{lnk_path}",
                QMessageBox.Icon.Information
            )
        except Exception as e:
            show_message(
                self,
                "添加桌面快捷方式",
                f"创建失败：\n{e}",
                QMessageBox.Icon.Critical
            )

    def accept(self):
        if self._pending_accept:
            return
        self._pending_accept = True
        self.ok_btn.set_loading(True)
        self.cancel_btn.setEnabled(False)
        QApplication.processEvents()
        QTimer.singleShot(0, self._do_accept)

    def _do_accept(self):
        try:
            self.selected_db_dir = (
                    self.db_dir_edit.text().strip()
                    or os.path.dirname(os.path.abspath(self.db.path))
            )
            self.db.set_setting("idle_threshold_min", str(self.idle_spin.value()))
            self.db.set_setting("close_behavior", self.close_combo.currentData())
            enabled = self.autostart_cb.isChecked()
            self.db.set_setting("autostart", "1" if enabled else "0")
            set_autostart(enabled)

            self.db.set_setting("week_start", self.week_combo.currentData())
            self.db.set_setting("card_scroll_interval", str(self.scroll_spin.value()))
            self.db.set_setting("log_retention_days", str(self.log_days_spin.value()))
            self.db.set_setting("avg_prorate", "1" if self.prorate_cb.isChecked() else "0")
            cleanup_old_logs(self.db)
        except Exception as e:
            self._pending_accept = False
            self.ok_btn.set_loading(False)
            self.cancel_btn.setEnabled(True)
            show_message(self, "错误", f"保存设置失败：{e}", QMessageBox.Icon.Critical)
            return

        self._pending_accept = False
        self.ok_btn.set_loading(False)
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

    def apply_theme_sync(self):
        t = theme()

        # 内容文字
        content = getattr(self, "_content_label", None)
        if content is not None:
            try:
                done = content.font().strikeOut()
                color = t["text_soft"] if done else t["text"]
                content.setStyleSheet(
                    f"QLabel#todoContentLabel {{ color:{color}; background:transparent; }}"
                )
            except RuntimeError:
                pass

        # 日期
        date_lbl = getattr(self, "_date_lbl", None)
        if date_lbl is not None:
            try:
                date_lbl.setStyleSheet(
                    f"QLabel#todoDateLabel {{ color:{t['text_soft']}; background:transparent; }}"
                )
            except RuntimeError:
                pass

        # 完成耗时
        dur_lbl = getattr(self, "_dur_lbl", None)
        if dur_lbl is not None:
            try:
                dur_lbl.setStyleSheet(
                    f"QLabel#todoDurLabel {{ color:{t['text_muted']}; background:transparent; }}"
                )
            except RuntimeError:
                pass

        # 自定义勾选框
        cb = getattr(self, "_check_btn", None)
        if cb is not None:
            try:
                if hasattr(cb, "apply_style"):
                    cb.apply_style()
            except RuntimeError:
                pass

        # 星标按钮：图标颜色固定，只更新 hover 背景
        star = getattr(self, "_star_widget", None)
        if star is not None and isinstance(star, QPushButton):
            try:
                star.setStyleSheet(f"""
                    QPushButton{{border:none;background:transparent;padding:0;}}
                    QPushButton:hover{{background:{t['accent_light']};border-radius:8px;}}
                """)
            except RuntimeError:
                pass

        # 删除按钮
        del_btn = getattr(self, "_del_btn", None)
        if del_btn is not None:
            try:
                del_btn.setIcon(ic("mdi.delete", t["danger"]))
                del_btn.setStyleSheet(f"""
                    QPushButton{{border:none;background:transparent;padding:0;}}
                    QPushButton:hover{{background:{t['danger_bg']};border-radius:8px;}}
                """)
            except RuntimeError:
                pass

    def finalize(self):
        QTimer.singleShot(0, self._safe_adjust_alignment)

    def _safe_adjust_alignment(self):
        try:
            from shiboken6 import isValid
            if not isValid(self):
                return
            if self._content_label is None or not isValid(self._content_label):
                return
        except Exception:
            return
        self.adjust_alignment()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.adjust_alignment()

    def adjust_alignment(self):
        try:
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
        except RuntimeError:
            return


class TodoCheckButton(QPushButton):
    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(TodoRowWidget.CONTROL_SIZE, TodoRowWidget.CONTROL_SIZE)
        self.setIconSize(QSize(24, 24))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hovered = False
        self.apply_style()
        self.toggled.connect(self._on_toggled)

    def apply_style(self):
        t = theme()
        self.setStyleSheet(f"""
            QPushButton {{
                border: 3px solid {t['accent']};
                border-radius: 8px;
                background: {t['input_bg']};
                padding: 0;
                outline: none;
            }}
            QPushButton:hover {{
                border-color: {t['accent_hover']};
            }}
            QPushButton:checked {{
                background: {t['accent']};
                border-color: {t['accent']};
            }}
            QPushButton:checked:hover {{
                background: {t['accent_hover']};
                border-color: {t['accent_hover']};
            }}
        """)
        self._update_icon()

    def _update_icon(self):
        if self.isChecked():
            self.setIcon(ic("mdi.check-bold", "#ffffff"))
        elif self._hovered:
            self.setIcon(QIcon(ensure_check_hover_icon()))
        else:
            self.setIcon(QIcon())

    def _on_toggled(self, checked: bool):
        self._update_icon()

    def enterEvent(self, event):
        self._hovered = True
        self._update_icon()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._update_icon()
        super().leaveEvent(event)


LOG_EVENT_VISUALS = {
    "process_start": ("mdi.play", "success"),
    "process_end": ("mdi.stop", "danger"),
    "fg_start": ("mdi.arrow-up", "success"),
    "fg_end": ("mdi.arrow-down", "danger"),
    "idle_start": ("mdi.pause", "warning"),
    "idle_end": ("mdi.play", "warning"),
    "app_start": ("mdi.power", "success"),
    "app_stop": ("mdi.power", "danger"),
}


def log_event_visual(event_type: str):
    return LOG_EVENT_VISUALS.get(event_type, ("mdi.dots-horizontal", "text"))


class LogRowWidget(QWidget):
    def __init__(self, proc_icon: QIcon, ev_icon: QIcon, text: str,
                 color: QColor, event_type: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("logRowWidget")
        self.setStyleSheet("QWidget#logRowWidget { background: transparent; }")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self._proc_icon = proc_icon
        self._event_type = event_type
        self._text = text

        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 3, 4, 3)
        lay.setSpacing(5)

        self._proc_lbl = QLabel()
        self._proc_lbl.setFixedSize(18, 18)
        self._proc_lbl.setPixmap(proc_icon.pixmap(18, 18))
        self._proc_lbl.setStyleSheet("border: none; background: transparent;")
        self._proc_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self._proc_lbl)

        self._ev_lbl = QLabel()
        self._ev_lbl.setFixedSize(16, 16)
        self._ev_lbl.setPixmap(ev_icon.pixmap(16, 16))
        self._ev_lbl.setStyleSheet("border: none; background: transparent;")
        self._ev_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self._ev_lbl)

        self._text_lbl = QLabel(text)
        self._text_lbl.setStyleSheet(
            f"border: none; background: transparent; "
            f"color: {color.name()}; font-size: 13px;"
        )
        self._text_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self._text_lbl, 1)

    def apply_theme(self):
        t = theme()
        try:
            if self._event_type:
                icon_name, color_key = log_event_visual(self._event_type)
                fg = QColor(t[color_key])
                ev_icon = ic(icon_name, t[color_key])
                self._ev_lbl.setPixmap(ev_icon.pixmap(16, 16))
            else:
                fg = QColor(t["text"])

            self._proc_lbl.setPixmap(self._proc_icon.pixmap(18, 18))
            self._text_lbl.setStyleSheet(
                f"border: none; background: transparent; "
                f"color: {fg.name()}; font-size: 13px;"
            )
        except RuntimeError:
            return


def format_log_detail(detail: str, p) -> str:
    if p is None:
        return detail
    orig = display_proc_name(p["name"])
    disp = proc_display_name(p)
    if disp and disp != orig and orig:
        return detail.replace(orig, disp)
    return detail


class SpinnerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._angle = 0
        self.setFixedSize(18, 18)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setStyleSheet("background: transparent; border: none;")
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._angle = 0
        self._timer.start()
        self.show()
        self.raise_()

    def stop(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        self._angle = (self._angle - 12) % 360
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        t = theme()
        rect = QRectF(3, 3, self.width() - 6, self.height() - 6)

        # 底环
        track = QColor(t["panel_border"])
        track.setAlpha(140)
        pen_track = QPen(track)
        pen_track.setWidthF(2.2)
        pen_track.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen_track)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)

        # 旋转弧
        arc_color = QColor(t["text_strong"])
        pen_arc = QPen(arc_color)
        pen_arc.setWidthF(2.4)
        pen_arc.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen_arc)
        # drawArc 角度单位 1/16 度，逆时针为正
        p.drawArc(rect, int(self._angle * 16), int(240 * 16))

        p.end()


class LoadingButton(QPushButton):
    """带 loading 状态的按钮：禁用、隐藏文字/图标并居中显示旋转圆弧。"""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._loading = False
        self._saved_text = ""
        self._saved_icon = QIcon()

        self._spinner = SpinnerWidget(self)
        self._spinner.hide()

    def is_loading(self) -> bool:
        return self._loading

    def set_loading(self, loading: bool):
        if loading == self._loading:
            return
        self._loading = loading
        if loading:
            self._saved_text = self.text()
            self._saved_icon = self.icon()
            self.setText("")
            self.setIcon(QIcon())
            self.setEnabled(False)
            self._center_spinner()
            self._spinner.start()
        else:
            self._spinner.stop()
            self.setText(self._saved_text)
            self.setIcon(self._saved_icon)
            self.setEnabled(True)

    def _center_spinner(self):
        w = self._spinner.width()
        h = self._spinner.height()
        x = max(0, (self.width() - w) // 2)
        y = max(0, (self.height() - h) // 2)
        self._spinner.setGeometry(x, y, w, h)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._center_spinner()


class ProcFilterChip(QFrame):
    clicked = Signal()

    def __init__(self, proc, selected: bool = False, parent=None):
        super().__init__(parent)
        self.proc = proc
        self.selected = selected
        self.setObjectName("procFilterChip")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMinimumHeight(30)

        h = QHBoxLayout(self)
        h.setContentsMargins(6, 2, 8, 2)
        h.setSpacing(4)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(20, 20)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setPixmap(process_icon(proc["name"], proc["path"]).pixmap(18, 18))
        icon_lbl.setStyleSheet("border:none; background:transparent;")
        icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        h.addWidget(icon_lbl)

        name_lbl = QLabel(proc_display_name(proc))
        name_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        h.addWidget(name_lbl)
        self.name_lbl = name_lbl

        if proc["name"] != "全部":
            try:
                alias = proc["alias"] or ""
            except (KeyError, IndexError, TypeError):
                alias = ""
            if alias.strip():
                self.setToolTip(display_proc_name(proc["name"]))

        self.apply_theme()

    def apply_theme(self):
        t = theme()
        if self.selected:
            bg = t["accent_light"]
            border = t["accent"]
            fg = t["text_strong"]
        else:
            bg = t["log_proc_bg"]
            border = t["log_proc_border"]
            fg = t["text"]

        self.setStyleSheet(f"""
            QFrame#procFilterChip {{
                background: {bg};
                border: 1px solid {border};
                border-radius: 14px;
            }}
            QFrame#procFilterChip:hover {{
                border-color: {t['accent']};
            }}
        """)
        self.name_lbl.setStyleSheet(
            f"color:{fg}; border:none; background:transparent; "
            f"font-family:'Microsoft YaHei'; font-size:13px; font-weight:600;"
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)


class AllLogsDialog(QDialog):
    def __init__(self, db: DB, task_id: int, parent=None):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        self.page = 0
        self.page_size = 100
        self.total_pages = 1
        self._loading = False
        self._applied_date_mode = "all"
        self._applied_start_ts = None
        self._applied_end_ts = None

        self.setWindowTitle("全部监控日志")
        self.resize(980, 720)
        self.setObjectName("allLogsDialog")

        t = theme()
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, QColor(t["bg"]))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
        pal.setColor(QPalette.ColorRole.Base, QColor(t["input_bg"]))
        pal.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
        pal.setColor(QPalette.ColorRole.Button, QColor(t["card_bg"]))
        pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
        self.setPalette(pal)
        self.setAutoFillBackground(True)

        self.setStyleSheet(f"""
            QDialog#allLogsDialog {{
                background: {t['bg']};
                color: {t['text']};
            }}
            QDialog#allLogsDialog QLabel {{
                background: transparent;
                color: {t['text']};
            }}
            QDialog#allLogsDialog QListWidget {{
                background: {t['panel']};
                color: {t['text']};
                border: 1px solid {t['panel_border']};
                border-radius: 6px;
                outline: none;
            }}
            QDialog#allLogsDialog QListWidget::item {{
                padding: 0;
            }}
            QDialog#allLogsDialog QListWidget::item:hover {{
                background: {t['tab_hover']};
            }}
            QDialog#allLogsDialog QPushButton {{
                background: {t['card_bg']};
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 5px;
                padding: 4px 10px;
                outline: none;
            }}
            QDialog#allLogsDialog QPushButton:hover {{
                background: {t['tab_hover']};
            }}
            QDialog#allLogsDialog QPushButton:disabled {{
                background: {t['panel']};
                color: {t['text_soft']};
                border-color: {t['panel_border']};
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        # 日期筛选
        date_row = QHBoxLayout()
        date_row.setSpacing(8)
        date_row.addWidget(QLabel("日期筛选："))

        self.date_mode_combo = HoverComboBox()
        self.date_mode_combo.addItem("全部日期", "all")
        self.date_mode_combo.addItem("单日", "single")
        self.date_mode_combo.addItem("日期范围", "range")
        self.date_mode_combo.setMinimumWidth(110)
        self.date_mode_combo.setObjectName("dateModeCombo")
        date_row.addWidget(self.date_mode_combo)

        today = date.today()
        self.start_date_edit = DateTimeField(date_only=True)
        self.start_date_edit.setMinimumWidth(190)
        self.start_date_edit.set_date(today - timedelta(days=7))
        date_row.addWidget(self.start_date_edit)

        self.date_sep_lbl = QLabel("至")
        date_row.addWidget(self.date_sep_lbl)

        self.end_date_edit = DateTimeField(date_only=True)
        self.end_date_edit.setMinimumWidth(190)
        self.end_date_edit.set_date(today)
        date_row.addWidget(self.end_date_edit)

        self.search_btn = QPushButton(ic("mdi.magnify", t["text"]), "查询")
        self.search_btn.setIconSize(QSize(16, 16))
        self.search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.search_btn.setAutoDefault(False)
        self.search_btn.setFixedHeight(36)
        self.search_btn.setToolTip("按当前日期条件查询日志")
        date_row.addWidget(self.search_btn)

        date_row.addStretch()
        root.addLayout(date_row)

        # 进程与页大小
        top = QHBoxLayout()
        top.setSpacing(8)

        top.addWidget(QLabel("进程筛选："))
        self.proc_combo = HoverComboBox()
        self.proc_combo.setObjectName("logProcessCombo")
        self.proc_combo.addItem("全部进程", None)
        procs = self.db.get_processes(self.task_id, include_deleted=True)
        for p in procs:
            self.proc_combo.addItem(proc_display_name(p), p["id"])
            if (p["alias"] or "").strip():
                idx = self.proc_combo.count() - 1
                self.proc_combo.setItemData(
                    idx,
                    display_proc_name(p["name"]),
                    Qt.ItemDataRole.ToolTipRole
                )
        self.proc_combo.setMinimumWidth(180)
        top.addWidget(self.proc_combo)

        top.addSpacing(8)
        top.addWidget(QLabel("每页："))
        self.size_combo = HoverComboBox()
        self.size_combo.setObjectName("logPageSizeCombo")
        for n in (50, 100, 200):
            self.size_combo.addItem(f"{n} 条", n)
        self.size_combo.setCurrentIndex(1)
        self.size_combo.setMinimumWidth(100)
        top.addWidget(self.size_combo)
        top.addStretch()

        self.refresh_btn = QPushButton(ic("mdi.refresh", t["text"]), "刷新")
        self.refresh_btn.setIconSize(QSize(16, 16))
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setAutoDefault(False)
        self.refresh_btn.setFixedHeight(36)
        self.refresh_btn.setToolTip("重新读取当前筛选条件下的监控日志")
        top.addWidget(self.refresh_btn)
        top.addSpacing(6)

        self.prev_btn = QPushButton(ic("mdi.chevron-left", t["text"]), "上一页")
        self.prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_btn = QPushButton(ic("mdi.chevron-right", t["text"]), "下一页")
        self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        for b in (self.prev_btn, self.next_btn):
            b.setIconSize(QSize(16, 16))
            b.setAutoDefault(False)
            b.setFixedHeight(36)
        self.page_lbl = QLabel("")

        root.addLayout(top)

        self.list = QListWidget()
        self.list.setCursor(Qt.CursorShape.ArrowCursor)
        if self.list.viewport() is not None:
            self.list.viewport().setCursor(Qt.CursorShape.ArrowCursor)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setStyleSheet(f"""
            QListWidget {{
                background: {t['panel']};
                border: 1px solid {t['panel_border']};
                border-radius: 6px;
                color: {t['text']};
                outline: none;
            }}
            QListWidget::item {{
                padding: 0;
            }}
            QListWidget::item:hover {{
                background: {t['tab_hover']};
            }}
        """)
        self.list.setWordWrap(True)
        self.list.setIconSize(QSize(18, 18))
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(self.list, 1)

        footer = QHBoxLayout()
        footer.setSpacing(6)
        footer.addStretch(1)
        footer.addWidget(self.prev_btn)
        footer.addWidget(self.page_lbl)
        footer.addWidget(self.next_btn)
        footer.addSpacing(8)
        footer.addWidget(QLabel("跳至"))
        self.goto_spin = QSpinBox()
        self.goto_spin.setRange(1, 1)
        self.goto_spin.setValue(1)
        self.goto_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.goto_spin.setFixedWidth(58)
        self.goto_spin.setKeyboardTracking(False)
        self.goto_spin.setAccelerated(True)
        self.goto_spin.setToolTip("输入页码后按 Enter，或点击“跳转”")
        self.goto_spin.setAccessibleName("跳转页码")
        footer.addWidget(self.goto_spin)
        footer.addWidget(QLabel("页"))
        self.goto_btn = QPushButton("跳转")
        self.goto_btn.setAutoDefault(False)
        self.goto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.goto_btn.setFixedHeight(36)
        self.goto_btn.setToolTip("跳转到指定页面")
        self.goto_btn.setAccessibleName("跳转到指定页面")
        footer.addWidget(self.goto_btn)
        root.addLayout(footer)

        self.prev_btn.clicked.connect(self.prev_page)
        self.next_btn.clicked.connect(self.next_page)
        self.search_btn.clicked.connect(self.submit_date_filter)
        self.refresh_btn.clicked.connect(self.refresh_logs)
        self.goto_spin.valueChanged.connect(self.goto_page)
        self.goto_spin.lineEdit().returnPressed.connect(self.goto_page)
        self.goto_btn.clicked.connect(self.goto_page)
        self.proc_combo.currentIndexChanged.connect(self.on_filter_changed)
        self.size_combo.currentIndexChanged.connect(self.on_page_size_changed)
        self.date_mode_combo.currentIndexChanged.connect(self.on_date_mode_changed)
        self.start_date_edit.edit.returnPressed.connect(self.submit_date_filter)
        self.end_date_edit.edit.returnPressed.connect(self.submit_date_filter)
        self.start_date_edit.edit.textChanged.connect(self._update_date_search_state)
        self.end_date_edit.edit.textChanged.connect(self._update_date_search_state)

        self.on_date_mode_changed()

        self.setStyleSheet(theme_qss() + """
            QComboBox#dateModeCombo,
            QComboBox#logProcessCombo,
            QComboBox#logPageSizeCombo {
                min-height: 26px;
            }
        """)

    def current_proc_id(self):
        data = self.proc_combo.currentData()
        return data if isinstance(data, int) else None

    def current_date_filter(self):
        return self._applied_start_ts, self._applied_end_ts

    def _date_fields_valid(self) -> bool:
        mode = self.date_mode_combo.currentData()
        if mode == "all":
            return True
        if not self.start_date_edit.is_valid():
            return False
        return mode == "single" or self.end_date_edit.is_valid()

    def _update_date_search_state(self, *_args):
        if hasattr(self, "search_btn"):
            self.search_btn.setEnabled(self._date_fields_valid())

    def submit_date_filter(self, *_args):
        self._apply_date_filter(reset_page=True)

    def _apply_date_filter(self, reset_page: bool):
        if self._loading:
            return False
        mode = self.date_mode_combo.currentData()
        if not self._date_fields_valid():
            self._update_date_search_state()
            if mode in ("single", "range") and not self.start_date_edit.is_valid():
                self.start_date_edit.edit.setFocus()
            elif mode == "range" and not self.end_date_edit.is_valid():
                self.end_date_edit.edit.setFocus()
            return False

        start_ts = None
        end_ts = None
        if mode != "all":
            start_d = self.start_date_edit.date_value()
            if mode == "single":
                end_d = start_d
            else:
                end_d = self.end_date_edit.date_value()
                if end_d < start_d:
                    start_d, end_d = end_d, start_d
            start_ts = day_start_ts(start_d)
            end_ts = day_end_ts(end_d)

        self._applied_date_mode = mode
        self._applied_start_ts = start_ts
        self._applied_end_ts = end_ts
        if reset_page:
            self.page = 0
        self.load_page()
        return True

    def refresh_logs(self, *_args):
        if not self._loading:
            self.load_page()

    def on_date_mode_changed(self):
        if self._loading:
            return
        mode = self.date_mode_combo.currentData()
        show_start = mode in ("single", "range")
        show_end = mode == "range"
        self.start_date_edit.setVisible(show_start)
        self.end_date_edit.setVisible(show_end)
        self.date_sep_lbl.setVisible(show_end)
        self.search_btn.setVisible(mode in ("single", "range"))
        self._update_date_search_state()
        self._apply_date_filter(reset_page=True)

    def on_filter_changed(self):
        if self._loading:
            return
        self.page = 0
        self.load_page()

    def on_page_size_changed(self):
        if self._loading:
            return
        data = self.size_combo.currentData()
        if isinstance(data, int) and data > 0:
            self.page_size = data
        self.page = 0
        self.load_page()

    def prev_page(self):
        if self.page > 0:
            self.page -= 1
            self.load_page()

    def next_page(self):
        start_ts, end_ts = self.current_date_filter()
        total = self.db.count_logs(
            self.task_id,
            process_id=self.current_proc_id(),
            start_ts=start_ts,
            end_ts=end_ts,
        )
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        if self.page + 1 < total_pages:
            self.page += 1
            self.load_page()

    def _sync_page_jump(self, total_pages):
        """同步可跳转页码范围，只有多页时才允许输入和跳转。"""
        self.total_pages = max(1, int(total_pages))
        enabled = self.total_pages > 1
        self.goto_spin.blockSignals(True)
        self.goto_spin.setRange(1, self.total_pages)
        self.goto_spin.setValue(self.page + 1)
        self.goto_spin.blockSignals(False)
        self.goto_spin.setEnabled(enabled)
        self.goto_btn.setEnabled(enabled)
        self.goto_spin.setToolTip(
            f"输入 1–{self.total_pages} 的页码后按 Enter，或点击“跳转”"
            if enabled else "当前只有一页"
        )

    def goto_page(self, *_args):
        if self._loading:
            return
        self.goto_spin.interpretText()
        total_pages = max(1, self.total_pages)
        target = max(1, min(self.goto_spin.value(), total_pages))
        self.goto_spin.blockSignals(True)
        self.goto_spin.setValue(target)
        self.goto_spin.blockSignals(False)
        if target - 1 == self.page:
            self._sync_page_jump(total_pages)
            return
        self.page = target - 1
        self.load_page()

    def load_page(self):
        self._loading = True
        try:
            pid = self.current_proc_id()
            start_ts, end_ts = self.current_date_filter()

            total = self.db.count_logs(
                self.task_id,
                process_id=pid,
                start_ts=start_ts,
                end_ts=end_ts,
            )
            total_pages = max(1, (total + self.page_size - 1) // self.page_size)
            if self.page >= total_pages:
                self.page = total_pages - 1
            if self.page < 0:
                self.page = 0

            rows = self.db.get_logs_page(
                self.task_id,
                offset=self.page * self.page_size,
                limit=self.page_size,
                process_id=pid,
                start_ts=start_ts,
                end_ts=end_ts,
            )

            procs = {p["id"]: p for p in self.db.get_processes(self.task_id, include_deleted=True)}
            t = theme()
            self.list.clear()

            for r in rows:
                dt = datetime.fromtimestamp(r["ts"]).strftime("%Y-%m-%d %H:%M:%S")
                et = r["event_type"]
                icon_name, color_key = log_event_visual(et)
                fg = QColor(t[color_key])
                ev_icon = ic(icon_name, t[color_key])

                proc_id = r["process_id"]
                p = procs.get(proc_id) if proc_id is not None else None
                if p is not None:
                    proc_icon = process_icon(p["name"], p["path"])
                    orig_detail = r["detail"]
                    disp_detail = format_log_detail(orig_detail, p)
                    if (p["alias"] or "").strip():
                        tooltip = f"{display_proc_name(p['name'])}\n{orig_detail}"
                    else:
                        tooltip = orig_detail
                else:
                    proc_icon = ic("mdi.dots-horizontal", t["text_muted"])
                    disp_detail = r["detail"]
                    tooltip = r["detail"]

                text = f"[{dt}] {disp_detail}"
                item = QListWidgetItem()
                item.setToolTip(tooltip)
                w = LogRowWidget(proc_icon, ev_icon, text, fg, event_type=et)
                item.setSizeHint(w.sizeHint())
                self.list.addItem(item)
                self.list.setItemWidget(item, w)

            self.page_lbl.setText(
                f"第 {self.page + 1} / {total_pages} 页，共 {total} 条"
            )
            self.prev_btn.setEnabled(self.page > 0)
            self.next_btn.setEnabled(self.page + 1 < total_pages)
            self._sync_page_jump(total_pages)
        finally:
            self._loading = False

class ScrollArrowButton(QPushButton):
    def __init__(self, side: str, parent=None):
        super().__init__(parent)
        self.side = side  # "left" or "right"
        self._hovered = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlat(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setStyleSheet(
            "QPushButton{border:none;background:transparent;padding:0;margin:0;outline:none;}"
        )

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        t = theme()
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        base_col = QColor(t["tab_hover"] if self._hovered else t["panel"])
        r, g, b = base_col.red(), base_col.green(), base_col.blue()
        opaque = QColor(r, g, b, 255)
        transparent = QColor(r, g, b, 0)

        grad = QLinearGradient(0, 0, w, 0)
        if self.side == "left":
            grad.setColorAt(0.0, opaque)
            grad.setColorAt(0.62, opaque)
            grad.setColorAt(1.0, transparent)
        else:
            grad.setColorAt(0.0, transparent)
            grad.setColorAt(0.38, opaque)
            grad.setColorAt(1.0, opaque)

        p.fillRect(self.rect(), grad)

        if self._hovered:
            fg = QColor(t["accent"])
            halo = QColor(t["accent_light"])
        else:
            fg = QColor(t["text"])
            if theme_name() == "light":
                halo = QColor(255, 255, 255, 220)
            else:
                halo = QColor(15, 23, 42, 220)

        icon_w = 14
        margin = 4
        cy = h / 2.0

        if self.side == "left":
            cx = margin + icon_w / 2.0
            path = QPainterPath()
            path.moveTo(cx + 3.5, cy - 6.0)
            path.lineTo(cx - 3.5, cy)
            path.lineTo(cx + 3.5, cy + 6.0)
        else:
            cx = w - margin - icon_w / 2.0
            path = QPainterPath()
            path.moveTo(cx - 3.5, cy - 6.0)
            path.lineTo(cx + 3.5, cy)
            path.lineTo(cx - 3.5, cy + 6.0)

        pen_halo = QPen(halo)
        pen_halo.setWidthF(5.2)
        pen_halo.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen_halo.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen_halo)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

        pen_main = QPen(fg)
        pen_main.setWidthF(2.6)
        pen_main.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen_main.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen_main)
        p.drawPath(path)

        p.end()


class LogWidget(QFrame):
    def __init__(self, db: DB, task_id: int, parent=None, defer_loading: bool = False):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        self._filter_process_id = None
        self._arrow_shown_state = {"left": False, "right": False}
        self.setObjectName("panel")

        t = theme()
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        self.title_lbl = QLabel("监控日志（今日）")
        self.title_lbl.setStyleSheet(
            f"font-weight:bold; font-size:15px; border:none; color:{t['text_strong']};"
        )
        title_row.addWidget(self.title_lbl)
        title_row.addStretch(1)

        self.view_all_btn = LinkTextButton("查看全部", "mdi.eye", kind="link")
        self.view_all_btn.clicked.connect(self.open_all_logs)
        title_row.addWidget(self.view_all_btn)
        root.addLayout(title_row)

        # 进程筛选栏容器：滚动区占满全部宽度，左右箭头悬浮覆盖在其上
        self.proc_bar = QWidget()
        self.proc_bar.setFixedHeight(46)
        self.proc_bar.setObjectName("logProcBar")
        self.proc_bar.setStyleSheet("QWidget#logProcBar { background: transparent; }")
        self.proc_bar.installEventFilter(self)

        bar_lay = QHBoxLayout(self.proc_bar)
        bar_lay.setContentsMargins(0, 0, 0, 0)
        bar_lay.setSpacing(0)

        self.proc_scroll = QScrollArea()
        self.proc_scroll.setWidgetResizable(True)
        self.proc_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.proc_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.proc_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.proc_scroll.setFixedHeight(46)
        self.proc_scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.proc_scroll.installEventFilter(self)
        self.proc_scroll.viewport().installEventFilter(self)
        bar_lay.addWidget(self.proc_scroll)

        self.proc_widget = QWidget()
        self.proc_widget.setObjectName("logProcWidget")
        self.proc_widget.setStyleSheet("QWidget#logProcWidget { background: transparent; }")
        self.proc_widget.installEventFilter(self)
        self.proc_layout = QHBoxLayout(self.proc_widget)
        self.proc_layout.setContentsMargins(16, 0, 16, 0)
        self.proc_layout.setSpacing(8)
        self.proc_scroll.setWidget(self.proc_widget)
        root.addWidget(self.proc_bar)

        # 悬浮左右箭头
        self.proc_left_btn = ScrollArrowButton("left", self.proc_bar)
        self.proc_left_btn.setFixedSize(34, 46)
        self.proc_left_btn.setToolTip("向左滚动")
        self.proc_left_btn.setVisible(False)
        self.proc_left_btn.clicked.connect(lambda: self.smooth_scroll_proc_chips(-100))

        self.proc_right_btn = ScrollArrowButton("right", self.proc_bar)
        self.proc_right_btn.setFixedSize(34, 46)
        self.proc_right_btn.setToolTip("向右滚动")
        self.proc_right_btn.setVisible(False)
        self.proc_right_btn.clicked.connect(lambda: self.smooth_scroll_proc_chips(100))

        self._arrow_effects = {}
        self._arrow_anims = {}
        for side, btn in (("left", self.proc_left_btn), ("right", self.proc_right_btn)):
            eff = QGraphicsOpacityEffect(btn)
            eff.setOpacity(0.0)
            btn.setGraphicsEffect(eff)
            anim = QPropertyAnimation(eff, b"opacity", self)
            anim.setDuration(180)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._arrow_effects[side] = eff
            self._arrow_anims[side] = anim

        self._chip_anim = QPropertyAnimation(
            self.proc_scroll.horizontalScrollBar(), b"value", self
        )
        self._chip_anim.setDuration(180)
        self._chip_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.proc_scroll.horizontalScrollBar().valueChanged.connect(
            self.update_proc_arrow_visibility
        )
        self.proc_scroll.horizontalScrollBar().rangeChanged.connect(
            self.update_proc_arrow_visibility
        )

        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setCursor(Qt.CursorShape.ArrowCursor)
        if self.list.viewport() is not None:
            self.list.viewport().setCursor(Qt.CursorShape.ArrowCursor)
        self.list.setStyleSheet(f"""
            QListWidget {{
                background: transparent;
                border: none;
                color: {t['text']};
                outline: none;
            }}
            QListWidget::item {{
                padding: 0;
            }}
            QListWidget::item:hover {{
                background: {t['tab_hover']};
            }}
        """)
        self.list.setWordWrap(True)
        self.list.setIconSize(QSize(18, 18))
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(self.list, 1)

        self._last_sig = None
        self._last_proc_sig = None
        self._last_procs_list_sig = None
        self._last_filter_sig = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._auto_refresh)
        self.timer.start(3000)

        if not defer_loading:
            self.refresh_proc_list()
            self.refresh()
        QTimer.singleShot(0, self.reposition_proc_arrows)

    def apply_theme_sync(self):
        t = theme()
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )
        self.title_lbl.setStyleSheet(
            f"font-weight:bold; font-size:15px; border:none; color:{t['text_strong']};"
        )
        self.list.setStyleSheet(f"""
            QListWidget {{ background: transparent; border: none; color: {t['text']}; outline: none; }}
            QListWidget::item {{ padding: 0; }}
            QListWidget::item:hover {{ background: {t['tab_hover']}; }}
        """)
        for chip in self.proc_widget.findChildren(ProcFilterChip):
            chip.apply_theme()
        for row in self.list.findChildren(LogRowWidget):
            row.apply_theme()

    def reposition_proc_arrows(self):
        if not hasattr(self, "proc_bar"):
            return
        w = self.proc_bar.width()
        h = self.proc_bar.height()
        bw = 34
        self.proc_left_btn.setGeometry(0, 0, bw, h)
        self.proc_right_btn.setGeometry(max(0, w - bw), 0, bw, h)
        self.proc_left_btn.raise_()
        self.proc_right_btn.raise_()

    def _set_arrow_visible(self, side: str, show: bool):
        if self._arrow_shown_state.get(side) == show:
            anim = self._arrow_anims[side]
            if anim.state() != QPropertyAnimation.State.Running:
                return

        self._arrow_shown_state[side] = show
        btn = self.proc_left_btn if side == "left" else self.proc_right_btn
        eff = self._arrow_effects[side]
        anim = self._arrow_anims[side]
        anim.stop()

        if show:
            btn.setVisible(True)
            btn.raise_()
            start = eff.opacity()
            if start >= 0.99:
                start = 0.0
            anim.setStartValue(start)
            anim.setEndValue(1.0)
            anim.start()
        else:
            start = eff.opacity()
            anim.setStartValue(start)
            anim.setEndValue(0.0)
            anim.start()
            QTimer.singleShot(200, lambda s=side: self._finalize_arrow_hide(s))

    def _finalize_arrow_hide(self, side: str):
        if self._arrow_shown_state.get(side):
            return
        btn = self.proc_left_btn if side == "left" else self.proc_right_btn
        eff = self._arrow_effects[side]
        if eff.opacity() < 0.05:
            btn.setVisible(False)

    def smooth_scroll_proc_chips(self, delta_px: int):
        sb = self.proc_scroll.horizontalScrollBar()
        if self._chip_anim.state() == QPropertyAnimation.State.Running:
            base = int(self._chip_anim.endValue())
        else:
            base = sb.value()
        target = max(sb.minimum(), min(sb.maximum(), base + delta_px))
        if target == sb.value() and target == base:
            return
        self._chip_anim.stop()
        self._chip_anim.setStartValue(sb.value())
        self._chip_anim.setEndValue(target)
        self._chip_anim.start()

    def update_proc_arrow_visibility(self, *args):
        sb = self.proc_scroll.horizontalScrollBar()
        can_left = sb.value() > sb.minimum()
        can_right = sb.value() < sb.maximum()
        self._set_arrow_visible("left", can_left)
        self._set_arrow_visible("right", can_right)

    def eventFilter(self, obj, event):
        if obj is self.proc_bar and event.type() == QEvent.Type.Resize:
            self.reposition_proc_arrows()
            return super().eventFilter(obj, event)

        if event.type() == QEvent.Type.Wheel:
            if (
                obj in (
                    self.proc_bar,
                    self.proc_scroll,
                    self.proc_scroll.viewport(),
                    self.proc_widget,
                )
                or self.proc_widget.isAncestorOf(obj)
            ):
                sb = self.proc_scroll.horizontalScrollBar()
                if sb.maximum() > 0:
                    pd = event.pixelDelta()
                    if not pd.isNull():
                        pixels = -pd.x() - pd.y()
                    else:
                        delta = event.angleDelta().y()
                        if delta == 0:
                            delta = event.angleDelta().x()
                        if delta == 0:
                            return super().eventFilter(obj, event)
                        pixels = -int(round(delta / 120.0 * 90))
                    if pixels != 0:
                        self.smooth_scroll_proc_chips(pixels)
                        event.accept()
                        return True
        return super().eventFilter(obj, event)

    def _auto_refresh(self):
        if not is_window_ui_active(self.window()):
            return
        if not self.isVisible():
            return
        self.refresh_proc_list()
        self.refresh()

    def open_all_logs(self):
        dlg = AllLogsDialog(self.db, self.task_id, self)
        dlg.exec()

    def _on_chip_clicked(self, proc_id):
        if self._filter_process_id == proc_id:
            self._filter_process_id = None
        else:
            self._filter_process_id = proc_id
        self._last_sig = None
        self.refresh_proc_list()
        self.refresh()

    def refresh_proc_list(self):
        procs = list(self.db.get_processes(self.task_id, include_deleted=False))
        active_ids = {p["id"] for p in procs}
        if self._filter_process_id is not None and self._filter_process_id not in active_ids:
            self._filter_process_id = None

        list_sig = [(p["id"], p["name"], p["path"], p["alias"]) for p in procs]
        old_list_sig = getattr(self, "_last_procs_list_sig", None)
        old_filter = getattr(self, "_last_filter_sig", None)

        if list_sig == old_list_sig:
            # 列表未变化：只更新选中状态，不重建控件，避免滚动条重置和箭头闪烁
            if self._filter_process_id != old_filter:
                self._last_filter_sig = self._filter_process_id
                for chip in self.proc_widget.findChildren(ProcFilterChip):
                    try:
                        pid = chip.proc["id"] if isinstance(chip.proc, dict) else chip.proc["id"]
                    except Exception:
                        pid = None
                    if pid is None:
                        sel = (self._filter_process_id is None)
                    else:
                        sel = (self._filter_process_id == pid)
                    chip.selected = sel
                    chip.apply_theme()
            return

        self._last_procs_list_sig = list_sig
        self._last_filter_sig = self._filter_process_id
        self._last_proc_sig = list_sig

        sb = self.proc_scroll.horizontalScrollBar()
        old_val = sb.value()

        while self.proc_layout.count():
            item = self.proc_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        t = theme()

        all_chip = ProcFilterChip(
            {"name": "全部", "path": "", "alias": ""},
            selected=(self._filter_process_id is None)
        )
        all_chip.clicked.connect(lambda: self._on_chip_clicked(None))
        self.proc_layout.addWidget(all_chip)

        if not procs:
            lbl = QLabel("暂无追踪进程")
            lbl.setStyleSheet(f"color:{t['text_muted']}; border:none;")
            self.proc_layout.addWidget(lbl)
            self.proc_layout.addStretch()
            QTimer.singleShot(0, self.update_proc_arrow_visibility)
            return

        for p in procs:
            chip = ProcFilterChip(
                p,
                selected=(self._filter_process_id == p["id"])
            )
            chip.clicked.connect(lambda pid=p["id"]: self._on_chip_clicked(pid))
            self.proc_layout.addWidget(chip)

        self.proc_layout.addStretch()
        self.proc_widget.adjustSize()
        self.proc_widget.updateGeometry()

        def restore_scroll():
            try:
                sb.setValue(old_val)
            except RuntimeError:
                return
            self.update_proc_arrow_visibility()

        QTimer.singleShot(0, restore_scroll)

    def refresh(self):
        rows = self.db.get_logs_today(
            self.task_id,
            process_id=self._filter_process_id,
            limit=500,
        )
        sig = [
            (r["id"], r["ts"], r["event_type"], r["process_id"], r["detail"])
            for r in rows
        ]
        sig.append(("__filter__", self._filter_process_id))
        if sig == self._last_sig:
            return
        self._last_sig = sig

        procs = {p["id"]: p for p in self.db.get_processes(self.task_id, include_deleted=True)}
        t = theme()
        self.list.clear()

        for r in rows:
            dt = datetime.fromtimestamp(r["ts"]).strftime("%H:%M:%S")
            et = r["event_type"]
            icon_name, color_key = log_event_visual(et)
            fg = QColor(t[color_key])
            ev_icon = ic(icon_name, t[color_key])

            pid = r["process_id"]
            p = procs.get(pid) if pid is not None else None
            if p is not None:
                proc_icon = process_icon(p["name"], p["path"])
                orig_detail = r["detail"]
                disp_detail = format_log_detail(orig_detail, p)
                if (p["alias"] or "").strip():
                    tooltip = f"{display_proc_name(p['name'])}\n{orig_detail}"
                else:
                    tooltip = orig_detail
            else:
                proc_icon = ic("mdi.dots-horizontal", t["text_muted"])
                disp_detail = r["detail"]
                tooltip = r["detail"]

            text = f"[{dt}] {disp_detail}"
            item = QListWidgetItem()
            item.setToolTip(tooltip)
            w = LogRowWidget(proc_icon, ev_icon, text, fg, event_type=et)
            item.setSizeHint(w.sizeHint())
            self.list.addItem(item)
            self.list.setItemWidget(item, w)

    def apply_theme(self):
        t = theme()
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; "
            f"border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )
        self.title_lbl.setStyleSheet(
            f"font-weight:bold; font-size:15px; border:none; color:{t['text_strong']};"
        )
        if hasattr(self, "proc_left_btn"):
            self.proc_left_btn.update()
            self.proc_right_btn.update()
        self.list.setStyleSheet(f"""
            QListWidget {{
                background: transparent;
                border: none;
                color: {t['text']};
                outline: none;
            }}
            QListWidget::item {{
                padding: 0;
            }}
            QListWidget::item:hover {{
                background: {t['tab_hover']};
            }}
        """)
        self._last_proc_sig = None
        self.refresh_proc_list()
        self._last_sig = None
        self.refresh()
        QTimer.singleShot(0, self.update_proc_arrow_visibility)

    def force_relayout(self):
        try:
            self.proc_layout.invalidate()
            self.proc_widget.adjustSize()
            self.proc_widget.updateGeometry()
            self.proc_scroll.updateGeometry()
            self.list.doItemsLayout()
            self.list.updateGeometry()
            self.reposition_proc_arrows()
            self.update_proc_arrow_visibility()
        except Exception:
            pass


class TodoWidget(QFrame):
    def __init__(self, db: DB, task_id: int, parent=None, defer_loading: bool = False):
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
        self.scroll_content.setObjectName("todoScrollContent")
        self.scroll_content.setStyleSheet(
            "QWidget#todoScrollContent { background: transparent; }"
        )
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_layout.setSpacing(4)
        self.scroll_layout.addStretch()

        self.unfinished_toggle = QToolButton()
        self.unfinished_toggle.setText("未完成待办")
        self.unfinished_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.unfinished_toggle.setIcon(ic("mdi.chevron-down", t["text"]))
        self.unfinished_toggle.setIconSize(QSize(16, 16))
        self.unfinished_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.unfinished_toggle.clicked.connect(self.toggle_unfinished)
        self.scroll_layout.insertWidget(0, self.unfinished_toggle)

        self.unfinished_container = QWidget()
        self.unfinished_container.setObjectName("todoUnfinishedContainer")
        self.unfinished_container.setStyleSheet(
            "QWidget#todoUnfinishedContainer { background: transparent; }"
        )
        self.unfinished_layout = QVBoxLayout(self.unfinished_container)
        self.unfinished_layout.setContentsMargins(8, 0, 18, 0)
        self.unfinished_layout.setSpacing(6)
        self.scroll_layout.insertWidget(1, self.unfinished_container)

        self.completed_toggle = QToolButton()
        self.completed_toggle.setText("已完成待办")
        self.completed_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.completed_toggle.setIcon(ic("mdi.chevron-right", t["text"]))
        self.completed_toggle.setIconSize(QSize(16, 16))
        self.completed_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.completed_toggle.clicked.connect(self.toggle_completed)
        self.scroll_layout.insertWidget(2, self.completed_toggle)

        self.completed_container = QWidget()
        self.completed_container.setObjectName("todoCompletedContainer")
        self.completed_container.setStyleSheet(
            "QWidget#todoCompletedContainer { background: transparent; }"
        )
        self.completed_layout = QVBoxLayout(self.completed_container)
        self.completed_layout.setContentsMargins(8, 0, 18, 0)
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
                outline: none;
            }}
            QPushButton:hover {{ background: {t['accent_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
            QPushButton:focus {{ outline: none; }}
        """)
        self.submit_imp_btn.setStyleSheet(f"""
            QPushButton {{
                background: {t['imp_btn_bg']};
                color: {t['imp_btn_text']};
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
                outline: none;
            }}
            QPushButton:hover {{ background: {t['imp_btn_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
            QPushButton:focus {{ outline: none; }}
        """)
        bottom.addWidget(self.input, 1)
        bottom.addWidget(self.submit_btn)
        bottom.addWidget(self.submit_imp_btn)
        root.addLayout(bottom)

        self.input.textChanged.connect(self.update_submit_state)
        self.input.returnPressed.connect(lambda: self.submit(False))
        self.submit_btn.clicked.connect(lambda: self.submit(False))
        self.submit_imp_btn.clicked.connect(lambda: self.submit(True))
        self.update_submit_state()
        if not defer_loading:
            self.refresh()

    def apply_theme_sync(self):
        t = theme()
        self.setStyleSheet(
            f"QFrame#panel {{ background: {t['panel']}; border: 1px solid {t['panel_border']}; border-radius: 8px; }}"
        )
        self.unfinished_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.completed_toggle.setStyleSheet(
            f"QToolButton{{border:none;font-weight:bold;font-size:15px;color:{t['text']};}}"
        )
        self.submit_btn.setStyleSheet(f"""
            QPushButton {{ background: {t['accent']}; color: #ffffff; border: none; border-radius: 6px; padding: 5px 12px; font-weight: bold; outline: none; }}
            QPushButton:hover {{ background: {t['accent_hover']}; }}
            QPushButton:disabled {{ background: {t['panel_border']}; color: {t['text_soft']}; }}
        """)
        self.submit_imp_btn.setStyleSheet(f"""
            QPushButton {{ background: {t['imp_btn_bg']}; color: {t['imp_btn_text']}; border: none; border-radius: 6px; padding: 5px 12px; font-weight: bold; outline: none; }}
            QPushButton:hover {{ background: {t['imp_btn_hover']}; }}
            QPushButton:disabled {{ background: {t['panel_border']}; color: {t['text_soft']}; }}
        """)
        for row in self.scroll_content.findChildren(TodoRowWidget):
            row.apply_theme_sync()

    def update_submit_state(self):
        ok = bool(self.input.text().strip())
        self.submit_btn.setEnabled(ok)
        self.submit_imp_btn.setEnabled(ok)

    def update_toggle_icons(self):
        t = theme()
        self.unfinished_toggle.setIcon(
            ic(
                "mdi.chevron-down"
                if not self.unfinished_container.isHidden()
                else "mdi.chevron-right",
                t["text"],
            )
        )
        self.completed_toggle.setIcon(
            ic(
                "mdi.chevron-down"
                if not self.completed_container.isHidden()
                else "mdi.chevron-right",
                t["text"],
            )
        )

    def initial_load(self):
        self.refresh()

    def toggle_unfinished(self):
        vis = self.unfinished_container.isHidden()
        self.unfinished_container.setVisible(vis)
        self.update_toggle_icons()

    def toggle_completed(self):
        vis = self.completed_container.isHidden()
        self.completed_container.setVisible(vis)
        self.update_toggle_icons()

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

        self.scroll_content.updateGeometry()

    def make_check_button(self, checked: bool) -> QPushButton:
        return TodoCheckButton(checked)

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
        w._check_btn = cb

        important = bool(todo["important"])
        star = self.make_star_widget(important, done, todo["id"])
        row.addWidget(star)
        w._controls.append(star)
        w._star_widget = star
        w._star_important = important
        w._star_done = done

        content = QLabel(make_wrap_text(todo["content"]))
        content.setObjectName("todoContentLabel")
        content.setWordWrap(True)
        content.setMinimumWidth(0)
        content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        content.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if done:
            f = content.font()
            f.setStrikeOut(True)
            content.setFont(f)
            content.setStyleSheet(
                f"QLabel#todoContentLabel {{ color:{t['text_soft']}; background:transparent; }}"
            )
        else:
            content.setStyleSheet(
                f"QLabel#todoContentLabel {{ color:{t['text']}; background:transparent; }}"
            )
        row.addWidget(content, 1)
        w._content_label = content
        w._text_widgets.append(content)

        w._dur_lbl = None
        w._date_lbl = None
        w._meta_box = None

        if done:
            ct = todo["completed_at"] or todo["created_at"]
            dur = fmt_dhms(ct - todo["created_at"])

            meta_box = QWidget()
            meta_box.setObjectName("todoMetaBox")
            meta_box.setStyleSheet(
                "QWidget#todoMetaBox { background: transparent; border: none; }"
            )
            meta_lay = QVBoxLayout(meta_box)
            meta_lay.setContentsMargins(0, 0, 0, 0)
            meta_lay.setSpacing(2)

            dur_lbl = QLabel(f"[{dur}]")
            dur_lbl.setObjectName("todoDurLabel")
            dur_lbl.setStyleSheet(
                f"QLabel#todoDurLabel {{ color:{t['text_muted']}; background:transparent; }}"
            )
            dur_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            meta_lay.addWidget(dur_lbl)

            date_lbl = QLabel(f"{fmt_date(todo['created_at'])} - {fmt_date(ct)}")
            date_lbl.setObjectName("todoDateLabel")
            date_lbl.setStyleSheet(
                f"QLabel#todoDateLabel {{ color:{t['text_soft']}; background:transparent; }}"
            )
            date_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            meta_lay.addWidget(date_lbl)

            meta_box.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            row.addWidget(meta_box, 0, Qt.AlignmentFlag.AlignVCenter)
            w._text_widgets.append(meta_box)

            w._meta_box = meta_box
            w._dur_lbl = dur_lbl
            w._date_lbl = date_lbl
        else:
            date_lbl = QLabel(fmt_date(todo["created_at"]))
            date_lbl.setObjectName("todoDateLabel")
            date_lbl.setStyleSheet(
                f"QLabel#todoDateLabel {{ color:{t['text_soft']}; background:transparent; }}"
            )
            date_lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            date_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(date_lbl)
            w._text_widgets.append(date_lbl)

            w._date_lbl = date_lbl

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
        w._del_btn = del_btn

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
                outline: none;
            }}
            QPushButton:hover {{ background: {t['accent_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
            QPushButton:focus {{ outline: none; }}
        """)
        self.submit_imp_btn.setStyleSheet(f"""
            QPushButton {{
                background: {t['imp_btn_bg']};
                color: {t['imp_btn_text']};
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
                outline: none;
            }}
            QPushButton:hover {{ background: {t['imp_btn_hover']}; }}
            QPushButton:disabled {{
                background: {t['panel_border']};
                color: {t['text_soft']};
            }}
            QPushButton:focus {{ outline: none; }}
        """)
        self.update_toggle_icons()
        self.refresh()
        self.force_relayout()

    def force_relayout(self):
        try:
            self.scroll_layout.invalidate()
            self.scroll_layout.activate()
            for w in self.scroll_content.findChildren(TodoRowWidget):
                w.finalize()
            self.scroll_content.updateGeometry()
            self.scroll.updateGeometry()
        except Exception:
            pass

    def get_ui_state(self) -> dict:
        return {
            "unfinished_visible": not self.unfinished_container.isHidden(),
            "completed_visible": not self.completed_container.isHidden(),
        }

    def apply_ui_state(self, state: dict):
        if not isinstance(state, dict):
            return
        u_vis = state.get("unfinished_visible", True)
        c_vis = state.get("completed_visible", False)
        if isinstance(u_vis, bool):
            self.unfinished_container.setVisible(u_vis)
        if isinstance(c_vis, bool):
            self.completed_container.setVisible(c_vis)
        self.update_toggle_icons()

class DualProgressBar(QWidget):
    def __init__(self, total_sec: float, fg_sec: float, parent=None):
        super().__init__(parent)
        self.total_sec = max(0.0, float(total_sec))
        self.fg_sec = max(0.0, min(float(fg_sec), self.total_sec))
        self.setFixedHeight(10)
        self.setMinimumWidth(40)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_values(self, total_sec: float, fg_sec: float):
        self.total_sec = max(0.0, float(total_sec))
        self.fg_sec = max(0.0, min(float(fg_sec), self.total_sec))
        self.update()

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


class LinkTextButton(QPushButton):
    def __init__(self, text="", icon_name="", kind="link", underline=False, parent=None):
        super().__init__(text, parent)
        self._icon_name = icon_name
        self._kind = kind
        self._underline = underline
        self._hovered = False
        self._focused = False
        self.setFlat(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(16, 16))
        # 鼠标点击不保留焦点高亮，键盘 Tab 仍可聚焦
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.apply_style()

    def _is_active(self):
        return self._hovered or self._focused or self.isDown()

    def _colors(self):
        t = theme()
        if self._kind == "danger":
            normal = t["danger"]
            active_text = t.get("danger_hover_text", t["danger_hover"])
            active_bg = t["danger_bg"]
        else:
            normal = t["link"]
            active_text = t.get("link_hover_text", t["text_strong"])
            active_bg = t["accent_light"]
        return normal, active_text, active_bg

    def apply_style(self):
        normal, active_text, active_bg = self._colors()
        active = self._is_active()
        fg = active_text if active else normal
        bg = active_bg if active else "transparent"
        deco = "underline" if self._underline else "none"

        if self._icon_name:
            self.setIcon(ic(self._icon_name, fg))
        else:
            self.setIcon(QIcon())

        self.ensurePolished()
        fm = self.fontMetrics()
        text_w = fm.horizontalAdvance(self.text())
        icon_w = (self.iconSize().width() + 4) if self._icon_name else 0
        self.setMinimumWidth(text_w + icon_w + 16)
        self.setMinimumHeight(max(24, fm.height() + 6))
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.setStyleSheet(f"""
            QPushButton {{
                border: none;
                background: {bg};
                color: {fg};
                padding: 2px 6px;
                border-radius: 4px;
                text-decoration: {deco};
                outline: none;
            }}
        """)

    def enterEvent(self, event):
        self._hovered = True
        self.apply_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.apply_style()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        self._focused = True
        self.apply_style()
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self._focused = False
        self.apply_style()
        super().focusOutEvent(event)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.apply_style()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        self.apply_style()


class FadeOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("mdFadeOverlay")
        self.setStyleSheet(
            "QWidget#mdFadeOverlay { background: transparent; border: none; }"
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        t = theme()
        c = QColor(t["card_bg"])
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        g = QLinearGradient(0, 0, 0, max(1, self.height()))
        c0 = QColor(c)
        c0.setAlpha(0)
        c1 = QColor(c)
        c1.setAlpha(255)
        g.setColorAt(0.0, c0)
        g.setColorAt(1.0, c1)

        p.fillRect(self.rect(), g)
        p.end()


class CollapsibleMarkdownPreview(QWidget):
    def __init__(self, content: str, parent=None):
        super().__init__(parent)
        self.setObjectName("collapsibleMdPreview")
        self.setStyleSheet(
            "QWidget#collapsibleMdPreview { background: transparent; border: none; }"
        )
        self.content = content or ""
        self.expanded = False
        self._updating = False
        self._last_width = -1
        self._full_height = 0
        self._has_overflow = False
        self._max_height = 214

        t = theme()
        self.browser = QTextBrowser(self)
        self.browser.setObjectName("collapsibleMdBrowser")
        self.browser.setFrameShape(QFrame.Shape.NoFrame)
        self.browser.setOpenExternalLinks(True)
        self.browser.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.browser.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.browser.setStyleSheet(
            f"QTextBrowser#collapsibleMdBrowser{{background:transparent;border:none;color:{t['text']};}}"
        )
        self.browser.setMarkdown(self.content)
        doc = self.browser.document()
        doc.setDocumentMargin(4)
        self.browser.setDocument(doc)
        self.browser.verticalScrollBar().setEnabled(False)

        self.overlay = FadeOverlay(self)

        self.show_all_btn = LinkTextButton(
            "全部显示", "mdi.chevron-down", kind="link", parent=self
        )
        self.show_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.show_all_btn.clicked.connect(self.expand_content)
        self.show_all_btn.setVisible(False)

        self.collapse_btn = LinkTextButton(
            "收起", "mdi.chevron-up", kind="link", parent=self
        )
        self.collapse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.collapse_btn.clicked.connect(self.collapse_content)
        self.collapse_btn.setVisible(False)

        for w in (
            self,
            self.browser,
            self.browser.viewport(),
            self.overlay,
            self.show_all_btn,
            self.collapse_btn,
        ):
            w.installEventFilter(self)

        self.setMinimumHeight(40)

    def set_content(self, content: str):
        self.content = content or ""
        self.browser.setMarkdown(self.content)
        doc = self.browser.document()
        doc.setDocumentMargin(4)
        self.browser.setDocument(doc)
        self._last_width = -1
        self.expanded = False
        self.overlay.setVisible(False)
        self.show_all_btn.setVisible(False)
        self.collapse_btn.setVisible(False)
        self._update_layout(force=True)
        self.updateGeometry()

    def apply_theme_sync(self):
        t = theme()
        self.browser.setStyleSheet(
            f"QTextBrowser#collapsibleMdBrowser{{background:transparent;border:none;color:{t['text']};}}"
        )
        self.overlay.update()

    def _forward_wheel_to_outer(self, event) -> bool:
        p = self.parentWidget()
        while p is not None:
            if isinstance(p, QScrollArea):
                vp = p.viewport()
                if vp is not None:
                    QApplication.sendEvent(vp, event)
                return True
            p = p.parentWidget()
        return True

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Wheel:
            if obj in (
                self,
                self.browser,
                self.browser.viewport(),
                self.overlay,
                self.show_all_btn,
                self.collapse_btn,
            ):
                return self._forward_wheel_to_outer(event)
        return super().eventFilter(obj, event)

    def _calc_doc_height(self, width: int) -> int:
        import math
        w = max(40, width)
        doc = self.browser.document()
        doc.setTextWidth(w)
        h = doc.size().height()
        return int(math.ceil(h)) + 2

    def expand_content(self):
        self.expanded = True
        self._update_layout(force=True)
        self.updateGeometry()

    def collapse_content(self):
        self.expanded = False
        self._update_layout(force=True)
        self.updateGeometry()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._deferred_update_layout)

    def _deferred_update_layout(self):
        try:
            self._update_layout(force=True)
        except RuntimeError:
            return

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_layout()

    def _update_layout(self, force: bool = False):
        if self._updating:
            return
        try:
            w = self.width()
        except RuntimeError:
            return
        if w <= 20:
            return
        if not force and w == self._last_width:
            return

        self._updating = True
        try:
            self._last_width = w
            full_h = self._calc_doc_height(w)
            self._full_height = full_h
            self._has_overflow = full_h > self._max_height

            if not self._has_overflow:
                self.expanded = False
                self.overlay.setVisible(False)
                self.show_all_btn.setVisible(False)
                self.collapse_btn.setVisible(False)
                self.browser.setGeometry(0, 0, w, full_h)
                self.browser.verticalScrollBar().setValue(0)
                self.setFixedHeight(full_h)
                return

            if self.expanded:
                self._layout_expanded(w, full_h)
            else:
                self._layout_collapsed(w)
        finally:
            self._updating = False

    def force_relayout(self):
        try:
            self._update_layout(force=True)
            self.updateGeometry()
            if self.parentWidget() is not None:
                self.parentWidget().updateGeometry()
        except RuntimeError:
            return

    def _layout_collapsed(self, w: int):
        h = self._max_height
        self.browser.setGeometry(0, 0, w, h)
        self.browser.verticalScrollBar().setValue(0)

        overlay_h = min(64, max(46, h // 3))
        self.overlay.setGeometry(0, max(0, h - overlay_h), w, overlay_h)
        self.overlay.setVisible(True)
        self.overlay.raise_()

        self.collapse_btn.setVisible(False)

        self.show_all_btn.setVisible(True)
        self.show_all_btn.ensurePolished()
        sh = self.show_all_btn.sizeHint()
        bw = max(96, sh.width() + 16)
        bh = max(28, sh.height() + 6)
        bx = max(0, (w - bw) // 2)
        by = max(0, h - bh - 4)
        self.show_all_btn.setGeometry(bx, by, bw, bh)
        self.show_all_btn.raise_()

        self.setFixedHeight(h)

    def _layout_expanded(self, w: int, full_h: int):
        self.show_all_btn.setVisible(False)
        self.overlay.setVisible(False)

        self.collapse_btn.setVisible(True)
        self.collapse_btn.ensurePolished()
        sh = self.collapse_btn.sizeHint()
        bw = max(72, sh.width() + 16)
        bh = max(28, sh.height() + 6)
        bx = max(0, (w - bw) // 2)

        self.browser.setGeometry(0, 0, w, full_h)
        self.browser.verticalScrollBar().setValue(0)

        self.collapse_btn.setGeometry(bx, full_h + 4, bw, bh)
        self.collapse_btn.raise_()

        self.setFixedHeight(full_h + bh + 10)


class DiaryWidget(QFrame):
    def __init__(self, db: DB, task_id: int, parent=None, defer_loading: bool = False):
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
        self.container.setObjectName("diaryContainer")
        self.container.setStyleSheet("QWidget#diaryContainer { background: transparent; }")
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
        self._history_loaded = False

        self.scroll.verticalScrollBar().valueChanged.connect(self.on_scroll)
        if not defer_loading:
            self.load_more()

    def refresh_day(self, date_str: str):
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            return
        frame = self.day_widgets.get(d)
        if frame is None:
            return
        try:
            self._update_day_rows(frame, d)
        except RuntimeError:
            return

    def apply_theme_sync(self):
        t = theme()
        self.setStyleSheet(f"""
            QFrame#panel {{ background: {t['panel']}; border: 1px solid {t['panel_border']}; border-radius: 8px; }}
            QTextBrowser {{ background: transparent; border: none; color: {t['text']}; }}
        """)

        for card in self.day_widgets.values():
            try:
                card.setStyleSheet(
                    f"QFrame#diaryDayCard{{background: {t['card_bg']}; border: 1px solid {t['panel_border']}; border-radius: 8px;}}"
                )
            except RuntimeError:
                continue

        for lbl in self.container.findChildren(QLabel, "diaryDayTitle"):
            try:
                lbl.setStyleSheet(
                    f"font-weight:bold; font-size:15px; color:{t['text_strong']}; border:none;"
                )
            except RuntimeError:
                pass

        for lbl in self.container.findChildren(QLabel, "diaryEmptyLabel"):
            try:
                lbl.setStyleSheet(f"color:{t['text_muted']}; border:none;")
            except RuntimeError:
                pass

        for lbl in self.container.findChildren(QLabel, "diaryProcName"):
            try:
                lbl.setStyleSheet(f"font-weight:bold; border:none; color:{t['text']};")
            except RuntimeError:
                pass

        for lbl in self.container.findChildren(QLabel, "diaryProcDuration"):
            try:
                lbl.setStyleSheet(f"color:{t['success']}; border:none;")
            except RuntimeError:
                pass

        for lbl in self.container.findChildren(QLabel, "diaryTipLabel"):
            try:
                lbl.setStyleSheet(f"border:none; color:{t['text_muted']};")
            except RuntimeError:
                pass

        for alert in self.container.findChildren(QLabel, "diaryAlertLabel"):
            try:
                alert.setPixmap(ic("mdi.alert-circle", t["danger"]).pixmap(18, 18))
            except RuntimeError:
                pass

        for btn in self.container.findChildren(LinkTextButton):
            try:
                btn.apply_style()
            except Exception:
                pass

        for md in self.container.findChildren(CollapsibleMarkdownPreview):
            try:
                md.apply_theme_sync()
            except Exception:
                pass

        for bar in self.container.findChildren(DualProgressBar):
            try:
                bar.update()
            except RuntimeError:
                pass

        self.container.update()

    def initial_load(self):
        if not self._history_loaded or not self.loaded_dates:
            self.load_more()
            if date.today() not in self.day_widgets:
                self.refresh_today()
        else:
            if date.today() not in self.day_widgets:
                self.refresh_today()
            self.refresh_loaded_in_place()

    def refresh_loaded_in_place(self):
        for d in list(self.loaded_dates):
            frame = self.day_widgets.get(d)
            if frame is None:
                continue
            try:
                self._update_day_rows(frame, d)
            except RuntimeError:
                pass

    def on_scroll(self, value):
        sb = self.scroll.verticalScrollBar()
        if value >= sb.maximum() - 20:
            self.load_more()

    def load_more(self):
        if self.next_date < self.task_created_date:
            self._history_loaded = True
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
        self._history_loaded = True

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
        frame = self.day_widgets.get(today)
        if frame is None:
            if not self.loaded_dates:
                self.load_more()
                return
            frame = self.build_day(today)
            self.day_widgets[today] = frame
            self.vbox.insertWidget(0, frame)
            if today in self.loaded_dates:
                self.loaded_dates.remove(today)
            self.loaded_dates.insert(0, today)
            if self.next_date >= today:
                self.next_date = today - timedelta(days=1)
            return

        try:
            self._update_day_rows(frame, today)
        except RuntimeError:
            return

    def build_day(self, d: date):
        t = theme()
        frame = QFrame()
        frame.setObjectName("diaryDayCard")
        frame.setStyleSheet(
            f"QFrame#diaryDayCard{{background: {t['card_bg']}; border: 1px solid {t['panel_border']}; border-radius: 8px;}}"
        )
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(6)

        title = QLabel(d.strftime("%Y年%m月%d日"))
        title.setObjectName("diaryDayTitle")
        title.setStyleSheet(
            f"font-weight:bold; font-size:15px; color:{t['text_strong']}; border:none;"
        )
        lay.addWidget(title)

        rows_box = QVBoxLayout()
        rows_box.setContentsMargins(0, 0, 0, 0)
        rows_box.setSpacing(6)
        lay.addLayout(rows_box)

        empty_lbl = QLabel("当日无追踪进程运行记录")
        empty_lbl.setObjectName("diaryEmptyLabel")
        empty_lbl.setStyleSheet(f"color:{t['text_muted']}; border:none;")
        empty_lbl.setVisible(False)
        lay.addWidget(empty_lbl)

        frame._day_layout = lay
        frame._rows_layout = rows_box
        frame._empty_lbl = empty_lbl
        frame._rows = {}

        self._populate_day(frame, d)
        return frame

    def _populate_day(self, frame, d: date):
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
            row = self.make_process_row(d, p, dur, fg_per.get(pid, 0.0))
            frame._rows_layout.addWidget(row)
            frame._rows[pid] = row

        frame._empty_lbl.setVisible(shown == 0)

    def _update_day_rows(self, frame, d: date):
        start = day_start_ts(d)
        end = min(day_end_ts(d), now_ts()) if d == date.today() else day_end_ts(d)
        _, per, _, fg_per = self.db.stats_for_range(self.task_id, start, end)
        proc_map = {
            p["id"]: p
            for p in self.db.get_processes(self.task_id, include_deleted=False)
        }

        active_pids = set()
        for pid, dur in sorted(per.items(), key=lambda x: -x[1]):
            if dur <= 0.5:
                continue
            p = proc_map.get(pid)
            if not p:
                continue
            active_pids.add(pid)
            fg_dur = fg_per.get(pid, 0.0)
            row = frame._rows.get(pid)
            if row is None:
                row = self.make_process_row(d, p, dur, fg_dur)
                frame._rows_layout.addWidget(row)
                frame._rows[pid] = row
            else:
                self._update_process_row(row, d, p, dur, fg_dur)

        for pid in list(frame._rows.keys()):
            if pid not in active_pids:
                w = frame._rows.pop(pid)
                frame._rows_layout.removeWidget(w)
                w.deleteLater()

        frame._empty_lbl.setVisible(len(active_pids) == 0)

    def make_process_row(self, d: date, proc, dur: float, fg_dur: float = 0.0):
        t = theme()
        box = QWidget()
        box.setObjectName("diaryProcessRow")
        box.setStyleSheet(
            "QWidget#diaryProcessRow { border: none; background: transparent; }"
        )
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 2, 0, 2)
        v.setSpacing(3)

        line = QHBoxLayout()
        line.setSpacing(6)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(process_icon(proc["name"], proc["path"]).pixmap(18, 18))
        icon_lbl.setStyleSheet("border:none;")
        line.addWidget(icon_lbl)

        name_lbl = QLabel(proc_display_name(proc))
        name_lbl.setObjectName("diaryProcName")
        name_lbl.setStyleSheet(
            f"QLabel#diaryProcName {{ font-weight:bold; border:none; color:{t['text']}; }}"
        )
        try:
            alias = proc["alias"] or ""
        except (KeyError, IndexError, TypeError):
            alias = ""
        if alias.strip():
            name_lbl.setToolTip(display_proc_name(proc["name"]))
        line.addWidget(name_lbl)

        dur_lbl = QLabel(f"运行时长 {fmt_hms(dur)} ({fmt_hms(fg_dur)})")
        dur_lbl.setObjectName("diaryProcDuration")
        dur_lbl.setStyleSheet(f"color:{t['success']}; border:none;")
        line.addWidget(dur_lbl)

        ds = d.strftime("%Y-%m-%d")
        content = self.db.get_diary(self.task_id, proc["id"], ds)
        box._has_content = bool(content and content.strip())
        box._diary_content = content or ""
        box._has_content = bool(content and content.strip())

        if content is None or content.strip() == "":
            alert = QLabel()
            alert.setObjectName("diaryAlertLabel")
            alert.setPixmap(ic("mdi.alert-circle", t["danger"]).pixmap(18, 18))
            alert.setStyleSheet("border:none;")
            line.addWidget(alert)

            tip = QLabel("尚未记录，立即")
            tip.setObjectName("diaryTipLabel")
            tip.setStyleSheet(f"border:none; color:{t['text_muted']};")
            line.addWidget(tip)

            add_btn = LinkTextButton("添加记录", "mdi.plus-circle", kind="link", underline=True)
            add_btn.clicked.connect(
                lambda checked=False, p=proc, dd=ds, c=None:
                self.edit_record(p, dd, c)
            )
            line.addWidget(add_btn)
        else:
            view_btn = LinkTextButton("查看完整记录", "mdi.eye", kind="link")
            view_btn.clicked.connect(
                lambda checked=False, b=box, title=f"{display_proc_name(proc['name'])} - {ds}":
                self.view_record(getattr(b, "_diary_content", ""), title)
            )
            line.addWidget(view_btn)

            edit_btn = LinkTextButton("修改记录", "mdi.pencil", kind="link")
            edit_btn.clicked.connect(
                lambda checked=False, b=box, p=proc, dd=ds:
                self.edit_record(p, dd, getattr(b, "_diary_content", ""))
            )
            line.addWidget(edit_btn)

            del_btn = LinkTextButton("删除记录", "mdi.delete", kind="danger")
            del_btn.clicked.connect(
                lambda checked=False, p=proc, dd=ds:
                self.delete_record(p, dd)
            )
            line.addWidget(del_btn)

        line.addStretch()
        v.addLayout(line)

        bar = DualProgressBar(dur, fg_dur)
        v.addWidget(bar)

        box._proc_id = proc["id"]
        box._name_lbl = name_lbl
        box._dur_lbl = dur_lbl
        box._bar = bar
        box._line_layout = line
        box._md_box = None

        if content and content.strip():
            preview = CollapsibleMarkdownPreview(content, parent=box)
            v.addWidget(preview)
            box._md_box = preview

        return box

    def _update_process_row(self, box, d: date, proc, dur: float, fg_dur: float):
        try:
            box._dur_lbl.setText(f"运行时长 {fmt_hms(dur)} ({fmt_hms(fg_dur)})")
            box._bar.set_values(dur, fg_dur)
        except RuntimeError:
            return

        # 只有在记录存在状态发生变化时，才重建右侧按钮区域；
        # 若只是时长变化，不动按钮，避免闪烁。
        ds = d.strftime("%Y-%m-%d")
        content = self.db.get_diary(self.task_id, proc["id"], ds)
        content = content or ""
        has_content = bool(content.strip())
        prev_has_content = getattr(box, "_has_content", False)
        prev_content = getattr(box, "_diary_content", "")

        if prev_has_content == has_content:
            # 有无记录状态没变；但如果文本内容变了，只更新 Markdown 预览
            if has_content and content != prev_content:
                box._diary_content = content
                preview = getattr(box, "_md_box", None)
                if preview is not None:
                    try:
                        preview.set_content(content)
                    except RuntimeError:
                        pass
            return

        box._has_content = has_content
        box._diary_content = content

        frame = box.parentWidget()
        if frame is None or not hasattr(frame, "_rows_layout"):
            return
        layout = frame._rows_layout
        idx = layout.indexOf(box)
        if idx < 0:
            return
        new_row = self.make_process_row(d, proc, dur, fg_dur)
        layout.insertWidget(idx, new_row)
        layout.removeWidget(box)
        box.deleteLater()
        frame._rows[proc["id"]] = new_row

    def view_record(self, content, title):
        dlg = ViewRecordDialog(title, content, self)
        dlg.exec()

    def edit_record(self, proc, date_str: str, content: Optional[str]):
        dlg = MarkdownEditorDialog(f"记录 - {proc['name']} - {date_str}", content or "", self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.db.set_diary(self.task_id, proc["id"], date_str, dlg.text())
            self.refresh_day(date_str)

    def delete_record(self, proc, date_str: str):
        if not confirm(self, "删除记录", f"确定删除 {proc['name']} 在 {date_str} 的记录吗？"):
            return
        self.db.delete_diary(self.task_id, proc["id"], date_str)
        self.refresh_day(date_str)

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
        try:
            self.vbox.activate()
            self.container.updateGeometry()
        except Exception:
            pass

    def force_relayout(self):
        try:
            self.vbox.invalidate()
            self.vbox.activate()
            for w in self.container.findChildren(CollapsibleMarkdownPreview):
                w.force_relayout()
            self.container.updateGeometry()
            self.scroll.updateGeometry()
        except Exception:
            pass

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
        self.setStyleSheet(f"""
            QPushButton {{
                border: none;
                background: transparent;
                padding: 2px 4px;
                margin: 0;
                border-radius: 4px;
                outline: none;
            }}
            QPushButton:hover {{
                background: {theme()['tab_hover']};
            }}
        """)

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
    def __init__(self, db: DB, task_id: int, main_window, parent=None, defer_loading: bool = False):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        self.main_window = main_window

        self.chart_mode = "day"
        self.range_count = 30
        self._mode_ranges = {
            "day": 30,
            "week": 10,
            "month": 6,
        }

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
        self._theme_dirty = False
        self._data_loaded = not defer_loading
        self._settings_dirty = False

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

        self.range_combo = HoverComboBox()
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
        self.legend_widget.setObjectName("legendWidget")
        self.legend_widget.setStyleSheet("QWidget#legendWidget { background: transparent; }")
        self.legend_layout = QHBoxLayout(self.legend_widget)
        self.legend_layout.setContentsMargins(8, 0, 8, 0)
        self.legend_layout.setSpacing(18)
        self.legend_scroll.setWidget(self.legend_widget)
        top_lay.addWidget(self.legend_scroll)

        root.addWidget(self.top_frame)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.log = LogWidget(db, task_id, defer_loading=defer_loading)
        self.todo = TodoWidget(db, task_id, defer_loading=defer_loading)
        self.diary = DiaryWidget(db, task_id, defer_loading=defer_loading)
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

        self._page_skeleton = None

        if defer_loading:
            self._page_skeleton = SkeletonPage(self)
            self._page_skeleton.setGeometry(self.rect())
            self._page_skeleton.start()
            self._page_skeleton.raise_()
        else:
            self.load_light()
            self.load_heavy(restore_state=True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        sk = getattr(self, "_page_skeleton", None)
        if sk is not None:
            try:
                sk.setGeometry(self.rect())
            except RuntimeError:
                pass

    def hide_page_skeleton(self):
        sk = getattr(self, "_page_skeleton", None)
        if sk is not None:
            try:
                sk.stop()
                sk.hide()
                sk.deleteLater()
            except RuntimeError:
                pass
            self._page_skeleton = None

    def load_light(self):
        try:
            self.refresh_top(force=True)
        except Exception:
            pass
        try:
            self.todo.initial_load()
        except Exception:
            pass

    def load_heavy(self, restore_state: bool = False):
        try:
            try:
                self.log.initial_load()
            except Exception:
                pass
            try:
                self.diary.initial_load()
            except Exception:
                pass
            try:
                self.update_chart()
            except Exception:
                pass
            if restore_state:
                try:
                    self.load_saved_state()
                except Exception:
                    pass
        finally:
            self._data_loaded = True
            self.hide_page_skeleton()

    def make_card(self, title: str):
        t = theme()
        frame = QFrame()
        frame.setObjectName("taskCard")
        frame.setMinimumHeight(104)
        frame.setStyleSheet(
            f"QFrame#taskCard{{background:{t['card_bg']};border:1px solid {t['card_border']};border-radius:10px;}}"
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
        if not is_window_ui_active(self.window()):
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
        self.lock_btn.setStyleSheet(f"""
            QPushButton {{
                border: none;
                background: transparent;
                padding: 0;
                outline: none;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background: {t['tab_hover']};
            }}
        """)

    def update_chart_mode_styles(self):
        t = theme()
        for mode, btn in self.chart_mode_btns.items():
            if mode == self.chart_mode:
                btn.setStyleSheet(
                    f"QPushButton{{"
                    f"background:{t['accent']};color:#ffffff;"
                    f"border:1px solid {t['accent']};border-radius:5px;"
                    f"padding:4px 10px;font-weight:bold;outline:none;"
                    f"}}"
                    f"QPushButton:hover{{background:{t['accent_hover']};}}"
                    f"QPushButton:pressed{{background:{t['accent_hover']};}}"
                    f"QPushButton:focus{{outline:none;}}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton{{"
                    f"background:{t['card_bg']};color:{t['text']};"
                    f"border:1px solid {t['border']};border-radius:5px;"
                    f"padding:4px 10px;outline:none;"
                    f"}}"
                    f"QPushButton:hover{{background:{t['tab_hover']};}}"
                    f"QPushButton:pressed{{background:{t['panel_border']};}}"
                    f"QPushButton:focus{{outline:none;}}"
                )

    def set_chart_mode(self, mode: str):
        if mode not in ("day", "week", "month"):
            return
        if self.chart_mode == mode:
            self.chart_mode_btns[mode].setChecked(True)
            return
        self.chart_mode = mode
        self.chart_mode_btns[mode].setChecked(True)

        allowed = {
            "day": [7, 15, 30, 60, 120],
            "week": [5, 10, 15, 20],
            "month": [6, 12, 24],
        }
        defaults = {"day": 30, "week": 10, "month": 6}

        rc = self._mode_ranges.get(mode, defaults[mode])
        if rc not in allowed[mode]:
            rc = defaults[mode]
        self._mode_ranges[mode] = rc
        self.range_count = rc

        self.range_combo.blockSignals(True)
        self.range_combo.clear()
        if mode == "day":
            self.range_combo.addItems(["7天", "15天", "30天", "60天", "120天"])
            self.range_combo.setCurrentText(f"{rc}天")
        elif mode == "week":
            self.range_combo.addItems(["5周", "10周", "15周", "20周"])
            self.range_combo.setCurrentText(f"{rc}周")
        else:
            self.range_combo.addItems(["6个月", "12个月", "24个月"])
            self.range_combo.setCurrentText(f"{rc}个月")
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
        self._mode_ranges[self.chart_mode] = self.range_count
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

                    top_txt = f"{v:.2f}" if v < 0.1 else f"{v:.1f}"
                    text_obj = ax.text(
                        rect.get_x() + rect.get_width() / 2,
                        visual_h,
                        top_txt,
                        ha="center",
                        va="top",
                        fontsize=9,
                        fontweight="bold",
                        color="white",
                        zorder=6,
                        transform=ax.transData + ScaledTranslation(
                            0, -4.0 / 72, self.figure.dpi_scale_trans
                        ),
                        path_effects=[pe.withStroke(
                            linewidth=1.4, foreground=color
                        )],
                    )

                    fg_text_obj = None
                    if fgv > 0.0001:
                        if fgv < 0.005:
                            fg_txt = "<0.01"
                        else:
                            fg_txt = f"{fgv:.2f}" if fgv < 0.1 else f"{fgv:.1f}"
                        fg_text_obj = ax.text(
                            rect.get_x() + rect.get_width() / 2,
                            0,
                            fg_txt,
                            ha="center",
                            va="bottom",
                            fontsize=9,
                            fontweight="bold",
                            color="white",
                            zorder=7,
                            transform=ax.transData + ScaledTranslation(
                                0, 3.0 / 72, self.figure.dpi_scale_trans
                            ),
                            path_effects=[pe.withStroke(
                                linewidth=1.4, foreground=dark_color
                            )],
                        )

                    rec = {
                        "rect": rect,
                        "value": v,
                        "fg_value": fgv,
                        "color": color,
                        "fg_color": dark_color,
                        "text": text_obj,
                        "fg_text": fg_text_obj,
                        "needs_hover": False,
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
            zorder=60,
            clip_on=False,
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
        gap_px = 4.0

        for rec in self._bar_records:
            rect = rec["rect"]
            text = rec.get("text")
            fg_text = rec.get("fg_text")
            fg_val = rec.get("fg_value", 0.0)

            try:
                rect_bbox = rect.get_window_extent(renderer)
            except Exception:
                rect_bbox = None

            top_hidden = False
            fg_hidden = False
            txt_bbox = None

            # 顶部总时长
            if text is not None and rect_bbox is not None:
                try:
                    txt_bbox = text.get_window_extent(renderer)
                except Exception:
                    txt_bbox = None

                if txt_bbox is None:
                    text.set_visible(False)
                    top_hidden = True
                else:
                    too_narrow = txt_bbox.width + 4 > rect_bbox.width
                    too_short = txt_bbox.height + 6 > rect_bbox.height
                    outside_vert = (
                            txt_bbox.y1 > rect_bbox.y1 - 0.5
                            or txt_bbox.y0 < rect_bbox.y0 + 1.0
                    )
                    if too_narrow or too_short or outside_vert:
                        text.set_visible(False)
                        top_hidden = True
                    else:
                        text.set_visible(True)
            elif text is not None:
                text.set_visible(False)
                top_hidden = True

            # 底部前台时长
            if fg_val > 0.0001:
                if fg_text is None or rect_bbox is None:
                    if fg_text is not None:
                        fg_text.set_visible(False)
                    fg_hidden = True
                else:
                    try:
                        fgtxt_bbox = fg_text.get_window_extent(renderer)
                    except Exception:
                        fgtxt_bbox = None

                    fg_rect = rec.get("fg_rect")
                    fg_bbox = None
                    if fg_rect is not None:
                        try:
                            fg_bbox = fg_rect.get_window_extent(renderer)
                        except Exception:
                            fg_bbox = None

                    if fgtxt_bbox is None or fg_bbox is None:
                        fg_text.set_visible(False)
                        fg_hidden = True
                    else:
                        too_narrow = fgtxt_bbox.width + 4 > rect_bbox.width
                        too_short_fg = fgtxt_bbox.height + 4 > fg_bbox.height
                        too_short_rect = fgtxt_bbox.height + 4 > rect_bbox.height
                        outside_vert = (
                                fgtxt_bbox.y0 < rect_bbox.y0 - 0.5
                                or fgtxt_bbox.y1 > rect_bbox.y1 + 0.5
                        )

                        overlap_top = False
                        if txt_bbox is not None and not top_hidden:
                            avail_h = rect_bbox.height - txt_bbox.height - gap_px
                            if avail_h < fgtxt_bbox.height:
                                overlap_top = True
                            if fgtxt_bbox.y1 > txt_bbox.y0 - gap_px:
                                overlap_top = True

                        if (
                                too_narrow
                                or too_short_fg
                                or too_short_rect
                                or outside_vert
                                or overlap_top
                        ):
                            fg_text.set_visible(False)
                            fg_hidden = True
                        else:
                            fg_text.set_visible(True)
            else:
                if fg_text is not None:
                    fg_text.set_visible(False)

            rec["needs_hover"] = bool(top_hidden or fg_hidden)
            if rec["needs_hover"]:
                any_hidden = True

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
        y = y0 + h + span * 0.045
        va = "bottom"
        if y > ylim[1] - span * 0.16:
            y = y0 + h - span * 0.025
            va = "top"

        v = rec["value"]
        txt_val = f"{v:.2f}" if v < 0.1 else f"{v:.1f}"
        fgv = rec.get("fg_value", 0)
        if fgv > 0.0001:
            if fgv < 0.005:
                fg_txt = "<0.01"
            else:
                fg_txt = f"{fgv:.2f}" if fgv < 0.1 else f"{fgv:.1f}"
            label = f"{txt_val}h\n前台 {fg_txt}h"
        else:
            label = f"{txt_val}h"

        if theme_name() == "dark":
            fc = darken_color(rec["color"], 0.35)
            ec = lighten_color(rec["color"], 0.25)
        else:
            fc = rec["color"]
            ec = "white"

        self._hover_text.set_text(label)
        self._hover_text.set_position((cx, y))
        self._hover_text.set_va(va)
        self._hover_text.set_color("white")
        self._hover_text.set_zorder(60)
        self._hover_text.set_visible(True)

        bbox = self._hover_text.get_bbox_patch()
        if bbox is not None:
            bbox.set_facecolor(fc)
            bbox.set_edgecolor(ec)
            bbox.set_alpha(1.0)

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
        if not is_window_ui_active(self.window()):
            return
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
                proc_display_name(p),
                colors[idx % len(colors)],
                p,
            )

        self._legend_proc_ids = [p["id"] for p in data["proc_list"]]
        self.legend_layout.addStretch()
        self.legend_layout.activate()
        self.legend_widget.updateGeometry()
        self.update_legend_styles()

    def _make_total_legend_pixmap(self, hidden: bool) -> QPixmap:
        t = theme()
        c = QColor("#cccccc" if hidden else chart_total_color())
        bg = QColor(t["top_bg"])

        pix = QPixmap(34, 20)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        pen = QPen(c)
        pen.setWidthF(2.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawLine(3, 10, 31, 10)

        p.setBrush(bg)
        p.setPen(QPen(c, 2.0))
        p.drawEllipse(QPointF(17, 10), 3.6, 3.6)

        p.end()
        return pix

    def update_legend_styles(self):
        t = theme()
        for key, info in self._legend_items.items():
            hidden = key in self._hidden_series
            color = info["color"]
            sw = info["sw"]
            lbl = info["lbl"]

            if key == "__total__":
                sw.setStyleSheet("background:transparent; border:none;")
                sw.setPixmap(self._make_total_legend_pixmap(hidden))
            else:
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
            sw.setStyleSheet("border:none;background:transparent;")
            sw.setPixmap(self._make_total_legend_pixmap(hidden))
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
        lbl.setObjectName("legendLabel")
        if proc:
            try:
                alias = proc["alias"] or ""
            except (KeyError, IndexError, TypeError):
                alias = ""
            if alias.strip():
                lbl.setToolTip(display_proc_name(proc["name"]))
        lbl.setStyleSheet(
            f"QLabel#legendLabel {{ font-size:15px; font-weight:600;"
            f"color:{t['text_soft'] if hidden else t['text']};"
            "border:none; background:transparent; }"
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
        self.apply_theme_sync()
        QTimer.singleShot(0, self._deferred_theme_heavy)

    def _deferred_theme_heavy(self):
        try:
            self.apply_theme_heavy()
        except RuntimeError:
            return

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

    def set_timers_running(self, running: bool):
        if running:
            self._setup_card_timer()
            if self._card_auto_scroll:
                self._card_timer.start()
            if getattr(self, "log", None) is not None:
                if not self.log.timer.isActive():
                    self.log.timer.start(3000)
        else:
            self._card_timer.stop()
            if getattr(self, "log", None) is not None:
                self.log.timer.stop()

    def force_relayout_and_refresh(self):
        if not is_window_ui_active(self.window()):
            return
        try:
            self.refresh_top()
            self.update_chart()
        except Exception:
            pass
        try:
            self.diary.refresh_today()
        except Exception:
            pass
        try:
            self.log.refresh_proc_list()
            self.log.refresh()
        except Exception:
            pass
        try:
            self.legend_layout.invalidate()
            self.legend_widget.adjustSize()
            self.legend_widget.updateGeometry()
        except Exception:
            pass
        self.todo.force_relayout()
        self.diary.force_relayout()
        self.log.force_relayout()
        try:
            self.canvas.updateGeometry()
            QTimer.singleShot(60, self._safe_update_chart_after_restore)
        except Exception:
            pass
        try:
            self.top_frame.updateGeometry()
            if self.layout() is not None:
                self.layout().activate()
        except Exception:
            pass
        self.update()
        self.force_full_repaint()

    def force_full_repaint(self):
        try:
            for w in self.findChildren(QWidget):
                try:
                    w.updateGeometry()
                    w.update()
                except RuntimeError:
                    pass
            for lay in (
                self.layout(),
                self.todo.layout(),
                self.diary.vbox,
                self.log.proc_layout,
                self.legend_layout,
            ):
                if lay is not None:
                    try:
                        lay.invalidate()
                        lay.activate()
                    except Exception:
                        pass
            try:
                self.todo.scroll_content.adjustSize()
                self.diary.container.adjustSize()
                self.log.proc_widget.adjustSize()
                self.legend_widget.adjustSize()
            except Exception:
                pass
            try:
                self.canvas.updateGeometry()
                QTimer.singleShot(0, self._safe_update_chart_after_restore)
            except Exception:
                pass
            self.updateGeometry()
            self.update()
        except Exception:
            pass

    def _safe_update_chart_after_restore(self):
        try:
            if not is_window_ui_active(self.window()):
                return
            if self.canvas.width() < 60 or self.canvas.height() < 60:
                return
            self._last_sig = None
            self.update_chart()
        except RuntimeError:
            return

    def save_ui_state(self):
        state = {
            "chart_mode": self.chart_mode,
            "range_count": self.range_count,
            "mode_ranges": dict(self._mode_ranges),
            "card_page_index": self._card_page_index,
            "card_auto_scroll": self._card_auto_scroll,
            "hidden_series": sorted(self._hidden_series),
            "todo": self.todo.get_ui_state(),
        }
        try:
            self.db.set_setting(
                f"ui_state_task_{self.task_id}",
                json.dumps(state, ensure_ascii=False),
            )
        except Exception:
            pass

    def load_saved_state(self):
        raw = self.db.get_setting(f"ui_state_task_{self.task_id}", "")
        if not raw:
            return
        try:
            state = json.loads(raw)
        except Exception:
            return
        if not isinstance(state, dict):
            return

        mode = state.get("chart_mode")
        if mode in ("day", "week", "month"):
            self.chart_mode = mode

            mr = state.get("mode_ranges")
            if isinstance(mr, dict):
                for k in ("day", "week", "month"):
                    if k in mr:
                        try:
                            v = int(mr[k])
                            if v > 0:
                                self._mode_ranges[k] = v
                        except Exception:
                            pass
            else:
                try:
                    rc_old = int(state.get("range_count", 0))
                    if rc_old > 0:
                        self._mode_ranges[mode] = rc_old
                except Exception:
                    pass

            allowed = {
                "day": [7, 15, 30, 60, 120],
                "week": [5, 10, 15, 20],
                "month": [6, 12, 24],
            }
            defaults = {"day": 30, "week": 10, "month": 6}

            rc = self._mode_ranges.get(mode, defaults[mode])
            if rc not in allowed[mode]:
                rc = defaults[mode]
                self._mode_ranges[mode] = rc
            self.range_count = rc

            self.range_combo.blockSignals(True)
            self.range_combo.clear()
            if mode == "day":
                self.range_combo.addItems(["7天", "15天", "30天", "60天", "120天"])
                self.range_combo.setCurrentText(f"{rc}天")
            elif mode == "week":
                self.range_combo.addItems(["5周", "10周", "15周", "20周"])
                self.range_combo.setCurrentText(f"{rc}周")
            else:
                self.range_combo.addItems(["6个月", "12个月", "24个月"])
                self.range_combo.setCurrentText(f"{rc}个月")
            self.range_combo.blockSignals(False)

            if mode in self.chart_mode_btns:
                self.chart_mode_btns[mode].setChecked(True)

        idx = state.get("card_page_index")
        if isinstance(idx, int) and 0 <= idx <= 3:
            self._card_page_index = idx

        auto_scroll = state.get("card_auto_scroll")
        if isinstance(auto_scroll, bool):
            self._card_auto_scroll = auto_scroll
            if self._card_auto_scroll:
                self._card_timer.start()
            else:
                self._card_timer.stop()

        hidden = state.get("hidden_series")
        if isinstance(hidden, list):
            self._hidden_series = {str(x) for x in hidden}

        todo_state = state.get("todo")
        if isinstance(todo_state, dict):
            self.todo.apply_ui_state(todo_state)

        self.update_chart_mode_styles()
        self.update_dot_styles()
        self.update_lock_btn()
        self.refresh_top(force=True)
        self.update_chart()
        self.update_legend_styles()
        self.draw_chart()

    def apply_theme_sync(self):
        """轻量同步换肤：只改样式，不重建控件、不画图、不查库。"""
        t = theme()

        for frame, tl, vl, cl in (
                (self.card1, self.card1_title, self.card1_val, self.card1_comp),
                (self.card2, self.card2_title, self.card2_val, self.card2_comp),
                (self.card3, self.card3_title, self.card3_val, self.card3_comp),
        ):
            frame.setObjectName("taskCard")
            frame.setStyleSheet(
                f"QFrame#taskCard{{background:{t['card_bg']};border:1px solid {t['card_border']};border-radius:10px;}}"
            )
            tl.setStyleSheet(
                f"color:{t['text_muted']};font-size:13px;border:none;background:transparent;"
            )
            vl.setStyleSheet(
                f"color:{t['text_strong']};font-weight:900;font-size:26px;border:none;background:transparent;"
            )
            cl.setStyleSheet(
                f"font-size:13px; font-weight:bold; color:{t['text_muted']}; border:none; background:transparent;"
            )

        try:
            self.refresh_top()
        except Exception:
            pass

        self.update_chart_mode_styles()
        self.update_dot_styles()
        self.update_lock_btn()
        self.update_legend_styles()

        for name, fn in (
                ("log", self.log.apply_theme_sync),
                ("todo", self.todo.apply_theme_sync),
                ("diary", self.diary.apply_theme_sync),
        ):
            try:
                fn()
            except Exception as e:
                import traceback
                print(f"[apply_theme_sync:{name}] {e}")
                traceback.print_exc()

        try:
            self.figure.patch.set_facecolor(t["chart_bg"])
            if self._chart_ax is not None:
                self._chart_ax.set_facecolor(t["chart_bg"])
            self.canvas.draw_idle()
        except Exception:
            pass
        sk = getattr(self, "_page_skeleton", None)
        if sk is not None:
            try:
                sk.update()
            except RuntimeError:
                pass

    def apply_theme_heavy(self):
        """重型/延迟部分：图表重绘、Markdown 重布局等。"""
        self.rebuild_legend()
        self.draw_chart()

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

    def focusInEvent(self, event):
        if self._hover_color:
            self.setIcon(ic(self._icon_name, self._hover_color))
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        if self._icon_name:
            self.setIcon(ic(self._icon_name, self._normal_color))
        super().focusOutEvent(event)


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
        self.settings_btn.clicked.connect(self.mw.open_settings)
        layout.addWidget(self.settings_btn)

        self.new_task_btn = QPushButton(" 新建任务")
        self.new_task_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_task_btn.setIconSize(QSize(16, 16))
        self.new_task_btn.clicked.connect(self.mw.new_task)
        layout.addWidget(self.new_task_btn)

        self.refresh_btn = QPushButton(" 刷新")
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setIconSize(QSize(16, 16))
        self.refresh_btn.clicked.connect(self.mw.refresh_all)
        layout.addWidget(self.refresh_btn)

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
        self.icon_lbl.setPixmap(app_icon().pixmap(20, 20))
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
            QPushButton:focus {{
                outline: none;
            }}
        """
        self.settings_btn.setStyleSheet(left_btn_style)
        self.new_task_btn.setStyleSheet(left_btn_style)
        self.refresh_btn.setStyleSheet(left_btn_style)
        self.settings_btn.setIcon(ic("mdi.cog", t["text"]))
        self.new_task_btn.setIcon(ic("mdi.plus", t["text"]))
        self.refresh_btn.setIcon(ic("mdi.refresh", t["text"]))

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
            QPushButton:focus {{
                outline: none;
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

    def sizeHint(self, option, index):
        fm = option.fontMetrics
        return QSize(160, max(fm.height() + 16, 32))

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

        # 选项之间绘制分隔线
        model = index.model()
        if model is not None and index.row() < model.rowCount() - 1:
            y = opt.rect.top() + opt.rect.height() - 1
            pen = QPen(QColor(t["border"]))
            pen.setWidth(1)
            painter.save()
            painter.setClipRect(opt.rect)
            painter.setPen(pen)
            painter.drawLine(opt.rect.left() + 6, y, opt.rect.right() - 6, y)
            painter.restore()


class ComboHoverListView(QListView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._hover_row = -1
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.viewport().setMouseTracking(True)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setItemDelegate(ComboItemDelegate(self, self))
        self.setUniformItemSizes(True)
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


class ComboPopup(QFrame):
    def __init__(self, combo: "HoverComboBox"):
        super().__init__(
            combo,
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.combo = combo
        self.setObjectName("comboPopup")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.view = ComboHoverListView(self)
        self.view.setModel(combo.model())
        self.view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.view.setUniformItemSizes(True)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        lay.addWidget(self.view)

        self.view.clicked.connect(self._on_clicked)
        self.view.activated.connect(self._on_clicked)

        idx = combo.currentIndex()
        if idx >= 0:
            self.view.setCurrentIndex(self.view.model().index(idx, 0))

        self.apply_theme()

    def apply_theme(self):
        t = theme()
        self.setStyleSheet(f"""
            QFrame#comboPopup {{
                background: {t['combo_bg']};
                border: 1px solid {t['combo_border']};
                border-radius: 5px;
            }}
            QListView {{
                background: transparent;
                border: none;
                outline: none;
            }}
        """)
        self.view.viewport().setAutoFillBackground(False)

    def _on_clicked(self, index):
        if index.isValid():
            self.combo.setCurrentIndex(index.row())
            self.combo.hidePopup()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.combo.hidePopup()
            self.combo.setFocus()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            idx = self.view.currentIndex()
            if idx.isValid():
                self._on_clicked(idx)
                event.accept()
                return
        super().keyPressEvent(event)

    def hideEvent(self, event):
        super().hideEvent(event)
        if getattr(self.combo, "_popup", None) is self:
            self.combo._popup = None
        try:
            self.combo._just_closed_ts = time.monotonic()
        except Exception:
            pass


class HoverComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._popup: Optional[ComboPopup] = None
        self._just_closed_ts = 0.0
        self.setView(ComboHoverListView(self))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)

    def _calc_popup_geometry(self, popup: ComboPopup) -> QRect:
        view = popup.view
        rows = self.count()
        if rows <= 0:
            return QRect()

        total_h = 0
        for i in range(rows):
            h = view.sizeHintForRow(i)
            if h <= 0:
                fm = self.fontMetrics()
                h = max(fm.height() + 16, 32)
            total_h += h

        frame = 2
        desired_h = total_h + frame
        desired_w = max(self.width(), 140)

        pos = self.mapToGlobal(QPoint(0, self.height()))
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return QRect(pos.x(), pos.y(), desired_w, desired_h)
        avail = screen.availableGeometry()

        space_below = avail.bottom() - pos.y() + 1
        space_above = pos.y() - self.height() - avail.top()

        if space_below >= desired_h:
            return QRect(pos.x(), pos.y(), desired_w, desired_h)
        if space_above >= desired_h:
            return QRect(pos.x(), pos.y() - desired_h, desired_w, desired_h)

        if space_below >= space_above:
            h = max(60, space_below)
            return QRect(pos.x(), pos.y(), desired_w, h)
        h = max(60, space_above)
        return QRect(pos.x(), pos.y() - h, desired_w, h)

    def showPopup(self):
        if self._popup is not None:
            self.hidePopup()
            return

        # Popup 因点击外部被 Qt 自动关闭后，同一次点击还会到达 ComboBox；
        # 短时间内的再次 showPopup 视为“再次点击关闭”，直接忽略。
        if time.monotonic() - self._just_closed_ts < 0.15:
            return

        if self.count() <= 0:
            return

        popup = ComboPopup(self)
        geo = self._calc_popup_geometry(popup)
        if geo.isEmpty():
            popup.deleteLater()
            return

        self._popup = popup
        popup.setGeometry(geo)
        popup.show()
        popup.raise_()

        idx = self.currentIndex()
        if idx >= 0:
            model_index = self.model().index(idx, 0)
            if model_index.isValid():
                popup.view.scrollTo(model_index)

        popup.view.setFocus()

    def hidePopup(self):
        if self._popup is not None:
            popup = self._popup
            self._popup = None
            popup.close()
            popup.deleteLater()
        else:
            super().hidePopup()



class HoverCursorFilter(QObject):
    def eventFilter(self, obj, event):
        et = event.type()

        if et in (QEvent.Type.Polish, QEvent.Type.Show, QEvent.Type.EnabledChange):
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
                        vp.unsetCursor()
                    obj.unsetCursor()

                elif isinstance(obj, QMenu):
                    obj.setCursor(Qt.CursorShape.PointingHandCursor)

                elif isinstance(obj, QPushButton):
                    if obj.isEnabled():
                        obj.setCursor(Qt.CursorShape.PointingHandCursor)
                    else:
                        obj.unsetCursor()

                elif isinstance(obj, QTabBar):
                    obj.setMouseTracking(True)
                    obj.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

                elif isinstance(obj, (QCheckBox, QRadioButton, QToolButton)):
                    if obj.isEnabled():
                        obj.setCursor(Qt.CursorShape.PointingHandCursor)
                    else:
                        obj.unsetCursor()
            except Exception:
                pass

        elif et in (QEvent.Type.MouseMove, QEvent.Type.HoverMove):
            try:
                view = None
                if isinstance(obj, QAbstractItemView):
                    view = obj
                else:
                    p = obj.parentWidget() if hasattr(obj, "parentWidget") else None
                    if isinstance(p, QAbstractItemView):
                        view = p

                if view is not None:
                    if view.selectionMode() == QAbstractItemView.SelectionMode.NoSelection:
                        view.unsetCursor()
                        if view.viewport() is not None:
                            view.viewport().unsetCursor()
                        return super().eventFilter(obj, event)

                    pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
                    if not isinstance(obj, QAbstractItemView):
                        # 事件发生在 viewport 上，pos 相对 viewport，indexAt 需要 viewport 坐标
                        pass

                    idx = view.indexAt(pos)
                    if idx.isValid():
                        view.setCursor(Qt.CursorShape.PointingHandCursor)
                        if view.viewport() is not None:
                            view.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
                    else:
                        view.unsetCursor()
                        if view.viewport() is not None:
                            view.viewport().unsetCursor()

            except Exception:
                pass

        elif et == QEvent.Type.Leave:
            try:
                view = None
                if isinstance(obj, QAbstractItemView):
                    view = obj
                else:
                    p = obj.parentWidget() if hasattr(obj, "parentWidget") else None
                    if isinstance(p, QAbstractItemView):
                        view = p
                if view is not None:
                    view.unsetCursor()
                    if view.viewport() is not None:
                        view.viewport().unsetCursor()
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


class NativeCloseButtonCursorFilter(QAbstractNativeEventFilter):
    """Windows 原生标题栏关闭按钮悬停时使用手形指针。"""

    WM_SETCURSOR = 0x0020
    HTCLOSE = 20
    IDC_HAND = 32649

    def __init__(self):
        super().__init__()
        self._msg_type = None
        self._hand_cursor = None
        if os.name == "nt":
            try:
                import ctypes.wintypes as wintypes
                self._msg_type = wintypes.MSG
                self._hand_cursor = ctypes.windll.user32.LoadCursorW(
                    None, self.IDC_HAND
                )
            except Exception:
                self._msg_type = None
                self._hand_cursor = None

    def nativeEventFilter(self, eventType, message):
        if self._msg_type is None or self._hand_cursor is None:
            return False, 0
        try:
            if bytes(eventType) not in (
                    b"windows_generic_MSG", b"windows_dispatcher_MSG"):
                return False, 0
            msg = self._msg_type.from_address(int(message))
            if (
                msg.message == self.WM_SETCURSOR
                and (int(msg.lParam) & 0xFFFF) == self.HTCLOSE
            ):
                ctypes.windll.user32.SetCursor(self._hand_cursor)
                return True, 0
        except Exception:
            pass
        return False, 0


def _get_real_exe_path() -> str:
    if os.name == "nt":
        try:
            buf = ctypes.create_unicode_buffer(32768)
            n = ctypes.windll.kernel32.GetModuleFileNameW(None, buf, 32768)
            if n > 0 and buf.value and os.path.isfile(buf.value):
                return os.path.abspath(buf.value)
        except Exception:
            pass

    candidates = []
    if sys.argv:
        candidates.append(os.path.abspath(sys.argv[0]))
    exe = getattr(sys, "executable", "") or ""
    if exe:
        candidates.append(os.path.abspath(exe))

    for p in candidates:
        if p and os.path.isfile(p):
            return p
    return candidates[0] if candidates else ""


class WorkerManager(QObject):
    def __init__(self, db: DB, parent=None):
        super().__init__(parent)
        self.db = db
        self.procs = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_workers)
        self.timer.start(3000)
        log_main_event("WORKER_MANAGER", f"初始化，日志文件: {main_log_path()}")

    def _worker_cmd(self, task_id: int):
        is_packaged = (
            getattr(sys, "frozen", False)
            or "__compiled__" in globals()
            or getattr(sys, "compiled", False)
            or (sys.argv and os.path.abspath(sys.argv[0]).lower().endswith(".exe"))
        )

        if is_packaged:
            exe_path = _get_real_exe_path()
            return [exe_path, "--worker", str(task_id)]

        entry = os.path.abspath(sys.argv[0])
        return [sys.executable, entry, "--worker", str(task_id)]

    def start_worker(self, task_id: int):
        p = self.procs.get(task_id)
        if p is not None and p.poll() is None:
            return
        if p is not None:
            old_pid = p.pid
            old_rc = p.returncode
            self.procs.pop(task_id, None)
            log_main_event(
                "WORKER_EXIT",
                f"任务 {task_id} 旧 worker 已结束 pid={old_pid} returncode={old_rc}，准备重启"
            )

        cmd = self._worker_cmd(task_id)
        exe_path = cmd[0] if cmd else ""

        if not exe_path or not os.path.isfile(exe_path):
            log_main_event(
                "WORKER_START_ERROR",
                f"任务 {task_id} worker 可执行文件不存在: cmd={cmd!r} "
                f"sys.argv={sys.argv!r} sys.executable={getattr(sys, 'executable', '')!r} "
                f"compiled={'__compiled__' in globals()}"
            )
            return

        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            kwargs["stdout"] = subprocess.DEVNULL
            kwargs["stderr"] = subprocess.DEVNULL

        cwd = os.path.dirname(exe_path)
        if cwd and os.path.isdir(cwd):
            kwargs["cwd"] = cwd

        env = os.environ.copy()
        env["NUITKA_LAUNCH_TOKEN"] = "1"
        kwargs["env"] = env

        try:
            p = subprocess.Popen(cmd, **kwargs)
            self.procs[task_id] = p
            log_main_event(
                "WORKER_START",
                f"任务 {task_id} worker 启动 pid={p.pid} cwd={cwd!r} cmd={cmd!r}"
            )
        except Exception as e:
            log_main_event(
                "WORKER_START_ERROR",
                f"任务 {task_id} worker 启动失败: {e} cmd={cmd!r} cwd={cwd!r} "
                f"exe_exists={os.path.isfile(exe_path)} cwd_exists={os.path.isdir(cwd)}"
            )

    def stop_worker(self, task_id: int):
        p = self.procs.pop(task_id, None)
        if p is None:
            return

        pid = p.pid
        try:
            if p.poll() is None:
                log_main_event("WORKER_STOP", f"任务 {task_id} 请求停止 worker pid={pid}")
                p.terminate()
                try:
                    p.wait(timeout=3)
                    log_main_event(
                        "WORKER_STOPPED",
                        f"任务 {task_id} worker 已退出 pid={pid} returncode={p.returncode}"
                    )
                except Exception:
                    log_main_event(
                        "WORKER_KILL",
                        f"任务 {task_id} worker 未在 3 秒内退出，强制结束 pid={pid}"
                    )
                    p.kill()
                    try:
                        p.wait(timeout=2)
                    except Exception:
                        pass
                    log_main_event(
                        "WORKER_KILLED",
                        f"任务 {task_id} worker 强制结束 pid={pid} returncode={p.returncode}"
                    )
            else:
                log_main_event(
                    "WORKER_STOPPED",
                    f"任务 {task_id} worker 此前已退出 pid={pid} returncode={p.returncode}"
                )
        except Exception as e:
            log_main_event(
                "WORKER_STOP_ERROR",
                f"任务 {task_id} 停止 worker pid={pid} 出错: {e}"
            )

    def sync(self, tasks):
        ids = {t["id"] for t in tasks}
        for tid in list(self.procs.keys()):
            if tid not in ids:
                self.stop_worker(tid)
        for tid in ids:
            self.start_worker(tid)

    def check_workers(self):
        for tid, p in list(self.procs.items()):
            if p.poll() is not None:
                pid = p.pid
                rc = p.returncode
                self.procs.pop(tid, None)
                log_main_event(
                    "WORKER_UNEXPECTED_EXIT",
                    f"任务 {tid} worker 意外退出 pid={pid} returncode={rc}"
                )
                try:
                    if self.db.get_task(tid) is not None:
                        log_main_event("WORKER_RESTART", f"任务 {tid} worker 自动重启")
                        self.start_worker(tid)
                except Exception as e:
                    log_main_event(
                        "WORKER_RESTART_ERROR",
                        f"任务 {tid} worker 自动重启检查失败: {e}"
                    )

    def stop_all(self):
        log_main_event("WORKER_MANAGER", "停止所有 worker")
        for tid in list(self.procs.keys()):
            self.stop_worker(tid)


class GlobalIdleMonitor(QObject):
    def __init__(self, db: DB, parent=None):
        super().__init__(parent)
        self.db = db
        self.idle_start = None
        self._started = False
        self._stopped = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def start(self):
        if self._started:
            return
        self._started = True
        self._stopped = False
        now = now_ts()
        try:
            self.db.fix_orphan_sessions(now)
            self.db.fix_orphan_fg_sessions(now)
            self.db.add_log(None, "app_start", None, "程序启动")
        except Exception:
            pass
        self.timer.start(2000)
        self.tick()

    def stop(self):
        if not self._started or self._stopped:
            return
        self._stopped = True
        self.timer.stop()
        now = now_ts()
        try:
            if self.idle_start is not None:
                self.db.add_idle(self.idle_start, now)
                self.db.add_log(
                    None, "idle_end", None,
                    f"结束闲置（持续 {fmt_hms(max(0.0, now - self.idle_start))}）"
                )
                self.idle_start = None
            self.db.add_log(None, "app_stop", None, "程序退出")
        except Exception:
            pass

    def tick(self):
        try:
            now = now_ts()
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
                    duration = max(0.0, now - self.idle_start)
                    self.idle_start = None
                    self.db.add_log(
                        None, "idle_end", None,
                        f"结束闲置（持续 {fmt_hms(duration)}）"
                    )
        except Exception:
            pass


class SingleInstance(QObject):
    show_requested = Signal()

    def __init__(self, name="WorkTracker_SingleInstance", parent=None):
        super().__init__(parent)
        self.name = name
        self.server = None

    def try_acquire(self) -> bool:
        socket = QLocalSocket()
        socket.connectToServer(self.name)
        if socket.waitForConnected(300):
            socket.write(b"show")
            socket.flush()
            socket.waitForBytesWritten(300)
            return False

        self.server = QLocalServer(self)
        self.server.newConnection.connect(self._on_new_connection)
        if not self.server.listen(self.name):
            QLocalServer.removeServer(self.name)
            if not self.server.listen(self.name):
                return False
        return True

    def _on_new_connection(self):
        while self.server.hasPendingConnections():
            conn = self.server.nextPendingConnection()
            try:
                conn.waitForReadyRead(300)
                conn.readAll()
            except Exception:
                pass
            self.show_requested.emit()
            try:
                conn.disconnectFromServer()
            except Exception:
                pass


def is_window_ui_active(win: QWidget) -> bool:
    try:
        if win is None:
            return False
        if not win.isVisible():
            return False
        if win.isMinimized():
            return False
        return True
    except Exception:
        return False


class SkeletonPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("skeletonPage")
        self._shimmer_w = 220.0
        self._shimmer_pos = -self._shimmer_w
        self._running = False

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(1200)
        self._anim.setStartValue(-self._shimmer_w)
        self._anim.setEndValue(1400.0)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self._anim.setLoopCount(-1)
        self._anim.valueChanged.connect(self._on_shimmer)

    def _on_shimmer(self, value):
        try:
            self._shimmer_pos = float(value)
            self.update()
        except Exception:
            pass

    def _restart_anim(self):
        self._anim.stop()
        self._shimmer_pos = -self._shimmer_w
        self._anim.setStartValue(-self._shimmer_w)
        self._anim.setEndValue(max(1400.0, float(self.width()) + self._shimmer_w))
        self._anim.start()
        self.update()

    def start(self):
        self._running = True
        self.show()
        self._restart_anim()

    def stop(self):
        self._running = False
        self._anim.stop()

    def showEvent(self, event):
        super().showEvent(event)
        if self._running:
            self._restart_anim()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._running:
            self._anim.setEndValue(max(1400.0, float(self.width()) + self._shimmer_w))

    def _shimmer_color(self, t):
        if theme_name() == "dark":
            return QColor(255, 255, 255, 130)
        return QColor(148, 163, 184, 135)

    def paintEvent(self, event):
        t = theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            p.end()
            return

        p.fillRect(self.rect(), QColor(t["bg"]))

        base = QColor(t["card_bg"])
        border = QColor(t["card_border"])
        inner = QColor(t["panel_border"] if theme_name() == "dark" else "#e2e8f0")

        def draw_shimmer(path, rect):
            if not self._running:
                return
            p.save()
            p.setClipPath(path)
            sx = self._shimmer_pos
            sw = self._shimmer_w
            grad = QLinearGradient(sx, 0, sx + sw, 0)
            c0 = QColor(255, 255, 255, 0)
            c1 = self._shimmer_color(t)
            c2 = QColor(255, 255, 255, 0)
            grad.setColorAt(0.0, c0)
            grad.setColorAt(0.45, c1)
            grad.setColorAt(0.55, c1)
            grad.setColorAt(1.0, c2)
            p.fillRect(rect, grad)
            p.restore()

        def block(x, y, bw, bh, r=10):
            if bw <= 4 or bh <= 4:
                return
            rect = QRectF(x, y, bw, bh)
            path = QPainterPath()
            path.addRoundedRect(rect, r, r)
            p.fillPath(path, base)
            p.strokePath(path, QPen(border, 1))
            draw_shimmer(path, rect)

        def bar(x, y, bw, bh, r=4):
            if bw <= 2 or bh <= 1:
                return
            rect = QRectF(x, y, bw, bh)
            path = QPainterPath()
            path.addRoundedRect(rect, r, r)
            p.fillPath(path, inner)
            draw_shimmer(path, rect)

        margin = 16
        gap = 12
        total_w = max(100, w - margin * 2)

        top_y = 16
        card_h = 96
        card_w = (total_w - gap * 2) / 3.0
        for i in range(3):
            x = margin + i * (card_w + gap)
            block(x, top_y, card_w, card_h, 10)
            bar(x + 14, top_y + 14, card_w * 0.38, 9, 3)
            bar(x + 14, top_y + 34, card_w * 0.58, 22, 5)
            bar(x + 14, top_y + 68, card_w * 0.45, 8, 3)

        chart_y = top_y + card_h + gap
        chart_h = max(170, int(h * 0.32))
        block(margin, chart_y, total_w, chart_h, 12)

        chart_inner_x = margin + 42
        chart_inner_y = chart_y + 22
        chart_inner_w = total_w - 70
        chart_inner_h = chart_h - 52
        for gi in range(5):
            gy = chart_inner_y + gi * chart_inner_h / 4.0
            bar(chart_inner_x, gy, chart_inner_w, 1.5, 1)

        bar_count = 14
        bar_gap = 10
        bar_w = max(6.0, (chart_inner_w - bar_gap * (bar_count - 1)) / bar_count)
        heights = [0.18, 0.25, 0.15, 0.32, 0.2, 0.42, 0.28, 0.55, 0.34, 0.48, 0.62, 0.4, 0.52, 0.3]
        for bi in range(bar_count):
            bh = max(8.0, chart_inner_h * heights[bi % len(heights)])
            bx = chart_inner_x + bi * (bar_w + bar_gap)
            by = chart_inner_y + chart_inner_h - bh
            bar(bx, by, bar_w, bh, 3)

        bottom_y = chart_y + chart_h + gap
        bottom_h = max(120, h - bottom_y - margin)
        bottom_w = (total_w - gap * 2) / 3.0
        for col in range(3):
            x = margin + col * (bottom_w + gap)
            block(x, bottom_y, bottom_w, bottom_h, 10)
            bar(x + 14, bottom_y + 14, bottom_w * 0.42, 11, 3)
            bar(x + 14, bottom_y + 34, bottom_w * 0.28, 8, 3)

            row_count = max(3, int((bottom_h - 64) / 30))
            for r in range(row_count):
                ry = bottom_y + 56 + r * 28
                if ry + 18 > bottom_y + bottom_h - 10:
                    break
                if col == 0:
                    bar(x + 14, ry + 4, 14, 14, 4)
                    bar(x + 34, ry + 6, bottom_w * 0.52, 9, 3)
                elif col == 1:
                    bar(x + 14, ry + 4, 16, 16, 5)
                    bar(x + 38, ry + 6, bottom_w * 0.58, 9, 3)
                else:
                    bar(x + 14, ry + 4, bottom_w - 28, 18, 4)

        p.end()


class MainWindow(QMainWindow):
    def __init__(self, db: DB, worker_manager: WorkerManager, idle_monitor: GlobalIdleMonitor):
        super().__init__()
        self.db = db
        self.worker_manager = worker_manager
        self.idle_monitor = idle_monitor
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
        self.setWindowIcon(app_icon())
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
        self.refresh_btn = self.title_bar.refresh_btn
        self.theme_btn = self.title_bar.theme_btn
        self.min_btn = self.title_bar.min_btn
        self.max_btn = self.title_bar.max_btn
        self.close_btn = self.title_bar.close_btn

        body = QWidget()
        body.setObjectName("mainBody")
        body.setStyleSheet("QWidget#mainBody { background: transparent; }")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(8, 8, 8, 8)
        body_lay.setSpacing(0)
        root.addWidget(body, 1)

        self.stack = QStackedWidget()
        body_lay.addWidget(self.stack)

        self.skeleton_page = SkeletonPage()
        self.stack.addWidget(self.skeleton_page)

        self.welcome = QWidget()
        self.welcome.setObjectName("welcomePage")
        self.welcome.setStyleSheet("QWidget#welcomePage { background: transparent; }")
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
        self.load_window_state()

        t = theme()
        self.tray = QSystemTrayIcon(app_icon(), self)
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

        self.ui_timer = QTimer(self)
        self.ui_timer.timeout.connect(self.refresh_current)

        self._restore_timer = QTimer(self)
        self._restore_timer.setSingleShot(True)
        self._restore_timer.setInterval(50)
        self._restore_timer.timeout.connect(self._restore_ui_now)

        self.stack.setCurrentWidget(self.skeleton_page)
        self.skeleton_page.start()
        QTimer.singleShot(450, self._startup_load)

        self.title_bar.apply_theme()

        if is_window_ui_active(self):
            self.start_ui_timers()
        else:
            self.stop_ui_timers()

        self.setStyleSheet(theme_qss())

    def event(self, event):
        et = event.type()
        if et in (
            QEvent.Type.WindowActivate,
            QEvent.Type.Expose,
            QEvent.Type.Show,
        ):
            QTimer.singleShot(0, self._schedule_global_relayout)
        return super().event(event)

    def force_global_relayout(self):
        try:
            if not self.isVisible() or self.isMinimized():
                return
            self._repair_window_mapping()
            self.start_ui_timers()
            self.force_relayout_and_refresh_current()

            cw = self.centralWidget()
            if cw is not None:
                for w in cw.findChildren(QWidget):
                    try:
                        w.updateGeometry()
                        w.update()
                    except RuntimeError:
                        pass
                for lay in (
                    cw.layout(),
                    self.layout(),
                    self.stack.layout(),
                    self.tab_widget.layout(),
                    self.tab_widget.currentWidget().layout()
                    if self.tab_widget.currentWidget() is not None else None,
                ):
                    if lay is not None:
                        try:
                            lay.invalidate()
                            lay.activate()
                        except Exception:
                            pass
                cw.updateGeometry()
                cw.update()
            self.updateGeometry()
            self.update()
        except Exception:
            pass

    def _schedule_global_relayout(self):
        if not self.isVisible() or self.isMinimized():
            return
        QTimer.singleShot(0, self.force_global_relayout)

    def _force_resize_nudge(self):
        """只强制内部布局重算，不改变主窗口尺寸。"""
        if not self.isVisible() or self.isMinimized():
            return
        try:
            QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
            cw = self.centralWidget()
            if cw is not None:
                cw.updateGeometry()
                if cw.layout() is not None:
                    cw.layout().invalidate()
                    cw.layout().activate()
            self.update()
        except Exception:
            pass

    def _deferred_load_task_page(self, page):
        try:
            if isinstance(page, TaskPage) and not page._data_loaded:
                page.load_heavy(restore_state=True)
        except RuntimeError:
            return

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._on_window_restored)

    def hideEvent(self, event):
        self.stop_ui_timers()
        super().hideEvent(event)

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
            if self.isMinimized():
                self.stop_ui_timers()
            else:
                QTimer.singleShot(0, self._on_window_restored)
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

    def start_ui_timers(self):
        ui_timer = getattr(self, "ui_timer", None)
        if ui_timer is not None and not ui_timer.isActive():
            ui_timer.start(10000)
        for page in getattr(self, "pages", {}).values():
            try:
                page.set_timers_running(True)
            except Exception:
                pass

    def stop_ui_timers(self):
        ui_timer = getattr(self, "ui_timer", None)
        if ui_timer is not None:
            ui_timer.stop()
        rt = getattr(self, "_restore_timer", None)
        if rt is not None:
            rt.stop()
        for page in getattr(self, "pages", {}).values():
            try:
                page.set_timers_running(False)
            except Exception:
                pass

    def _repair_window_mapping(self):
        """恢复被 Qt 丢失的顶层窗口映射状态。

        最小化到托盘、从后台恢复或被遮挡后，Windows/Qt 偶尔会留下
        WA_Mapped=False。此时输入事件和业务逻辑仍会执行，但 update()
        的重绘请求会被丢弃，表现为界面卡死、只有改变窗口大小才刷新。
        """
        if not is_window_ui_active(self):
            return
        if self.testAttribute(Qt.WidgetAttribute.WA_Mapped):
            return
        self.setAttribute(Qt.WidgetAttribute.WA_Mapped, True)
        # 仅调用 update() 在复现中仍不会刷新，修复后需要同步重绘一次。
        self.repaint()

    def _on_window_restored(self):
        if not is_window_ui_active(self):
            return
        self._repair_window_mapping()
        self.start_ui_timers()
        if hasattr(self, "_restore_timer"):
            self._restore_timer.start()
        self._schedule_global_relayout()

    def _restore_ui_now(self):
        if not is_window_ui_active(self):
            return
        if self.stack.currentWidget() is self.skeleton_page:
            return
        self._schedule_global_relayout()
    def force_relayout_and_refresh_current(self):
        try:
            if self.layout() is not None:
                self.layout().activate()
            cw = self.centralWidget()
            if cw is not None:
                cw.updateGeometry()
            w = self.tab_widget.currentWidget()
            if isinstance(w, TaskPage):
                w.force_relayout_and_refresh()
            self.update()
        except Exception:
            pass

    def show_normal(self):
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()
        QTimer.singleShot(0, self._on_window_restored)

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_normal()

    def on_tab_changed(self, index):
        self.update_tab_button_colors()
        w = self.tab_widget.widget(index)
        if isinstance(w, TaskPage):
            if not getattr(w, "_data_loaded", True):
                try:
                    w.load_light()
                except Exception:
                    pass
                QTimer.singleShot(0, lambda p=w: self._deferred_load_task_page(p))
            if getattr(w, "_settings_dirty", False):
                w._settings_dirty = False
                try:
                    w.reload_settings()
                except Exception:
                    pass
                try:
                    w.diary.refresh_loaded_in_place()
                except Exception:
                    pass
            if getattr(w, "_theme_dirty", False):
                w.apply_theme_sync()
                w._theme_dirty = False
                QTimer.singleShot(0, lambda p=w: self._deferred_page_theme_heavy(p))
            if is_window_ui_active(self):
                QTimer.singleShot(0, lambda p=w: self._deferred_force_relayout(p))

    def _deferred_page_theme_heavy(self, page):
        try:
            page.apply_theme_heavy()
        except RuntimeError:
            return

    def _deferred_force_relayout(self, page):
        try:
            if is_window_ui_active(self):
                page.force_relayout_and_refresh()
        except RuntimeError:
            return

    def _startup_load(self):
        self.load_tasks(defer_loading=True)
        QTimer.singleShot(0, self._startup_step_light)

    def _startup_step_light(self):
        page = self.tab_widget.currentWidget()
        if isinstance(page, TaskPage):
            try:
                page.load_light()
            except Exception:
                pass
        QTimer.singleShot(0, self._startup_step_heavy)

    def _startup_step_heavy(self):
        page = self.tab_widget.currentWidget()
        if isinstance(page, TaskPage):
            try:
                page.load_heavy(restore_state=True)
            except Exception:
                pass
        QTimer.singleShot(0, self._startup_finish)

    def _startup_finish(self):
        try:
            if self.tab_widget.count() > 0:
                self.stack.setCurrentWidget(self.tab_widget)
            else:
                self.stack.setCurrentWidget(self.welcome)
        finally:
            self.skeleton_page.stop()

    def refresh_all(self):
        cur = self.tab_widget.currentWidget()

        if isinstance(cur, TaskPage):
            self.skeleton_page.start()
            self.stack.setCurrentWidget(self.skeleton_page)
            QTimer.singleShot(0, lambda p=cur: self._refresh_step_light(p))
        else:
            self.skeleton_page.start()
            self.stack.setCurrentWidget(self.skeleton_page)
            QTimer.singleShot(0, self._reload_tasks_with_skeleton)

    def _refresh_step_light(self, page):
        try:
            page.load_light()
        except Exception:
            pass
        QTimer.singleShot(0, lambda: self._refresh_step_heavy(page))

    def _refresh_step_heavy(self, page):
        try:
            page.load_heavy()
        except Exception:
            pass
        QTimer.singleShot(0, lambda: self._refresh_finish(page))

    def _refresh_finish(self, page):
        try:
            self.stack.setCurrentWidget(self.tab_widget)
            self.tab_widget.setCurrentWidget(page)
        finally:
            self.skeleton_page.stop()

    def _reload_tasks_with_skeleton(self):
        self.load_tasks(defer_loading=True)
        QTimer.singleShot(0, self._startup_step_light)

    def load_tasks(self, select_id: Optional[int] = None, defer_loading: bool = False):
        tasks = list(self.db.get_tasks())
        while self.tab_widget.count() > 0:
            w = self.tab_widget.widget(0)
            self.tab_widget.removeTab(0)
            if w is not None:
                w.deleteLater()
        self.pages.clear()
        self.tab_menu_buttons.clear()
        if not tasks:
            self.worker_manager.sync([])
            if not defer_loading:
                self.stack.setCurrentWidget(self.welcome)
            return

        if not defer_loading:
            self.stack.setCurrentWidget(self.tab_widget)
        for task in tasks:
            page = TaskPage(self.db, task["id"], self, defer_loading=defer_loading)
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
        else:
            last_id = self.get_last_task_id()
            if last_id and last_id in self.pages:
                self.tab_widget.setCurrentWidget(self.pages[last_id])
        self.update_tab_button_colors()
        if not defer_loading:
            if is_window_ui_active(self):
                self.refresh_current()
            else:
                self.stop_ui_timers()
        self.worker_manager.sync(tasks)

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
        dlg.on_after_save = self._on_task_saved
        dlg.exec()

    def edit_task(self, task_id: int):
        task = self.db.get_task(task_id)
        if not task:
            return
        dlg = TaskDialog(self.db, task, self)
        dlg.on_after_save = self._on_task_saved
        dlg.exec()

    def _on_task_saved(self, task_id: int):
        task = self.db.get_task(task_id)
        if not task:
            return

        old_page = self.pages.pop(task_id, None)
        old_btn = self.tab_menu_buttons.pop(task_id, None)
        if old_page is not None:
            idx = self.tab_widget.indexOf(old_page)
            if idx >= 0:
                self.tab_widget.removeTab(idx)
            old_page.deleteLater()
        if old_btn is not None:
            old_btn.deleteLater()

        self.stack.setCurrentWidget(self.tab_widget)
        page = TaskPage(self.db, task_id, self, defer_loading=True)
        self.pages[task_id] = page
        idx = self.tab_widget.addTab(page, task["name"])
        btn = QPushButton("...")
        btn.setFixedSize(30, 22)
        btn.setStyleSheet(
            "QPushButton{border:none;background:transparent;font-weight:bold;color:#1f3a68;}"
        )
        btn.clicked.connect(lambda checked=False, tid=task_id: self.show_tab_menu(tid))
        self.tab_widget.tabBar().setTabButton(idx, QTabBar.ButtonPosition.RightSide, btn)
        self.tab_menu_buttons[task_id] = btn
        self.tab_widget.setCurrentWidget(page)
        self.update_tab_button_colors()
        self.worker_manager.sync(list(self.db.get_tasks()))

        QTimer.singleShot(0, lambda p=page: self._load_task_page_light(p))

    def _load_task_page_light(self, page):
        try:
            if page.isVisible():
                page.load_light()
        except Exception:
            pass
        QTimer.singleShot(0, lambda p=page: self._load_task_page_heavy(p))

    def _load_task_page_heavy(self, page):
        try:
            if page.isVisible():
                page.load_heavy(restore_state=True)
        except Exception:
            pass

    def delete_task(self, task_id: int):
        task = self.db.get_task(task_id)
        if not task:
            return
        if not confirm(self, "删除任务", f"确定删除任务“{task['name']}”吗？\n该任务的追踪记录、待办和日记都会被删除，且不可恢复。"):
            return
        self.worker_manager.stop_worker(task_id)
        self.db.delete_task(task_id)
        self._remove_task_page(task_id)

    def _remove_task_page(self, task_id: int):
        old_page = self.pages.pop(task_id, None)
        old_btn = self.tab_menu_buttons.pop(task_id, None)
        if old_page is not None:
            idx = self.tab_widget.indexOf(old_page)
            if idx >= 0:
                self.tab_widget.removeTab(idx)
            old_page.deleteLater()
        if old_btn is not None:
            old_btn.deleteLater()

        if self.tab_widget.count() == 0:
            self.stack.setCurrentWidget(self.welcome)
            self.worker_manager.sync([])
        else:
            self.update_tab_button_colors()
            self.worker_manager.sync(list(self.db.get_tasks()))

    def move_task(self, task_id: int, action: str):
        self.db.move_task(task_id, action)
        self.load_tasks(select_id=task_id)

    def open_settings(self):
        dlg = SettingsDialog(self.db, self)
        result = dlg.exec()
        if getattr(dlg, "_runtime_data_changed", False):
            self._refresh_after_runtime_data_change()
        if result != QDialog.DialogCode.Accepted:
            return

        cur = self.tab_widget.currentWidget()
        for page in self.pages.values():
            if page is cur:
                try:
                    page.reload_settings()
                except Exception:
                    pass
            else:
                page._settings_dirty = True

        new_dir = getattr(dlg, "selected_db_dir", None)
        current_dir = os.path.dirname(os.path.abspath(self.db.path))
        if new_dir and os.path.abspath(new_dir) != os.path.abspath(current_dir):
            self.handle_db_location_change(new_dir)

    def _refresh_after_runtime_data_change(self):
        """运行时间明细被编辑后，立即刷新当前页并把其它页标记为待刷新。"""
        cur = self.tab_widget.currentWidget()
        for page in self.pages.values():
            if page is cur:
                try:
                    page.reload_settings()
                except Exception:
                    pass
                try:
                    page.diary.refresh_loaded_in_place()
                except Exception:
                    pass
            else:
                page._settings_dirty = True

    def get_last_task_id(self):
        raw = self.db.get_setting("ui_state_global", "")
        if not raw:
            return None
        try:
            state = json.loads(raw)
            tid = state.get("last_task_id")
            return tid if isinstance(tid, int) else None
        except Exception:
            return None

    def load_window_state(self):
        raw = self.db.get_setting("ui_state_global", "")
        if not raw:
            return
        try:
            state = json.loads(raw)
        except Exception:
            return
        if not isinstance(state, dict):
            return

        w = int(state.get("w", 0) or 0)
        h = int(state.get("h", 0) or 0)
        x = int(state.get("x", 0) or 0)
        y = int(state.get("y", 0) or 0)

        if w >= 400 and h >= 300:
            target = QRect(x, y, w, h)
            screens = QApplication.screens()
            if screens:
                on_screen = False
                for sc in screens:
                    if sc.availableGeometry().intersects(target):
                        on_screen = True
                        break
                if not on_screen:
                    avail = screens[0].availableGeometry()
                    target = QRect(
                        avail.center().x() - w // 2,
                        avail.center().y() - h // 2,
                        w,
                        h,
                    )
            self._normal_geometry = target
            self.setGeometry(target)

        if state.get("maximized"):
            screen = self.screen() or QApplication.primaryScreen()
            if screen:
                if not self._normal_geometry.isValid():
                    self._normal_geometry = self.geometry()
                self._is_custom_maximized = True
                self.setGeometry(screen.availableGeometry())
                self.update_max_button()

    def save_all_ui_state(self):
        try:
            geo = self._normal_geometry if self._normal_geometry.isValid() else self.geometry()
            maximized = bool(self._is_custom_maximized or self.isMaximized())
            cur = self.tab_widget.currentWidget()
            cur_task_id = cur.task_id if isinstance(cur, TaskPage) else None

            global_state = {
                "x": geo.x(),
                "y": geo.y(),
                "w": geo.width(),
                "h": geo.height(),
                "maximized": maximized,
                "last_task_id": cur_task_id,
            }
            self.db.set_setting(
                "ui_state_global",
                json.dumps(global_state, ensure_ascii=False),
            )
        except Exception:
            pass

        for page in self.pages.values():
            try:
                page.save_ui_state()
            except Exception:
                pass

    def handle_db_location_change(self, new_dir: str):
        new_dir = (new_dir or "").strip()
        if not new_dir:
            return

        old_db_path = os.path.abspath(self.db.path)
        old_dir = os.path.dirname(old_db_path)
        new_dir = os.path.abspath(new_dir)

        if os.path.normcase(old_dir) == os.path.normcase(new_dir):
            return

        if os.path.exists(new_dir) and not os.path.isdir(new_dir):
            show_message(self, "提示", "所选路径不是文件夹，请重新选择。", QMessageBox.Icon.Warning)
            return

        try:
            os.makedirs(new_dir, exist_ok=True)
        except Exception as e:
            show_message(self, "提示", f"无法创建目录：\n{new_dir}\n{e}", QMessageBox.Icon.Warning)
            return

        new_db_path = os.path.join(new_dir, "work_tracker_data.db")
        target_exists = os.path.exists(new_db_path)

        if target_exists:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setWindowTitle("数据库位置")
            msg.setText("目标位置已存在数据库文件。\n请选择：")
            btn_overwrite = msg.addButton("覆盖并迁移当前数据库", QMessageBox.ButtonRole.AcceptRole)
            btn_use = msg.addButton("使用目标位置的现有数据库", QMessageBox.ButtonRole.ActionRole)
            btn_cancel = msg.addButton("取消", QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(btn_cancel)
            apply_theme_to_message_box(msg)
            msg.exec()
            clicked = msg.clickedButton()
            if clicked == btn_cancel:
                return
            migrate = (clicked == btn_overwrite)
        else:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setWindowTitle("数据库位置")
            msg.setText("是否将当前数据库迁移到新位置？")
            btn_migrate = msg.addButton("迁移", QMessageBox.ButtonRole.AcceptRole)
            btn_no = msg.addButton("不迁移", QMessageBox.ButtonRole.ActionRole)
            btn_cancel = msg.addButton("取消", QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(btn_migrate)
            apply_theme_to_message_box(msg)
            msg.exec()
            clicked = msg.clickedButton()
            if clicked == btn_cancel:
                return
            migrate = (clicked == btn_migrate)

        log_main_event(
            "DB_MIGRATE",
            f"数据库位置变更: old={old_db_path} new={new_db_path} migrate={migrate}"
        )

        try:
            self.save_all_ui_state()
            self.worker_manager.stop_all()
        except Exception:
            pass
        try:
            self.idle_monitor.stop()
        except Exception:
            pass
        try:
            self.db.close()
        except Exception:
            pass

        try:
            if migrate:
                for suffix in ("", "-wal", "-shm"):
                    target = new_db_path + suffix
                    if os.path.exists(target):
                        os.remove(target)

                for suffix in ("", "-wal", "-shm"):
                    src = old_db_path + suffix
                    if os.path.exists(src):
                        shutil.move(src, new_db_path + suffix)

            set_db_path(new_db_path)
        except Exception as e:
            show_message(self, "错误", f"数据库迁移/设置失败：\n{e}", QMessageBox.Icon.Critical)
            try:
                set_db_path(old_db_path)
            except Exception:
                pass
            self.restart_application()
            return

        show_message(self, "数据库位置", "数据库位置已更改，程序将重启以生效。")
        self.restart_application()

    def restart_application(self):
        log_main_event("APP_RESTART", "准备重启主进程")
        self.save_all_ui_state()
        self.stop_ui_timers()
        try:
            self.worker_manager.stop_all()
        except Exception:
            pass
        try:
            self.idle_monitor.stop()
        except Exception:
            pass
        try:
            self.tray.hide()
        except Exception:
            pass
        try:
            self.db.close()
        except Exception:
            pass

        if getattr(sys, "frozen", False):
            QProcess.startDetached(sys.executable, sys.argv[1:])
        else:
            QProcess.startDetached(sys.executable, sys.argv)

        QApplication.quit()

    def refresh_current(self):
        if not is_window_ui_active(self):
            return
        self._repair_window_mapping()
        w = self.tab_widget.currentWidget()
        if isinstance(w, TaskPage):
            w.refresh_top()
            w.update_chart()
            w.diary.refresh_today()
            w.log.refresh_proc_list()
            w.log.refresh()

    def quit_app(self):
        self.save_all_ui_state()
        self.stop_ui_timers()
        self.worker_manager.stop_all()
        self.idle_monitor.stop()
        self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        behavior = self.db.get_setting("close_behavior", "ask")
        if behavior == "tray":
            self.stop_ui_timers()
            event.ignore()
            self.save_all_ui_state()
            self.hide()
            self.show_tray_message("程序已最小化到托盘，继续记录中。")
            return
        if behavior == "quit":
            self.save_all_ui_state()
            self.stop_ui_timers()
            self.worker_manager.stop_all()
            self.idle_monitor.stop()
            event.accept()
            QApplication.quit()
            return

        msg = QMessageBox(self)
        msg.setWindowTitle("关闭主窗口")
        msg.setText("是否最小化到托盘继续记录？")
        btn_tray = msg.addButton("最小化到托盘", QMessageBox.ButtonRole.AcceptRole)
        btn_quit = msg.addButton("退出程序", QMessageBox.ButtonRole.DestructiveRole)
        btn_cancel = msg.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        msg.setEscapeButton(btn_cancel)
        cb = QCheckBox("不再提示")
        msg.setCheckBox(cb)
        apply_theme_to_message_box(msg)
        msg.exec()

        clicked = msg.clickedButton()
        if clicked == btn_tray:
            if cb.isChecked():
                self.db.set_setting("close_behavior", "tray")
            self.save_all_ui_state()
            self.stop_ui_timers()
            event.ignore()
            self.hide()
            self.show_tray_message("程序已最小化到托盘，继续记录中。")
        elif clicked == btn_quit:
            if cb.isChecked():
                self.db.set_setting("close_behavior", "quit")
            self.save_all_ui_state()
            self.stop_ui_timers()
            self.worker_manager.stop_all()
            self.idle_monitor.stop()
            event.accept()
            QApplication.quit()
        else:
            # 点击“取消”或右上角 X 关闭弹窗，均视为取消关闭主窗口
            event.ignore()

    def toggle_theme(self):
        new = "dark" if theme_name() == "light" else "light"
        set_theme_name(new)
        self.db.set_setting("theme", new)

        apply_app_style(QApplication.instance())
        self.setStyleSheet(theme_qss())

        self.title_bar.apply_theme()
        self.apply_welcome_btn_style()
        self.update_tab_button_colors()

        cur = self.tab_widget.currentWidget()
        for page in getattr(self, "pages", {}).values():
            if page is cur:
                try:
                    page.apply_theme_sync()
                except Exception:
                    pass
                page._theme_dirty = False
            else:
                page._theme_dirty = True

        QTimer.singleShot(0, self._apply_theme_heavy)

    def _apply_theme_heavy(self):
        cur = self.tab_widget.currentWidget()
        if isinstance(cur, TaskPage):
            cur.apply_theme_heavy()

        t = theme()
        self.act_show.setIcon(ic("mdi.window-maximize", t["text"]))
        self.act_set.setIcon(ic("mdi.cog", t["text"]))
        self.act_quit.setIcon(ic("mdi.exit-to-app", t["text"]))
        self.tray.setIcon(app_icon())

    def _apply_theme_to_pages(self):
        cur = self.tab_widget.currentWidget()
        for page in self.pages.values():
            if page is cur:
                page.apply_theme()
                page._theme_dirty = False
            else:
                page._theme_dirty = True

        t = theme()
        self.act_show.setIcon(ic("mdi.window-maximize", t["text"]))
        self.act_set.setIcon(ic("mdi.cog", t["text"]))
        self.act_quit.setIcon(ic("mdi.exit-to-app", t["text"]))
        self.tray.setIcon(app_icon())

    def show_tray_message(self, text: str, msec: int = 2000):
        try:
            if self.db.get_setting("tray_notify", "1") != "1":
                return
        except Exception:
            pass
        self.tray.showMessage(
            APP_NAME, text,
            QSystemTrayIcon.MessageIcon.Information, msec
        )


def main_gui():
    log_main_event("MAIN_START", f"主进程启动 pid={os.getpid()} argv={sys.argv}")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("WorkTracker.App")
        except Exception:
            pass

    single = SingleInstance()
    if not single.try_acquire():
        log_main_event("SINGLE_INSTANCE", "检测到已有实例，当前进程退出")
        return

    db = DB(db_path())
    set_theme_name(db.get_setting("theme", "light"))
    apply_app_style(app)
    cleanup_legacy_ui_cache_files()
    cleanup_old_logs(db)

    hover_filter = HoverCursorFilter(app)
    app.installEventFilter(hover_filter)
    dialog_title_filter = DialogTitleBarFilter(app)
    app.installEventFilter(dialog_title_filter)
    native_close_cursor_filter = NativeCloseButtonCursorFilter()
    app.installNativeEventFilter(native_close_cursor_filter)

    if db.recovered:
        show_message(
            None,
            "数据库恢复",
            "检测到数据库文件损坏，已备份并重新初始化。\n"
            f"备份文件：{db.recovered_backup or '（备份失败）'}",
            QMessageBox.Icon.Warning
        )

    app.setWindowIcon(app_icon())

    idle_monitor = GlobalIdleMonitor(db)
    worker_manager = WorkerManager(db)
    idle_monitor.start()

    win = MainWindow(db, worker_manager, idle_monitor)
    single.show_requested.connect(win.show_normal)
    win.show()

    log_main_event("MAIN_READY", f"主窗口已显示，数据库={db.path}")

    rc = app.exec()

    log_main_event("MAIN_EXIT", f"主循环结束 rc={rc}，开始清理")
    worker_manager.stop_all()
    idle_monitor.stop()
    try:
        db.close()
    except Exception:
        pass
    log_main_event("MAIN_STOPPED", "主进程退出完成")
    sys.exit(rc)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--worker" in argv:
        try:
            i = argv.index("--worker")
            task_id = int(argv[i + 1])
        except Exception:
            sys.exit(2)
        from worker import run_task_worker
        run_task_worker(task_id)
    else:
        main_gui()
