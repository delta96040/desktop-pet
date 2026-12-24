"""Colours, fonts and controls from DESIGN.md."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QGuiApplication

RED, PAPER, INK, WOOD, INK_LINK = "#CF3A2B", "#FBF1DC", "#23202B", "#E6C98D", "#A32A1E"
LIGHT = {"window": "#FFFFFF", "side": "#DFE3E6", "button": "#ECECF0", "line": "#C9CBD2", "text": "#1C1C20",
         "second": "#4D4F57", "link": "#A32A1E", "off": "#8B8E97", "ash": "#4B4540"}
DARK = {"window": "#222327", "side": "#2D3337", "button": "#3A3C43", "line": "#565963", "text": "#EDEDF0",
        "second": "#ACAEB7", "link": "#FF9A89", "off": "#70737D", "ash": "#8A827B"}


def colours() -> dict[str, str]:
    dark = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    return DARK if dark else LIGHT


def font(size: int, weight: QFont.Weight = QFont.Weight.Normal, digits: bool = False) -> QFont:
    f = QGuiApplication.font()
    f.setPixelSize(size)
    f.setWeight(weight)
    if digits:                                    # digits all the same width, so a clock doesn't wobble
        f.setFeature(QFont.Tag("tnum"), 1)
    return f


def sheet() -> str:
    c = colours()
    return f"""
    QWidget#page {{ background: {c['window']}; }}
    QLabel {{ color: {c['text']}; background: transparent; }}
    QLabel#hint {{ color: {c['second']}; }}
    QPushButton {{ background: {c['button']}; color: {c['text']}; border: 2px solid transparent;
                   border-radius: 3px; padding: 7px 14px; }}
    QPushButton:hover {{ border-color: {c['line']}; }}
    QPushButton:focus {{ border-color: {c['link']}; }}
    QPushButton:checked, QPushButton#main {{ background: {RED}; color: #FFFFFF; }}
    QPushButton#main {{ padding: 8px 18px; font-weight: 600; }}
    QPushButton#main:hover {{ background: #B93325; border-color: transparent; }}
    QPushButton#main:focus, QPushButton:checked:focus {{ border-color: {c['text']}; }}
    QPushButton:disabled {{ color: {c['off']}; }}
    QPushButton:checked:disabled {{ color: #FFFFFF; }}
    """
