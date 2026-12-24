"""The top bar's word that a newer Global version is ready, and the panel under it (4.47.0; UX decisions 36 and 59; 4.336.0,
GM-3, his card 2026-12-23 18:24 MT: "Drop the name and badge, keep sharing").

With nothing newer to take the top bar says nothing: the number is in the window's title and on the pages of the Global
menu. When a newer one is ready the mark is on every page. A click opens one small panel: the version this PC is on, what
will change, in counts, before anything happens, that the person's work is not touched, and Use it now.

Connecting a PC is in Settings > Where Global comes from (connect_file, connect_folder). Rules only (No AI)."""
import os

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout

import datum as DT
import diag
import globalfolder as GF
from . import design as D


def state(w):
    return DT.state(w.config_dir, GF.folder())


def install(w):
    """Put the mark in the top bar, beside the mode, and keep it current whenever the window's title is."""
    w.datum_mark = D.Pill("", "accent", dot=True)
    w.datum_mark.setCursor(Qt.PointingHandCursor)
    w.datum_mark.setToolTip("Click to see what changes, and to use it")
    w.datum_mark.mousePressEvent = lambda _e: open_panel(w)
    try:
        lay = w.mode_chip.parentWidget().layout()
        lay.insertWidget(lay.indexOf(w.mode_chip) + 1, w.datum_mark, 0, Qt.AlignVCenter)
    except Exception:  # noqa: BLE001  a bar laid out another way still gets its mark
        diag.swallowed()
        w.statusBar().addPermanentWidget(w.datum_mark)
    orig = w.title

    def title():
        orig()
        refresh(w)
    w.title = title
    refresh(w)
    return w.datum_mark


def refresh(w):
    try:
        st = state(w)
        w.datum_mark.setText(DT.mark(st))
        w.datum_mark.setVisible(st["kind"] == DT.READY)
        return st
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def lines(w, st=None):
    """What the panel says: {"title", "says": [lines]}."""
    st = st or state(w)
    wc = DT.will_change(w.config_dir, GF.folder()) or {"words": ""}
    on = f"This PC is on {DT.NAME} {st['number']}." if st["number"] else f"This PC has no {DT.NAME} yet."
    return {"title": DT.mark(st) or DT.line(st), "says": [x for x in (on, wc["words"], DT.NOT_TOUCHED) if x]}


class Panel(QDialog):
    """One small panel under the mark. It closes when a click lands outside it."""

    def __init__(self, w):
        super().__init__(w, Qt.Popup)
        self.w = w
        self.setObjectName("datumPanel")
        v = QVBoxLayout(self); v.setContentsMargins(14, 12, 14, 12); v.setSpacing(D.SPACE["s"])
        self.said = lines(w)
        self.title = D.label(f"<b>{self.said['title']}</b>", None, wrap=False); v.addWidget(self.title)
        self.rows = []
        for s in self.said["says"]:
            lab = D.label(s, None); lab.setWordWrap(True)
            v.addWidget(lab); self.rows.append(lab)
        self.main = D.button("Use it now", "primary", lambda: self.take())
        v.addWidget(self.main, 0, Qt.AlignLeft)
        self.setMinimumWidth(320)

    def take(self):
        self.close()
        return take(self.w)


def open_panel(w):
    p = Panel(w)
    at = w.datum_mark.mapToGlobal(QPoint(0, w.datum_mark.height() + 4))
    p.move(at)
    p.show()
    w.datum_panel = p
    return p


def _settings(w):
    return w.settings_page


def connect_file(w, path=None):
    """Connect from a file...: a Global version from a file someone sent."""
    from . import globalview as GV
    said = GV.install(_settings(w), path)
    w.title()
    return said


def connect_folder(w, path=None):
    """Connect to a folder...: the folder Global is kept in; this PC stays current from it."""
    from . import globalview as GV
    got = GV.link(_settings(w), path)
    if got and os.path.isdir(got):
        GV.at_open(w)                       # a folder that already holds one: take it now, as the app does when it opens
    w.title()
    return got


def take(w):
    """Take the newer one that is ready."""
    from . import globalview as GV
    said = GV.use_now(_settings(w))
    w.title()
    return said


def started_label(host):
    """For the effort's details: which Global version it was started on. Hidden when that was never recorded."""
    said = DT.started(getattr(host, "ws", None))
    lab = D.label(said, "muted")
    lab.setVisible(bool(said))
    return lab


def ready_row(host):
    """For a readiness list (Make the setup): what this PC works from. Never blocks: nothing is restricted without one."""
    return (True, DT.line(state(host)), 0)
