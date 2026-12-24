"""Colours, fonts and controls from DESIGN.md."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication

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


def label_font(size: int) -> QFont:
    """The heavy condensed face on box labels. Each system has one; a shared one is still to be chosen."""
    if "Condensed ExtraBold" in QFontDatabase.styles("Futura"):
        f = QFontDatabase.font("Futura", "Condensed ExtraBold", 12)
    else:
        f = QFont(["Impact", "Haettenschweiler", QGuiApplication.font().family()])
        if not QFontDatabase.hasFamily("Impact"):
            f.setWeight(QFont.Weight.Black)
            f.setStretch(75)
    f.setPixelSize(size)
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
    QPushButton#main:disabled {{ background: {c['button']}; color: {c['off']}; }}
    QPushButton#filter {{ background: transparent; color: {c['second']}; padding: 4px 9px; }}
    QPushButton#filter:hover {{ color: {c['text']}; border-color: transparent; }}
    QPushButton#filter:checked {{ color: {c['text']}; font-weight: 600; }}
    QPushButton#filter:focus {{ border-color: {c['link']}; }}
    QLineEdit {{ background: {c['window']}; color: {c['text']}; border: 1px solid {c['off']}; border-radius: 3px;
                 padding: 6px 9px; selection-background-color: {RED}; selection-color: #FFFFFF; }}
    QLineEdit:focus {{ border: 2px solid {c['link']}; padding: 5px 8px; }}
    QRadioButton {{ color: {c['text']}; spacing: 9px; padding: 2px 0; background: transparent; }}
    QRadioButton::indicator {{ width: 14px; height: 14px; border-radius: 8px; border: 1px solid {c['off']}; background: {c['window']}; }}
    QRadioButton::indicator:checked {{ width: 6px; height: 6px; border: 5px solid {RED}; background: #FFFFFF; }}
    QRadioButton::indicator:focus {{ border-color: {c['link']}; }}
    QSlider {{ background: transparent; min-height: 22px; }}
    QSlider::groove:horizontal {{ height: 4px; border-radius: 2px; background: {c['line']}; }}
    QSlider::sub-page:horizontal {{ height: 4px; border-radius: 2px; background: {RED}; }}
    QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -7px 0; border-radius: 9px;
                                  background: #FFFFFF; border: 1px solid {c['off']}; }}
    QSlider::handle:horizontal:focus {{ width: 14px; height: 14px; border: 2px solid {c['link']}; }}
    QPlainTextEdit {{ background: {c['window']}; color: {c['text']}; border: 1px solid {c['off']}; border-radius: 3px;
                      padding: 6px; selection-background-color: {RED}; selection-color: #FFFFFF; }}
    QPlainTextEdit:focus {{ border: 2px solid {c['link']}; padding: 5px; }}
    QWidget#side {{ background: {c['side']}; }}
    QLabel#sideword {{ color: {c['text']}; }}
    QDialog {{ background: {c['window']}; }}
    QScrollArea, QWidget#shelf, QWidget#form {{ background: {c['window']}; border: none; }}
    QFrame#drop {{ background: {c['window']}; border: 2px solid {c['line']}; border-radius: 3px; }}
    QFrame#drop[over="true"] {{ border-color: {RED}; }}
    """
