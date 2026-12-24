"""Page Numbers (4.349.0, XP-2 and XP-4 of claude/stationkeeper-cross-references-direction.md, "The Cross-references window
and page numbering"; his words of 2026-12-24: "tooling that is flexible enough to allow this customization in the app and
to preview it and to support multiple paginations in a doc and to preview and enforce this"). Part of Formatting: opened by
Page Numbers beside Page Layout, on a Global set or on the open effort's own.

  How the volume will read     sample pages, each with its number, as he picks
  the parts                    one row each with a real example (None, i, 4-39, A-1); Add a Part; Check a Draft
  the part picked              its name, where it starts, how its pages count, the section number in front, the mark
                               between, where it starts again, the words before it
  How the contents will read   the same numbers in the table of contents

Check a Draft takes the page's place: each section of a draft, what it should read and reads, and why; Fix Page Numbers in
a Copy. The rules are pagenums.py's and pagecheck.py's. Every pick is saved at once. Rules only (No AI); nothing leaves
the PC."""
import os
import sys

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

import bgwork
import diag
import effortset as ES
import pagecheck as PC
import pagenums as PG
import prodcopy as PCY
import prodrules as PRL
from . import design as D, docpicker, setvaluesview as SVV
from .commandbar import CommandBar
from .titlecase import keep

MOST = 6                                                  # parts a person can add up to (his mockup)
KEPT = "Saved. Update Field Codes in Word and a new template use it."


class Pick(QComboBox):
    """A dropdown the wheel scrolls past: a pick here is saved at once."""

    def __init__(self, name, fn):
        super().__init__()
        self.setAccessibleName(name); self.setFocusPolicy(Qt.StrongFocus); self.setMinimumWidth(240)
        self.activated.connect(lambda _i: fn(self.currentData()))

    def wheelEvent(self, e):
        e.ignore()

    def show(self, rows, value):
        self.blockSignals(True); self.clear()
        for k, words in rows:
            self.addItem(words, k)
        i = self.findData(value)
        if i < 0:                                         # a value the list does not offer (set on Page Layout) stays as it is
            self.addItem(str(value), value); i = self.count() - 1
        self.setCurrentIndex(i); self.blockSignals(False)


class Strip(QWidget):
    """The sample pages in a row: the heading at the top of a page that has one, its number at the foot."""
    W, H, GAP = 104, 134, 12

    def __init__(self):
        super().__init__()
        self.pages, self.sel = [], ""
        self.setFixedHeight(self.H + 8); self.setAccessibleName("Sample pages with their numbers")

    def show_pages(self, pages, sel):
        self.pages, self.sel = pages, sel
        self.setMinimumWidth(len(pages) * (self.W + self.GAP) + 4)
        self.setAccessibleDescription(", ".join(p["number"] or "no number" for p in pages))
        self.updateGeometry(); self.update()

    def sizeHint(self):
        return QSize(self.minimumWidth(), self.H + 8)

    def paintEvent(self, _e):
        t, p = D.tokens(), QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for i, g in enumerate(self.pages):
            r = QRectF(2 + i * (self.W + self.GAP), 3, self.W, self.H)
            mine = g["part"] == self.sel
            p.setPen(QColor(t["accent"] if mine else t["border_strong"])); p.setBrush(QColor(t["surface"])); p.drawRect(r)
            f = QFont(self.font()); f.setPointSizeF(8); f.setBold(True); p.setFont(f); p.setPen(QColor(t["text"]))
            if g["heading"]:
                p.drawText(r.adjusted(9, 9, -9, -80), Qt.TextWordWrap, g["heading"])
            p.setPen(Qt.NoPen); p.setBrush(QColor(t["border"]))
            for k in range(4):
                p.drawRect(QRectF(r.x() + 9, r.y() + 60 + k * 9, (self.W - 18) * (0.6 if k == 3 else 1), 2))
            p.setPen(QColor(t["accent"] if mine else t["muted"])); f.setBold(mine); f.setPointSizeF(9); p.setFont(f)
            p.drawText(QRectF(r.x() + 4, r.bottom() - 22, self.W - 8, 16), Qt.AlignCenter,
                       p.fontMetrics().elidedText(g["number"], Qt.ElideMiddle, self.W - 8))
        p.end()


class PartRow(QPushButton):
    """A part in the list: its name, where it starts, and its example."""

    def __init__(self, r, fn):
        super().__init__()
        self.key = r["key"]
        self.setObjectName("partrow"); self.setCheckable(True); self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(f"{r['name']}, starts at {r['starts_words']}, example {r['example']}")
        D.themed(self, lambda t: f"QPushButton#partrow{{text-align:left;border:1px solid {t['border']};border-radius:6px;background:{t['surface']};padding:0;min-height:54px}}"
                                 f"QPushButton#partrow:checked{{border-color:{t['accent']};background:{t['accent_soft']}}}"
                                 f"QPushButton#partrow:focus{{border:2px solid {t['accent']}}}")
        h = QHBoxLayout(self); h.setContentsMargins(12, 6, 12, 6)
        v = QVBoxLayout(); v.setSpacing(0); h.addLayout(v, 1)
        self.name, self.where, self.num = D.label(r["name"], None, wrap=False), D.label(f"Starts at {r['starts_words']}", "muted", wrap=False), keep(D.label(r["example"], "title", wrap=False))
        for x in (self.name, self.where, self.num):
            x.setAttribute(Qt.WA_TransparentForMouseEvents)
        v.addWidget(self.name); v.addWidget(self.where); h.addWidget(self.num)
        self.clicked.connect(lambda _c=False: fn(r["key"]))


def _empty(lay):
    while lay.count():
        w = lay.takeAt(0).widget()
        if w is not None:
            w.hide(); w.deleteLater()                     # later: a row is often emptied by its own click


class PageNumbersPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host, self.std, self.own, self.sel, self.path = host, None, False, "body", ""
        self._work, self._result, self._for = None, None, None
        outer = QVBoxLayout(self); outer.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        self.stack = QStackedWidget(); outer.addWidget(self.stack)
        self.stack.addWidget(self._shape()); self.stack.addWidget(self._check())
        self.timer = QTimer(self, interval=200, timeout=self.tick)

    def std_actions(self):
        return {"excel": False}

    # ------------------------------------------------------------------ the numbering
    def _shape(self):
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame)
        inner = QWidget(); sc.setWidget(inner)
        v = QVBoxLayout(inner); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        self.bar = CommandBar(); v.addWidget(self.bar)
        self.b_add = self.bar.add("Add a Part", lambda: self.add_part(), "Pages with numbers of their own, such as cost notes")
        self.b_out = self.bar.add("Take Out This Part", lambda: self.take_out(), "A part you added. The volume's own parts stay.")
        self.b_reset = self.bar.add("Undo This Effort's Changes", lambda: self.reset(), "Its page numbers go back to what it started with from its Global set")
        self.b_check = self.bar.primary("Check a Draft", lambda: self.pick_draft(), "What each section of a Word draft should read and reads. The draft is only read.")
        v.addWidget(D.label("How the volume will read", "title", wrap=False))
        self.strip_sc = QScrollArea(); self.strip_sc.setFrameShape(QFrame.NoFrame); self.strip_sc.setWidgetResizable(True)
        self.strip_sc.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.strip_sc.setFixedHeight(Strip.H + 26)
        self.strip = Strip(); self.strip_sc.setWidget(self.strip); v.addWidget(self.strip_sc)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["l"]); v.addLayout(row)
        left = QWidget(); self.parts = QVBoxLayout(left); self.parts.setContentsMargins(0, 0, 0, 0); self.parts.setSpacing(D.SPACE["s"])
        row.addWidget(left, 2, Qt.AlignTop)
        self.card = D.Card("Part"); row.addWidget(self.card, 3, Qt.AlignTop)
        g = QGridLayout(); g.setHorizontalSpacing(D.SPACE["m"]); g.setVerticalSpacing(D.SPACE["s"]); g.setColumnStretch(1, 1); self.card.body.addLayout(g)
        self.f, self.lab = {}, {}

        def add(key, words, w):
            i = g.rowCount()
            if words:
                self.lab[key] = D.label(words, None, wrap=False); self.lab[key].setBuddy(w); g.addWidget(self.lab[key], i, 0)
                g.addWidget(w, i, 1, Qt.AlignLeft)
            else:
                g.addWidget(w, i, 1)
            self.f[key] = w
        for key, words in (("name", "Name"), ("starts", "Starts at"), ("fmt", "Page counts as")):
            add(key, words, self._line(key, words) if key == "name" else Pick(words, lambda v_, k=key: self.change(k, v_)))
        sec = QCheckBox("Put the section number in front"); sec.clicked.connect(lambda on: self.change("section", bool(on))); add("section", "", sec)
        add("look", "Sections are numbered", Pick("Sections are numbered", lambda v_: self.change("look", v_)))
        add("look_note", "", D.label("This is the heading's own numbering, so the headings change with it.", "muted"))
        add("separator", "Between them", Pick("Between them", lambda v_: self.change("separator", v_)))
        add("restart", "Starts again at 1", Pick("Starts again at 1", lambda v_: self.change("restart", v_)))
        add("before", "Words before it in the footer", self._line("before", "Words before it in the footer"))
        self.note = D.label("", "muted"); add("note", "", self.note)
        self.said = D.label("", "muted"); self.card.add(self.said)
        v.addWidget(D.label("How the contents will read", "title", wrap=False))
        box = QFrame(); box.setMaximumWidth(620); self.toc = QGridLayout(box); self.toc.setContentsMargins(0, 0, 0, 0); self.toc.setColumnStretch(1, 1)
        v.addWidget(box); v.addStretch(1)
        return sc

    def _line(self, key, words):
        e = QLineEdit(); e.setAccessibleName(words); e.setMinimumWidth(240)
        e.editingFinished.connect(lambda: self.change(key, e.text()) if e.isModified() else None)
        return e

    def place(self):
        return SVV.place(self.host)

    def refresh(self):
        try:
            pl = self.place()
            here = (pl.ws.root if pl.ws is not None else "", ES.set_here() if pl.ws is None else "")
            if here != self._for:                         # another set or effort: nothing of the last one stays
                self._for, self.path, self.sel = here, "", "body"
                self.said.setText(""); self.stack.setCurrentIndex(0)
            self.std, self.own = PG.load(pl)
            self.fill()
        except Exception:  # noqa: BLE001
            diag.swallowed()

    def row(self):
        rows = PG.parts(self.std)
        return next((r for r in rows if r["key"] == self.sel), rows[0] if rows else None)

    def fill(self):
        rows = PG.parts(self.std)
        if not rows:
            return
        if self.sel not in {r["key"] for r in rows}:
            self.sel = next((r["key"] for r in rows if r["section"]), rows[0]["key"])
        self.strip.show_pages(PG.pages(self.std), self.sel)
        _empty(self.parts); self.part_rows = {}
        for r in rows:
            b = self.part_rows[r["key"]] = PartRow(r, self.pick); b.setChecked(r["key"] == self.sel); self.parts.addWidget(b)
        self.b_add.setEnabled(len(rows) < MOST)
        self.fill_part()
        _empty(self.toc)
        for i, (h, n) in enumerate(PG.contents(self.std)):
            dots = QFrame(); dots.setFixedHeight(1); D.themed(dots, lambda t: f"background:{t['border']}")
            self.toc.addWidget(D.label(h, None, wrap=False), i, 0); self.toc.addWidget(dots, i, 1); self.toc.addWidget(D.label(n, None, wrap=False), i, 2)

    def fill_part(self):
        r, f = self.row(), self.f
        self.card.title.setText(r["name"])
        for k in ("name", "before"):
            f[k].setText(r[k]); f[k].setModified(False)
        f["starts"].show(PG.starts_choices(self.std, r["key"]), r["starts"]); f["starts"].setEnabled(r["starts"] not in ("first", "last"))
        f["fmt"].show(PG.COUNTS, r["fmt"]); f["section"].setChecked(r["section"]); f["look"].show(PG.LOOKS, r["look"])
        f["separator"].show(PG.MARKS, r["separator"]); f["restart"].show(PG.AGAIN, r["restart"])
        n, s = bool(r["fmt"]), bool(r["fmt"] and r["section"])
        for k, on in {"section": n, "look": s, "look_note": s, "separator": s, "restart": n, "before": n and r["before_ok"], "note": bool(r["note"])}.items():
            f[k].setVisible(on)
            if k in self.lab:
                self.lab[k].setVisible(on)
        self.note.setText(r["note"])
        self.b_out.setVisible(r["own"]); self.b_reset.setVisible(self.own)

    def pick(self, key):
        self.sel = key; self.said.setText(""); self.fill()
        self.part_rows[key].setFocus()

    def change(self, what, v):
        """One thing about the part picked, saved at once."""
        why = PG.change(self.std, self.row()["key"], what, v)
        if why:
            self.said.setText(why); self.fill_part()
            return False
        return self.keep(KEPT)

    def keep(self, said):
        try:
            PG.save(self.place(), self.std)
        except OSError as e:
            self.said.setText(f"Not saved: {e.strerror or type(e).__name__}. Close the workbook in Excel and pick it again.")
            return False
        diag.activity("page_numbers_changed")
        self.std, self.own = PG.load(self.place())
        self.said.setText(said); self.fill()
        return True

    def add_part(self):
        self.sel = PG.add_part(self.std, self.sel)
        if self.keep("Added. Name it and pick where it starts."):
            self.f["name"].setFocus(); self.f["name"].selectAll()

    def take_out(self):
        name = self.row()["name"]
        if PG.remove_part(self.std, self.sel):
            self.sel = "body"; self.keep(f"{name} is taken out.")

    def reset(self):
        PG.reset(self.place()); self.refresh(); self.said.setText("Back to the page numbers this effort started with.")

    # ------------------------------------------------------------------ a draft against it
    def _check(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        self.check_bar = CommandBar(); v.addWidget(self.check_bar)
        self.b_back = self.check_bar.add("Back to Page Numbers", lambda: self.stack.setCurrentIndex(0))
        self.b_open = self.check_bar.add("Open the Copy", lambda: self.open_copy(), "The fixed copy, in Word")
        self.b_fix = self.check_bar.primary("Fix Page Numbers in a Copy", lambda: self.fix(), "A dated copy with its page numbers put right. The draft is not changed.")
        self.check_name = keep(D.label("", "title")); v.addWidget(self.check_name)
        self.check_said = D.label("", "muted"); v.addWidget(self.check_said)
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame); inner = QWidget(); sc.setWidget(inner)
        iv = QVBoxLayout(inner); iv.setContentsMargins(0, 0, 0, 0); iv.setSpacing(D.SPACE["s"])
        self.checks = QVBoxLayout(); self.checks.setSpacing(D.SPACE["s"]); iv.addLayout(self.checks); iv.addStretch(1)
        v.addWidget(sc, 1)
        self.copy = ""
        return w

    def pick_draft(self, path=None):
        if path is None and self.place().ws is not None:
            rows = [r for r in docpicker.rows_for(self.host, "fixcopy") if r.path.lower().endswith((".docx", ".docm"))]
            got = docpicker.choose(self, "fixcopy", many=False, go="Check", rows=rows)
            if not got:
                return False
            path = got[0].path
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "A Word draft to check (it is only read)", os.path.expanduser("~"), "Word (*.docx *.docm)")
        if not path:
            return False
        self.path, self.copy = path, ""
        self.stack.setCurrentIndex(1); self.check_name.setText(os.path.basename(path))
        std = self.check_std(path)
        return self._start("Reading the draft...", lambda: ("rows", PC.rows(path, std)))

    def check_std(self, path):
        """What the draft is held to: the set in view, or the effort's own with the draft's volume."""
        pl = self.place()
        if pl.ws is not None:
            return self.host.fixcopy_page.std_for(path)
        with pl.here():
            return PRL.load(pl.config_dir)["company"]

    def _start(self, words, fn):
        if self._work is not None and self._work.is_alive():
            return False
        _empty(self.checks); self.check_said.setText(words)
        for b in (self.b_fix, self.b_open):
            b.setVisible(False)
        self._result = None

        def run():
            try:
                self._result = fn()
            except (PCY.Busy, PCY.NotAllowed) as e:
                self._result = ("error", f"Not copied: {e}")
            except Exception as e:  # noqa: BLE001
                diag.swallowed()
                self._result = ("error", f"The draft could not be read ({type(e).__name__}). It was not changed.")
        self._work = bgwork.start(run, "stationkeeper-pagenumbers")
        self.timer.start()
        return True

    def tick(self):
        if self._work is not None and self._work.is_alive():
            return None
        bgwork.settle(); self.timer.stop()
        res, self._result = self._result, None
        if res is None:
            return None
        if res[0] == "rows":
            bad = sum(1 for r in res[1] if not r["ok"])
            self.show_rows(res[1], f"{bad} section{'s' if bad != 1 else ''} to look at." if bad else "Every section reads as it should.")
            self.b_fix.setVisible(any(r["fix"] and not r["ok"] for r in res[1]))
            diag.activity("page_numbers_checked", n=len(res[1]), rows=bad)
        elif res[0] == "fixed":
            job, rows, worded = res[1:]
            self.copy = job.copy
            no = [s["refused"] for s in job.steps if s.get("refused") and s.get("key") != "word_update"]
            self.check_name.setText(os.path.basename(job.copy))
            self.show_rows(rows, "Fixed in a copy. The draft is not changed." + ("" if worded else " In Word, run Update Field Codes so the contents read the new numbers.")
                           + (f" Not done: {' '.join(no)}" if no else "") + f" The copy is in {os.path.dirname(job.copy)}.")
            self.b_open.setVisible(True)
            diag.activity("page_numbers_fixed", n=len(rows))
        else:
            self.check_said.setText(res[1])
        return res[0]

    def show_rows(self, rows, said):
        _empty(self.checks); self.check_said.setText(said); self.check_rows = rows
        for r in rows:
            c = QFrame(); c.setObjectName("pagerow")
            D.themed(c, lambda t, ok=r["ok"]: f"QFrame#pagerow{{background:{t['surface']};border:1px solid {t['border']};border-left:4px solid {t['ok'] if ok else t['warn']};border-radius:4px}}")
            g = QGridLayout(c); g.setContentsMargins(12, 8, 12, 8); g.setColumnStretch(1, 1); g.setHorizontalSpacing(D.SPACE["l"])
            n = D.label(r["name"]); n.setFixedWidth(260); f = n.font(); f.setBold(True); n.setFont(f)
            g.addWidget(n, 0, 0, 2, 1, Qt.AlignTop); g.addWidget(D.label(r["says"]), 0, 1); g.addWidget(D.label(r["why"], "muted"), 1, 1)
            self.checks.addWidget(c)

    def fix(self, word=None, open_list=PCY._ASK):
        if not self.path:
            return False
        path, std, fx = self.path, self.check_std(self.path), self.host.fixcopy_page
        folder, parts = fx.effort_folder(), fx.locked_parts(path) if self.place().ws is not None else None
        if word is None and sys.platform.startswith("win") and not os.environ.get("AH_TEST"):
            import prodword
            word = prodword.update_fields

        def go():
            job, rows = PC.put_right(path, folder, std, word=word, open_list=open_list, parts=parts)
            return "fixed", job, rows, any(s.get("key") == "word_update" and s.get("changed") for s in job.steps)
        return self._start("Making the copy and putting its page numbers right...", go)

    def open_copy(self):
        return __import__("skqt.teamlibview", fromlist=["x"])._open(self.copy) if self.copy else False
