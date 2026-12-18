"""Dark engineering theme (Fusion + palette + style sheet) and the icon loader."""
from __future__ import annotations
from pathlib import Path
from PySide6 import QtGui, QtWidgets, QtCore

ASSETS = Path(__file__).resolve().parent / "assets"
ICONS = ASSETS / "icons"

BG, PANEL, CARD, HEADER, BORDER = "#1b1f27", "#20252e", "#232833", "#262c38", "#353c4a"
TEXT, MUTED, DISABLED = "#e6e9ef", "#9aa6b8", "#5b6372"
ACCENT, ACCENT_HOVER, GREEN, INPUT = "#3d8bfd", "#5a9cff", "#22c55e", "#1e232c"


def icon(name: str) -> QtGui.QIcon:
    return QtGui.QIcon(str(ICONS / f"{name}.svg"))


def app_icon() -> QtGui.QIcon:
    ic = QtGui.QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        ic.addFile(str(ASSETS / f"app_{s}.png"), QtCore.QSize(s, s))
    return ic


def _url(name):
    return (ICONS / f"{name}.svg").as_posix()


def stylesheet() -> str:
    return f"""
QWidget {{ background: {BG}; color: {TEXT}; font-size: 10.5pt; }}
QMainWindow::separator {{ background: {BORDER}; width: 1px; height: 1px; }}
QToolBar {{ background: {PANEL}; border: none; border-bottom: 1px solid {BORDER}; spacing: 2px; padding: 3px; }}
QToolBar::separator {{ background: {BORDER}; width: 1px; margin: 4px 6px; }}
QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 6px; padding: 4px 6px; color: {TEXT}; }}
QToolButton:hover {{ background: #2b3240; border-color: {BORDER}; }}
QToolButton:pressed, QToolButton:checked {{ background: #2a3a55; border-color: {ACCENT}; }}
QToolButton:disabled {{ color: {DISABLED}; }}
QDockWidget {{ color: {TEXT}; titlebar-close-icon: none; }}
QDockWidget::title {{ background: {HEADER}; padding: 6px 8px; border-bottom: 1px solid {BORDER}; font-weight: 600; }}
QTreeWidget, QListWidget, QPlainTextEdit, QTextEdit {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 4px;
    selection-background-color: #2f5fb3; selection-color: #ffffff; }}
QTreeWidget::item, QListWidget::item {{ padding: 2px 0; }}
QTreeWidget::item:hover, QListWidget::item:hover {{ background: #2a303c; }}
QHeaderView::section {{ background: {HEADER}; color: {MUTED}; border: none; border-bottom: 1px solid {BORDER}; padding: 4px 6px; }}
QStatusBar {{ background: {PANEL}; border-top: 1px solid {BORDER}; color: {MUTED}; }}
QStatusBar QLabel {{ background: transparent; color: {MUTED}; }}
QProgressBar {{ background: {INPUT}; border: 1px solid {BORDER}; border-radius: 4px; text-align: center; color: {TEXT}; height: 14px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 3px; }}
QMenuBar {{ background: {PANEL}; border-bottom: 1px solid {BORDER}; }}
QMenuBar::item:selected {{ background: #2b3240; }}
QMenu {{ background: {CARD}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 5px 24px 5px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: #2f5fb3; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 6px; }}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 6px; top: -1px; background: {BG}; }}
QTabBar::tab {{ background: {CARD}; border: 1px solid {BORDER}; border-bottom: none; border-top-left-radius: 6px; border-top-right-radius: 6px;
    padding: 7px 16px; margin-right: 3px; color: {MUTED}; }}
QTabBar::tab:selected {{ background: {BG}; color: {TEXT}; }}
QTabBar::tab:hover:!selected {{ color: {TEXT}; }}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{ background: {INPUT}; border: 1px solid #3a4251; border-radius: 5px; padding: 5px 8px; min-height: 18px; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {ACCENT}; }}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{ color: {DISABLED}; border-color: #2c323d; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{ image: url({_url("combo-arrow")}); width: 14px; height: 14px; }}
QComboBox::down-arrow:disabled {{ image: url({_url("combo-arrow-disabled")}); }}
QAbstractSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; width: 22px; border: none; }}
QAbstractSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; width: 22px; border: none; }}
QAbstractSpinBox::up-arrow {{ image: url({_url("chevron-up")}); width: 10px; height: 10px; }}
QAbstractSpinBox::down-arrow {{ image: url({_url("chevron-down")}); width: 10px; height: 10px; }}
QAbstractSpinBox::up-arrow:disabled, QAbstractSpinBox::down-arrow:disabled {{ image: none; }}
QComboBox QAbstractItemView {{ background: {CARD}; border: 1px solid {BORDER}; selection-background-color: #2f5fb3; }}
QPushButton {{ background: {CARD}; border: 1px solid #3a4251; border-radius: 6px; padding: 6px 16px; min-height: 20px; }}
QPushButton:hover {{ background: #2b3240; border-color: #4a5366; }}
QPushButton:pressed {{ background: #222833; }}
QPushButton:disabled {{ color: {DISABLED}; border-color: #2c323d; }}
QPushButton#primary {{ border: 2px solid {GREEN}; }}
QPushButton#primary:hover {{ background: #1f3329; }}
QCheckBox {{ spacing: 10px; background: transparent; }}
QCheckBox:disabled {{ color: {DISABLED}; }}
QCheckBox::indicator {{ width: 20px; height: 20px; border: 2px solid #6b7586; border-radius: 4px; background: transparent; }}
QCheckBox::indicator:hover {{ border-color: {ACCENT_HOVER}; }}
QCheckBox::indicator:checked {{ background: {GREEN}; border-color: {GREEN}; image: url({_url("check")}); }}
QCheckBox::indicator:disabled {{ border-color: #3a4150; }}
QCheckBox::indicator:checked:disabled {{ background: #2d5c3f; border-color: #2d5c3f; }}
QLabel {{ background: transparent; }}
QLabel:disabled {{ color: {DISABLED}; }}
QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: {BG}; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #3a4251; border-radius: 5px; min-height: 30px; }}
QScrollBar:horizontal {{ background: {BG}; height: 10px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: #3a4251; border-radius: 5px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px; }}
QFrame#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; }}
QFrame#cardHeader {{ background: {HEADER}; border: none; border-top-left-radius: 8px; border-top-right-radius: 8px; }}
QFrame#cardHeader[accent="true"] {{ border-left: 3px solid {ACCENT}; }}
QFrame#banner {{ background: #1d2a40; border: 1px solid {ACCENT}; border-radius: 6px; }}
QFrame#vline {{ background: {BORDER}; max-width: 1px; }}
QLabel#cardTitle {{ font-size: 14pt; font-weight: 600; }}
QLabel#cardSubtitle {{ color: {MUTED}; font-size: 10pt; letter-spacing: 0.5px; }}
QLabel#bannerValue {{ color: {ACCENT}; font-size: 12pt; font-weight: 600; }}
QLabel#columnTitle {{ font-size: 11pt; font-weight: 600; }}
QLabel#hint {{ color: {MUTED}; }}
"""


def apply(app: QtWidgets.QApplication):
    app.setStyle("Fusion")
    pal = QtGui.QPalette()
    for role, c in ((QtGui.QPalette.Window, BG), (QtGui.QPalette.WindowText, TEXT), (QtGui.QPalette.Base, PANEL),
                    (QtGui.QPalette.AlternateBase, CARD), (QtGui.QPalette.Text, TEXT), (QtGui.QPalette.Button, CARD),
                    (QtGui.QPalette.ButtonText, TEXT), (QtGui.QPalette.Highlight, "#2f5fb3"), (QtGui.QPalette.HighlightedText, "#ffffff"),
                    (QtGui.QPalette.ToolTipBase, CARD), (QtGui.QPalette.ToolTipText, TEXT), (QtGui.QPalette.PlaceholderText, MUTED),
                    (QtGui.QPalette.Link, ACCENT)):
        pal.setColor(role, QtGui.QColor(c))
    for role in (QtGui.QPalette.WindowText, QtGui.QPalette.Text, QtGui.QPalette.ButtonText):
        pal.setColor(QtGui.QPalette.Disabled, role, QtGui.QColor(DISABLED))
    app.setPalette(pal)
    app.setStyleSheet(stylesheet())
    app.setWindowIcon(app_icon())
