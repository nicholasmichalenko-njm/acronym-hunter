"""Suggest Meanings: the review list (4.351.0, SM-A, open item 273; acrpropose.py says what is proposed and why). His words,
2026-12-24 15:35 MT: "take a stab at defining for the user and still allow the finds to be reviewed ... a thing that could be run
after the initial acronym read like a separate tool"; 15:39 MT: "show where the proposed meaning was found to assist with
deciding". His cards: "Yes, as one review list", "Add it to the Effort List".

Opened from Decide's bar, by him, never on its own. On the left every find still to decide in three groups (Strong, Check Each
One, No Meaning Found), each with its meaning, where it was found and the sentence. On the right the one picked: its meanings
with every source, the box to correct it, Accept and Skip, and the Preview at the place, switched to where the acronym is used.
Accept adds the term to the Effort List as any Add does, so its doubtful places stay to decide (acrdoubt). Only the strong
ones can be accepted together. Undo takes back the last press. Skip leaves this list only; the next run offers it again.

open_(page, run) -> the window. The documents are read off the window's thread; closing stops it.
Plain Qt; rules only (No AI); nothing leaves the PC."""
import html

from PySide6.QtCore import QSize, Qt, Slot
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit, QRadioButton, QScrollArea, QSplitter,
                               QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import acrdoubt as DB
import acrpages as AG
import acrpropose as SM
import diag
import picmeaning as PM
from counted import s as _pl
from . import design as D

TITLE = "Suggest Meanings"
TIP = "Proposes a meaning for every term still to decide, from your databases, the customer's lists and the documents, for you to review"
HEADS = {"strong": "Strong", "check": "Check Each One", "none": "No Meaning Found"}
WHY = {"strong": "One meaning, on a list or written beside the term, and nothing disagrees",
       "check": "First letters only, words in a picture, several meanings, or sources that disagree. Accept these one at a time",
       "none": "No list and no document has a meaning. Type one, or leave it to decide"}
SAYS = {"beside": "Beside the term", "written": "In the text", "letters": "First letters match", "picture": "In a picture"}
WAIT = "Wait until the scan is done, then press Suggest Meanings."
NONE = "Nothing is left to decide."
ROW = Qt.UserRole + 1


def install(page, bar):
    page.b_suggest = bar.add(TITLE, lambda: open_(page), TIP)
    return page.b_suggest


# ------------------------------------------------------------------ what it works on
def finds(page):
    """{term: a copy of its find} for each term still to decide, with the databases as they are now."""
    import copy
    import acrlater as LT
    import acrmeanings as AM
    import app_gui as A
    from .acronympage import status_ok
    s, out = page.session, {}
    marks, base = LT.marks(s), AM._database()
    for t, d in s.results.items():
        if not AG._real(t, d) or AG.state_of(d) != "decide" or not status_ok(d, "To decide", A.status_kind(d.get("status", "")), marks.get(t)):
            continue
        d = copy.deepcopy(d)
        if not d.get("in_db") and base.get(A.fold(t)):
            d.update(in_db=True, client=False, definitions=list(base[A.fold(t)].get("definitions") or []))
        out[t] = d
    return out


def files(page, todo=()):
    """[(a draft's volume or "", its file)]: every document Acronyms reads (acrdoclist), and any the terms were found in that
    is not where it was (it is named as not read)."""
    import os
    import app_gui as A
    from .acrdecidetab import _names
    import draftvols as DV
    from . import acrdoclist as AD
    out, vols = [("", p) for p in AD.paths(page)], set(AD.volumes(page))
    fp = getattr(page.host, "draftacr_page", None)
    if vols:
        out += [(r["volume"], r["file"]) for r in DV.drafts(page.host.ws, fp.M() if fp is not None else None)
                if r.get("file") and r["volume"] in vols]
    for name in sorted({n for d in dict(todo).values() for n in _names(d)}):
        if os.path.splitext(name)[1].lower() in A.SUPPORTED_EXTS and not os.path.isfile(page.path_of(name) or ""):
            out.append(("", name))
    return out


def job(todo, docs, left_out):
    """What the thread runs: (the rows, the names of the files that could not be read)."""
    from .foundview import one_at_a_time

    def run(progress, stop):
        texts, missed, pics = [], [], []
        for k, one in enumerate(docs, 1):                       # a file at a time: the Preview uses the same PDF reader
            if stop():
                return None
            progress((k - 1) / len(docs), f"Reading {k} of {len(docs)}: {SM.os.path.basename(one[1])}")
            got, bad = one_at_a_time(SM.read)([one])
            texts += got; missed += bad
            pics += one_at_a_time(PM.read)([one], got, stop)
        progress(1.0, "Comparing the meanings")
        return None if stop() else (SM.rows(todo, SM.sweep(todo, texts, pics), left_out), missed)
    return run


def open_(page, run=True):
    s = page.session
    if s is None or s.effort is None:
        return None
    if page.worker is not None:
        page.host.status(WAIT)
        return None
    todo = finds(page)
    if not todo:
        page.host.status(NONE)
        return None
    dlg = page.suggest_dlg = Suggest(page, todo)
    diag.activity("acronym_suggest_meanings", n=len(todo))
    if run:
        dlg.exec()
        if dlg.worker is None:                                  # else once its reading has stopped (_read)
            dlg.deleteLater()
    return dlg


# ------------------------------------------------------------------ the list's rows
def marked(src):
    """A source's sentence with the matching words marked."""
    t, text, out, at = D.tokens(), src["words"], [], 0
    for a, b in src["marks"]:
        out += [html.escape(text[at:a]), f"<b style='background-color:{t['warn_soft']}'>{html.escape(text[a:b])}</b>"]
        at = b
    return "".join(out) + html.escape(text[at:])


def said(src):
    """Where a source is, in words: a list's name, or how it was found and the place."""
    if src["kind"] == "picture" and "picture" in SM.place(src["where"]):
        return SM.place(src["where"])
    return src["name"] or f"{SAYS[src['kind']]}: {SM.place(src['where'])}"


class Rows(QStyledItemDelegate):
    """A row of the list as a few lines of text: the term and its meaning, where it is from, the sentence."""

    def _doc(self, idx, width):
        h = idx.data(ROW)
        if not h:
            return None
        doc = QTextDocument(); doc.setDocumentMargin(5); doc.setDefaultFont(self.parent().font())
        doc.setHtml(h); doc.setTextWidth(width)
        return doc

    def _wide(self):
        tree = self.parent()
        return max(120, tree.viewport().width() - tree.indentation() - 4)

    def sizeHint(self, opt, idx):
        doc = self._doc(idx, self._wide())
        return super().sizeHint(opt, idx) + QSize(0, 8) if doc is None else QSize(int(doc.idealWidth()), int(doc.size().height()) + 2)

    def paint(self, p, opt, idx):
        doc = self._doc(idx, self._wide())
        if doc is None:
            return super().paint(p, opt, idx)
        o = QStyleOptionViewItem(opt); self.initStyleOption(o, idx); o.text = ""
        t = D.tokens()
        if o.state & QStyle.State_Selected:                     # a soft fill: the words keep their own colors on it
            p.fillRect(opt.rect, D.color("accent_soft"))
            p.fillRect(opt.rect.x(), opt.rect.y(), 3, opt.rect.height(), D.color("accent"))
        p.save(); p.translate(opt.rect.topLeft()); doc.drawContents(p); p.restore()
        p.setPen(D.color("border") if "border" in t else p.pen().color())
        p.drawLine(opt.rect.bottomLeft(), opt.rect.bottomRight())


# ------------------------------------------------------------------ the window
class Suggest(QDialog):
    def __init__(self, page, todo):
        super().__init__(page)
        self.page, self.s = page, page.session
        self.rows, self.missed, self.undos = [], [], []
        self.reading, self.closed, self.changed, self.now, self.mode, self.fv = True, False, False, None, "written", None
        self.setWindowTitle(TITLE); self.resize(1320, 860)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["s"])
        self.head = D.label("", "muted"); v.addWidget(self.head)
        self.split = QSplitter(Qt.Horizontal); v.addWidget(self.split, 1)
        self._left(); self._right()
        self.split.setStretchFactor(0, 5); self.split.setStretchFactor(1, 6); self.split.setSizes([590, 710])
        foot = QHBoxLayout(); v.addLayout(foot)
        self.said = D.label("", None); foot.addWidget(self.said, 1)
        self.b_undo = D.button("Undo", None, self.undo, "Takes back the last Accept or Skip")
        self.b_close = D.button("Close", None, self.close)
        foot.addWidget(self.b_undo); foot.addWidget(self.b_close)
        for b in (self.b_all, self.b_undo, self.b_close, self.b_accept, self.b_skip):
            b.setAutoDefault(False)
        self._show_row(None); self._counts()
        self.tree.setFocus()
        self._start(todo)

    def _left(self):
        w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        self.b_all = D.button("Accept All Strong", None, self.accept_all, "Adds every term under Strong to the Effort List with its meaning. One Undo takes them all back")
        top = QHBoxLayout(); top.addWidget(self.b_all); top.addStretch(1); v.addLayout(top)
        self.tree = QTreeWidget(); self.tree.setHeaderHidden(True); self.tree.setIndentation(10); self.tree.setRootIsDecorated(True)
        self.tree.setVerticalScrollMode(QTreeWidget.ScrollPerPixel); self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tree.setItemDelegate(Rows(self.tree)); self.tree.setAccessibleName("Suggested meanings")
        self.tree.currentItemChanged.connect(self._picked)
        self.split.splitterMoved.connect(self._rewrap)
        v.addWidget(self.tree, 1); self.split.addWidget(w)

    def _right(self):
        from .viewswitch import switch
        w = self.side = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(D.SPACE["m"], 0, 0, 0); v.setSpacing(D.SPACE["s"])
        self.term = D.label("", "title"); self.term.setProperty("sk_case", "keep"); v.addWidget(self.term)      # the term as written
        self.note = D.label("", "muted"); v.addWidget(self.note)
        self.means = QScrollArea(); self.means.setWidgetResizable(True); self.means.setFrameShape(QScrollArea.NoFrame)
        v.addWidget(self.means)
        self.radios = []
        line = QHBoxLayout(); v.addLayout(line)
        self.edit = QLineEdit(); self.edit.setPlaceholderText("The meaning to add"); self.edit.setAccessibleName("The meaning to add")
        self.edit.textChanged.connect(lambda t: self.b_accept.setEnabled(bool(t.strip()) and self.now is not None))
        self.edit.returnPressed.connect(self.accept_one)
        self.b_accept = D.button("Accept", "primary", self.accept_one, "Adds the term to the Effort List with the meaning in the box")
        self.b_skip = D.button("Skip", None, self.skip, "Leaves it to decide. The next run offers it again")
        line.addWidget(self.edit, 1); line.addWidget(self.b_accept); line.addWidget(self.b_skip)
        self.views, seg = switch(self, [("written", "Where It Is Written"), ("used", "Where It Is Used")], self.mode, self.look)
        self.views["written"].setToolTip("The place the meaning was found"); self.views["used"].setToolTip("The places the acronym is used")
        row = QHBoxLayout(); row.addWidget(seg); row.addStretch(1); v.addLayout(row)
        self.hold = QVBoxLayout(); v.addLayout(self.hold, 1)
        self.split.addWidget(w)

    # ---- reading
    def _start(self, todo):
        from .progress import JobWorker
        import acronlyas as OA
        self.head.setText("Reading the documents...")
        self.worker = JobWorker(job(todo, files(self.page, todo), {t: OA.left_out_meanings(self.s, t) for t in todo}))
        self.worker.progress.connect(self._reads); self.worker.done.connect(self._read)
        self.worker.start()

    @Slot(float, str)
    def _reads(self, _f, text):
        if not self.closed:
            self.head.setText(text)

    @Slot(object)
    def _read(self, res):
        from .progress import let_go
        self.worker, self.reading = let_go(self.worker), False
        if self.closed:
            return self.deleteLater()
        if res is None:
            return
        if isinstance(res, Exception):
            self.head.setText(f"The meanings could not be looked for ({type(res).__name__}). Nothing was changed.")
            return
        self.rows, self.missed = res
        self._fill(self.rows[0]["term"] if self.rows else None)

    # ---- the list
    def row(self, term):
        return next((r for r in self.rows if r["term"] == term), None)

    def current(self):
        return self.now

    def html_of(self, r):
        t = D.tokens()
        term = f"<b>{html.escape(r['term'])}</b>"
        if not r["meanings"]:
            return term
        m = r["meanings"][0]
        src = next((x for x in m["sources"] if x["words"]), None)
        more = len(r["meanings"]) - 1
        out = [f"{term}&nbsp;&nbsp;{html.escape(m['definition'])}" + (f" <span style='color:{t['warn']}'>and {more} more</span>" if more else ""),
               f"<span style='color:{t['muted']}'>{html.escape('; '.join(said(x) for x in m['sources']))}</span>"]
        out.append(marked(src) if src else f"<span style='color:{t['muted']}'>{html.escape(r['note'])}</span>" if r["note"] else "")
        return "<br>".join(x for x in out if x)

    def _fill(self, pick=None):
        tree = self.tree
        y = tree.verticalScrollBar().value()
        shut = {tree.topLevelItem(i).data(0, Qt.UserRole) for i in range(tree.topLevelItemCount()) if not tree.topLevelItem(i).isExpanded()}
        tree.blockSignals(True); tree.clear()
        found = None
        for g in SM.GROUPS:
            mine = [r for r in self.rows if r["group"] == g]
            if not mine:
                continue
            top = QTreeWidgetItem([f"{HEADS[g]} ({len(mine)})"]); top.setData(0, Qt.UserRole, g); top.setToolTip(0, WHY[g])
            f = top.font(0); f.setBold(True); top.setFont(0, f); top.setFlags(Qt.ItemIsEnabled)
            tree.addTopLevelItem(top)
            for r in mine:
                it = QTreeWidgetItem(); it.setData(0, ROW, self.html_of(r)); it.setData(0, Qt.UserRole, r["term"])
                it.setData(0, Qt.AccessibleTextRole, f"{r['term']}: {r['meanings'][0]['definition'] if r['meanings'] else HEADS['none']}")
                top.addChild(it)
                found = it if r["term"] == pick else found
            top.setExpanded(g not in shut or found is not None and found.parent() is top)
        tree.blockSignals(False)
        tree.verticalScrollBar().setValue(y)
        if found is not None:
            tree.setCurrentItem(found); tree.scrollToItem(found)
        else:
            self._show_row(None)
        self._counts()

    def _counts(self):
        n = {g: sum(1 for r in self.rows if r["group"] == g) for g in SM.GROUPS}
        self.b_all.setText(f"Accept All Strong ({n['strong']})" if n["strong"] else "Accept All Strong"); self.b_all.setEnabled(bool(n["strong"]))
        self.b_undo.setEnabled(bool(self.undos))
        if not self.reading:
            miss = f" Not read, so not searched: {', '.join(self.missed[:3])}{' and more' if len(self.missed) > 3 else ''}." if self.missed else ""
            self.head.setText((f"{len(self.rows)} term{_pl(len(self.rows))} to decide. Nothing is added until you accept it." if self.rows
                               else "Nothing is left on this list.") + miss)

    def _rewrap(self, *_a):
        self._fit()
        self.tree.scheduleDelayedItemsLayout()

    def resizeEvent(self, e):
        super().resizeEvent(e); self._rewrap()

    def pick(self, term):
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            for k in range(top.childCount()):
                if top.child(k).data(0, Qt.UserRole) == term:
                    self.tree.setCurrentItem(top.child(k))
                    return term
        return None

    def _picked(self, item, _was=None):
        self._show_row(self.row(item.data(0, Qt.UserRole)) if item is not None and item.parent() is not None else None)

    # ---- the one picked
    def _show_row(self, r):
        self.now, self.radios = r, []
        self.side.setEnabled(r is not None)
        self.term.setText(r["term"] if r else ""); self.note.setText((r["note"] or (WHY["none"] if r["group"] == "none" else "")) if r else "")
        self.edit.setText(r["meanings"][0]["definition"] if r and r["meanings"] else "")
        self.b_accept.setEnabled(bool(self.edit.text().strip()))
        box = QWidget(); v = QVBoxLayout(box); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(4)
        for i, m in enumerate(r["meanings"] if r else ()):
            b = QRadioButton(m["definition"].replace("&", "&&")); b.setChecked(i == 0)
            b.clicked.connect(lambda _c=False, i_=i: self._choose(i_))
            self.radios.append(b); v.addWidget(b)
            lines = []
            for j, x in enumerate(m["sources"]):
                name = html.escape(said(x))
                lines.append((f"<a href='{i}:{j}'>{name}</a>" if x["where"] else name) + (f"<br>{marked(x)}" if x["words"] else ""))
            lab = QLabel("<br>".join(lines)); lab.setTextFormat(Qt.RichText); lab.setWordWrap(True); lab.setContentsMargins(24, 0, 0, 4)
            lab.linkActivated.connect(self._place); v.addWidget(lab)
        v.addStretch(1)
        self.means.setWidget(box); self.means.setVisible(bool(self.radios))
        self._fit()
        self._at(0)

    def _fit(self):
        """The meanings take the height they need at this width, up to 230."""
        box = self.means.widget()
        if box is not None and self.radios:
            self.means.setFixedHeight(min(230, box.layout().heightForWidth(max(200, self.means.width() - 4)) + 4))

    def _choose(self, i):
        self.edit.setText(self.now["meanings"][i]["definition"])
        self._at(i)

    def _at(self, i, j=None):
        """The Preview at meaning i (its source j, else its first place); where the acronym is used when it has none."""
        srcs = self.now["meanings"][i]["sources"] if self.now and self.now["meanings"] else []
        self.shown = srcs[j] if j is not None else next((x for x in srcs if x["where"]), None)
        self.views["written"].setEnabled(self.shown is not None)
        self.look("written" if self.shown is not None else "used")

    def _place(self, href):
        i, j = (int(x) for x in href.split(":"))
        if not self.radios[i].isChecked():
            self.radios[i].setChecked(True); self.edit.setText(self.now["meanings"][i]["definition"])
        self._at(i, j)

    def look(self, mode):
        """The Preview where the meaning is written, or where the acronym is used."""
        from . import acruses as US
        from .acrcard import copies_dir
        from .foundview import FoundView
        self.mode = mode; self.views[mode].setChecked(True)
        if self.fv is not None:
            self.hold.removeWidget(self.fv); self.fv.hide(); self.fv.deleteLater(); self.fv = None
        if self.now is None:
            return None
        if mode == "written":
            term, locs = self.shown["said"], [self.shown["where"]]
        else:
            term, locs = self.now["term"], [AG.place_of(x) for x in (self.s.results.get(self.now["term"]) or {}).get("locations") or []]
        copies = lambda: copies_dir(self.page)
        self.fv = US.install(FoundView(term, list(dict.fromkeys(locs)), self.page.path_of, big=True, on_meaning=self.edit.setText, copies=copies),
                             self.page.path_of, copies)
        self.fv.stack.setMinimumHeight(220)                     # the window's height is shared with the meanings
        if mode == "written":                                   # one place: nothing to step through
            self.fv.b_fprev.hide(); self.fv.b_fnext.hide()
        self.hold.addWidget(self.fv, 1)
        return self.fv

    # ---- the answers
    def _done(self, terms, line, back, gone):
        """The rows in gone leave the list; the next one is open; back takes it all back."""
        order = [r["term"] for r in self.rows]
        at = min((order.index(t) for t in terms), default=0)
        self.rows = [r for r in self.rows if r not in gone]
        nxt = self.rows[min(at, len(self.rows) - 1)]["term"] if self.rows else None
        self.undos.append({"line": line, "back": back, "rows": gone, "pick": terms[0]})
        self.said.setText(line)
        self._fill(nxt)

    def _add(self, pairs):
        """Adds each (term, meaning) as any Add does. Returns what takes it back."""
        s, was = self.s, AG.before(self.s, [t for t, _m in pairs])
        s.said_in = {t: self._from(t, m) for t, m in pairs}
        try:
            for t, m in pairs:
                s.add([t], m)
        finally:
            s.said_in = {}
        self.changed = True

        def back():
            new = [t for t, w in was.items() if not w["in_list"]]
            if new:
                s.list_remove(new)                              # together: the list is written once
            AG.undo_not_term(s, {t: w for t, w in was.items() if w["in_list"]})
        return back

    def _from(self, term, meaning):
        """The document or list the meaning was written in, for the term's History; "" for one typed here."""
        r = self.row(term)
        srcs = next((m["sources"] for m in (r["meanings"] if r else ()) if m["definition"] == meaning), [])
        return next((x["name"] or __import__("app_gui")._file_of(x["where"]) for x in srcs if x["name"] or x["where"]), "")

    def _held(self, terms):
        held = DB.terms(self.s)
        n = sum(held.get(t, 0) for t in terms)
        return f" {n} place{_pl(n)} stay{'s' if n == 1 else ''} to decide, because the meaning there is in doubt." if n else ""

    def accept_one(self):
        r, m = self.now, " ".join(self.edit.text().split())
        if r is None or not m:
            return None
        t = r["term"]
        back = self._add([(t, m)])
        diag.activity("acronym_suggested_accepted", n=1)
        self._done([t], f"{t} added to the Effort List.{self._held([t])}", back, [r])
        return t

    def accept_all(self):
        mine = [r for r in self.rows if r["group"] == "strong"]
        if not mine:
            return None
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            back = self._add([(r["term"], r["meanings"][0]["definition"]) for r in mine])
        finally:
            QApplication.restoreOverrideCursor()
        terms = [r["term"] for r in mine]
        diag.activity("acronym_suggested_accepted", n=len(terms))
        self._done(terms, f"{len(terms)} term{_pl(len(terms))} added to the Effort List.{self._held(terms)}", back, mine)
        return terms

    def skip(self):
        r = self.now
        if r is None:
            return None
        self._done([r["term"]], f"{r['term']} skipped. It stays to decide.", None, [r])
        return r["term"]

    def undo(self):
        if not self.undos:
            return None
        u = self.undos.pop()
        if u["back"] is not None:
            u["back"]()
        self.rows = sorted(self.rows + u["rows"], key=lambda r: (SM.GROUPS.index(r["group"]), r["term"].casefold(), r["term"]))
        self.said.setText("Taken back.")
        self._fill(u["pick"])
        return u["pick"]

    # ---- closing
    def closeEvent(self, e):
        self.done(0)
        e.accept()

    def done(self, code):
        if not self.closed:
            self.closed = True
            if self.worker is not None:
                self.worker.stop_asked = True
            super().done(code)
            self.page.suggest_dlg = None
            if self.changed:                                    # Decide shows what is left; its Undo takes back the last Accept
                from . import acrmove as MV
                last = next((u for u in reversed(self.undos) if u["back"] is not None), None)
                MV.decided(self.page.onpage, "", last["back"] if last else None, move=False, line=last["line"] if last else "")
