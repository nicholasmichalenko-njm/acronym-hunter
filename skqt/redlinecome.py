"""Bringing a returned copy into Redlining, and comparing two versions (4.354.0, RL-B, open item 275; his decision of
2026-11-25 14:21, section 5 of claude/stationkeeper-redlining-in-the-app-direction-2026-11-25.md).

ask           one question, "Is this an update or a replacement?", with one line under each answer
ComparePane   two versions beside each other: New, Changed, No longer there, Unchanged; a click opens the page there
Rules only (No AI); nothing leaves the PC."""
import html, os

from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QTextDocument
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QStyle,
                               QStyledItemDelegate, QTableWidget, QTableWidgetItem, QVBoxLayout)

import redlineversions as RV
from counted import s as _pl
from . import design as D
from .redlinelist import NAME, _cut
from .titlecase import keep

COLS = ("What", "Place", "", "")


def summary(rows):
    n = RV.counts(rows)
    got = [f"{n[k]} {w}" for k, w in ((RV.NEW, "new"), (RV.CHANGED, "changed"), (RV.GONE, "no longer there"), (RV.SAME, "unchanged")) if n[k]]
    return ", ".join(got) or "No redlines"


class Ask(QDialog):
    """how: "update", "replacement" or "" when he closed it; of: the version it replaces."""
    def __init__(self, parent, file, name, have, line, notes=()):
        super().__init__(parent)
        self.how, self.of = "", have[-1]["n"]
        self.setWindowTitle("Returned Copy"); self.setMinimumWidth(560)
        v = QVBoxLayout(self); v.setContentsMargins(*[D.SPACE["l"]] * 4); v.setSpacing(D.SPACE["m"])
        v.addWidget(keep(D.label("Is this an update or a replacement?", "title")))
        t = D.label(f"{file}, against Version {have[-1]['n']} of {name}: {line}.", "muted"); t.setWordWrap(True); v.addWidget(t)
        for n in notes:
            x = D.label(n, "muted"); x.setWordWrap(True); v.addWidget(x)
        g = QGridLayout(); g.setHorizontalSpacing(D.SPACE["m"]); g.setVerticalSpacing(D.SPACE["m"]); g.setColumnStretch(1, 1); v.addLayout(g)
        last, nxt = have[-1]["n"], have[-1]["n"] + 1
        self.b_update = D.button("Update", None, lambda: self._take("update"), "")
        self.b_replace = D.button("Replacement", None, lambda: self._take("replacement"), "")
        self.l_update = D.label(f"Update to Version {last}. It becomes Version {nxt}.")
        self.l_replace = D.label("")
        for i, (b, text) in enumerate(((self.b_update, self.l_update), (self.b_replace, self.l_replace))):
            b.setAutoDefault(False); text.setWordWrap(True)
            g.addWidget(b, i, 0); g.addWidget(text, i, 1)
        live = [x["n"] for x in reversed(have) if not x["replaced"]]
        self.which = QComboBox(); self.which.setAccessibleName("The version it replaces")
        for n in live:
            self.which.addItem(f"Version {n}" + (" (current)" if n == last else ""), n)
        self.which.currentIndexChanged.connect(self._which)
        g.addWidget(self.which, 2, 1, Qt.AlignLeft); self.which.setVisible(len(live) > 1)
        self._which()
        h = QHBoxLayout(); h.addStretch(1); self.b_no = D.button("Cancel", None, self.reject, ""); self.b_no.setAutoDefault(False); h.addWidget(self.b_no); v.addLayout(h)

    def _which(self, *_a):
        self.of = self.which.currentData() or self.of
        self.l_replace.setText(f"Replaces Version {self.of}. Version {self.of} is kept, under Replaced.")

    def _take(self, how):
        self.how = how
        if how == "update":
            self.of = None
        self.accept()


class _Cell(QStyledItemDelegate):
    def doc(self, i, wide):
        t = D.tokens()
        m = i.data(Qt.UserRole)
        esc = lambda x: html.escape(_cut(x))   # noqa: E731
        if not isinstance(m, dict):
            body = f"<b>{esc(i.data() or '')}</b>" if i.column() == 0 else esc(i.data() or "")
        elif m["kind"] == "Comment":
            body = f"<span style='color:{t['muted']}'>Comment:</span> {esc(m['note'])}"
        else:
            body = (f"<span style='color:{t['crit']};text-decoration:line-through'>{esc(m['words'])}</span> " if m["words"] else "") + \
                   (f"<span style='color:{t['crit']};text-decoration:underline'>{esc(m['new'])}</span>" if m["new"] else "")
        d = QTextDocument(); d.setDefaultFont(self.parent().font()); d.setDocumentMargin(6)
        d.setHtml(f"<div style='color:{t['text']}'>{body}</div>"); d.setTextWidth(max(40, wide))
        return d

    def paint(self, p, opt, i):
        t = D.tokens()
        p.save(); p.setClipRect(opt.rect)
        p.fillRect(opt.rect, QColor(t["accent_soft"] if opt.state & QStyle.State_Selected else t["surface"]))
        p.translate(opt.rect.topLeft())
        self.doc(i, opt.rect.width()).drawContents(p, QRectF(0, 0, opt.rect.width(), opt.rect.height()))
        p.restore()

    def sizeHint(self, _opt, i):
        w = self.parent().columnWidth(i.column())
        return QSize(w, int(self.doc(i, w).size().height()))


def words(m):
    return "" if m is None else f"Comment: {m['note']}" if m["kind"] == "Comment" else f"{NAME[m['kind']]}: {' to '.join(x for x in (_cut(m['words']), _cut(m['new'])) if x)}"


class ComparePane(QFrame):
    left = Signal()                               # back to the page
    chosen = Signal(int, int)                     # two versions
    went = Signal(str)                            # a redline of the current version

    def __init__(self):
        super().__init__()
        self.setProperty("card", "true")
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["m"], D.SPACE["m"], D.SPACE["m"], 1); v.setSpacing(D.SPACE["m"])
        h = QHBoxLayout(); h.setSpacing(D.SPACE["s"]); v.addLayout(h)
        self.a, self.b = QComboBox(), QComboBox()
        self.a.setAccessibleName("The version before"); self.b.setAccessibleName("The version to compare with it")
        h.addWidget(D.label("Compare")); h.addWidget(self.a); h.addWidget(D.label("with")); h.addWidget(self.b)
        self.count = D.label("", "muted"); h.addWidget(self.count, 1)
        self.b_page = D.button("Back to the Page", None, self.left.emit, ""); h.addWidget(self.b_page)
        for c in (self.a, self.b):
            c.activated.connect(lambda _i: self.chosen.emit(self.a.currentData(), self.b.currentData()))
        t = self.table = QTableWidget(0, 4); v.addWidget(t, 1)
        t.setItemDelegate(_Cell(t)); t.setFrameShape(QFrame.NoFrame); t.verticalHeader().setVisible(False)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel); t.setAccessibleName("The redlines of two versions, compared. Enter opens one on the page.")
        hh = t.horizontalHeader(); hh.setSectionResizeMode(QHeaderView.Stretch)
        for c, w in ((0, 140), (1, 220)):
            hh.setSectionResizeMode(c, QHeaderView.Fixed); t.setColumnWidth(c, w)
        t.cellActivated.connect(lambda r, _c: self._go(r)); t.cellDoubleClicked.connect(lambda r, _c: self._go(r))
        self.rows = []

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QTimer.singleShot(0, self.table.resizeRowsToContents)

    def _go(self, r):
        m = self.rows[r]["b"]
        if m is not None and m.get("id"):
            self.went.emit(m["id"])

    def show_rows(self, have, a, b, rows, place):
        for c, n in ((self.a, a), (self.b, b)):
            c.clear()
            for v in reversed(have):
                c.addItem(RV.said(v) + (", replaced" if v["replaced"] else ""), v["n"])
            c.setCurrentIndex(c.findData(n))
        self.rows = sorted(rows, key=lambda x: RV.ORDER.index(x["what"]))       # each kind together, in page order
        self.count.setText(summary(rows))
        t = self.table
        t.setHorizontalHeaderLabels(["What", "Place", f"Version {a}", f"Version {b}"])
        t.setRowCount(len(self.rows))
        for r, x in enumerate(self.rows):
            for c, val in enumerate((x["what"], place(x["b"] or x["a"]), x["a"], x["b"])):
                it = QTableWidgetItem(val if c < 2 else words(val))
                if c >= 2 and val is not None:
                    it.setData(Qt.UserRole, val)
                t.setItem(r, c, it)
        t.resizeRowsToContents()


def ask(host, file, name, have, rows, back):
    n, k = len(back["edits"]), len(back["lost"])
    notes = []
    if n:
        notes.append(f"{n} edit{_pl(n)} {_pl(n, 'were', 'was')} made without marking {_pl(n, 'them', 'it')}. {_pl(n, 'They are', 'It is')} listed after this and not taken in.")
    if k:
        notes.append(f"{k} redline{_pl(k)} {_pl(k, 'are', 'is')} on words that are not in the customer's document, and {_pl(k, 'are', 'is')} listed after this.")
    d = Ask(host, file, name, have, summary(rows), notes)
    if not os.environ.get("AH_TEST"):
        d.exec()
    return d
