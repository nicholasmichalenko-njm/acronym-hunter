"""Whose Jobs (4.307.0, BD-D; claude/stationkeeper-where-things-stand-direction.md; his card 2026-12-22 "Role first, then assign by name"):
where the proposal manager gives a job of the effort, or one document of it, to a person. With nobody named, a job belongs to
the roles that open its tool. A pick is kept at once (jobpeople.py). Nothing leaves the PC.

Dialog(host): picks {the board's key: its picker}, open_job(job): a row for each of its documents."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

import diag
import jobpeople as JP
import roleaccess as RA
import standboard as SB
from . import design as D
from .standcard import Line
from .titlecase import keep, tc

TITLE = "Whose Jobs"
SAYS = "With nobody named, a job belongs to the roles that open its tool. Name a person to give it to them."
SAME, NOBODY = "Same as the job", "By role: "


def may_give(host):
    return host.profile()[0] in (RA.PM, RA.ADMIN)


def people(host):
    """The effort's people first, then the author list's names for it."""
    out = []
    try:
        import effortrec as ER
        import effortstate as ES
        out = ES.people_of(ER.Record(host.ws.root), host.review.M if host.review is not None else None)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    have = {n.casefold() for n in out}
    return out + [n for n in host.people() if n.casefold() not in have]


class Dialog(QDialog):
    def __init__(self, host):
        super().__init__(host)
        self.host, self.picks, self.opened, self.changed = host, {}, set(), False
        self.names = people(host)
        self.setWindowTitle(TITLE); self.setMinimumWidth(620); self.resize(660, 560)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["m"])
        v.addWidget(D.label(SAYS if self.names else SAYS + " Add the effort's people in Effort settings first.", "muted"))
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); v.addWidget(self.scroll, 1)
        row = QHBoxLayout(); row.addStretch(1); row.addWidget(D.button("Done", "primary", self.accept)); v.addLayout(row)
        g = JP.given(host.ws)
        self.opened = {k.split("|", 1)[0] for k in g if "|" in k}
        self.draw()

    def draw(self):
        g, self.picks = JP.given(self.host.ws), {}
        body = QWidget(); grid = QGridLayout(body); grid.setContentsMargins(0, 0, D.SPACE["s"], 0)
        grid.setHorizontalSpacing(D.SPACE["m"]); grid.setVerticalSpacing(D.SPACE["s"]); grid.setColumnStretch(0, 1)
        n = 0
        for r in (self.host.board or {}).get("jobs") or []:
            on = r["key"] in self.opened
            self._row(grid, n, r, D.label(tc(r["name"]), "label"), g); n += 1
            if r["kids"]:
                b = D.button("Hide documents" if on else "By document", "ghost", lambda k=r["key"]: self.open_job(k, not k in self.opened))
                b.setAccessibleName(f"{r['name']}: {b.text()}"); grid.addWidget(b, n - 1, 2)
            for k in r["kids"] if on else ():
                lab = Line(k["name"], "text"); lab.setContentsMargins(D.SPACE["l"], 0, 0, 0)
                self._row(grid, n, k, lab, g); n += 1
        grid.setRowStretch(n, 1)
        self.scroll.setWidget(body)

    def _row(self, grid, n, r, lab, g):
        key = r["key"]
        box = QComboBox(); keep(box); box.setFixedWidth(260); box.setAccessibleName(f"Who has {r['name']}")
        box.addItem(SAME if "|" in key else NOBODY + (", ".join(RA.roles_for(SB.PAGE[key])) or "everyone"), "")
        now = JP.own(g, key)
        for name in self.names + ([now] if now and now not in self.names else []):
            box.addItem(name, name)
        box.setCurrentIndex(max(0, box.findData(now)))
        box.setToolTip(box.itemText(0) if not now else now)
        box.setFocusPolicy(Qt.StrongFocus); box.wheelEvent = lambda e: e.ignore()     # scrolling the list never changes a name
        box.activated.connect(lambda _i, k=key, b=box: self.give(k, b.currentData()))
        grid.addWidget(lab, n, 0); grid.addWidget(box, n, 1); self.picks[key] = box

    def give(self, key, name):
        JP.give(self.host.ws, key, name)
        diag.activity("job_given")
        self.changed = True

    def open_job(self, job, on=True):
        (self.opened.add if on else self.opened.discard)(job)
        self.draw()


def ask(host):
    if host.ws is None or not may_give(host):
        return False
    dlg = Dialog(host); dlg.exec()
    return dlg.changed
