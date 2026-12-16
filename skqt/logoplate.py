"""The company logos drawn in a row (4.202.0, his ask 2026-12-16): one shared drawing for Stationkeeper's menu and
Graphics Review's Files panel. A logo made for the dark look (logo_01_dark.png) sits on the dark menu itself; every other
logo sits on a white plate, so any logo reads. One logo fills the width, up to ONE_HIGH pixels high, so a square logo
fills the space; two or three share the width, up to MANY_HIGH high. Only PySide6 and branding: Graphics Review loads it
too. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel
import branding

ONE_HIGH = 128          # one logo: a square logo shows 128 x 128 (it was 44 x 44)
MANY_HIGH = 64          # two or three logos side by side
GAP = 10
WHITE = "#FFFFFF"


def size(n, width):
    """(width, height) each logo may take, for n logos in a row width pixels wide."""
    if n <= 1:
        return width, ONE_HIGH
    return max(40, (width - GAP * (n - 1)) // n), MANY_HIGH


def fill(plate, row, paths, width, name="logoPlate", margin=""):
    """Empties row (plate's layout) and puts paths' logos in it, centred. The plate is white when every logo needs the
    white plate, clear when every logo is made for the dark look, and clear with a white box behind each logo that needs
    one when they are mixed. Returns the labels."""
    while row.count():
        it = row.takeAt(0)
        if it.widget() is not None:
            it.widget().setParent(None)
    pms = [(p, QPixmap(p)) for p in paths]
    pms = [(p, pm) for p, pm in pms if not pm.isNull()]
    darks = [branding.on_dark(p) for p, _ in pms]
    whole = bool(pms) and not any(darks)
    bg = WHITE if whole else "transparent"
    plate.setStyleSheet(f"QFrame#{name} {{ background: {bg}; border-radius: 10px; {margin} }} QLabel {{ background: transparent; }}")
    w_each, hgt = size(len(pms), width)
    labs = []
    row.addStretch(1)
    for (p, pm), dark in zip(pms, darks):
        lab = QLabel(); lab.setAlignment(Qt.AlignCenter)
        pad = 0 if whole or dark else 6
        lab.setPixmap(pm.scaled(w_each - 2 * pad, hgt - 2 * pad, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        if pad:
            lab.setStyleSheet(f"QLabel {{ background: {WHITE}; border-radius: 8px; padding: {pad}px; }}")
        lab.setToolTip("Your company")
        row.addWidget(lab); labs.append(lab)
    row.addStretch(1)
    return labs
