"""A switch: a few words side by side, one of them on (4.326.0; out of standcard.py). The board's By Job and By Document,
its Mine and Everyone, and Schedule's Calendar, Tasks and Meetings."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QWidget

from . import design as D


def switch(parent, choices, now, pick):
    """choices [(key, words)], the one on now, and pick(key) when one is pressed -> ({key: button}, the widget)."""
    out, seg = {}, QWidget()
    grp = QButtonGroup(parent)
    h = QHBoxLayout(seg); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(0)
    for k, words in choices:
        b = QPushButton(words); b.setCheckable(True); b.setObjectName("standView"); b.setCursor(Qt.PointingHandCursor); b.setChecked(k == now)
        D.themed(b, lambda t: f"QPushButton#standView{{border:1px solid {t['border_strong']};padding:3px 12px;background:{t['surface']};color:{t['text']};border-radius:0}}"
                              f"QPushButton#standView:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}"
                              f"QPushButton#standView:focus{{border:2px solid {t['accent']}}}")
        b.clicked.connect(lambda _c=False, k_=k: pick(k_)); grp.addButton(b); h.addWidget(b); out[k] = b
    return out, seg
