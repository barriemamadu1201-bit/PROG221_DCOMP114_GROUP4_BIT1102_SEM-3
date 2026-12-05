"""VaxTrack - Vaccination Tracker (PyQt6).   Run:  python main.py

All GUI code lives in this file: theme, widgets, login, pages and the main window.
Data layer: db.py   Domain model: models.py   In-memory cache: registry.py
"""
import base64
import csv
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path
from string import Template
from typing import TextIO, TypeVar

from PyQt6.QtCore import (Qt, QRectF, QPointF, QDate, QTime, QSettings, QTimer, QVariantAnimation,
                          QEasingCurve, pyqtSignal, QThread)
from PyQt6.QtGui import (QPainter, QColor, QPen, QPainterPath, QLinearGradient, QBrush, QFont, QPixmap,
                         QTextDocument, QShortcut, QKeySequence)
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                             QFormLayout, QFrame, QLabel, QLineEdit, QComboBox, QDateEdit, QTimeEdit,
                             QSpinBox, QPushButton, QCheckBox, QDialog, QMessageBox, QScrollArea,
                             QTabWidget, QInputDialog, QFileDialog, QStackedWidget, QButtonGroup,
                             QTableWidget, QTableWidgetItem, QAbstractItemView, QAbstractButton,
                             QHeaderView)

import notifier
from db import Database, patient_code
from models import Patient, User, StockBatch, Appointment
from registry import PatientRegistry

APP_VERSION = "1.0.0"

T = TypeVar("T")


def req(obj: T | None, what: str = "Widget") -> T:
    """Return obj, or raise a clear error if it is None (PyQt6 marks headers, status bar etc. as Optional)."""
    if obj is None:
        raise RuntimeError(f"{what} is not available.")
    return obj


# =====================================================================================
# THEME
# =====================================================================================
PALETTES = {
    "light": dict(bg="#eef2f9", panel="#ffffff", card="#ffffff", border="#d5deee", text="#12214a",
                  muted="#5d6d8f", accent="#0b4bd1", accent_hover="#0a3fb3", danger="#dc2626",
                  success="#16a34a", warn="#f59e0b", input="#ffffff", sidebar="#0f1f4a",
                  side_text="#c9d5ee", alt="#f4f7fc", hero1="#dbe7ff", hero2="#f1f5ff",
                  tint_blue="#dbe7ff", tint_orange="#fcdcc4", tint_red="#f6c2b8", tint_green="#d2efce",
                  tint_plain="#ffffff", ink_blue="#0b2a8a", ink_orange="#c2410c", ink_red="#991b1b",
                  ink_green="#15803d"),
    "dark": dict(bg="#0b1220", panel="#111a2e", card="#16213a", border="#24324f", text="#e6edf7",
                 muted="#8fa1c0", accent="#4f8cff", accent_hover="#6ba0ff", danger="#ef4444",
                 success="#22c55e", warn="#f59e0b", input="#0e172b", sidebar="#0a1020",
                 side_text="#c7d2e8", alt="#131d34", hero1="#16305f", hero2="#111a2e",
                 tint_blue="#14305f", tint_orange="#4a2f1a", tint_red="#4a2020", tint_green="#17402a",
                 tint_plain="#16213a", ink_blue="#8fb4ff", ink_orange="#fdba74", ink_red="#fca5a5",
                 ink_green="#86efac"),
}
_state = {"name": "light"}


def theme_settings() -> QSettings:
    return QSettings("VaxTrack", "VaxTrack")


def load_saved_theme():
    n = theme_settings().value("theme", "light")
    _state["name"] = n if n in PALETTES else "light"


def theme_name() -> str:
    return _state["name"]


def palette() -> dict:
    return PALETTES[_state["name"]]


def switch_theme() -> str:
    _state["name"] = "light" if _state["name"] == "dark" else "dark"
    theme_settings().setValue("theme", _state["name"])
    return _state["name"]


def apply_theme():
    QApplication.instance().setStyleSheet(stylesheet())


def stylesheet() -> str:
    return Template(_QSS).safe_substitute(palette())


# noinspection SpellCheckingInspection
_QSS = """
* { font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial; font-size: 13px; color: $text; }
QMainWindow, QDialog, QWidget#login { background: $bg; }
QLabel { background: transparent; }
QToolTip { background: $card; color: $text; border: 1px solid $border; padding: 4px; }

/* ---------- sidebar ---------- */
#sidebar { background: $sidebar; }
#sidebar QLabel { color: $side_text; }
#sidebar QLabel#brand { font-size: 20px; font-weight: 800; color: #ffffff; }
#sidebar QLabel#brandSub { font-size: 11px; color: #8da2cc; }
#userCard { background: rgba(255,255,255,24); border-radius: 12px; }
#sidebar QLabel#avatar { background: $accent; color: #ffffff; border-radius: 22px; font-weight: 800; font-size: 16px; }
#sidebar QLabel#userName { color: #ffffff; font-weight: 700; }
#sidebar QLabel#userMail { color: #9fb2d9; font-size: 11px; }
QPushButton#nav { background: transparent; color: $side_text; text-align: left; padding: 11px 16px;
                  border: none; border-radius: 8px; font-weight: 600; }
QPushButton#nav:hover { background: rgba(255,255,255,22); }
QPushButton#nav:checked { background: $accent; color: #ffffff; }
QPushButton#sideBtn { background: rgba(255,255,255,18); color: #ffffff; border: none; padding: 9px; }
QPushButton#sideBtn:hover { background: rgba(255,255,255,40); }

/* ---------- buttons ---------- */
QPushButton { background: $accent; color: #ffffff; border: none; border-radius: 8px;
              padding: 8px 16px; font-weight: 600; }
QPushButton:hover { background: $accent_hover; }
QPushButton:disabled { background: $border; color: $muted; }
QPushButton#secondary { background: transparent; color: $accent; border: 1px solid $accent; }
QPushButton#secondary:hover { background: $alt; }
QPushButton#secondary:disabled { color: $muted; border: 1px solid $border; background: transparent; }
QPushButton#danger { background: $danger; }
QPushButton#danger:disabled { background: $border; color: $muted; }
QPushButton#link { background: transparent; color: $accent; padding: 0; border: none; font-weight: 600; text-align: left; }
QPushButton#link:hover { text-decoration: underline; }
QPushButton#authTab { background: $alt; color: $muted; border-radius: 0; border-bottom: 3px solid transparent;
                      padding: 11px 24px; font-size: 15px; }
QPushButton#authTab:checked { background: $card; color: $accent; border-bottom: 3px solid $accent; }
QPushButton#pg { background: transparent; color: $text; border: none; padding: 5px 11px; }
QPushButton#pg:hover { background: $alt; }
QPushButton#pg:disabled { color: $muted; background: transparent; }
QPushButton#pgOn { background: $accent; color: #ffffff; padding: 5px 11px; border-radius: 6px; }
QPushButton#quick { background: $accent; border-radius: 12px; padding: 16px; font-size: 14px; font-weight: 700;
                    text-align: center; min-height: 52px; }
QPushButton#dayHead { background: transparent; color: $text; border-radius: 8px; padding: 6px; font-weight: 700; }
QPushButton#dayHead:hover { background: $alt; }
QPushButton#dayHead:checked { background: $accent; color: #ffffff; }

/* ---------- inputs ---------- */
QLineEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox, QTextEdit {
    background: $input; border: 1px solid $border; border-radius: 8px; padding: 7px 10px;
    selection-background-color: $accent; selection-color: #ffffff; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus, QSpinBox:focus { border: 1px solid $accent; }
QLineEdit:disabled, QComboBox:disabled { color: $muted; }
QComboBox QAbstractItemView { background: $panel; border: 1px solid $border;
    selection-background-color: $accent; selection-color: #ffffff; outline: 0; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid $border; border-radius: 4px; background: $input; }
QCheckBox::indicator:checked { background: $accent; border: 1px solid $accent; }

/* ---------- cards, labels ---------- */
#card { background: $card; border: 1px solid $border; border-radius: 14px; }
#card QTableWidget { border: none; background: transparent; }
#hero { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $hero1, stop:1 $hero2);
        border: 1px solid $border; border-radius: 14px; }
QFrame#stat { border: 1px solid $border; border-radius: 14px; background: $tint_plain; }
QFrame#stat[tint="blue"] { background: $tint_blue; }
QFrame#stat[tint="orange"] { background: $tint_orange; }
QFrame#stat[tint="red"] { background: $tint_red; }
QFrame#stat[tint="green"] { background: $tint_green; }
QLabel#statTitle { color: $muted; font-weight: 700; font-size: 12px; }
QLabel#statValue { font-size: 34px; font-weight: 800; }
QLabel#statValue[tint="blue"] { color: $ink_blue; }
QLabel#statValue[tint="orange"] { color: $ink_orange; }
QLabel#statValue[tint="red"] { color: $ink_red; }
QLabel#statValue[tint="green"] { color: $ink_green; }
QLabel#statSub { font-weight: 600; font-size: 12px; color: $muted; }
QLabel#statSub[tint="blue"] { color: $ink_green; }
QLabel#statSub[tint="orange"] { color: $ink_orange; }
QLabel#statSub[tint="red"] { color: $ink_red; }
QLabel#statSub[tint="green"] { color: $ink_green; }
#h1 { font-size: 26px; font-weight: 800; }
#h2 { font-size: 18px; font-weight: 800; }
#cardTitle { font-size: 16px; font-weight: 800; }
#muted { color: $muted; }
#error { color: $danger; font-weight: 600; }
#ok { color: $success; font-weight: 600; }
QFrame#hline { background: $border; min-height: 1px; max-height: 1px; border: none; }
QLabel#drop { border: 2px dashed $accent; border-radius: 10px; background: $tint_blue; color: $ink_blue; padding: 8px; }

/* ---------- tables ---------- */
QTableWidget { background: $panel; alternate-background-color: $alt; border: 1px solid $border;
               border-radius: 10px; gridline-color: transparent;
               selection-background-color: $tint_blue; selection-color: $text; }
QTableWidget::item { padding: 6px; }
QHeaderView::section { background: $card; color: $muted; border: none; border-bottom: 1px solid $border;
                       padding: 8px; font-weight: 700; }
QTableCornerButton::section { background: $card; border: none; }

/* ---------- tabs ---------- */
QTabWidget::pane { border: 1px solid $border; border-radius: 10px; top: -1px; background: $panel; }
QTabBar::tab { background: $alt; color: $muted; padding: 8px 18px; border-radius: 8px; margin-right: 4px; font-weight: 600; }
QTabBar::tab:selected { background: $card; color: $accent; border-bottom: 3px solid $accent; }

/* ---------- scrolling ---------- */
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: $border; border-radius: 5px; min-height: 30px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
QScrollBar::handle:horizontal { background: $border; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QStatusBar { background: $sidebar; color: $side_text; }
QStatusBar QLabel { color: $side_text; }
QMessageBox { background: $bg; }

/* ---------- login ---------- */
#loginBrand { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1e3a8a, stop:0.55 #1d4ed8, stop:1 #0ea5e9); }
#loginBrand QLabel { color: #ffffff; }
#loginBrand QLabel#brandTitle { font-size: 30px; font-weight: 800; }
#loginBrand QLabel#brandHero { font-size: 40px; font-weight: 800; }
#loginBrand QLabel#brandTag { font-size: 15px; color: #dbe7ff; }
#loginBrand QLabel#brandPoint { font-size: 15px; font-weight: 700; }
#loginBrand QLabel#featIcon { background: rgba(255,255,255,50); border-radius: 21px; font-size: 18px; font-weight: 800; }
#loginBrand QLabel#brandFoot { font-size: 12px; color: #c7d8ff; }
"""


# =====================================================================================
# HELPERS
# =====================================================================================
SERIES = ["#2563eb", "#22c55e", "#a855f7", "#f59e0b", "#06b6d4", "#ef4444"]
INK = {"red": "#dc2626", "amber": "#d97706", "green": "#16a34a", "gray": "#6b7280", "blue": "#2563eb"}
PILLS = {"red": ("#dc2626", "#ffffff"), "amber": ("#f59e0b", "#2b1a00"), "green": ("#16a34a", "#ffffff"),
         "blue": ("#2563eb", "#ffffff"), "purple": ("#7c5cc4", "#ffffff"), "gray": ("#6b7280", "#ffffff"),
         "orange": ("#ea580c", "#ffffff")}
CENTER = Qt.AlignmentFlag.AlignCenter
LEFT_V = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT_V = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


def err_text(e: Exception) -> str:
    msg = str(e).strip()
    return msg.splitlines()[0] if msg else e.__class__.__name__


def notify(widget, msg: str):
    w = widget.window()
    if hasattr(w, "statusBar"):
        req(w.statusBar()).showMessage(msg, 6000)


def clear_layout(layout):
    while layout.count():
        it = layout.takeAt(0)
        w = it.widget()
        if w is not None:
            w.deleteLater()
        elif it.layout() is not None:
            clear_layout(it.layout())


def outline_button(text):
    b = QPushButton(text); b.setObjectName("secondary"); return b


def danger_button(text):
    b = QPushButton(text); b.setObjectName("danger"); return b


def link_button(text):
    b = QPushButton(text); b.setObjectName("link"); b.setCursor(Qt.CursorShape.PointingHandCursor); return b


def header_row(title, subtitle="", buttons=()):
    box = QWidget()
    lay = QHBoxLayout(box); lay.setContentsMargins(0, 0, 0, 0)
    col = QVBoxLayout(); col.setSpacing(2)
    t = QLabel(title); t.setObjectName("h1"); col.addWidget(t)
    if subtitle:
        s = QLabel(subtitle); s.setObjectName("muted"); col.addWidget(s)
    lay.addLayout(col, 1)
    for b in buttons:
        lay.addWidget(b)
    return box


def humanize_due(d):
    if d is None:
        return "—"
    days = (d - date.today()).days
    if days < 0:
        n = -days
        return f"Overdue {n} day{'s' if n != 1 else ''}"
    if days == 0:
        return "Due today"
    if days <= 45:
        return f"Due in {days} day{'s' if days != 1 else ''}"
    months = round(days / 30.44)
    if months < 12:
        return f"Due in {months} months"
    y, m = divmod(months, 12)
    s = f"{y} year{'s' if y != 1 else ''}"
    if m:
        s += f" {m} month{'s' if m != 1 else ''}"
    return "Due in " + s


def due_color(d):
    if d is None:
        return "gray"
    days = (d - date.today()).days
    return "red" if days < 0 else "amber" if days <= 30 else "green"


def badge_color(text):
    t = str(text).lower().strip()
    if "failed" in t:
        return "red"
    table = {"overdue": "red", "expired": "red", "cancelled": "red", "out of stock": "red", "disabled": "red",
             "no-show": "gray", "logout": "gray", "completed": "green", "in stock": "green", "active": "green",
             "upcoming": "green", "confirmed": "blue", "pending": "amber", "low stock": "amber",
             "due soon": "amber", "female": "purple", "male": "blue", "login": "blue"}
    if t in table:
        return table[t]
    first = t.split(" ")[0]
    return {"deleted": "red", "added": "green", "updated": "green", "created": "green", "recorded": "blue",
            "exported": "blue", "booked": "blue", "imported": "blue", "changed": "amber", "due": "amber",
            "overdue": "red"}.get(first, "blue")


def make_pill(text, color):
    bg, fg = PILLS.get(color, PILLS["blue"])
    lbl = QLabel(str(text))
    lbl.setStyleSheet(f"background:{bg};color:{fg};border-radius:10px;padding:3px 10px;"
                      f"font-weight:700;font-size:12px;")
    return lbl


def pill_cell(text, color=None):
    w = QWidget()
    lay = QHBoxLayout(w); lay.setContentsMargins(8, 0, 8, 0)
    lay.addWidget(make_pill(text, color or badge_color(text))); lay.addStretch()
    return w


def initials(name: str) -> str:
    return "".join(p[0] for p in name.split()[:2]).upper() or "?"


def avatar_label(text, size=40, color=None):
    a = QLabel(initials(text)); a.setFixedSize(size, size); a.setAlignment(CENTER)
    colors = ["#1d4ed8", "#16a34a", "#ea580c", "#7c3aed", "#0891b2", "#be123c"]
    c = color or colors[sum(map(ord, text)) % len(colors)]
    a.setStyleSheet(f"background:{c};color:#fff;border-radius:{size // 2}px;font-weight:800;")
    return a


class Ctx:
    """Shared context handed to every page: database, signed-in user and callbacks."""

    def __init__(self, db, user, navigate, branding):
        self.db, self.user, self.navigate, self.branding = db, user, navigate, branding
        self.workers: list = []   # background notification threads

    def log(self, action, details="", patient=None):
        self.db.log(self.user.username, action, details, patient)

    def need(self, perm, parent, what) -> bool:
        if self.user.can(perm):
            return True
        QMessageBox.warning(parent, "Permission denied",
                            f"Your account is not allowed to {what}.\nAsk an administrator to change your permissions.")
        return False

def export_csv(ctx: "Ctx", parent: QWidget, rows: list[dict], name: str) -> str | None:
    if not ctx.need("export", parent, "export data"):
        return None
    if not rows:
        QMessageBox.information(parent, "Export", "There is nothing to export.")
        return None
    path, _ = QFileDialog.getSaveFileName(parent, "Export CSV", f"{name}.csv", "CSV files (*.csv)")
    if not path:
        return None
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    except OSError as e:
        QMessageBox.warning(parent, "Export", err_text(e))
        return None
    ctx.log("Exported report", f"{name} ({len(rows)} rows)")
    notify(parent, f"Exported {len(rows)} rows to {path}")
    return path


def save_pdf(parent, html, default_name):
    path, _ = QFileDialog.getSaveFileName(parent, "Save PDF", default_name, "PDF files (*.pdf)")
    if not path:
        return None
    doc = QTextDocument(); doc.setHtml(html)
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(path)
    doc.print(printer)
    return path


# =====================================================================================
# REUSABLE WIDGETS
# =====================================================================================
class ToggleSwitch(QAbstractButton):
    def __init__(self, checked=False):
        super().__init__()
        self.setCheckable(True); self.setChecked(checked)
        self.setFixedSize(46, 26); self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on = self.isChecked()
        track = QColor(palette()["accent"] if on else "#9aa5b8")
        if not self.isEnabled():
            track.setAlpha(110)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(track)
        p.drawRoundedRect(QRectF(self.rect()), 13, 13)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(self.width() - 23 if on else 3, 3, 20, 20))
        p.end()


class StatCard(QFrame):
    def __init__(self, title, tint="plain", sub=""):
        super().__init__()
        self.setObjectName("stat"); self.setProperty("tint", tint)
        lay = QVBoxLayout(self); lay.setContentsMargins(16, 14, 16, 14); lay.setSpacing(2)
        self.title = QLabel(title.upper()); self.title.setObjectName("statTitle")
        self.value_lbl = QLabel("0"); self.value_lbl.setObjectName("statValue"); self.value_lbl.setProperty("tint", tint)
        self.sub = QLabel(sub); self.sub.setObjectName("statSub"); self.sub.setProperty("tint", tint)
        for w in (self.title, self.value_lbl, self.sub):
            w.setAlignment(CENTER); lay.addWidget(w)
        self.sub.setWordWrap(True)

    def set(self, value, sub=None):
        self.value_lbl.setText(f"{value:,}" if isinstance(value, int) else str(value))
        if sub is not None:
            self.sub.setText(sub)


class Card(QFrame):
    """Titled container used around charts, tables and forms."""

    def __init__(self, title, body, right=None):
        super().__init__()
        self.setObjectName("card")
        lay = QVBoxLayout(self); lay.setContentsMargins(18, 16, 18, 16); lay.setSpacing(10)
        top = QHBoxLayout()
        self.title = QLabel(title); self.title.setObjectName("cardTitle")
        top.addWidget(self.title); top.addStretch()
        if right is not None:
            top.addWidget(right)
        lay.addLayout(top); lay.addWidget(body, 1)


class LogoWidget(QWidget):
    """Painted shield-and-syringe logo."""

    def __init__(self, size=56):
        super().__init__(); self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        path = QPainterPath(); path.moveTo(w * .5, h * .04)
        path.lineTo(w * .92, h * .2); path.lineTo(w * .92, h * .52)
        path.quadTo(w * .92, h * .85, w * .5, h * .97)
        path.quadTo(w * .08, h * .85, w * .08, h * .52)
        path.lineTo(w * .08, h * .2); path.closeSubpath()
        g = QLinearGradient(0, 0, w, h); g.setColorAt(0, QColor("#60a5fa")); g.setColorAt(1, QColor("#1e40af"))
        p.fillPath(path, QBrush(g))
        p.setPen(QPen(QColor("#ffffff"), max(w / 20, 2))); p.drawPath(path)
        p.setPen(QPen(QColor("#ffffff"), max(w / 14, 3), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(w * .33, h * .66), QPointF(w * .66, h * .33))
        p.setPen(QPen(QColor("#ffffff"), max(w / 20, 2), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(w * .56, h * .27), QPointF(w * .73, h * .44))
        p.drawLine(QPointF(w * .70, h * .30), QPointF(w * .80, h * .20))
        p.end()


class DropLabel(QLabel):
    """Click or drag-and-drop an image (PNG/JPG up to 2 MB); keeps it as base64."""
    # noinspection PyArgumentList
    changed = pyqtSignal(str)
    DEFAULT = "⬆  Drag & drop logo here or click to browse\nPNG, JPG up to 2MB"

    def __init__(self):
        super().__init__(self.DEFAULT)
        self.b64 = ""
        self.setObjectName("drop"); self.setAlignment(CENTER); self.setMinimumHeight(92)
        self.setAcceptDrops(True); self.setCursor(Qt.CursorShape.PointingHandCursor)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = e.mimeData().urls()
        if urls:
            self.load(urls[0].toLocalFile())

    def mousePressEvent(self, e):
        path, _ = QFileDialog.getOpenFileName(self, "Choose clinic logo", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            self.load(path)

    def load(self, path):
        if not path.lower().endswith((".png", ".jpg", ".jpeg")):
            QMessageBox.warning(self, "Logo", "Please choose a PNG or JPG image."); return
        if os.path.getsize(path) > 2 * 1024 * 1024:
            QMessageBox.warning(self, "Logo", "The image is larger than 2 MB."); return
        with open(path, "rb") as f:
            self.set_b64(base64.b64encode(f.read()).decode())
        self.changed.emit(self.b64)

    def set_b64(self, b64):
        self.b64 = b64
        pm = QPixmap()
        if b64 and pm.loadFromData(base64.b64decode(b64)):
            self.setPixmap(pm.scaledToHeight(72, Qt.TransformationMode.SmoothTransformation))
        else:
            self.b64 = ""; self.setText(self.DEFAULT)


# ------------------------------------------------------------------ charts
class ChartBase(QWidget):
    def __init__(self, min_h=230):
        super().__init__()
        self.setMinimumHeight(min_h)
        self.data, self._t = [], 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(700); self._anim.setStartValue(0.0); self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._tick)

    def _tick(self, v):
        self._t = float(v); self.update()

    def set_data(self, data):
        self.data = list(data)
        self._anim.stop(); self._anim.start()

    def _painter(self):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); return p

    def _empty(self, p):
        p.setPen(QColor(palette()["muted"]))
        p.drawText(self.rect(), CENTER, "No data yet")
        p.end()


class HBarChart(ChartBase):
    """Horizontal bars. data: [(label, value, color)]"""

    def __init__(self, suffix="", maximum=None, target=None, min_h=210):
        super().__init__(min_h)
        self.suffix, self.maximum, self.target = suffix, maximum, target

    def paintEvent(self, _):
        p = self._painter(); pal = palette()
        if not self.data:
            self._empty(p)
            return
        w, h = self.width(), self.height()
        fm = p.fontMetrics()
        lw = min(max(fm.horizontalAdvance(str(l)) for l, _, _ in self.data) + 16, 180)
        right = 64
        mx = self.maximum or max(v for _, v, _ in self.data) or 1
        n = len(self.data); rowh = h / n; bh = min(rowh * 0.62, 30)
        bw_max = max(w - lw - right, 20)
        for i, (label, val, color) in enumerate(self.data):
            cy = rowh * i + rowh / 2
            p.setPen(QColor(pal["text"]))
            p.drawText(QRectF(0, cy - 12, lw - 10, 24), RIGHT_V,
                       fm.elidedText(str(label), Qt.TextElideMode.ElideRight, int(lw - 14)))
            bw = max(bw_max * (val / mx) * self._t, 2)
            path = QPainterPath(); path.addRoundedRect(QRectF(lw, cy - bh / 2, bw, bh), 5, 5)
            c = QColor(color)
            g = QLinearGradient(lw, 0, lw + bw, 0); g.setColorAt(0, c.darker(125)); g.setColorAt(1, c)
            p.fillPath(path, QBrush(g))
            f = QFont(p.font()); f.setBold(True); p.setFont(f)
            p.setPen(QColor(pal["text"]))
            p.drawText(QRectF(lw + bw + 8, cy - 12, right, 24), LEFT_V, f"{val * self._t:.0f}{self.suffix}")
            f.setBold(False); p.setFont(f)
        if self.target is not None:
            x = lw + bw_max * (self.target / mx)
            p.setPen(QPen(QColor(pal["danger"]), 1, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(x, 0), QPointF(x, h))
        p.end()


class DonutChart(ChartBase):
    """data: [(label, value, color)] ; centre text shown in the hole."""

    def __init__(self):
        super().__init__(230)
        self.center = ""

    def set_data(self, data, center=""):
        self.center = center
        super().set_data(data)

    def paintEvent(self, _):
        p = self._painter(); pal = palette()
        total = sum(v for _, v, _ in self.data)
        if not self.data or total == 0:
            self._empty(p)
            return
        w, h = self.width(), self.height()
        size = min(h - 24, w * 0.5)
        rect = QRectF(14, (h - size) / 2, size, size)
        thick = size * 0.16
        ring = rect.adjusted(thick / 2, thick / 2, -thick / 2, -thick / 2)
        p.setPen(QPen(QColor(pal["border"]), thick)); p.drawArc(ring, 0, 360 * 16)
        start = 90 * 16
        for _, val, color in self.data:
            span = -int(360 * 16 * (val / total) * self._t)
            p.setPen(QPen(QColor(color), thick, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            p.drawArc(ring, start, span); start += span
        f = QFont(p.font()); f.setPointSize(18); f.setBold(True)
        p.setFont(f); p.setPen(QColor(pal["text"])); p.drawText(ring, CENTER, self.center)
        f.setPointSize(10); f.setBold(False); p.setFont(f)
        x0 = rect.right() + 30; y0 = h / 2 - len(self.data) * 15
        for i, (label, val, color) in enumerate(self.data):
            y = y0 + i * 30
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(color)); p.drawEllipse(QPointF(x0, y + 9), 6, 6)
            p.setPen(QColor(pal["text"]))
            txt = p.fontMetrics().elidedText(f"{label}: {val}", Qt.TextElideMode.ElideRight, int(max(w - x0 - 24, 40)))
            p.drawText(QRectF(x0 + 14, y, max(w - x0 - 14, 40), 18), LEFT_V, txt)
        p.end()


class LineChart(ChartBase):
    """data: [(label, value)]"""

    def paintEvent(self, _):
        p = self._painter(); pal = palette()
        if not self.data:
            self._empty(p)
            return
        w, h = self.width(), self.height()
        left, right, top, bottom = 40, 22, 26, 34
        cw, ch = w - left - right, h - top - bottom
        mx = max(v for _, v in self.data) or 1
        for i in range(5):
            y = top + ch * i / 4
            p.setPen(QPen(QColor(pal["border"]), 1)); p.drawLine(left, int(y), w - right, int(y))
            p.setPen(QColor(pal["muted"]))
            p.drawText(QRectF(0, y - 9, left - 8, 18), RIGHT_V, str(int(round(mx * (1 - i / 4)))))
        n = len(self.data)
        pts = [QPointF(left + i * cw / max(n - 1, 1), top + ch * (1 - (v / mx) * self._t))
               for i, (_, v) in enumerate(self.data)]
        line = QPainterPath(pts[0])
        for a, b in zip(pts, pts[1:]):
            cx = (a.x() + b.x()) / 2
            line.cubicTo(QPointF(cx, a.y()), QPointF(cx, b.y()), b)
        area = QPainterPath(line)
        area.lineTo(pts[-1].x(), top + ch); area.lineTo(pts[0].x(), top + ch); area.closeSubpath()
        c1, c2 = QColor(pal["accent"]), QColor(pal["accent"]); c1.setAlpha(110); c2.setAlpha(0)
        g = QLinearGradient(0, top, 0, top + ch); g.setColorAt(0, c1); g.setColorAt(1, c2)
        p.fillPath(area, QBrush(g))
        p.setPen(QPen(QColor(pal["accent"]), 3)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(line)
        for pt, (label, val) in zip(pts, self.data):
            p.setPen(QPen(QColor(pal["accent"]), 2)); p.setBrush(QColor(pal["card"])); p.drawEllipse(pt, 4.5, 4.5)
            p.setPen(QColor(pal["text"]))
            p.drawText(QRectF(pt.x() - 25, pt.y() - 24, 50, 18), CENTER, str(int(round(val * self._t))))
            p.setPen(QColor(pal["muted"]))
            p.drawText(QRectF(pt.x() - 30, h - bottom + 8, 60, 18), CENTER, str(label))
        p.end()


# ------------------------------------------------------------------ paged table
class PagedTable(QWidget):
    """Table with search/filter, coloured badges, and Prev / 1 2 3 / Next pagination.

    columns: [(row_key, header, kind)]  kind = text | link | badge | pill | due | days | num
    """
    # noinspection PyArgumentList
    selected = pyqtSignal(object)

    def __init__(self, columns, page_size=8, noun="records", row_h=42):
        super().__init__()
        self.columns, self.page_size, self.noun, self.row_h = columns, page_size, noun, row_h
        self.all_rows, self.rows, self._chunk = [], [], []
        self.page, self.text, self.pred = 1, "", None
        lay = QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(8)
        self.table = QTableWidget(0, len(columns))
        self.table.setHorizontalHeaderLabels([c[1] for c in columns])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True); self.table.setShowGrid(False); self.table.setWordWrap(False)
        req(self.table.verticalHeader()).setVisible(False)
        hh = req(self.table.horizontalHeader())
        hh.setStretchLastSection(True)
        hh.setMinimumSectionSize(80)
        self.table.itemSelectionChanged.connect(self._on_select)
        foot = QHBoxLayout()
        self.info = QLabel(""); self.info.setObjectName("muted")
        self.pager = QHBoxLayout(); self.pager.setSpacing(2)
        foot.addWidget(self.info); foot.addStretch(); foot.addLayout(self.pager)
        lay.addWidget(self.table, 1); lay.addLayout(foot)
        self._render()

    # ---- data
    def set_rows(self, rows, keep_page=False):
        self.all_rows = list(rows)
        self._apply(keep_page)

    def set_filter(self, text="", pred=None):
        self.text, self.pred = text.lower().strip(), pred
        self._apply(False)

    def _apply(self, keep_page):
        t = self.text
        self.rows = [r for r in self.all_rows
                     if (self.pred is None or self.pred(r)) and
                     (not t or t in " ".join("" if v is None else str(v) for k, v in r.items()
                                             if not k.startswith("_")).lower())]
        pages = self.pages()
        self.page = min(self.page, pages) if keep_page else 1
        self._render()

    def pages(self):
        return max(1, -(-len(self.rows) // self.page_size))

    def selected_row(self):
        r = self.table.currentRow()
        return self._chunk[r] if 0 <= r < len(self._chunk) else None

    def clear_selection(self):
        self.table.clearSelection()

    def export_data(self):
        """Rows keyed by column header (what the user sees), ready for CSV."""
        out = []
        for r in self.rows:
            d = {}
            for key, head, kind in self.columns:
                v = r.get(key)
                d[head] = "" if v is None else v
            out.append(d)
        return out

    # ---- rendering
    def _render(self):
        pal = palette()
        start = (self.page - 1) * self.page_size
        self._chunk = self.rows[start:start + self.page_size]
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(self._chunk))
        for r, row in enumerate(self._chunk):
            self.table.setRowHeight(r, self.row_h)
            for c, (key, _head, kind) in enumerate(self.columns):
                v = row.get(key)
                item = QTableWidgetItem("")
                if kind == "badge":
                    self.table.setCellWidget(r, c, pill_cell(v if v not in (None, "") else "—"))
                elif kind == "pill":
                    self.table.setCellWidget(r, c, pill_cell(v, "blue"))
                else:
                    txt = "" if v is None else str(v)
                    if kind == "due":
                        txt = f"{v}  ·  {humanize_due(v)}" if v else "—"
                        item.setForeground(QColor(INK[due_color(v)]))
                    elif kind == "days":
                        txt = str(v) if v else "—"
                        if v:
                            item.setForeground(QColor(INK["red"]))
                    elif kind == "num":
                        txt = f"{v:,}" if isinstance(v, int) else txt
                        try:
                            item.setTextAlignment(RIGHT_V)
                        except TypeError:
                            item.setTextAlignment(int(RIGHT_V.value))
                    elif kind == "link":
                        item.setForeground(QColor(pal["accent"]))
                        f = item.font(); f.setBold(True); item.setFont(f)
                    item.setText(txt); item.setToolTip(txt)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
        for c, (_k, _h, kind) in enumerate(self.columns):
            if kind in ("badge", "pill"):
                self.table.setColumnWidth(c, max(self.table.columnWidth(c), 150))
            else:
                self.table.setColumnWidth(c, self.table.columnWidth(c) + 18)
        req(self.table.horizontalHeader()).setStretchLastSection(True)
        self.table.blockSignals(False)
        self._render_footer(start)

    def _render_footer(self, start):
        pages = self.pages()
        if not self.rows:
            self.info.setText(f"No {self.noun} found")
        else:
            self.info.setText(f"Showing {start + 1}–{start + len(self._chunk)} of {len(self.rows)} "
                              f"{self.noun}  •  Page {self.page} of {pages}")
        clear_layout(self.pager)
        prev = QPushButton("‹ Prev"); prev.setObjectName("pg"); prev.setEnabled(self.page > 1)
        prev.clicked.connect(lambda: self._goto(self.page - 1)); self.pager.addWidget(prev)
        nums = ([*range(1, pages + 1)] if pages <= 7 else None)
        if nums is None:
            keep = sorted(n for n in {1, pages, self.page - 1, self.page, self.page + 1} if 1 <= n <= pages)
            nums, last = [], 0
            for n in keep:
                if n - last > 1:
                    nums.append(None)
                nums.append(n); last = n
        for n in nums:
            if n is None:
                dots = QLabel("…"); dots.setObjectName("muted"); self.pager.addWidget(dots); continue
            b = QPushButton(str(n)); b.setObjectName("pgOn" if n == self.page else "pg")
            b.clicked.connect(lambda _, n=n: self._goto(n)); self.pager.addWidget(b)
        nxt = QPushButton("Next ›"); nxt.setObjectName("pg"); nxt.setEnabled(self.page < pages)
        nxt.clicked.connect(lambda: self._goto(self.page + 1)); self.pager.addWidget(nxt)

    def _goto(self, n):
        self.page = max(1, min(n, self.pages())); self._render()

    def _on_select(self):
        self.selected.emit(self.selected_row())


# =====================================================================================
# LOGIN WINDOW
# =====================================================================================
class LoginWindow(QWidget):
    # noinspection PyArgumentList
    logged_in = pyqtSignal(object)  # emits a models.User
    MAX_TRIES, LOCK_SECONDS = 5, 30

    def __init__(self, db):
        super().__init__()
        self.db, self.fails, self.lock_until = db, 0, 0.0
        self.setObjectName("login")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("VaxTrack - Vaccination Tracker")
        self.resize(1000, 640)
        self.setMinimumSize(900, 600)
        root = QHBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)
        root.addWidget(self._brand_panel(), 5)
        root.addWidget(self._form_panel(), 6)
        last = theme_settings().value("last_user", "")
        if last:
            self.user.setText(str(last)); self.remember.setChecked(True); self.pw.setFocus()
        # noinspection PyBroadException
        try:
            if self.db.default_admin_active():
                self.hint.setText("First run: sign in with admin / admin123, then change the password in "
                                  "Settings → Users & Roles.")
        except Exception:
            pass
        self._sync_theme_btn()

    # ------------------------------------------------------------ panels
    @staticmethod
    def _brand_panel():
        left = QFrame(); left.setObjectName("loginBrand"); left.setMinimumWidth(400)
        ll = QVBoxLayout(left); ll.setContentsMargins(52, 48, 40, 36)
        head = QHBoxLayout(); head.addWidget(LogoWidget(64))
        t = QLabel("VaxTrack"); t.setObjectName("brandTitle"); head.addWidget(t); head.addStretch()
        ll.addLayout(head); ll.addSpacing(26)
        hero = QLabel("Track. Protect.\nPrevent."); hero.setObjectName("brandHero"); ll.addWidget(hero)
        tag = QLabel("A professional vaccination tracking system for clinics & healthcare providers.")
        tag.setObjectName("brandTag"); tag.setWordWrap(True); ll.addWidget(tag); ll.addSpacing(26)
        for icon, text in (("✓", "Secure patient & vaccination records"),
                           ("▮", "Real-time reports & analytics dashboard"),
                           ("▣", "Inventory & stock monitoring made easy")):
            row = QHBoxLayout()
            ic = QLabel(icon); ic.setObjectName("featIcon"); ic.setFixedSize(42, 42); ic.setAlignment(CENTER)
            tx = QLabel(text); tx.setObjectName("brandPoint"); tx.setWordWrap(True)
            row.addWidget(ic); row.addSpacing(8); row.addWidget(tx, 1)
            ll.addLayout(row); ll.addSpacing(12)
        ll.addStretch()
        foot = QLabel("Secure  •  Reliable  •  Role-based access"); foot.setObjectName("brandFoot")
        ll.addWidget(foot)
        return left

    def _form_panel(self):
        right = QWidget()
        rl = QVBoxLayout(right); rl.setContentsMargins(56, 22, 56, 22)
        top = QHBoxLayout()
        self.theme_btn = outline_button(""); self.theme_btn.clicked.connect(self.toggle_theme)
        top.addWidget(self.theme_btn); top.addStretch()
        self.tab_login, self.tab_signup = QPushButton("Login"), QPushButton("Sign Up")
        grp = QButtonGroup(self); grp.setExclusive(True)
        for b in (self.tab_login, self.tab_signup):
            b.setObjectName("authTab"); b.setCheckable(True); grp.addButton(b); top.addWidget(b)
        self.tab_login.setChecked(True)
        self.tab_login.clicked.connect(lambda: self._show(0))
        self.tab_signup.clicked.connect(lambda: self._show(1))
        rl.addLayout(top)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._login_page()); self.stack.addWidget(self._signup_page())
        rl.addWidget(self.stack, 1)
        foot = QLabel(f"Version {APP_VERSION}  •  Need help? Contact your IT administrator")
        foot.setObjectName("muted"); foot.setAlignment(CENTER); rl.addWidget(foot)
        return right

    def _show(self, i):
        self.stack.setCurrentIndex(i)
        (self.tab_login if i == 0 else self.tab_signup).setChecked(True)

    @staticmethod
    def _field(label, edit):
        box = QVBoxLayout(); box.setSpacing(4)
        box.addWidget(QLabel(label)); box.addWidget(edit)
        return box

    # ------------------------------------------------------------ login page
    def _login_page(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(0, 18, 0, 0)
        lay.addStretch()
        h = QLabel("Welcome back"); h.setObjectName("h1")
        sub = QLabel("Please sign in to your account to continue"); sub.setObjectName("muted")
        lay.addWidget(h); lay.addWidget(sub); lay.addSpacing(14)
        self.user = QLineEdit(); self.user.setPlaceholderText("Enter your username")
        self.pw = QLineEdit(); self.pw.setPlaceholderText("Enter your password")
        self.pw.setEchoMode(QLineEdit.EchoMode.Password)
        for f in (self.user, self.pw):
            f.setMinimumHeight(40)
        lay.addLayout(self._field("Username", self.user)); lay.addSpacing(8)
        pw_row = QHBoxLayout(); pw_row.setSpacing(6); pw_row.addWidget(self.pw, 1)
        self.eye = outline_button("Show"); self.eye.setFixedWidth(64); self.eye.setMinimumHeight(40)
        self.eye.clicked.connect(self._toggle_pw); pw_row.addWidget(self.eye)
        box = QVBoxLayout(); box.setSpacing(4); box.addWidget(QLabel("Password")); box.addLayout(pw_row)
        lay.addLayout(box); lay.addSpacing(8)
        opts = QHBoxLayout()
        self.remember = QCheckBox("Remember me")
        forgot = link_button("Forgot password?"); forgot.clicked.connect(self._forgot)
        opts.addWidget(self.remember); opts.addStretch(); opts.addWidget(forgot)
        lay.addLayout(opts)
        self.err = QLabel(""); self.err.setObjectName("error"); self.err.setWordWrap(True); lay.addWidget(self.err)
        self.btn = QPushButton("Login"); self.btn.setMinimumHeight(44); self.btn.clicked.connect(self.attempt)
        lay.addWidget(self.btn); lay.addSpacing(10)
        sep = QHBoxLayout()
        for part in ("l", "t", "r"):
            if part == "t":
                lab = QLabel("or continue with"); lab.setObjectName("muted"); lab.setVisible(SSO_ENABLED); sep.addWidget(lab)
            else:
                ln = QFrame(); ln.setObjectName("hline"); ln.setVisible(SSO_ENABLED); sep.addWidget(ln, 1)
        lay.addLayout(sep); lay.addSpacing(8)
        sso = QHBoxLayout()
        for name in ("Google", "Microsoft"):
            b = outline_button(name); b.setMinimumHeight(40)
            b.clicked.connect(self._sso); b.setVisible(SSO_ENABLED); sso.addWidget(b)
        lay.addLayout(sso); lay.addSpacing(8)
        reg = QHBoxLayout(); reg.addStretch()
        reg.addWidget(QLabel("Don't have an account?"))
        go = link_button("Sign up here"); go.clicked.connect(lambda: self._show(1)); reg.addWidget(go); reg.addStretch()
        lay.addLayout(reg)
        self.hint = QLabel(""); self.hint.setObjectName("muted"); self.hint.setWordWrap(True)
        self.hint.setAlignment(CENTER); lay.addWidget(self.hint)
        lay.addStretch()
        self.user.returnPressed.connect(self.pw.setFocus)
        self.pw.returnPressed.connect(self.attempt)
        return w

    def _toggle_pw(self):
        show = self.pw.echoMode() == QLineEdit.EchoMode.Password
        self.pw.setEchoMode(QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password)
        self.eye.setText("Hide" if show else "Show")

    def _forgot(self):
        QMessageBox.information(self, "Forgot password",
                                "Ask a VaxTrack administrator to reset your password "
                                "(Settings → Users & Roles → Reset password).")

    def _sso(self):
        QMessageBox.information(self, "Single sign-on",
                                "Single sign-on is not set up for this installation.\n"
                                "Please sign in with your VaxTrack username and password.")

    # ------------------------------------------------------------ sign-up page
    def _signup_page(self):
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(0, 18, 0, 0)
        lay.addStretch()
        h = QLabel("Create account"); h.setObjectName("h1")
        sub = QLabel("New accounts must be approved by an administrator"); sub.setObjectName("muted")
        lay.addWidget(h); lay.addWidget(sub); lay.addSpacing(12)
        self.s_name, self.s_user, self.s_email = QLineEdit(), QLineEdit(), QLineEdit()
        self.s_pw, self.s_pw2 = QLineEdit(), QLineEdit()
        for f in (self.s_pw, self.s_pw2):
            f.setEchoMode(QLineEdit.EchoMode.Password)
        self.s_name.setPlaceholderText("e.g. Fatmata Kamara"); self.s_user.setPlaceholderText("Choose a username")
        self.s_email.setPlaceholderText("Optional")
        for lab, f in (("Full name", self.s_name), ("Username", self.s_user), ("Email", self.s_email),
                       ("Password (6+ characters)", self.s_pw), ("Confirm password", self.s_pw2)):
            f.setMinimumHeight(38); lay.addLayout(self._field(lab, f)); lay.addSpacing(4)
        self.s_err = QLabel(""); self.s_err.setObjectName("error"); self.s_err.setWordWrap(True)
        lay.addWidget(self.s_err)
        b = QPushButton("Create account"); b.setMinimumHeight(44); b.clicked.connect(self.signup)
        lay.addWidget(b)
        row = QHBoxLayout(); row.addStretch(); row.addWidget(QLabel("Already have an account?"))
        back = link_button("Login"); back.clicked.connect(lambda: self._show(0)); row.addWidget(back); row.addStretch()
        lay.addLayout(row); lay.addStretch()
        return w

    def signup(self):
        name, u = self.s_name.text().strip(), self.s_user.text().strip().lower()
        pw = self.s_pw.text()
        if not name:
            self.s_err.setText("Enter your full name."); return
        if len(u) < 3 or not u.replace("_", "").replace(".", "").isalnum():
            self.s_err.setText("Username needs 3+ characters (letters, numbers, dot or underscore)."); return
        if len(pw) < 6:
            self.s_err.setText("Password must be at least 6 characters."); return
        if pw != self.s_pw2.text():
            self.s_err.setText("Passwords do not match."); return
        try:
            self.db.create_user(u, name, "nurse", pw, email=self.s_email.text(), active=False)
        except Exception as e:
            self.s_err.setText("That username is already taken." if "duplicate" in str(e).lower() else err_text(e))
            return
        self.db.log(u, "Created account", f"Sign-up request from {name} (awaiting approval)")
        for f in (self.s_name, self.s_user, self.s_email, self.s_pw, self.s_pw2):
            f.clear()
        self.s_err.setText("")
        QMessageBox.information(self, "Account created",
                                "Your account was created and is waiting for administrator approval.\n"
                                "You can sign in once it has been enabled.")
        self.user.setText(u); self._show(0)

    # ------------------------------------------------------------ theme
    def _sync_theme_btn(self):
        self.theme_btn.setText("☀  Light mode" if theme_name() == "dark" else "☾  Dark mode")

    def toggle_theme(self):
        switch_theme(); apply_theme(); self._sync_theme_btn()

    # ------------------------------------------------------------ sign in
    def attempt(self):
        now = time.time()
        if now < self.lock_until:
            self.err.setText(f"Too many attempts. Try again in {int(self.lock_until - now) + 1}s.")
            return
        u, p = self.user.text().strip(), self.pw.text()
        if not u or not p:
            self.err.setText("Enter your username and password."); return
        try:
            row = self.db.authenticate(u, p)
        except Exception as e:
            self.err.setText("Database error: " + err_text(e)); return
        if row is None:
            self.fails += 1
            self.pw.clear(); self.pw.setFocus()
            if self.fails >= self.MAX_TRIES:
                self.fails, self.lock_until = 0, now + self.LOCK_SECONDS
                self.db.log(u, "Login locked", "too many failed attempts")
                self.err.setText(f"Too many failed attempts. Locked for {self.LOCK_SECONDS} seconds.")
            else:
                self.db.log(u, "Login failed", "")
                self.err.setText(f"Invalid username or password, or the account is not active. "
                                 f"{self.MAX_TRIES - self.fails} attempt(s) left.")
            return
        user = User.from_row(row)
        theme_settings().setValue("last_user", user.username if self.remember.isChecked() else "")
        self.db.log(user.username, "Login", "")
        self.fails = 0; self.pw.clear(); self.err.setText("")
        self.logged_in.emit(user)


# =====================================================================================
# PAGE: HOME DASHBOARD
# =====================================================================================
class DashboardPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        outer = QVBoxLayout(self); outer.setContentsMargins(24, 20, 24, 10)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget(); col = QVBoxLayout(body); col.setSpacing(16); col.setContentsMargins(0, 0, 8, 8)
        scroll.setWidget(body); outer.addWidget(scroll)

        hero = QFrame(); hero.setObjectName("hero")
        hl = QHBoxLayout(hero); hl.setContentsMargins(22, 16, 22, 16)
        txt = QVBoxLayout(); txt.setSpacing(2)
        self.welcome = QLabel(); self.welcome.setObjectName("h1")
        self.when = QLabel(); self.when.setObjectName("muted")
        txt.addWidget(self.welcome); txt.addWidget(self.when)
        ref = outline_button("⟳  Refresh Data"); ref.clicked.connect(self.refresh)
        hl.addLayout(txt, 1); hl.addWidget(ref)
        col.addWidget(hero)

        row = QHBoxLayout(); row.setSpacing(16)
        self.k_pat = StatCard("Total patients", "blue"); self.k_today = StatCard("Vaccinations today", "blue")
        self.k_due = StatCard("Due this week", "orange"); self.k_low = StatCard("Low stock alerts", "red")
        for k in (self.k_pat, self.k_today, self.k_due, self.k_low):
            row.addWidget(k)
        col.addLayout(row)

        mid = QHBoxLayout(); mid.setSpacing(16)
        self.c_vac = HBarChart(min_h=250)
        mid.addWidget(Card("Vaccinations by Vaccine  (last 30 days)", self.c_vac), 1)
        up_wrap = QWidget(); upl = QVBoxLayout(up_wrap); upl.setContentsMargins(0, 0, 0, 0)
        self.up_box = QWidget(); self.up_lay = QVBoxLayout(self.up_box); self.up_lay.setContentsMargins(0, 0, 0, 0)
        more = link_button("View all upcoming  →"); more.clicked.connect(lambda: ctx.navigate("reports"))
        upl.addWidget(self.up_box, 1); upl.addWidget(more, 0, Qt.AlignmentFlag.AlignRight)
        mid.addWidget(Card("Upcoming Due", up_wrap), 1)
        col.addLayout(mid)

        qa = QWidget(); ql = QHBoxLayout(qa); ql.setContentsMargins(0, 0, 0, 0); ql.setSpacing(14)
        for text, sub, key in (("Add Patient", "Register new patient", "patients"),
                               ("Record Vaccination", "Log new vaccination", "vaccinations"),
                               ("Add Stock", "Update inventory stock", "stock"),
                               ("View Reports", "Open analytics & reports", "reports")):
            b = QPushButton(f"{text}\n{sub}"); b.setObjectName("quick")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, target=key: ctx.navigate(target)); ql.addWidget(b)
        col.addWidget(Card("Quick Actions", qa))
        self.status = QLabel(""); self.status.setObjectName("muted"); col.addWidget(self.status)
        col.addStretch()

    def refresh(self):
        db, u = self.ctx.db, self.ctx.user
        try:
            s, by_vac, due, st = db.dashboard_stats(), db.doses_by_vaccine(30), db.due_list(), db.get_settings()
        except Exception as e:
            self.status.setText(f"●  Database error: {err_text(e)}"); return
        now = datetime.now()
        self.welcome.setText(f"Welcome back, {u.first_name_only} — Today overview")
        self.when.setText(f"{now:%A, %d %b %Y}  •  {now:%I:%M %p}  •  {st['clinic_name']}")
        diff = int(s["today"]) - int(s["yesterday"])
        self.k_pat.set(int(s["patients"]), f"{s['vaccinated']} vaccinated so far")
        self.k_today.set(int(s["today"]), f"{diff:+d} vs yesterday")
        self.k_due.set(int(s["overdue"]) + int(s["soon"]), f"{s['overdue']} overdue  •  {s['soon']} due soon")
        low = s["low_stock"]
        low_txt = "All stock levels OK"
        if low:
            low_txt = ", ".join(low[:3]) + ("…" if len(low) > 3 else "")
        self.k_low.set(len(low), low_txt)
        self.c_vac.set_data([(r["vaccine"], r["doses"], SERIES[i % len(SERIES)]) for i, r in enumerate(by_vac[:6])])
        clear_layout(self.up_lay)
        if not due:
            m = QLabel("No upcoming doses yet."); m.setObjectName("muted"); self.up_lay.addWidget(m)
        for r in due[:6]:
            color = due_color(r["due_date"])
            row = QHBoxLayout(); row.setSpacing(10)
            dot = QLabel("●"); dot.setStyleSheet(f"color:{INK[color]};font-size:14px;")
            info = QVBoxLayout(); info.setSpacing(0)
            nm = QLabel(r["patient"]); nm.setStyleSheet("font-weight:700;")
            det = QLabel(f"{patient_code(r['patient_id'])} • {r['vaccine']}   Due: {r['due_date']}")
            det.setObjectName("muted")
            info.addWidget(nm); info.addWidget(det)
            row.addWidget(dot); row.addLayout(info, 1); row.addWidget(make_pill(humanize_due(r["due_date"]), color))
            self.up_lay.addLayout(row)
        self.up_lay.addStretch()
        self.status.setText(f"●  System status: database connected   •   Data updated: {now:%d %b %Y %H:%M}")


# =====================================================================================
# PAGE: PATIENTS
# =====================================================================================
class PatientsPage(QWidget):
    COLS = [("code", "Patient ID", "link"), ("first_name", "First Name", "text"),
            ("last_name", "Last Name", "text"), ("dob", "Date of Birth", "text"),
            ("gender", "Gender", "badge"), ("phone", "Phone", "text"),
            ("address", "Address", "text"), ("district", "District", "text")]

    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.registry, self.sel = ctx, PatientRegistry(), None
        self.districts = ctx.db.districts()
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 14); lay.setSpacing(12)
        imp = outline_button("⊞  Import Patients"); imp.clicked.connect(self.import_csv)
        exp = outline_button("⇩  Export CSV")
        exp.clicked.connect(lambda: export_csv(ctx, self, self.table.export_data(), "patients"))
        lay.addWidget(header_row("Patients", "Register, search and manage patient records", [imp, exp]))

        sc = QFrame(); sc.setObjectName("card")
        sl = QHBoxLayout(sc); sl.setContentsMargins(14, 10, 14, 10)
        self.search = QLineEdit(); self.search.setPlaceholderText("Search by name, ID or phone...")
        self.f_district = QComboBox(); self.f_district.addItem("District: All Districts", None)
        for d in self.districts:
            self.f_district.addItem(d["name"], d["district_id"])
        sl.addWidget(self.search, 1); sl.addWidget(self.f_district)
        lay.addWidget(sc)

        self.count = QLabel(""); self.count.setObjectName("muted")
        self.table = PagedTable(self.COLS, page_size=6, noun="patients")
        lay.addWidget(Card("Patient Records", self.table, self.count), 1)

        self.sel_label = QLabel("Selected: none"); self.sel_label.setObjectName("muted")
        self.f_first, self.f_last = QLineEdit(), QLineEdit()
        self.f_dob = QDateEdit(QDate.currentDate()); self.f_dob.setCalendarPopup(True)
        self.f_dob.setMaximumDate(QDate.currentDate()); self.f_dob.setDisplayFormat("yyyy-MM-dd")
        self.f_gender = QComboBox(); self.f_gender.addItem("Female", "F"); self.f_gender.addItem("Male", "M")
        self.f_phone, self.f_addr = QLineEdit(), QLineEdit()
        self.f_dist = QComboBox()
        for d in self.districts:
            self.f_dist.addItem(d["name"], d["district_id"])
        form = QWidget(); g = QGridLayout(form)
        g.setContentsMargins(0, 0, 0, 0); g.setHorizontalSpacing(24); g.setVerticalSpacing(4)

        def put(label, widget, r, c):
            g.addWidget(QLabel(label), r * 2, c); g.addWidget(widget, r * 2 + 1, c)
        put("First Name", self.f_first, 0, 0); put("Last Name", self.f_last, 0, 1)
        put("Date of Birth", self.f_dob, 1, 0); put("Gender", self.f_gender, 1, 1)
        put("Phone", self.f_phone, 2, 0); put("Address", self.f_addr, 2, 1)
        put("District", self.f_dist, 3, 0)
        btns = QHBoxLayout()
        self.b_add, self.b_upd = QPushButton("+  Add"), QPushButton("Update")
        self.b_del = danger_button("Delete"); b_clr = outline_button("Clear")
        for b, fn in ((self.b_add, self.add), (self.b_upd, self.update), (self.b_del, self.delete), (b_clr, self.clear)):
            b.clicked.connect(fn); btns.addWidget(b)
        g.addLayout(btns, 7, 1)
        lay.addWidget(Card("Patient Details", form, self.sel_label))

        if not ctx.user.can("add"):
            for b in (self.b_add, self.b_upd):
                b.setEnabled(False); b.setToolTip("Your account cannot add or edit patients")
        if not ctx.user.can("delete"):
            self.b_del.setEnabled(False); self.b_del.setToolTip("Your account cannot delete patients")
        self.search.textChanged.connect(self.apply_filter)
        self.f_district.currentIndexChanged.connect(self.apply_filter)
        self.table.selected.connect(self.on_select)

    # ---- data
    def refresh(self):
        try:
            rows = self.ctx.db.list_patients()
        except Exception as e:
            QMessageBox.warning(self, "Patients", err_text(e)); return
        self.registry.clear()
        for r in rows:
            try:
                self.registry.add(Patient(r["first_name"], r["last_name"], r["dob"], r["gender"],
                                          r["phone"] or "", r["address"] or "", r["district"] or "",
                                          r["patient_id"], r["district_id"]))
            except ValueError:
                continue  # skip malformed legacy rows
        self.apply_filter()

    def apply_filter(self, *_):
        items = self.registry.filter(self.search.text(), self.f_district.currentData())
        self.table.set_rows([p.to_row() for p in items])
        self.count.setText(f"{len(items)} of {len(self.registry)} patients")

    def on_select(self, row):
        if not row:
            return
        p = row["_obj"]; self.sel = p
        self.f_first.setText(p.first_name); self.f_last.setText(p.last_name)
        self.f_dob.setDate(QDate(p.dob.year, p.dob.month, p.dob.day))
        self.f_gender.setCurrentIndex(max(self.f_gender.findData(p.gender), 0))
        self.f_phone.setText(p.phone); self.f_addr.setText(p.address)
        self.f_dist.setCurrentIndex(max(self.f_dist.findData(p.district_id), 0))
        self.sel_label.setText(f"Selected: {p.code} — {p.full_name}")

    def read_form(self):
        phone = self.f_phone.text().strip()
        if not Patient.is_valid_phone(phone):
            raise ValueError("Invalid phone number (use 8 to 15 digits, optional +).")
        d = self.f_dob.date()
        p = Patient(self.f_first.text(), self.f_last.text(), date(d.year(), d.month(), d.day()),
                    self.f_gender.currentData(), phone, self.f_addr.text().strip(),
                    self.f_dist.currentText(), None, self.f_dist.currentData())
        return p, self.f_dist.currentData()

    # ---- actions
    def clear(self):
        for f in (self.f_first, self.f_last, self.f_phone, self.f_addr):
            f.clear()
        self.f_dob.setDate(QDate.currentDate()); self.sel = None
        self.table.clear_selection(); self.sel_label.setText("Selected: none")

    def add(self):
        ctx = self.ctx
        if not ctx.need("add", self, "add patients"):
            return
        try:
            p, did = self.read_form()
            pid = ctx.db.add_patient(p, did)
        except Exception as e:
            QMessageBox.warning(self, "Add patient", err_text(e)); return
        ctx.log("Added patient", f"Created new patient: {p.full_name}, DOB {p.dob}", patient_code(pid))
        notify(self, f"Added {p.full_name} ({patient_code(pid)})")
        self.clear(); self.refresh()

    def update(self):
        ctx = self.ctx
        if not ctx.need("add", self, "edit patients"):
            return
        if self.sel is None:
            QMessageBox.information(self, "Update", "Please choose a patient from the table first."); return
        try:
            p, did = self.read_form()
            ctx.db.update_patient(self.sel.id, p, did)
        except Exception as e:
            QMessageBox.warning(self, "Update patient", err_text(e)); return
        ctx.log("Updated patient", f"Updated patient details: {p.full_name}", self.sel.code)
        notify(self, f"Updated {p.full_name}")
        self.refresh()

    def delete(self):
        ctx = self.ctx
        if not ctx.need("delete", self, "delete patients"):
            return
        if self.sel is None:
            QMessageBox.information(self, "Delete", "Please choose a patient from the table first."); return
        p = self.sel
        if QMessageBox.question(self, "Confirm delete",
                                f"Delete {p.full_name} ({p.code}) and all their vaccinations?") \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            ctx.db.delete_patient(p.id)
        except Exception as e:
            QMessageBox.warning(self, "Delete patient", err_text(e)); return
        ctx.log("Deleted patient", f"Deleted record: {p.full_name} — removed patient from database", p.code)
        notify(self, f"Deleted {p.full_name}")
        self.clear(); self.refresh()

    def import_csv(self):
        ctx = self.ctx
        if not ctx.need("add", self, "import patients"):
            return
        path, _ = QFileDialog.getOpenFileName(self, "Import patients (CSV)", "", "CSV files (*.csv)")
        if not path:
            return
        dmap = {d["name"].lower(): d["district_id"] for d in self.districts}
        ok, bad, reasons = 0, 0, []
        try:
            with open(path, newline="", encoding="utf-8-sig") as f:
                for i, r in enumerate(csv.DictReader(f), start=2):
                    r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
                    try:
                        did = dmap.get(r.get("district", "").lower())
                        if did is None:
                            raise ValueError("unknown district")
                        p = Patient(r.get("first_name", ""), r.get("last_name", ""),
                                    date.fromisoformat(r.get("dob", "")), r.get("gender", ""),
                                    r.get("phone", ""), r.get("address", ""))
                        if not Patient.is_valid_phone(p.phone):
                            raise ValueError("invalid phone")
                        ctx.db.add_patient(p, did); ok += 1
                    except Exception as e:
                        bad += 1
                        if len(reasons) < 5:
                            reasons.append(f"row {i}: {err_text(e)}")
        except OSError as e:
            QMessageBox.warning(self, "Import", err_text(e)); return
        ctx.log("Imported patients", f"{ok} imported, {bad} skipped from {Path(path).name}")
        msg = f"Imported {ok} patient(s). Skipped {bad}."
        if reasons:
            msg += "\n\n" + "\n".join(reasons)
        msg += "\n\nExpected columns: first_name, last_name, dob (YYYY-MM-DD), gender, phone, address, district"
        QMessageBox.information(self, "Import patients", msg)
        self.refresh()


# =====================================================================================
# PAGE: VACCINATIONS
# =====================================================================================
class VaccinationsPage(QWidget):
    COLS = [("patient_label", "Patient", "link"), ("vaccine", "Vaccine", "text"),
            ("dose_label", "Dose", "text"), ("batch_number", "Batch", "text"),
            ("date_given", "Date Given", "text"), ("administered_by", "Given By", "text"),
            ("next_due_date", "Next Due Date", "due")]

    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.hist = ctx, []
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 14); lay.setSpacing(12)
        sched = outline_button("Vaccination Schedule"); sched.clicked.connect(self.show_schedule)
        exp = outline_button("⇩  Export CSV")
        exp.clicked.connect(lambda: export_csv(ctx, self, self.table.export_data(), "vaccinations"))
        lay.addWidget(header_row("Vaccinations", "Record doses and review vaccination history", [sched, exp]))

        self.patient, self.vaccine, self.worker = QComboBox(), QComboBox(), QComboBox()
        self.patient.setEditable(True); self.patient.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        comp = req(self.patient.completer())
        comp.setFilterMode(Qt.MatchFlag.MatchContains); comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.dose = QComboBox()
        for n in range(1, 6):
            self.dose.addItem(f"Dose {n}", n)
        self.batch = QComboBox(); self.batch.setEditable(True)
        self.batch.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        req(self.batch.lineEdit()).setPlaceholderText("e.g. FLU-2024-B42")
        form = QWidget(); g = QGridLayout(form)
        g.setContentsMargins(0, 0, 0, 0); g.setHorizontalSpacing(12); g.setVerticalSpacing(4)
        for c, (lab, w) in enumerate((("Patient", self.patient), ("Vaccine", self.vaccine),
                                      ("Administered by", self.worker), ("Dose number", self.dose),
                                      ("Batch number", self.batch))):
            g.addWidget(QLabel(lab), 0, c); g.addWidget(w, 1, c)
        rec = QPushButton("+  Record vaccination"); rec.setMinimumHeight(38); rec.clicked.connect(self.record)
        g.addWidget(rec, 1, 5); g.setColumnStretch(0, 3)
        for c in (1, 2, 3, 4):
            g.setColumnStretch(c, 2)
        if not ctx.user.can("add"):
            rec.setEnabled(False); rec.setToolTip("Your account cannot record vaccinations")
        lay.addWidget(Card("Record New Vaccination", form))
        note = QLabel("All fields are required. The next due date is calculated automatically."); note.setObjectName("muted")
        lay.addWidget(note)

        self.search = QLineEdit(); self.search.setPlaceholderText("Search by patient, vaccine, batch...")
        self.search.setMinimumWidth(300)
        self.table = PagedTable(self.COLS, page_size=6, noun="records")
        self.search.textChanged.connect(lambda t: self.table.set_filter(t))
        lay.addWidget(Card("Vaccination History", self.table, self.search), 1)
        self.patient.currentIndexChanged.connect(self.on_patient)
        self.vaccine.currentIndexChanged.connect(self.on_vaccine)

    def refresh(self):
        db = self.ctx.db
        try:
            patients, vaccines, workers, log = db.list_patients(), db.offered_vaccines(), db.workers(), db.vaccination_log()
        except Exception as e:
            QMessageBox.warning(self, "Vaccinations", err_text(e)); return
        cur_p, cur_v, cur_w = self.patient.currentData(), self.vaccine.currentData(), self.worker.currentData()
        for cb in (self.patient, self.vaccine, self.worker):
            cb.blockSignals(True); cb.clear()
        for r in patients:
            self.patient.addItem(f'{r["first_name"].title()} {r["last_name"].title()} — {patient_code(r["patient_id"])}',
                                 r["patient_id"])
        for v in vaccines:
            self.vaccine.addItem(v["name"], v["vaccine_id"])
        for k in workers:
            self.worker.addItem(k["name"], k["worker_id"])
        self.patient.setCurrentIndex(max(self.patient.findData(cur_p), 0) if patients else -1)
        self.vaccine.setCurrentIndex(max(self.vaccine.findData(cur_v), 0) if vaccines else -1)
        w_idx = self.worker.findData(cur_w)
        if w_idx < 0:
            w_idx = max(self.worker.findText(self.ctx.user.display_name), 0)
        self.worker.setCurrentIndex(w_idx if workers else -1)
        for cb in (self.patient, self.vaccine, self.worker):
            cb.blockSignals(False)
        rows = []
        for r in log:
            d = dict(r)
            d["patient_label"] = f'{r["patient"]} — {patient_code(r["patient_id"])}'
            d["dose_label"] = f'Dose {r["dose"]}'
            rows.append(d)
        self.table.set_rows(rows)
        self.load_batches(); self.on_patient()

    def on_patient(self, *_):
        pid = self.patient.currentData()
        # noinspection PyBroadException
        try:
            self.hist = self.ctx.db.history(pid) if pid is not None else []
        except Exception:
            self.hist = []
        self.suggest_dose()

    def on_vaccine(self, *_):
        self.load_batches(); self.suggest_dose()

    def load_batches(self):
        self.batch.clear()
        vid = self.vaccine.currentData()
        if vid is not None:
            # noinspection PyBroadException
            try:
                for b in self.ctx.db.batches_for_vaccine(vid):
                    self.batch.addItem(b["batch_number"])
            except Exception:
                pass
        self.batch.setCurrentIndex(-1); self.batch.setEditText("")

    def suggest_dose(self):
        name = self.vaccine.currentText()
        given = [n for n in (dose_num(h["dose"]) for h in self.hist if h["vaccine"] == name) if n is not None]
        self.dose.setCurrentIndex(min(max(given, default=0), 4))

    def record(self):
        ctx = self.ctx
        if not ctx.need("add", self, "record vaccinations"):
            return
        pid, vid, wid = self.patient.currentData(), self.vaccine.currentData(), self.worker.currentData()
        dose, batch = self.dose.currentData(), self.batch.currentText().strip()
        if self.patient.findText(self.patient.currentText()) < 0:
            QMessageBox.warning(self, "Record vaccination", "Choose a patient from the list."); return
        if pid is None or vid is None or wid is None or not batch:
            QMessageBox.warning(self, "Record vaccination", "All fields are required."); return
        vname = self.vaccine.currentText()
        if any(h["vaccine"] == vname and dose_num(h["dose"]) == dose for h in self.hist):
            QMessageBox.warning(self, "Record vaccination", f"Dose {dose} of {vname} is already recorded for this patient.")
            return
        try:
            b = ctx.db.get_batch(batch)
            if b:
                sb = StockBatch.from_row(b)
                if b["vaccine_id"] != vid:
                    raise ValueError(f"Batch {batch} belongs to {sb.vaccine}, not {vname}.")
                if sb.expired:
                    raise ValueError(f"Batch {batch} expired on {sb.expiry}. Do not use it.")
                if sb.quantity <= 0:
                    raise ValueError(f"Batch {batch} is out of stock.")
            ctx.db.record_vaccination(pid, vid, wid, dose, batch)
            used = ctx.db.consume_dose(batch)
        except Exception as e:
            QMessageBox.warning(self, "Record vaccination", err_text(e)); return
        ctx.log("Recorded vaccination", f"Recorded {vname} — Dose {dose}, Batch {batch}", patient_code(pid))
        notify(self, "Vaccination recorded" + (" and stock updated" if used else " (batch not tracked in stock)"))
        self.refresh()

    def show_schedule(self):
        try:
            rows = self.ctx.db.vaccines()
        except Exception as e:
            QMessageBox.warning(self, "Schedule", err_text(e)); return
        dlg = QDialog(self); dlg.setWindowTitle("Vaccination schedule"); dlg.resize(760, 460)
        lay = QVBoxLayout(dlg)
        t = QLabel("Vaccines and schedule"); t.setObjectName("h2"); lay.addWidget(t)
        cols = [(k, k.replace("_", " ").title(), "text") for k in (rows[0].keys() if rows else [])
                if not k.endswith("_id")]
        table = PagedTable(cols, page_size=8, noun="vaccines"); table.set_rows(rows)
        lay.addWidget(table, 1)
        close = QPushButton("Close"); close.clicked.connect(dlg.accept); lay.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        dlg.exec()


# =====================================================================================
# PAGE: APPOINTMENTS / SCHEDULING
# =====================================================================================
class NotifyWorker(QThread):
    """Sends emails / SMS off the UI thread (no database access in here)."""
    # noinspection PyArgumentList
    done = pyqtSignal(list)

    def __init__(self, cfg, jobs, parent=None):
        super().__init__(parent)
        self.cfg, self.jobs = cfg, jobs          # jobs: [(info, kind)]

    def run(self):
        out = []
        for info, kind in self.jobs:
            out.append((info, kind, notifier.dispatch(self.cfg, info, kind)))
        self.done.emit(out)


def send_notifications(ctx, parent, jobs, quiet=False):
    """jobs: [(appointment_info_dict, 'confirmation' | 'reminder' | 'cancelled')].
    Marks appointments as notified when at least one channel succeeds."""
    try:
        cfg = ctx.db.get_settings()
    except Exception as e:
        if not quiet:
            QMessageBox.warning(parent, "Notifications", err_text(e))
        return
    worker = NotifyWorker(cfg, jobs, parent)
    ctx.workers = getattr(ctx, "workers", [])
    ctx.workers.append(worker)

    def finished(results):
        for info, kind, res in results:
            ok = [r for r in res if r[1]]
            if ok and kind in ("confirmation", "reminder"):
                # noinspection PyBroadException
                try:
                    ctx.db.mark_notified(info["appt_id"], kind)
                except Exception:
                    pass
            summary = "; ".join(f"{c}: {'sent to ' + m if k else 'not sent (' + m + ')'}" for c, k, m in res)
            ctx.log(f"Sent {kind}", summary, patient_code(info["patient_id"]))
        if not quiet:
            lines = [f"{info['patient']}:  " + "   ".join(
                         f"{c} ✔" if k else f"{c} ✘ {m}" for c, k, m in res) for info, _k, res in results]
            QMessageBox.information(parent, "Notifications", "\n".join(lines))
        if worker in ctx.workers:
            ctx.workers.remove(worker)
    worker.done.connect(finished)
    worker.start()


def run_reminder_check(ctx, parent):
    """Quietly send reminders for appointments that are coming up soon."""
    # noinspection PyBroadException
    try:
        s = ctx.db.get_settings()
        if s.get("auto_reminders") != "1" or "1" not in (s.get("notify_email"), s.get("notify_sms")):
            return
        due = ctx.db.due_reminders(s.get("reminder_days") or 1)
    except Exception:
        return
    if due:
        send_notifications(ctx, parent, [(dict(r), "reminder") for r in due], quiet=True)


class AppointmentsPage(QWidget):
    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    STATUS_COLOR = {"Completed": "#16a34a", "Confirmed": "#2563eb", "Pending": "#ea580c",
                    "Cancelled": "#dc2626", "No-show": "#6b7280"}
    COLS = [("time", "Time", "text"), ("patient_label", "Patient", "link"),
            ("vaccine", "Vaccine", "text"), ("doctor", "Doctor", "text"),
            ("status", "Status", "badge")]

    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.week_rows = ctx, []
        today = date.today()
        self.week_start, self.sel_day = today - timedelta(days=today.weekday()), today
        outer = QVBoxLayout(self); outer.setContentsMargins(24, 20, 24, 14); outer.setSpacing(12)
        new = QPushButton("＋  New Appointment"); new.clicked.connect(lambda: self.f_patient.setFocus())
        exp = outline_button("⇩  Export")
        exp.clicked.connect(lambda: export_csv(ctx, self, self.week_export(), "appointments"))
        outer.addWidget(header_row("Appointments / Scheduling", "", [new, exp]))

        kp = QHBoxLayout(); kp.setSpacing(16)
        self.k_today = StatCard("Appointments today", "blue"); self.k_up = StatCard("Upcoming this week", "blue")
        self.k_miss = StatCard("Missed / No-show", "orange"); self.k_done = StatCard("Completed", "green")
        for k in (self.k_today, self.k_up, self.k_miss, self.k_done):
            kp.addWidget(k)
        outer.addLayout(kp)

        body = QHBoxLayout(); body.setSpacing(16)
        left = QVBoxLayout(); left.setSpacing(12)
        wk = QFrame(); wk.setObjectName("card")
        wl = QVBoxLayout(wk); wl.setContentsMargins(18, 14, 18, 14)
        top = QHBoxLayout()
        self.week_title = QLabel(); self.week_title.setObjectName("cardTitle")
        prev, nxt, tod = outline_button("‹"), outline_button("›"), outline_button("Today")
        prev.clicked.connect(lambda: self.shift_week(-1)); nxt.clicked.connect(lambda: self.shift_week(1))
        tod.clicked.connect(self.go_today)
        top.addWidget(self.week_title); top.addStretch()
        for b in (prev, tod, nxt):
            top.addWidget(b)
        wl.addLayout(top)
        self.day_group = QButtonGroup(self); self.day_group.setExclusive(True)
        self.grid_box = QWidget(); self.grid = QGridLayout(self.grid_box); self.grid.setContentsMargins(0, 0, 0, 0)
        wl.addWidget(self.grid_box)
        left.addWidget(wk)

        day = QWidget(); dl = QVBoxLayout(day); dl.setContentsMargins(0, 0, 0, 0)
        self.table = PagedTable(self.COLS, page_size=5, noun="appointments", row_h=40)
        dl.addWidget(self.table, 1)
        acts = QHBoxLayout()
        acts.addWidget(QLabel("Mark selected as:"))
        for status in ("Confirmed", "Completed", "Cancelled", "No-show"):
            b = outline_button(status); b.clicked.connect(lambda _, s=status: self.set_status(s)); acts.addWidget(b)
        acts.addStretch()
        rem = outline_button("✉  Send reminder"); rem.clicked.connect(self.send_selected)
        acts.addWidget(rem); dl.addLayout(acts)
        self.day_card = Card("Appointments", day)
        left.addWidget(self.day_card, 1)
        body.addLayout(left, 1)

        # ---- booking form
        form = QWidget(); fl = QVBoxLayout(form); fl.setContentsMargins(0, 0, 0, 0); fl.setSpacing(4)
        self.f_patient, self.f_vaccine = QComboBox(), QComboBox()
        self.f_patient.setEditable(True); self.f_patient.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        c = req(self.f_patient.completer())
        c.setFilterMode(Qt.MatchFlag.MatchContains); c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.f_date = QDateEdit(QDate.currentDate()); self.f_date.setCalendarPopup(True)
        self.f_date.setMinimumDate(QDate.currentDate()); self.f_date.setDisplayFormat("yyyy-MM-dd")
        self.f_time = QTimeEdit(QTime(9, 0)); self.f_time.setDisplayFormat("HH:mm")
        self.f_notes = QLineEdit(); self.f_notes.setPlaceholderText("Add any notes...")
        self.f_doctor, self.f_email = QComboBox(), QLineEdit()
        self.f_email.setPlaceholderText("patient@example.com (for email notices)")
        self.f_notify = QCheckBox("Send confirmation by email "); self.f_notify.setChecked(True)
        self.f_patient.currentIndexChanged.connect(self._load_email)
        for lab, w in (("Patient", self.f_patient), ("Patient email", self.f_email), ("Vaccine", self.f_vaccine),
                       ("Doctor / health worker", self.f_doctor), ("Date", self.f_date),
                       ("Time", self.f_time), ("Notes", self.f_notes)):
            fl.addWidget(QLabel(lab)); fl.addWidget(w); fl.addSpacing(6)
        fl.addWidget(self.f_notify)
        book = QPushButton("Book Appointment"); book.setMinimumHeight(42); book.clicked.connect(self.book)
        if not ctx.user.can("add"):
            book.setEnabled(False); book.setToolTip("Your account cannot book appointments")
        fl.addWidget(book)
        tip = QLabel("Tip: mark an appointment Completed after the vaccination is given."); tip.setObjectName("muted")
        tip.setWordWrap(True); fl.addWidget(tip); fl.addStretch()
        form_scroll = QScrollArea(); form_scroll.setWidgetResizable(True); form_scroll.setFrameShape(QFrame.Shape.NoFrame)
        form_scroll.setWidget(form)
        book_card = Card("Book Appointment", form_scroll); book_card.setFixedWidth(340)
        body.addWidget(book_card)
        outer.addLayout(body, 1)

    # ---- data
    def refresh(self):
        db = self.ctx.db
        try:
            s = db.appointment_stats()
            self.week_rows = db.appointments(self.week_start, self.week_start + timedelta(days=6))
            patients, vaccines = db.list_patients(), db.offered_vaccines()
            workers = db.workers()
        except Exception as e:
            QMessageBox.warning(self, "Appointments", err_text(e)); return
        today, done = int(s["today"]), int(s["completed"])
        rate = round(100 * done / today) if today else 0
        t = date.today()
        self.k_today.set(today, f"{s['remaining']} still scheduled")
        self.k_up.set(int(s["upcoming"]), f"{t + timedelta(days=1):%d %b} — {t + timedelta(days=7):%d %b}")
        self.k_miss.set(int(s["missed"]), "no-shows in the last 7 days")
        self.k_done.set(done, f"{rate}% completion rate today")
        cp, cv = self.f_patient.currentData(), self.f_vaccine.currentData()
        self.f_patient.blockSignals(True); self.f_patient.clear(); self.f_vaccine.clear()
        for r in patients:
            self.f_patient.addItem(f'{r["first_name"].title()} {r["last_name"].title()} — {patient_code(r["patient_id"])}',
                                   r["patient_id"])
        for v in vaccines:
            self.f_vaccine.addItem(v["name"], v["vaccine_id"])
        cd = self.f_doctor.currentData(); self.f_doctor.clear()
        for w in workers:
            self.f_doctor.addItem(w["name"], w["worker_id"])
        self.f_doctor.setCurrentIndex(max(self.f_doctor.findData(cd), 0) if workers else -1)
        self.f_patient.setCurrentIndex(max(self.f_patient.findData(cp), 0) if patients else -1)
        self.f_vaccine.setCurrentIndex(max(self.f_vaccine.findData(cv), 0) if vaccines else -1)
        self.f_patient.blockSignals(False)
        self._load_email()
        self.render_week()

    def render_week(self):
        ws = self.week_start
        self.week_title.setText(f"Week View  •  {ws:%b %d} – {ws + timedelta(days=6):%b %d, %Y}")
        clear_layout(self.grid)
        for i in range(7):
            d = ws + timedelta(days=i)
            b = QPushButton(f"{self.DAYS[i]} {d.day}" + ("  •" if d == date.today() else ""))
            b.setObjectName("dayHead"); b.setCheckable(True); b.setChecked(d == self.sel_day)
            self.day_group.addButton(b); b.clicked.connect(lambda _=False, day=d: self.pick_day(day))
            self.grid.addWidget(b, 0, i)
            colw = QWidget(); cl = QVBoxLayout(colw); cl.setContentsMargins(0, 4, 0, 0); cl.setSpacing(4)
            todays = [a for a in self.week_rows if a["appt_date"] == d]
            for a in todays[:4]:
                chip = QLabel(f"{a['vaccine']}\n{a['patient']} · {a['time']}"); chip.setWordWrap(True)
                chip.setStyleSheet(f"background:{self.STATUS_COLOR.get(a['status'], '#2563eb')};color:#ffffff;"
                                   f"border-radius:6px;padding:4px 6px;font-weight:700;font-size:11px;")
                cl.addWidget(chip)
            if len(todays) > 4:
                more = QLabel(f"+{len(todays) - 4} more"); more.setObjectName("muted"); cl.addWidget(more)
            cl.addStretch()
            colw.setMinimumHeight(120)
            self.grid.addWidget(colw, 1, i); self.grid.setColumnStretch(i, 1)
        self.fill_day()

    def fill_day(self):
        rows = []
        for a in self.week_rows:
            if a["appt_date"] == self.sel_day:
                d = dict(a); d["patient_label"] = f'{a["patient"]} — {patient_code(a["patient_id"])}'
                rows.append(d)
        self.table.set_rows(rows)
        self.day_card.title.setText(f"Appointments — {self.sel_day:%a %d %b}")

    def pick_day(self, d):
        self.sel_day = d; self.fill_day()

    def shift_week(self, n):
        self.week_start += timedelta(days=7 * n)
        self.sel_day = self.week_start
        self.refresh()

    def go_today(self):
        t = date.today()
        self.week_start, self.sel_day = t - timedelta(days=t.weekday()), t
        self.refresh()

    def week_export(self):
        return [{"Patient": a["patient"], "Vaccine": a["vaccine"], "Date": a["appt_date"], "Time": a["time"], "Doctor": a["doctor"],
                 "Status": a["status"], "Notes": a["notes"]} for a in self.week_rows]

    # ---- actions
    def book(self):
        ctx = self.ctx
        if not ctx.need("add", self, "book appointments"):
            return
        pid, vid = self.f_patient.currentData(), self.f_vaccine.currentData()
        if self.f_patient.findText(self.f_patient.currentText()) < 0 or pid is None or vid is None:
            QMessageBox.warning(self, "Book appointment", "Choose a patient and a vaccine from the lists."); return
        d, t = self.f_date.date().toPyDate(), self.f_time.time().toPyTime()
        email = self.f_email.text().strip()
        if email and ("@" not in email or "." not in email.split("@")[-1]):
            QMessageBox.warning(self, "Book appointment", "That email address does not look valid."); return
        try:
            Appointment(d, t)  # validates the date
            appt_id = ctx.db.add_appointment(pid, vid, d, t, self.f_notes.text().strip(), ctx.user.username,
                                             self.f_doctor.currentData())
            if email != ctx.db.patient_email(pid):
                ctx.db.set_patient_email(pid, email)
        except Exception as e:
            QMessageBox.warning(self, "Book appointment", err_text(e)); return
        if self.f_notify.isChecked():
            info = ctx.db.appointment_info(appt_id)
            if info:
                send_notifications(ctx, self, [(dict(info), "confirmation")])
        ctx.log("Booked appointment", f"{self.f_vaccine.currentText()} on {d} at {t:%H:%M}", patient_code(pid))
        notify(self, "Appointment booked")
        self.f_notes.clear()
        self.sel_day, self.week_start = d, d - timedelta(days=d.weekday())
        self.refresh()

    def _load_email(self, *_):
        pid = self.f_patient.currentData()
        # noinspection PyBroadException
        try:
            self.f_email.setText(self.ctx.db.patient_email(pid) if pid else "")
        except Exception:
            self.f_email.clear()

    # noinspection PyUnresolvedReferences
    def send_selected(self):
        row = self.table.selected_row()
        if row is None:
            QMessageBox.information(self, "Appointments", "Select an appointment in the table first.")
            return
        info = self.ctx.db.appointment_info(row["appt_id"])
        if info:
            send_notifications(self.ctx, self, [(dict(info), "reminder")])

    # noinspection PyUnresolvedReferences
    def set_status(self, status):
        ctx = self.ctx
        if not ctx.need("add", self, "change appointments"):
            return
        row = self.table.selected_row()
        if row is None:
            QMessageBox.information(self, "Appointments", "Select an appointment in the table first.")
            return
        try:
            ctx.db.set_appointment_status(row["appt_id"], status)
        except Exception as e:
            QMessageBox.warning(self, "Appointments", err_text(e)); return
        ctx.log("Changed appointment status", f'{row["patient"]}: {row["vaccine"]} → {status}',
                patient_code(row["patient_id"]))
        self.refresh()


# =====================================================================================
# PAGE: REPORTS DASHBOARD
# =====================================================================================
# Google / Microsoft sign-in needs OAuth credentials; hidden until configured.
SSO_ENABLED = False


def dose_num(value):
    """'1/1', '2', 2 -> 1, 2, 2 (the dose number); None / junk -> None."""
    try:
        return int(str(value).split("/")[0].strip())
    except (TypeError, ValueError):
        return None


class ReportsPage(QWidget):
    COLS = [("code", "Patient ID", "link"), ("patient", "Patient Name", "text"), ("phone", "Phone", "text"),
            ("vaccine", "Vaccine", "text"), ("dose_text", "Last Dose", "text"),
            ("due_text", "Next Due Date", "text"),
            ("days_overdue", "Days Overdue", "days"), ("status_text", "Status", "badge")]

    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.rows, self.all_rows = ctx, [], []
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 14); lay.setSpacing(12)
        exp = outline_button("⇩  Export CSV")
        exp.clicked.connect(lambda: export_csv(ctx, self, self.table.export_data(), "due_vaccinations"))
        ref = outline_button("⟳  Refresh"); ref.clicked.connect(self.refresh)
        lay.addWidget(header_row("Reports Dashboard", "Vaccination coverage and overdue follow-ups", [exp, ref]))

        kp = QHBoxLayout(); kp.setSpacing(16)
        self.k_adults = StatCard("Adults vaccinated", "blue"); self.k_children = StatCard("Children vaccinated", "blue")
        self.k_total = StatCard("Total vaccinated", "plain"); self.k_due = StatCard("Due / Overdue", "orange")
        for k in (self.k_adults, self.k_children, self.k_total, self.k_due):
            kp.addWidget(k)
        lay.addLayout(kp)

        bar = QFrame(); bar.setObjectName("hero")
        bl = QHBoxLayout(bar); bl.setContentsMargins(16, 10, 16, 10)
        self.summary = QLabel(""); self.summary.setStyleSheet("font-weight:700;")
        self.f_aud, self.f_stat = QComboBox(), QComboBox()
        for text, data in (("All Patients", None), ("Adults (18+)", "adult"), ("Children (<18)", "child")):
            self.f_aud.addItem(text, data)
        for text, data in (("Overdue and due soon", None), ("Overdue only", "Overdue"), ("Due soon only", "Due soon")):
            self.f_stat.addItem(text, data)
        apply_btn = QPushButton("Apply Filters"); apply_btn.clicked.connect(self.apply)
        bl.addWidget(self.summary, 1); bl.addWidget(QLabel("Filter:")); bl.addWidget(self.f_aud)
        bl.addWidget(self.f_stat); bl.addWidget(apply_btn)
        lay.addWidget(bar)

        self.search = QLineEdit(); self.search.setPlaceholderText("Search any patient to see their doses and due dates..."); self.search.setMinimumWidth(260)
        self.search.textChanged.connect(self.apply)
        self.table = PagedTable(self.COLS, page_size=6, noun="records")
        lay.addWidget(Card("Overdue / Due Vaccinations", self.table, self.search), 1)

    def refresh(self):
        db = self.ctx.db
        try:
            c, m, due, st = db.vaccinated_counts(), db.vaccinated_this_month(), db.due_list(), db.get_settings()
        except Exception as e:
            QMessageBox.warning(self, "Reports", err_text(e)); return
        self.k_adults.set(int(c["adults"]), f"▲ +{m['adults']} this month")
        self.k_children.set(int(c["children"]), f"▲ +{m['children']} this month")
        self.k_total.set(int(c["total"]), f"▲ +{m['total']} this month")
        od = sum(1 for r in due if r["status"] == "Overdue")
        soon = sum(1 for r in due if r["status"] == "Due soon")
        self.k_due.set(od + soon, f"{od} overdue  •  {soon} due soon")
        self.summary.setText(f"Summary  •  Period: All time   |   Location: {st['clinic_name']}   |   "
                             f"Updated: {datetime.now():%d %b %Y %H:%M}")
        try:
            everything = db.dose_status()
        except Exception as e:
            QMessageBox.warning(self, "Reports", err_text(e)); return
        self.all_rows = [self._row(r) for r in everything]
        self.rows = [r for r in self.all_rows if r["status"] in ("Overdue", "Due soon")]
        self.apply()

    @staticmethod
    def _row(r):
        d = dict(r)
        d["code"] = patient_code(r["patient_id"])
        d["dose_text"] = f"Dose {r['dose']}" if r.get("dose") else ""
        due = r["due_date"]
        d["due_text"] = str(due) if due else "No further dose due"
        if due is None:
            d["status_text"] = "Series complete"
        else:
            days = (due - date.today()).days
            d["status_text"] = ("Overdue" if r["status"] == "Overdue"
                                else "Due today" if days == 0 else f"Due in {days} days")
        return d

    def apply(self, *_):
        aud, stat = self.f_aud.currentData(), self.f_stat.currentData()
        text = self.search.text().strip()
        # With no search: only overdue / due-soon. When searching: any patient's doses.
        self.table.set_rows(self.all_rows if text else self.rows)

        def pred(r):
            if aud is not None and (int(r["age"] or 0) >= 18) != (aud == "adult"):
                return False
            return text != "" or stat is None or r["status"] == stat
        self.table.set_filter(text, pred)


# =====================================================================================
# PAGE: ANALYTICS / INSIGHTS
# =====================================================================================
class AnalyticsPage(QWidget):
    TARGET = 90

    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.cov_rows, self.trend_rows, self.kpi = ctx, [], [], {}
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 14); lay.setSpacing(12)
        lay.addWidget(header_row("Analytics / Insights", "Coverage, uptake trends and missed appointments"))

        fc = QFrame(); fc.setObjectName("hero")
        fl = QHBoxLayout(fc); fl.setContentsMargins(16, 10, 16, 10); fl.setSpacing(10)
        self.f_dist, self.f_vac = QComboBox(), QComboBox()
        self.f_dist.addItem("All Districts", None); self.f_vac.addItem("All Vaccines", None)
        for d in ctx.db.districts():
            self.f_dist.addItem(d["name"], d["district_id"])
        for v in ctx.db.vaccines():
            self.f_vac.addItem(v["name"], v["name"])
        t = date.today()
        self.f_from = QDateEdit(QDate(t.year, 1, 1)); self.f_to = QDateEdit(QDate.currentDate())
        for e in (self.f_from, self.f_to):
            e.setCalendarPopup(True); e.setDisplayFormat("yyyy-MM-dd")
        go = QPushButton("Apply Filters"); go.clicked.connect(self.refresh)
        fl.addWidget(QLabel("Filters:"))
        for lab, w in (("District", self.f_dist), ("Vaccine", self.f_vac), ("From", self.f_from), ("To", self.f_to)):
            col = QVBoxLayout(); col.setSpacing(2); col.addWidget(QLabel(lab)); col.addWidget(w); fl.addLayout(col)
        fl.addStretch(); fl.addWidget(go)
        lay.addWidget(fc)

        kp = QHBoxLayout(); kp.setSpacing(16)
        self.k_cov = StatCard("Overall coverage", "blue"); self.k_trend = StatCard("Vaccine uptake trend", "blue")
        self.k_miss = StatCard("Missed appointments rate", "orange")
        for k in (self.k_cov, self.k_trend, self.k_miss):
            kp.addWidget(k)
        lay.addLayout(kp)

        tabs = QTabWidget(); lay.addWidget(tabs, 1)
        # overview tab
        ov = QWidget(); ol = QVBoxLayout(ov); ol.setContentsMargins(14, 14, 14, 14)
        self.ov_table = PagedTable([("district", "District", "text"), ("patients", "Patients", "num"),
                                    ("vaccinated", "Vaccinated", "num"), ("coverage_text", "Coverage", "text")],
                                   page_size=6, noun="districts")
        ol.addWidget(self.ov_table)
        tabs.addTab(ov, "Overview")
        # insights tab
        ins = QWidget(); il = QHBoxLayout(ins); il.setContentsMargins(14, 14, 14, 14); il.setSpacing(14)
        left = QVBoxLayout(); left.setSpacing(12)
        self.c_cov = HBarChart(suffix="%", maximum=100, target=self.TARGET, min_h=170)
        self.c_miss = DonutChart()
        self.c_trend = LineChart(300)
        left.addWidget(Card("Coverage by District  (target 90%)", self.c_cov))
        left.addWidget(Card("Missed Appointments Rate", self.c_miss))
        il.addLayout(left, 1)
        il.addWidget(Card("Vaccine Uptake Trend", self.c_trend), 1)
        ins.setMinimumHeight(820)          # charts keep their full size; the tab scrolls
        ins_scroll = QScrollArea(); ins_scroll.setWidgetResizable(True)
        ins_scroll.setFrameShape(QFrame.Shape.NoFrame); ins_scroll.setWidget(ins)
        tabs.addTab(ins_scroll, "Analytics / Insights")
        # export tab
        ex = QWidget(); el = QVBoxLayout(ex); el.setContentsMargins(18, 18, 18, 18); el.setSpacing(10)
        el.addWidget(QLabel("Export the data behind the charts using the current filters."))
        b1 = outline_button("⇩  Export coverage CSV"); b2 = outline_button("⇩  Export uptake trend CSV")
        b3 = QPushButton("Download Insights PDF")
        b1.clicked.connect(lambda: export_csv(ctx, self, self.cov_export(), "coverage_by_district"))
        b2.clicked.connect(lambda: export_csv(ctx, self, self.trend_export(), "uptake_trend"))
        b3.clicked.connect(self.pdf)
        for b in (b1, b2, b3):
            b.setMinimumHeight(40); b.setMaximumWidth(280); el.addWidget(b)
        el.addStretch()
        tabs.addTab(ex, "Export / Reports")
        tabs.setCurrentIndex(1)

    def refresh(self):
        db = self.ctx.db
        d_from, d_to = self.f_from.date().toPyDate(), self.f_to.date().toPyDate()
        if d_from > d_to:
            QMessageBox.warning(self, "Analytics", "The start date must be before the end date."); return
        vac, did = self.f_vac.currentData(), self.f_dist.currentData()
        try:
            cov = db.coverage_by_district(vac, d_from, d_to)
            if did is not None:
                cov = [r for r in cov if r["district_id"] == did]
            trend = db.uptake_trend(d_from, d_to, vac, did)
            miss = db.missed_stats(d_from, d_to)
        except Exception as e:
            QMessageBox.warning(self, "Analytics", err_text(e)); return
        total_p, vacc = sum(r["patients"] for r in cov), sum(r["vaccinated"] for r in cov)
        overall = 100.0 * vacc / total_p if total_p else 0.0
        change = "n/a"
        if len(trend) >= 2 and trend[-2][1] > 0:
            change = f"{(trend[-1][1] - trend[-2][1]) * 100.0 / trend[-2][1]:+.0f}%"
        missed = int(miss["no_show"]) + int(miss["cancelled"])
        rate = 100.0 * missed / miss["total"] if miss["total"] else 0.0
        self.k_cov.set(f"{overall:.1f}%", f"Target coverage: {self.TARGET}%")
        self.k_trend.set(change, "vs previous month")
        self.k_miss.set(f"{rate:.1f}%", f"{missed} of {miss['total']} appointments")
        self.c_cov.set_data([(r["district"], r["coverage_pct"],
                              "#16a34a" if r["coverage_pct"] >= self.TARGET else "#2563eb" if r["coverage_pct"] >= 70 else "#f59e0b")
                             for r in sorted(cov, key=lambda r: -r["coverage_pct"])[:6]])
        self.c_miss.set_data([("No-show", int(miss["no_show"]), "#ea580c"),
                              ("Cancelled", int(miss["cancelled"]), "#6b7280")], f"{rate:.1f}%")
        self.c_trend.set_data(trend)
        self.cov_rows = [dict(r, coverage_text=f'{r["coverage_pct"]}%') for r in cov]
        self.trend_rows = trend
        self.kpi = {"coverage": f"{overall:.1f}%", "trend": change, "missed": f"{rate:.1f}%"}
        self.ov_table.set_rows(self.cov_rows)

    def cov_export(self):
        return [{"District": r["district"], "Patients": r["patients"], "Vaccinated": r["vaccinated"],
                 "Coverage %": r["coverage_pct"]} for r in self.cov_rows]

    def trend_export(self):
        return [{"Month": m, "Doses": n} for m, n in self.trend_rows]

    def pdf(self):
        ctx = self.ctx
        if not ctx.need("export", self, "export reports"):
            return
        rows = "".join(f"<tr><td>{escape(r['district'])}</td><td>{r['patients']}</td><td>{r['vaccinated']}</td>"
                       f"<td>{r['coverage_pct']}%</td></tr>" for r in self.cov_rows)
        trend = "".join(f"<tr><td>{escape(str(m))}</td><td>{n}</td></tr>" for m, n in self.trend_rows)
        html = f"""<h1>VaxTrack - Insights</h1>
        <p>Period {self.f_from.date().toString('yyyy-MM-dd')} to {self.f_to.date().toString('yyyy-MM-dd')}
        &nbsp;|&nbsp; Generated {datetime.now():%Y-%m-%d %H:%M} by {escape(ctx.user.display_name)}</p>
        <p><b>Overall coverage:</b> {self.kpi.get('coverage', '-')} &nbsp; <b>Uptake trend:</b> {self.kpi.get('trend', '-')}
        &nbsp; <b>Missed appointments:</b> {self.kpi.get('missed', '-')}</p>
        <h2>Coverage by district</h2>
        <table border="1" cellspacing="0" cellpadding="6" width="100%"><tr bgcolor="#e5e7eb">
        <th>District</th><th>Patients</th><th>Vaccinated</th><th>Coverage</th></tr>{rows}</table>
        <h2>Doses per month</h2>
        <table border="1" cellspacing="0" cellpadding="6"><tr bgcolor="#e5e7eb"><th>Month</th><th>Doses</th></tr>{trend}</table>"""
        path = save_pdf(self, html, "vaxtrack_insights.pdf")
        if path:
            ctx.log("Exported report", "Insights PDF")
            notify(self, f"Insights saved to {path}")


# =====================================================================================
# PAGE: STOCK / INVENTORY
# =====================================================================================
class StockPage(QWidget):
    COLS = [("vaccine", "Vaccine", "pill"), ("batch_number", "Batch Number", "text"),
            ("quantity", "Doses in Stock", "num"), ("expiry_date", "Expiry Date", "text"),
            ("storage_temp", "Storage Temp", "text"), ("status", "Status", "badge")]
    STATUSES = ("In Stock", "Low Stock", "Expired", "Out of Stock")

    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        vaccines = ctx.db.vaccines()
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 14); lay.setSpacing(12)
        exp = outline_button("⇩  Export Inventory")
        exp.clicked.connect(lambda: export_csv(ctx, self, self.table.export_data(), "stock_inventory"))
        ref = outline_button("⟳  Refresh"); ref.clicked.connect(self.refresh)
        lay.addWidget(header_row("Stock / Inventory", "Vaccine batches, expiry dates and low-stock alerts", [exp, ref]))

        kp = QHBoxLayout(); kp.setSpacing(16)
        self.k_batches = StatCard("Batches in stock", "blue"); self.k_low = StatCard("Low stock alerts", "orange")
        self.k_exp = StatCard("Expired batches", "red"); self.k_doses = StatCard("Total doses available", "blue")
        for k in (self.k_batches, self.k_low, self.k_exp, self.k_doses):
            kp.addWidget(k)
        lay.addLayout(kp)

        fc = QFrame(); fc.setObjectName("hero")
        fl = QHBoxLayout(fc); fl.setContentsMargins(16, 10, 16, 10); fl.setSpacing(10)
        self.f_vac, self.f_stat = QComboBox(), QComboBox()
        self.f_vac.addItem("All Vaccines", None); self.f_stat.addItem("All Statuses", None)
        for v in vaccines:
            self.f_vac.addItem(v["name"], v["name"])
        for s in self.STATUSES:
            self.f_stat.addItem(s, s)
        self.search = QLineEdit(); self.search.setPlaceholderText("Search by batch, vaccine...")
        fl.addWidget(QLabel("Filters:"))
        for lab, w in (("Vaccine", self.f_vac), ("Status", self.f_stat)):
            col = QVBoxLayout(); col.setSpacing(2); col.addWidget(QLabel(lab)); col.addWidget(w); fl.addLayout(col)
        fl.addStretch(); fl.addWidget(self.search)
        lay.addWidget(fc)

        self.table = PagedTable(self.COLS, page_size=6, noun="batches")
        lay.addWidget(Card("Stock Inventory", self.table), 1)
        for w in (self.f_vac, self.f_stat):
            w.currentIndexChanged.connect(self.apply)
        self.search.textChanged.connect(self.apply)

        form = QWidget(); g = QGridLayout(form)
        g.setContentsMargins(0, 0, 0, 0); g.setHorizontalSpacing(12); g.setVerticalSpacing(4)
        self.a_vac = QComboBox()
        for v in vaccines:
            self.a_vac.addItem(v["name"], v["vaccine_id"])
        self.a_batch = QLineEdit(); self.a_batch.setPlaceholderText("e.g. HEPB-2024-302")
        self.a_qty = QSpinBox(); self.a_qty.setRange(1, 1000000); self.a_qty.setValue(100)
        self.a_exp = QDateEdit(QDate.currentDate().addYears(1)); self.a_exp.setCalendarPopup(True)
        self.a_exp.setDisplayFormat("yyyy-MM-dd")
        self.a_temp = QLineEdit("2-8°C")
        for c, (lab, w) in enumerate((("Vaccine", self.a_vac), ("Batch", self.a_batch), ("Quantity", self.a_qty),
                                      ("Expiry", self.a_exp), ("Storage temp", self.a_temp))):
            g.addWidget(QLabel(lab), 0, c); g.addWidget(w, 1, c); g.setColumnStretch(c, 2)
        add = QPushButton("+  Add Stock"); add.setMinimumHeight(38); add.clicked.connect(self.add_stock)
        g.addWidget(add, 1, 5)
        if not ctx.user.can("add"):
            add.setEnabled(False); add.setToolTip("Your account cannot add stock")
        lay.addWidget(Card("Add Stock", form))
        note = QLabel("Ensure batch and expiry are valid. Stock is added to available inventory immediately; "
                      "adding an existing batch number increases its quantity.")
        note.setObjectName("muted"); note.setWordWrap(True); lay.addWidget(note)

    def refresh(self):
        db = self.ctx.db
        try:
            raw, thr = db.stock_list(), db.low_threshold()
        except Exception as e:
            QMessageBox.warning(self, "Stock", err_text(e)); return
        rows, usable, low, expired, doses = [], 0, 0, 0, 0
        for r in raw:
            sb = StockBatch.from_row(r); status = sb.status(thr)
            d = dict(r); d["status"] = status; rows.append(d)
            if status == "Expired":
                expired += 1
            elif status == "Low Stock":
                low += 1
            if sb.usable:
                usable += 1; doses += sb.quantity
        self.k_batches.set(usable, f"{len(rows)} batches recorded")
        self.k_low.set(low, f"below {thr} doses")
        self.k_exp.set(expired, "remove from fridge" if expired else "none")
        self.k_doses.set(doses, "usable doses")
        self.table.set_rows(rows)
        self.apply()

    def apply(self, *_):
        vac, st = self.f_vac.currentData(), self.f_stat.currentData()
        self.table.set_filter(self.search.text(), lambda r: (vac is None or r["vaccine"] == vac)
                              and (st is None or r["status"] == st))

    def add_stock(self):
        ctx = self.ctx
        if not ctx.need("add", self, "add stock"):
            return
        vid, batch = self.a_vac.currentData(), self.a_batch.text().strip()
        qty, exp = self.a_qty.value(), self.a_exp.date().toPyDate()
        if vid is None or not batch:
            QMessageBox.warning(self, "Add stock", "Choose a vaccine and enter a batch number."); return
        if exp < date.today():
            QMessageBox.warning(self, "Add stock", "That expiry date has already passed."); return
        try:
            ctx.db.add_stock(vid, batch, qty, exp, self.a_temp.text())
        except Exception as e:
            QMessageBox.warning(self, "Add stock", err_text(e)); return
        ctx.log("Added stock", f"{self.a_vac.currentText()}: batch {batch}, +{qty} doses (expires {exp})")
        notify(self, f"Added {qty} doses to batch {batch}")
        self.a_batch.clear(); self.refresh()


# =====================================================================================
# PAGE: AUDIT LOG  (administrators only)
# =====================================================================================
class AuditPage(QWidget):
    COLS = [("timestamp", "Timestamp", "text"), ("user", "User", "text"), ("action", "Action", "badge"),
            ("patient_id", "Patient ID", "link"), ("details", "Details", "text"),
            ("ip_device", "IP / Device", "text")]

    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 14); lay.setSpacing(12)
        exp = outline_button("⇩  Export Log")
        exp.clicked.connect(lambda: export_csv(ctx, self, self.table.export_data(), "audit_log"))
        ref = outline_button("⟳  Refresh"); ref.clicked.connect(self.refresh)
        lay.addWidget(header_row("Audit Log", "Who did what, and when", [exp, ref]))

        kp = QHBoxLayout(); kp.setSpacing(16)
        self.k_total = StatCard("Total actions today", "blue"); self.k_login = StatCard("Logins", "plain")
        self.k_edit = StatCard("Edits", "plain"); self.k_del = StatCard("Deletes", "orange")
        for k in (self.k_total, self.k_login, self.k_edit, self.k_del):
            kp.addWidget(k)
        lay.addLayout(kp)

        fc = QFrame(); fc.setObjectName("hero")
        fl = QHBoxLayout(fc); fl.setContentsMargins(16, 10, 16, 10); fl.setSpacing(10)
        self.f_user, self.f_action = QComboBox(), QComboBox()
        self.f_from = QDateEdit(QDate.currentDate().addDays(-7)); self.f_to = QDateEdit(QDate.currentDate())
        for e in (self.f_from, self.f_to):
            e.setCalendarPopup(True); e.setDisplayFormat("yyyy-MM-dd")
        self.search = QLineEdit(); self.search.setPlaceholderText("Search logs...")
        go = QPushButton("Apply Filters"); go.clicked.connect(self.refresh)
        fl.addWidget(QLabel("Filters:"))
        for lab, w in (("User", self.f_user), ("Action", self.f_action), ("From", self.f_from), ("To", self.f_to)):
            col = QVBoxLayout(); col.setSpacing(2); col.addWidget(QLabel(lab)); col.addWidget(w); fl.addLayout(col)
        fl.addStretch(); fl.addWidget(self.search); fl.addWidget(go)
        lay.addWidget(fc)

        self.table = PagedTable(self.COLS, page_size=8, noun="events", row_h=40)
        self.search.textChanged.connect(lambda t: self.table.set_filter(t))
        lay.addWidget(Card("Audit Log", self.table), 1)

    def refresh(self):
        db = self.ctx.db
        d_from, d_to = self.f_from.date().toPyDate(), self.f_to.date().toPyDate()
        if d_from > d_to:
            QMessageBox.warning(self, "Audit log", "The start date must be before the end date."); return
        try:
            users, actions = db.audit_filters()
            cu, ca = self.f_user.currentData(), self.f_action.currentData()
            for cb, items, label, cur in ((self.f_user, users, "All Users", cu), (self.f_action, actions, "All Actions", ca)):
                cb.blockSignals(True); cb.clear(); cb.addItem(label, None)
                for it in items:
                    cb.addItem(it, it)
                cb.setCurrentIndex(max(cb.findData(cur), 0)); cb.blockSignals(False)
            rows = db.audit_rows(d_from, d_to, self.f_user.currentData(), self.f_action.currentData())
            s = db.audit_stats()
        except Exception as e:
            QMessageBox.warning(self, "Audit log", err_text(e)); return
        self.k_total.set(int(s["total"]), "events recorded today")
        self.k_login.set(int(s["logins"]), "sign-ins today")
        self.k_edit.set(int(s["edits"]), "adds and updates today")
        self.k_del.set(int(s["deletes"]), "deletions today")
        self.table.set_rows([dict(r, patient_id=r["patient_id"] or "—") for r in rows])
        self.table.set_filter(self.search.text())


# =====================================================================================
# PAGE: SETTINGS / CLINIC PROFILE  (administrators only)
# =====================================================================================
class UserDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Add user"); self.setMinimumWidth(420)
        self.values = None
        lay = QVBoxLayout(self)
        t = QLabel("New user"); t.setObjectName("h2"); lay.addWidget(t)
        form = QFormLayout(); form.setSpacing(10)
        self.username, self.full, self.email = QLineEdit(), QLineEdit(), QLineEdit()
        self.role = QComboBox()
        for key, text in (("nurse", "Nurse"), ("doctor", "Doctor"), ("admin", "Admin")):
            self.role.addItem(text, key)
        self.pw, self.pw2 = QLineEdit(), QLineEdit()
        for f in (self.pw, self.pw2):
            f.setEchoMode(QLineEdit.EchoMode.Password)
        for label, w in (("Username", self.username), ("Full name", self.full), ("Email", self.email),
                         ("Role", self.role), ("Password", self.pw), ("Confirm password", self.pw2)):
            form.addRow(label, w)
        lay.addLayout(form)
        self.err = QLabel(""); self.err.setObjectName("error"); self.err.setWordWrap(True); lay.addWidget(self.err)
        row = QHBoxLayout(); row.addStretch()
        cancel = outline_button("Cancel"); cancel.clicked.connect(self.reject)
        save = QPushButton("Create user"); save.clicked.connect(self.accept)
        row.addWidget(cancel); row.addWidget(save); lay.addLayout(row)

    def accept(self):
        u = self.username.text().strip().lower()
        if len(u) < 3 or not u.replace("_", "").replace(".", "").isalnum():
            self.err.setText("Username needs 3+ characters (letters, numbers, dot or underscore)."); return
        if not self.full.text().strip():
            self.err.setText("Enter the user's full name."); return
        if len(self.pw.text()) < 6:
            self.err.setText("Password must be at least 6 characters."); return
        if self.pw.text() != self.pw2.text():
            self.err.setText("Passwords do not match."); return
        self.values = (u, self.full.text().strip(), self.role.currentData(), self.pw.text(), self.email.text().strip())
        super().accept()


# noinspection PyUnresolvedReferences
class SettingsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.users, self.uw, self.checks = ctx, [], {}, []
        outer = QVBoxLayout(self); outer.setContentsMargins(24, 20, 24, 14); outer.setSpacing(12)
        outer.addWidget(header_row("Settings / Clinic Profile", "Clinic details, available vaccines, users and permissions"))
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget(); bl = QHBoxLayout(body); bl.setSpacing(16); bl.setContentsMargins(0, 0, 8, 8)
        scroll.setWidget(body); outer.addWidget(scroll, 1)

        # ---- left column
        left = QVBoxLayout(); left.setSpacing(14)
        det = QWidget(); dl = QVBoxLayout(det); dl.setContentsMargins(0, 0, 0, 0); dl.setSpacing(4)
        self.c_name, self.c_addr, self.c_phone = QLineEdit(), QLineEdit(), QLineEdit()
        self.c_email, self.c_hours = QLineEdit(), QLineEdit()
        self.logo = DropLabel()
        dl.addWidget(QLabel("Clinic Name")); dl.addWidget(self.c_name)
        dl.addWidget(QLabel("Clinic Logo")); dl.addWidget(self.logo)
        dl.addWidget(QLabel("Address")); dl.addWidget(self.c_addr)
        pe = QHBoxLayout()
        for lab, w in (("Phone", self.c_phone), ("Email", self.c_email)):
            col = QVBoxLayout(); col.setSpacing(4); col.addWidget(QLabel(lab)); col.addWidget(w); pe.addLayout(col)
        dl.addLayout(pe)
        dl.addWidget(QLabel("Working Hours")); dl.addWidget(self.c_hours)
        left.addWidget(Card("Clinic Details", det))

        vac = QWidget(); vl = QVBoxLayout(vac); vl.setContentsMargins(0, 0, 0, 0)
        hint = QLabel("Select vaccines offered at this clinic"); hint.setObjectName("muted"); vl.addWidget(hint)
        self.vgrid_box = QWidget(); self.vgrid = QGridLayout(self.vgrid_box); self.vgrid.setContentsMargins(0, 0, 0, 0)
        vl.addWidget(self.vgrid_box)
        br = QHBoxLayout()
        bk = outline_button("⇩  Backup Data"); bk.clicked.connect(self.backup)
        ex = QPushButton("⇩  Export Clinic Settings"); ex.clicked.connect(self.export_settings)
        br.addWidget(bk); br.addWidget(ex); vl.addLayout(br)
        left.addWidget(Card("Vaccines Available", vac))

        nt = QWidget(); nl = QVBoxLayout(nt); nl.setContentsMargins(0, 0, 0, 0); nl.setSpacing(4)
        self.n_email, self.n_sms = QCheckBox("Send email notices"), QCheckBox("Send SMS notices")
        self.n_auto = QCheckBox("Automatically remind patients before their appointment")
        self.n_days = QSpinBox(); self.n_days.setRange(1, 14); self.n_days.setSuffix(" day(s) before")
        self.n_host, self.n_port, self.n_user = QLineEdit(), QLineEdit(), QLineEdit()
        self.n_pass, self.n_from = QLineEdit(), QLineEdit()
        self.n_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.t_sid, self.t_token, self.t_from = QLineEdit(), QLineEdit(), QLineEdit()
        self.t_token.setEchoMode(QLineEdit.EchoMode.Password)
        self.n_host.setPlaceholderText("smtp.gmail.com"); self.n_port.setPlaceholderText("587")
        self.n_from.setPlaceholderText("clinic@example.com"); self.t_from.setPlaceholderText("+1555... (Twilio number)")
        for w in (self.n_email, self.n_sms, self.n_auto):
            nl.addWidget(w)
        nl.addWidget(QLabel("Send reminders")); nl.addWidget(self.n_days)
        for lab, w in (("SMTP server", self.n_host), ("SMTP port", self.n_port), ("Email username", self.n_user),
                       ("Email password / app password", self.n_pass), ("Send from (email)", self.n_from),
                       ("Twilio Account SID", self.t_sid), ("Twilio Auth Token", self.t_token),
                       ("Twilio phone number", self.t_from)):
            nl.addWidget(QLabel(lab)); nl.addWidget(w)
        test = outline_button("✉  Send test email to clinic address"); test.clicked.connect(self.test_email)
        nl.addWidget(test)
        left.addWidget(Card("Notifications (Email / SMS)", nt)); left.addStretch()
        bl.addLayout(left, 4)

        # ---- right column
        ur = QWidget(); ul = QVBoxLayout(ur); ul.setContentsMargins(0, 0, 0, 0); ul.setSpacing(10)
        self.ut = QTableWidget(0, 6)
        self.ut.setHorizontalHeaderLabels(["User", "Role", "Can Add", "Can Delete", "Can Export", "Active"])
        self.ut.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.ut.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.ut.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.ut.setAlternatingRowColors(True); self.ut.setShowGrid(False)
        req(self.ut.verticalHeader()).setVisible(False); self.ut.setMinimumHeight(300)
        h = req(self.ut.horizontalHeader()); h.setStretchLastSection(False)
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c in range(1, 6):
            h.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        ul.addWidget(self.ut, 1)
        acts = QHBoxLayout()
        add = outline_button("＋  Add User"); add.clicked.connect(self.add_user)
        rst = outline_button("Reset password"); rst.clicked.connect(self.reset_pw)
        dele = danger_button("Delete user"); dele.clicked.connect(self.delete_user)
        for b in (add, rst, dele):
            acts.addWidget(b)
        acts.addStretch(); ul.addLayout(acts)
        bottom = QHBoxLayout(); bottom.addStretch()
        cancel = outline_button("Cancel"); cancel.clicked.connect(self.load)
        save = QPushButton("Save Changes"); save.setMinimumHeight(40); save.clicked.connect(self.save)
        bottom.addWidget(cancel); bottom.addWidget(save); ul.addLayout(bottom)
        bl.addWidget(Card("Users & Roles", ur), 5)

    # ---- load
    def refresh(self):
        self.load()

    def load(self):
        db = self.ctx.db
        try:
            s, vaccines, users = db.get_settings(), db.vaccines(), db.list_users()
        except Exception as e:
            QMessageBox.warning(self, "Settings", err_text(e)); return
        self.c_name.setText(s["clinic_name"]); self.c_addr.setText(s["address"]); self.c_phone.setText(s["phone"])
        self.c_email.setText(s["email"]); self.c_hours.setText(s["working_hours"]); self.logo.set_b64(s["logo_b64"])
        self.n_email.setChecked(s["notify_email"] == "1"); self.n_sms.setChecked(s["notify_sms"] == "1")
        self.n_auto.setChecked(s["auto_reminders"] == "1")
        self.n_days.setValue(int(s["reminder_days"] or 1) if str(s["reminder_days"]).isdigit() else 1)
        for w, k in ((self.n_host, "smtp_host"), (self.n_port, "smtp_port"), (self.n_user, "smtp_user"),
                     (self.n_pass, "smtp_password"), (self.n_from, "smtp_from"), (self.t_sid, "twilio_sid"),
                     (self.t_token, "twilio_token"), (self.t_from, "twilio_from")):
            w.setText(s[k])
        offered = {n for n in s["offered_vaccines"].split("|") if n}
        clear_layout(self.vgrid); self.checks = []
        for i, v in enumerate(vaccines):
            cb = QCheckBox(v["name"]); cb.setChecked(not offered or v["name"] in offered)
            self.checks.append(cb); self.vgrid.addWidget(cb, i // 3, i % 3)
        self.users = users; self.uw = {}
        self.ut.setRowCount(len(users))
        for r, u in enumerate(users):
            self.ut.setRowHeight(r, 56)
            self.ut.setItem(r, 0, QTableWidgetItem(""))
            cell = QWidget(); hl = QHBoxLayout(cell); hl.setContentsMargins(8, 0, 8, 0)
            hl.addWidget(avatar_label(u["full_name"], 34))
            col = QVBoxLayout(); col.setSpacing(0)
            nm = QLabel(u["username"]); nm.setStyleSheet("font-weight:700;")
            em = QLabel(u["email"] or u["full_name"]); em.setObjectName("muted")
            col.addWidget(nm); col.addWidget(em); hl.addLayout(col); hl.addStretch()
            self.ut.setCellWidget(r, 0, cell)
            role = QComboBox()
            for key in ("admin", "doctor", "nurse"):
                role.addItem(key.title(), key)
            role.setCurrentIndex(max(role.findData(u["role"]), 0))
            self.ut.setCellWidget(r, 1, role)
            toggles = [ToggleSwitch(bool(u[k])) for k in ("can_add", "can_delete", "can_export", "active")]
            for c, t in enumerate(toggles, start=2):
                wrap = QWidget(); wl = QHBoxLayout(wrap); wl.setContentsMargins(0, 0, 0, 0)
                wl.addWidget(t, 0, CENTER); self.ut.setCellWidget(r, c, wrap)
            self.uw[u["user_id"]] = (role, *toggles)
            role.currentIndexChanged.connect(lambda _, uid=u["user_id"]: self._lock(uid))
            self._lock(u["user_id"])

    def _lock(self, uid):
        role, ta, td, te, act = self.uw[uid]
        is_admin = role.currentData() == "admin"
        if is_admin:
            for t in (ta, td, te):
                t.setChecked(True)
        for t in (ta, td, te):
            t.setEnabled(not is_admin)
        if uid == self.ctx.user.id:
            role.setEnabled(False); act.setChecked(True); act.setEnabled(False)

    def _selected(self):
        r = self.ut.currentRow()
        if 0 <= r < len(self.users):
            return self.users[r]
        QMessageBox.information(self, "Users", "Select a user in the table first (click next to the name).")
        return None

    # ---- actions
    def save(self):
        ctx = self.ctx
        if not any(cb.isChecked() for cb in self.checks):
            QMessageBox.warning(self, "Settings", "Select at least one vaccine offered at the clinic."); return
        if not [u for u, (role, _a, _d, _e, act) in self.uw.items() if role.currentData() == "admin" and act.isChecked()]:
            QMessageBox.warning(self, "Settings", "At least one active administrator is required."); return
        offered = [cb.text() for cb in self.checks if cb.isChecked()]
        try:
            ctx.db.save_settings({
                "clinic_name": self.c_name.text().strip() or "VaxTrack Clinic", "address": self.c_addr.text().strip(),
                "phone": self.c_phone.text().strip(), "email": self.c_email.text().strip(),
                "working_hours": self.c_hours.text().strip(), "logo_b64": self.logo.b64,
                "offered_vaccines": "" if len(offered) == len(self.checks) else "|".join(offered),
                "notify_email": "1" if self.n_email.isChecked() else "0",
                "notify_sms": "1" if self.n_sms.isChecked() else "0",
                "auto_reminders": "1" if self.n_auto.isChecked() else "0",
                "reminder_days": str(self.n_days.value()),
                "smtp_host": self.n_host.text().strip(), "smtp_port": self.n_port.text().strip() or "587",
                "smtp_user": self.n_user.text().strip(), "smtp_password": self.n_pass.text(),
                "smtp_from": self.n_from.text().strip(), "twilio_sid": self.t_sid.text().strip(),
                "twilio_token": self.t_token.text().strip(), "twilio_from": self.t_from.text().strip()})
            for uid, (role, ta, td, te, act) in self.uw.items():
                ctx.db.update_access(uid, role.currentData(), ta.isChecked(), td.isChecked(), te.isChecked(), act.isChecked())
        except Exception as e:
            QMessageBox.warning(self, "Settings", err_text(e)); return
        ctx.log("Changed settings", "Clinic profile and user permissions updated")
        ctx.branding(); notify(self, "Settings saved"); self.load()

    def test_email(self):
        cfg = {"smtp_host": self.n_host.text().strip(), "smtp_port": self.n_port.text().strip() or "587",
               "smtp_user": self.n_user.text().strip(), "smtp_password": self.n_pass.text(),
               "smtp_from": self.n_from.text().strip()}
        to = self.c_email.text().strip() or self.n_from.text().strip()
        if not to:
            QMessageBox.information(self, "Test email", "Enter the clinic email address first."); return
        try:
            notifier.send_email(cfg, to, "VaxTrack test email", "Email notifications are working.")
        except Exception as e:
            QMessageBox.warning(self, "Test email", err_text(e)); return
        QMessageBox.information(self, "Test email", f"Test email sent to {to}.")

    def add_user(self):
        dlg = UserDialog(self)
        if dlg.exec():
            u, name, role, pw, email = dlg.values
            try:
                self.ctx.db.create_user(u, name, role, pw, email=email)
            except Exception as e:
                QMessageBox.warning(self, "Add user",
                                    "That username is already taken." if "duplicate" in str(e).lower() else err_text(e))
                return
            self.ctx.log("Created account", f"Created user {u} ({role})")
            notify(self, f"User {u} created"); self.load()

    def reset_pw(self):
        u = self._selected()
        if u is None:
            return
        text, ok = QInputDialog.getText(self, "Reset password", f'New password for {u["username"]}:',
                                        QLineEdit.EchoMode.Password)
        if not ok:
            return
        if len(text) < 6:
            QMessageBox.warning(self, "Reset password", "Password must be at least 6 characters."); return
        try:
            self.ctx.db.set_password(u["user_id"], text)
        except Exception as e:
            QMessageBox.warning(self, "Reset password", err_text(e)); return
        self.ctx.log("Changed settings", f'Password reset for {u["username"]}')
        notify(self, f'Password reset for {u["username"]}')

    def delete_user(self):
        u = self._selected()
        if u is None:
            return
        if u["user_id"] == self.ctx.user.id:
            QMessageBox.warning(self, "Users", "You cannot delete your own account."); return
        if QMessageBox.question(self, "Confirm delete", f'Delete user {u["username"]}?') != QMessageBox.StandardButton.Yes:
            return
        try:
            self.ctx.db.delete_user(u["user_id"])
        except Exception as e:
            QMessageBox.warning(self, "Users", err_text(e)); return
        self.ctx.log("Deleted account", f'Deleted user {u["username"]}')
        self.load()

    def backup(self):
        ctx = self.ctx
        if not ctx.need("export", self, "back up data"):
            return
        folder = QFileDialog.getExistingDirectory(self, "Choose a folder for the backup")
        if not folder:
            return
        out = os.path.join(folder, f"vaxtrack_backup_{datetime.now():%Y%m%d_%H%M}")
        lo, hi = date(2000, 1, 1), date(2100, 1, 1)
        try:
            os.makedirs(out, exist_ok=True)
            sets = {"patients": ctx.db.list_patients(), "vaccinations": ctx.db.vaccination_log(),
                    "appointments": ctx.db.appointments(lo, hi), "stock": ctx.db.stock_list(),
                    "audit_log": ctx.db.audit_rows(lo, hi, limit=100000), "users": ctx.db.list_users()}
            for name, rows in sets.items():
                if not rows:
                    continue
                with open(os.path.join(out, f"{name}.csv"), "w", newline="", encoding="utf-8-sig") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
        except Exception as e:
            QMessageBox.warning(self, "Backup", err_text(e)); return
        ctx.log("Exported report", "Full data backup (CSV)")
        QMessageBox.information(self, "Backup complete", f"Backup saved to:\n{out}")

    def export_settings(self):
        ctx = self.ctx
        if not ctx.need("export", self, "export settings"):
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export clinic settings", "clinic_settings.json", "JSON (*.json)")
        if not path:
            return
        try:
            s = ctx.db.get_settings(); s.pop("logo_b64", None)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(s, f, indent=2, ensure_ascii=False)
        except Exception as e:
            QMessageBox.warning(self, "Export", err_text(e)); return
        ctx.log("Exported report", "Clinic settings (JSON)")
        notify(self, f"Settings exported to {path}")


# =====================================================================================
# CRASH GUARD  (PyQt6 closes the whole app on any unhandled error; this shows it instead)
# =====================================================================================
LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vaxtrack_error.log")


class _CrashState:
    busy: bool = False
    fault_file: TextIO | None = None


# noinspection PyTypeChecker
def install_crash_guard():
    import faulthandler
    import traceback
    try:  # native crashes (segfaults) are written to the log as well
        _CrashState.fault_file = open(LOG_PATH, "a", buffering=1, encoding="utf-8")
        faulthandler.enable(_CrashState.fault_file)
    except (OSError, RuntimeError, ValueError):
        pass  # logging is optional

    def hook(exc_type, exc, tb):
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        try:
            sys.stderr.write(text)
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(f"\n--- {datetime.now():%Y-%m-%d %H:%M:%S} ---\n{text}")
        except (OSError, AttributeError):
            pass  # no console / log not writable
        if _CrashState.busy:
            return
        _CrashState.busy = True
        try:
            box = QMessageBox(QMessageBox.Icon.Critical, "VaxTrack - unexpected error",
                              f"{exc_type.__name__}: {exc}\n\nThe app is still running. "
                              f"The full error was saved to:\n{LOG_PATH}")
            box.setDetailedText(text)
            box.exec()
        finally:
            _CrashState.busy = False
    sys.excepthook = hook


# =====================================================================================
# MAIN WINDOW AND APP ENTRY
# =====================================================================================
class MainWindow(QMainWindow):
    # noinspection PyArgumentList
    logout_requested = pyqtSignal()

    def __init__(self, db: Database, user: User):
        super().__init__()
        self.db, self.user = db, user
        self.setWindowTitle("VaxTrack - Vaccination Tracker")
        self.resize(1360, 820)
        self.setMinimumSize(1120, 680)
        self.ctx = Ctx(db, user, self.go_key, self.refresh_branding)

        defs = [("home", "⌂   Home Dashboard", DashboardPage), ("patients", "☺   Patients", PatientsPage),
                ("vaccinations", "✚   Vaccinations", VaccinationsPage),
                ("appointments", "▦   Appointments", AppointmentsPage), ("reports", "▤   Reports", ReportsPage),
                ("analytics", "◔   Analytics", AnalyticsPage), ("stock", "▣   Stock / Inventory", StockPage)]
        if user.is_admin:
            defs += [("audit", "☰   Audit Log", AuditPage), ("settings", "⚙   Settings / Clinic Profile", SettingsPage)]
        self.keys = [d[0] for d in defs]
        self.labels = [d[1] for d in defs]
        self.pages = [d[2](self.ctx) for d in defs]

        root = QWidget()
        lay = QHBoxLayout(root); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        lay.addWidget(self._build_sidebar())
        self.stack = QStackedWidget()
        for p in self.pages:
            self.stack.addWidget(p)
        lay.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        status = req(self.statusBar())
        self.clock = QLabel(); status.addPermanentWidget(self.clock)
        status.showMessage(f"Signed in as {user.display_name} ({user.role()})", 6000)
        t = QTimer(self); t.timeout.connect(self._tick); t.start(1000); self._tick()

        for i in range(min(len(self.pages), 9)):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self).activated.connect(lambda idx=i: self.go(idx))
        QShortcut(QKeySequence("Ctrl+T"), self).activated.connect(self.toggle_theme)
        QShortcut(QKeySequence("F5"), self).activated.connect(self._refresh_current)
        self.refresh_branding()
        self.go(0)
        # automatic appointment reminders: check shortly after start-up, then every 30 minutes
        self._rem = QTimer(self); self._rem.timeout.connect(lambda: run_reminder_check(self.ctx, self))
        self._rem.start(30 * 60 * 1000); QTimer.singleShot(5000, lambda: run_reminder_check(self.ctx, self))

    # ------------------------------------------------------------ sidebar
    def _build_sidebar(self) -> QFrame:
        side = QFrame(); side.setObjectName("sidebar"); side.setFixedWidth(256)
        lay = QVBoxLayout(side); lay.setContentsMargins(14, 18, 14, 14); lay.setSpacing(4)
        brand = QHBoxLayout(); brand.setSpacing(10)
        self.logo_w = LogoWidget(40)
        self.logo_img = QLabel(); self.logo_img.setFixedSize(40, 40); self.logo_img.hide()
        col = QVBoxLayout(); col.setSpacing(0)
        b = QLabel("VaxTrack"); b.setObjectName("brand")
        self.clinic_lbl = QLabel(""); self.clinic_lbl.setObjectName("brandSub")
        col.addWidget(b); col.addWidget(self.clinic_lbl)
        brand.addWidget(self.logo_w); brand.addWidget(self.logo_img); brand.addLayout(col, 1)
        lay.addLayout(brand); lay.addSpacing(14)

        card = QFrame(); card.setObjectName("userCard")
        cl = QVBoxLayout(card); cl.setContentsMargins(12, 12, 12, 12); cl.setSpacing(2)
        av = QLabel(initials(self.user.display_name)); av.setObjectName("avatar"); av.setFixedSize(44, 44)
        av.setAlignment(CENTER)
        nm = QLabel(self.user.display_name); nm.setObjectName("userName")
        mail = QLabel(self.user.email or self.user.role()); mail.setObjectName("userMail")
        cl.addWidget(av, 0, Qt.AlignmentFlag.AlignHCenter); cl.addWidget(nm, 0, Qt.AlignmentFlag.AlignHCenter)
        cl.addWidget(mail, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(card); lay.addSpacing(12)

        self.nav_group = QButtonGroup(self); self.nav_group.setExclusive(True)
        self.nav_buttons = []
        for i, text in enumerate(self.labels):
            btn = QPushButton(text); btn.setObjectName("nav"); btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, idx=i: self.go(idx))
            self.nav_group.addButton(btn); self.nav_buttons.append(btn); lay.addWidget(btn)
        lay.addStretch()
        self.theme_btn = QPushButton(); self.theme_btn.setObjectName("sideBtn")
        self.theme_btn.setToolTip("Ctrl+T"); self.theme_btn.clicked.connect(self.toggle_theme)
        out = QPushButton("⎋   Log out"); out.setObjectName("sideBtn"); out.clicked.connect(self.logout)
        lay.addWidget(self.theme_btn); lay.addWidget(out)
        self._sync_theme_btn()
        return side
    # ------------------------------------------------------------ behaviour
    def refresh_branding(self):
        # noinspection PyBroadException
        try:
            s = self.db.get_settings()
        except Exception:
            return
        self.clinic_lbl.setText(s["clinic_name"])
        pm = QPixmap()
        if s["logo_b64"] and pm.loadFromData(base64.b64decode(s["logo_b64"])):
            self.logo_img.setPixmap(pm.scaled(40, 40, Qt.AspectRatioMode.KeepAspectRatio,
                                              Qt.TransformationMode.SmoothTransformation))
            self.logo_img.show(); self.logo_w.hide()
        else:
            self.logo_img.hide(); self.logo_w.show()

    def go_key(self, key: str):
        if key in self.keys:
            self.go(self.keys.index(key))

    def go(self, i: int):
        self.nav_buttons[i].setChecked(True)
        self.stack.setCurrentIndex(i)
        self._refresh_current()

    def _refresh_current(self):
        page = self.pages[self.stack.currentIndex()]
        if hasattr(page, "refresh"):
            try:
                page.refresh()
            except Exception as e:
                sys.excepthook(type(e), e, e.__traceback__)  # logs it and shows a dialog; the app keeps running

    def _sync_theme_btn(self):
        self.theme_btn.setText("☀   Light mode" if theme_name() == "dark" else "☾   Dark mode")

    def toggle_theme(self):
        switch_theme(); apply_theme(); self._sync_theme_btn()
        for c in self.findChildren(ChartBase):
            if isinstance(c, ChartBase):
                c.update()
        self._refresh_current()

    def _tick(self):
        self.clock.setText(datetime.now().strftime("%a %d %b %Y   %H:%M:%S") + "   ")

    def logout(self):
        self.db.log(self.user.username, "Logout", "")
        self.logout_requested.emit()


class Controller:
    """Switches between the login window and the main window without quitting the app."""

    def __init__(self, db: Database):
        self.db, self.login, self.win = db, None, None

    def show_login(self):
        self.login = LoginWindow(self.db)
        self.login.logged_in.connect(self.on_login)
        self.login.show()

    def on_login(self, user: User):
        try:
            win = MainWindow(self.db, user)
        except Exception as e:
            QMessageBox.critical(self.login, "Could not open VaxTrack", err_text(e))
            return
        self.win = win
        win.logout_requested.connect(self.on_logout)
        win.show()
        self.login.close()

    def on_logout(self):
        old = self.win
        self.show_login()
        old.close()
        self.win = None


def main():
    app = QApplication(sys.argv)
    install_crash_guard()
    app.setApplicationName("VaxTrack"); app.setOrganizationName("VaxTrack")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    load_saved_theme(); apply_theme()
    try:
        db = Database()
        db.ensure_schema()
    except Exception as e:
        QMessageBox.critical(None, "Database connection failed", str(e))
        return 1
    ctl = Controller(db)
    ctl.show_login()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())