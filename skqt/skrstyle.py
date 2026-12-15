"""Stationkeeper Review's look (GR1): Stationkeeper's colors, type and control style (skqt.design's tokens and style
sheet) without the parts of design.apply that read Stationkeeper's settings or the engine, so the slim program stays
slim. Light or dark follows Windows; SK_THEME (tests) wins."""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QPushButton

from . import design as D


def apply(app):
    app.setStyle("Fusion")
    want = os.environ.get("SK_THEME", "").lower()
    try:
        dark = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:                                  # noqa: BLE001  an older Windows: light
        dark = False
    if want in ("light", "dark"):
        dark = want == "dark"
    t = D.DARK if dark else D.LIGHT
    D._current.update(t=t, dark=dark)
    pal = QPalette()
    for role, key in ((QPalette.Window, "bg"), (QPalette.WindowText, "text"), (QPalette.Base, "surface"),
                      (QPalette.AlternateBase, "surface2"), (QPalette.Text, "text"), (QPalette.Button, "surface"),
                      (QPalette.ButtonText, "text"), (QPalette.Highlight, "accent"), (QPalette.HighlightedText, "accent_fg"),
                      (QPalette.ToolTipBase, "surface"), (QPalette.ToolTipText, "text"), (QPalette.PlaceholderText, "faint"),
                      (QPalette.Mid, "border")):
        pal.setColor(role, QColor(t[key]))
    app.setPalette(pal)
    app.setFont(QFont(D.UI_FONT, D.TYPE["body"]))
    app.setStyleSheet(D.qss(t))
    return dark


def color(name):
    return D._current["t"][name]


def button(text, fn=None, tip="", kind=None):
    b = QPushButton(text)
    if kind:
        b.setProperty("kind", kind)
    if fn:
        b.clicked.connect(fn)
    if tip:
        b.setToolTip(tip)
    return b
