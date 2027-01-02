"""Acronyms, On the page (3.93.0; claude/stationkeeper-acronyms-two-tabs-3.93.md). The customer's pages one at a time,
like Verify: the pages with finds to decide on the left, the page in the middle with every find boxed (yellow to
decide, green in the list, orange read with doubt, blue selected). Click a box to select it, Ctrl or Shift adds; drag on
the page to select every find inside (the drag box is gone when you let go; words the scan never found are selected as
the reader sees them). The card beside the selection decides (acrselbar), in the right margin (acrmargin, 4.56.0), and
the next find to decide is selected (acrmove; Page done is gone, his answer 10). acrpages holds the rules. Files are only read. Rules and the trained readers only (No AI); nothing leaves the PC."""
import html
import os

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPen, QTextCursor
from PySide6.QtWidgets import (QApplication, QFrame, QGraphicsRectItem, QHBoxLayout, QListWidget, QListWidgetItem, QStackedWidget,
                               QVBoxLayout, QWidget)

import acrdoubt as DB, acrfixbox as _FB, acrgone as GO, acrlater as LT
import acrpages as AG
import app_gui as A
import diag
from . import acrdragkeep as _DK, findgrip as _GR, redrawbox as _RB
from . import acrmargin as MG
from . import acrmove as MV, cardmin as CM
from . import decidecard as _EF, design as D, parttabs as PT
from . import acrpdfview as PD, acrwordview as WV, cardclear as CC
from . import foundview as FV
from .acrpagetext import PageText                    # 4.213.0: its own module (file size)
from .acrpageread import _none_here, read_page       # 4.288.0: their own module (file size)
from .whereview import parse_loc
from counted import s as _pl

_PICS = {}                                   # page key -> (QImage, lines, typed finds, note); the session's pages
FILL = {"decide": (252, 231, 161), "list": None, "doubt": None, "sel": (46, 123, 224), "not": None, "skipped": None}
MEANING = "Use as the meaning"   # SF18 (4.168.1): words selected near the find go into the open card's meaning box
TEXT_BG = {"decide": "#FCE7A1", "list": "#D9F2E1", "doubt": "#F9D3BF", "sel": "#F9A8D4", "not": "#E5E7EB", "later": "#E9DDFB", "skipped": "#E2E8F0"}


def _mods():
    return bool(QApplication.keyboardModifiers() & (Qt.ControlModifier | Qt.ShiftModifier))


EVERY_DOC = "Every document"


class OnPage(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page                       # the AcronymPage: its session, host and files
        self.key = None
        self.items, self.sel = [], []           # the finds on the page shown; the ones selected (their indexes)
        self.new_text, self.new_area = "", None  # words in a dragged box the scan never found
        self.part_terms = []                     # SF2 (4.167.4): finds inside a longer term selected
        self.new_boxes = []
        self.lines = []
        self.show_not = False
        self.undo = None                         # (words, what each term was) after Not a term
        self.state = "none"
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
        left = QVBoxLayout(); left.setSpacing(D.SPACE["s"])
        left.addWidget(D.label("PAGES WITH FINDS TO DECIDE", "faint", wrap=False))
        from PySide6.QtWidgets import QComboBox                  # 4.26.1 (answer 19): its own document picker; it follows
        self.doc_pick = QComboBox(); self.doc_pick.setMaximumWidth(320)      # the document open in Shred until you pick
        self.doc_pick.setToolTip("The pages of one document, or of every document. It follows the document open in "
                                 "Shred > Requirements until you pick one here.")
        self.doc_pick.addItem(EVERY_DOC, "")
        self.doc_pick.currentIndexChanged.connect(lambda _i: (MV.clear_pass(self), self.fill(keep=False)) if not self._filling else None)
        self._filling, self._followed = False, None
        # 4.29.3 (Nicholas 2026-11-13 11:13): how much is left, large, first in the column, again after every decision
        self.progress_lab = D.label("", "title", wrap=False); left.addWidget(self.progress_lab)
        from PySide6.QtWidgets import QProgressBar
        self.progress_bar = QProgressBar(); self.progress_bar.setTextVisible(False); self.progress_bar.setFixedHeight(6)
        left.addWidget(self.progress_bar)
        left.addWidget(self.doc_pick)
        self.list = QListWidget(); self.list.setMinimumWidth(240); self.list.setMaximumWidth(320)
        self.list.setTextElideMode(Qt.ElideMiddle); self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.currentItemChanged.connect(lambda cur, _prev: self._picked(cur))
        left.addWidget(self.list, 1)
        self.foot = D.label("", "muted"); left.addWidget(self.foot)
        h.addLayout(left)
        mid = self.mid = QVBoxLayout(); mid.setSpacing(D.SPACE["s"])
        from .adaptive import FlowLayout                 # SF12 (4.167.4): the key wraps, so the page fits a narrow window
        self.legend_w = QWidget()                        # 4.292.0: Decide puts it over the list and the page (acrdecidetab)
        top = self.legend_row = FlowLayout(self.legend_w); top.setSpacing(D.SPACE["s"])
        for name, col, fill in (("to decide", AG.COLORS["decide"], "rgba(252,231,161,160)"), ("added to effort list", AG.COLORS["list"], "transparent"),
                                ("read with doubt", AG.COLORS["doubt"], "transparent"), ("for author review", AG.COLORS["later"], "transparent"),
                                ("skipped here", AG.COLORS["skipped"], "transparent"),
                                ("selected", AG.COLORS["sel"], "rgba(46,123,224,60)")):
            sw = QFrame(); sw.setFixedSize(12, 12); sw.setStyleSheet(f"QFrame{{border:2px solid {col};background:{fill}}}")
            pair = QWidget(); ph = QHBoxLayout(pair); ph.setContentsMargins(0, 0, 0, 0); ph.setSpacing(6)
            ph.addWidget(sw); ph.addWidget(D.label(name, "muted", wrap=False)); ph.addStretch(1)
            top.addWidget(pair)
        __import__("skqt.acrtag", fromlist=["x"]).legend(top)   # 4.169.0: what the tags and their fill mean, on the colours' line (it wraps when narrow)
        mid.addWidget(self.legend_w)
        self.where = D.label("", "muted"); CM.install(self, mid, self.where)    # SF12: its own line, wrapped; 4.296.0: Show Decision Card
        self.stack = QStackedWidget()
        self.view = FV.PicView(); self.view.on_click = self.clicked; self.view.on_area = self.dragged
        self.text = PageText(); self.text.setOpenLinks(False); self.text.anchorClicked.connect(lambda u: self.link(u.toString()))
        self.text.on_blank = lambda: self.select([]) if self.bar is not None else None
        self.text.setStyleSheet("QTextBrowser{background:#FFFFFF;color:#111111}")
        self.text.selectionChanged.connect(lambda: self._sel_timer.start())
        self._sel_timer = QTimer(self, singleShot=True, interval=300, timeout=self.text_selected)
        from . import addsel as AS                       # 4.135.0 (T1): highlight or draw a box, right-click, Add selected as a term
        ex, sx = [("Flag this place...", lambda: self.flag_selected())], __import__("skqt.selexcl", fromlist=["x"]).for_view(self)  # FL1; XS-A
        AS.on_text(self.text, lambda: self.text.textCursor().selectedText(), lambda t: self.add_selected(t),
                   extra=[(MEANING, lambda: self.use_as_meaning(self.text.textCursor().selectedText()))] + ex, excl=sx)
        AS.on_picture(self.view, lambda: self.area_words(), lambda t: self.add_selected(t, self.drag_box), excl=sx,
                      extra=[(MEANING, lambda: self.use_as_meaning(self.area_words())),
                             ("Copy", lambda: QApplication.clipboard().setText(" ".join(self.area_words().split())))] + ex)
        self.drag_box = None
        self.empty = D.label("", "muted"); self.empty.setAlignment(Qt.AlignCenter); self.empty.setWordWrap(True)
        for w in (self.view, self.text, self.empty):
            self.stack.addWidget(w)
        mid.addWidget(self.stack, 1)
        hint = self.hint_row = QHBoxLayout()
        self.hint = D.label("Click a box to select it; Ctrl or Shift adds; drag on the page to select every find inside. Drag "
                            "around words that were not found to add them.", "muted")
        self.undo_lab = D.label("", None); self.undo_lab.setTextFormat(Qt.RichText)   # SF12: wraps
        self.undo_lab.linkActivated.connect(lambda _h: self.undo_last())
        self.left_lab = D.label("", "muted", wrap=False)
        hint.addWidget(self.hint, 1); hint.addWidget(self.undo_lab); hint.addWidget(self.left_lab)
        mid.addLayout(hint)
        h.addLayout(mid, 1)
        self.bar = None
        self.after_load, self.said, self.margin_on = None, "", False
        self.install_keys()
        for sb in (self.view.horizontalScrollBar(), self.view.verticalScrollBar(), self.text.verticalScrollBar()):
            sb.valueChanged.connect(lambda _v: self.place_bar())
            sb.rangeChanged.connect(lambda _a, _b: self.place_bar())       # 4.56.0: a zoom or a resize moves the find too
        _GR.attach(self)                         # RB-A: handles on a selected find's box
        _DK.watch(self)                          # 4.276.0: was the card's meaning box in use before a drag
        WV.install(self)                         # WP-A (4.288.0): a Word file on its own pages, Back
        CC.watch(self)                           # CC-A (4.293.0): his wheel or press ends a glide
        MG.gutter(self, True)                    # 4.56.0: the card's right margin while On the page shows (acrtabs.switch)

    # ------------------------------------------------------------ the pages
    @property
    def session(self):
        return self.page.session

    def pages(self):
        s = self.session
        if s is None:
            return []
        import acrskiphere as SH                        # SF18 (4.168.1): a find skipped here is decided, counted apart
        return LT.adjust_pages(s, SH.adjust_pages(s, DB.adjust_pages(s, AG.pages(s.results))))      # 4.56.0: no Page done marks (kept, not read); Later counted apart

    def shown_pages(self):
        """The pages of the document picked (every document: all of them)."""
        only = self.doc_pick.currentData()
        from . import acrdecidetab as DT                # 4.169.0 (NT1): Showing narrows the pages too
        return DT.pages(self.page, [p for p in self.pages() if not only or p["name"] == only])

    def docs(self, pgs=None):
        """The documents that have pages with finds, in the pages' order."""
        return list(dict.fromkeys(p["name"] for p in (pgs if pgs is not None else self.pages())))

    def follow(self):
        """4.26.1 (answer 19): show the pages of the document open in Shred > Requirements, once each time that document
        changes. A pick made here stays until then. Returns the name followed, or None."""
        ap = getattr(self.page.host, "assign_page", None)
        name = getattr(ap, "file", None) if ap is not None else None
        if not name or name == self._followed or name not in self.docs() or getattr(self.page, "showing_box", None) is not None:
            return None                                 # 4.169.0 (T7): Decide opens on everything; Showing narrows it
        self._followed = name
        self._fill_docs()
        i = self.doc_pick.findData(name)
        if i >= 0 and i != self.doc_pick.currentIndex():
            self.doc_pick.setCurrentIndex(i)            # fills the list for it
        return name

    def _fill_docs(self, pgs=None):
        names = self.docs(pgs)
        have = [self.doc_pick.itemData(i) for i in range(1, self.doc_pick.count())]
        if have == names:
            return
        keep = self.doc_pick.currentData()
        self._filling = True
        self.doc_pick.clear(); self.doc_pick.addItem(EVERY_DOC, "")
        for n in names:
            self.doc_pick.addItem(n, n)
        self.doc_pick.setCurrentIndex(max(0, self.doc_pick.findData(keep or "")))
        self._filling = False
        self.doc_pick.setVisible(len(names) > 1 and getattr(self.page, "showing_box", None) is None)

    def fill(self, keep=True):
        """The page list again (after any decision); the page shown stays."""
        pgs = self.pages()
        self._fill_docs(pgs)
        only = self.doc_pick.currentData()
        if only:
            pgs = [p for p in pgs if p["name"] == only]
        pgs = __import__("skqt.acrdecidetab", fromlist=["x"]).pages(self.page, pgs)
        cur = self.key if keep else None
        self.list.blockSignals(True)
        self.list.clear()
        last = None
        t = D.tokens()
        for p in pgs:
            if p["name"] != last:
                hd = QListWidgetItem(p["name"]); hd.setFlags(Qt.NoItemFlags)
                f = hd.font(); f.setBold(True); hd.setFont(f); hd.setForeground(QColor(t["text"]))
                self.list.addItem(hd); last = p["name"]
            n = p["to_decide"]
            it = QListWidgetItem(f"    {p['label']}    " + (LT.words(n, p["later"]) if n or any(p["later"].values())
                                                                  else MV.NOTHING.rstrip(".")))
            it.setData(Qt.UserRole, p["key"])
            it.setForeground(QColor(t["faint"] if not n else t["warn"]))
            self.list.addItem(it)
            if p["key"] == cur:
                self.list.setCurrentItem(it)
        self.list.blockSignals(False)
        self.show_progress(pgs)
        tot = AG.totals(pgs)
        nodef = sum(1 for d in self.session.results.values() if d.get("effort") == "In the list"
                    and not " ".join(str(d.get("list_definition") or "").split())) if pgs else 0
        self.foot.setText((f"{tot['to_decide']} to decide in {tot['pages_left']} page{_pl(tot['pages_left'])}." + (f" {nodef} in the effort list with "
                           "no definition yet." if nodef else "")) if pgs else "")
        if not pgs:
            self.key = None
            self.show_empty("Scan the customer documents (in The list, More): every page with a find shows here.")
        elif cur is None or cur not in [p["key"] for p in pgs]:
            self.go(__import__("skqt.acrordinaryui", fromlist=["x"]).first_page(self, pgs))
        else:
            self.redraw()
        self.left_lab.setText(f"{self.left_here()} to decide on this page" if self.key else "")
        return pgs

    def show_progress(self, pgs):
        """The finds left to decide of all the finds shown (the documents picked), in words and as a bar. 4.56.0: a find
        marked Later is not to decide; it is counted by its reason beside it."""
        total = sum(len(p["terms"]) for p in pgs)
        left = sum(p["to_decide"] for p in pgs)
        later = {}
        for p in pgs:
            for k, n in p.get("later", {}).items():
                later[k] = later.get(k, 0) + n
        self.progress_bar.setRange(0, max(1, total)); self.progress_bar.setValue(total - left - sum(later.values()))
        self.progress_bar.setVisible(bool(total)); self.progress_lab.setVisible(bool(total))
        self.progress_lab.setText(MV.NOTHING if total and not left and not any(later.values()) else LT.words(left, later))
        return left, total

    def left_here(self):
        s = self.session
        if s is None or not self.key:
            return 0
        mk = LT.marks(s)
        here = {t for t in {x["term"] for x in self.items if x.get("term") and not x.get("taken")}
                if DB.open_at(s, self.key, t) and t not in mk}
        WV = __import__("skqt.acrwordview", fromlist=["x"])
        return len(WV.left_on_page(self, here) if self.state == "pages" and not WV.PD.on(self) else here)

    def _picked(self, item):
        """SF18 (4.168.1; his words 2026-12-09: "Some items I'm clicking on in the left list that are yellow ... sometimes I
        can't find the highlighted yellow item that I need to make a decison on"): a page picked opens with its first find
        to decide selected and in view; a find the page could not box is named on the page's line."""
        key = item.data(Qt.UserRole) if item is not None else None
        if not key:
            return None
        if key != self.key:
            return MV.go_then(self, key, stay=True)
        return MV._first(self, False, stay=True)

    def go(self, key):
        """Show a page: its picture (read off the window's thread) or its typed text."""
        __import__("skqt.acrviewkeep", fromlist=["x"]).leaving(self)  # 4.187.7: its zoom and place, for the next page
        self.key, self.items, self.sel, self.lines = key, [], [], []
        self.new_text, self.new_area, self.drag_box, self.part_terms = "", None, None, []
        self.close_bar(); WV.leaving(self)
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == key:
                self.list.blockSignals(True); self.list.setCurrentRow(i); self.list.blockSignals(False)
        name = parse_loc(key)[0]
        self.where.setText(key)
        path = self.page.path_of(name)
        if not path or not os.path.isfile(path):
            self.state = "missing"
            return self.show_empty(__import__("skqt.saveask", fromlist=["x"]).away_words(self.page)      # 4.356.0 (D66)
                                   or f"{name} is not on this PC where it was scanned, so its page cannot be shown.")
        try:
            import pictures as PIC
            srcs = FV.sources(path)
            idx = PIC.match_source([lbl for lbl, _ld in srcs], key)
        except Exception:  # noqa: BLE001  the typed text can still show
            diag.swallowed()
            srcs, idx = [], None
        if idx is None:                                  # WP-A: a Word file's pages, else its text
            return WV.show(self, path) or WV.text(self, path)
        if path.lower().endswith(".pdf"):                # WP-B (4.300.0): a PDF's pages scroll like a Word file's
            return PD.show(self, path, srcs[idx][1], idx)
        if key in _PICS:
            return self.paint(*_PICS[key])
        self.state = "reading"
        self.show_empty("Reading the page...")
        label, loader = srcs[idx]
        terms = self.terms_here()
        from .progress import JobWorker
        w = JobWorker(lambda _p, _s: read_page(path, loader, key, terms))

        def done(res, want=key):
            if isinstance(res, tuple):
                PD.keep(self, want, res)
            try:
                if self.key == want:
                    self.paint(*res) if isinstance(res, tuple) else self.show_empty(f"The page could not be read ({type(res).__name__}).")
            except RuntimeError:                 # closed meanwhile
                pass
        w.done.connect(done)
        FV._ALIVE.append(w); w.finished.connect(lambda w=w: FV._ALIVE.remove(w) if w in FV._ALIVE else None)
        diag.activity("acronym_page_read")
        w.start()
        return w

    def terms_here(self):
        s = self.session
        return sorted({t for t, d in s.results.items() if AG._real(t, d)
                       and any(AG.place_of(x) == self.key for x in d.get("locations") or [])} | self.gone_here())

    def gone_here(self):
        """4.317.0: the terms taken out on this page (Not text, this page, this document), while Show Not a Term is ticked."""
        return GO.on(self.session, self.key) if self.show_not else set()

    def wait(self, seconds=60):
        """Tests: until the page being read is shown."""
        import time
        t0 = time.time()
        while self.state == "reading" and time.time() - t0 < seconds:
            QApplication.processEvents(); time.sleep(0.02)
        return self.state

    def show_empty(self, text):
        self.empty.setText(text)
        self.stack.setCurrentWidget(self.empty)
        return None

    # ------------------------------------------------------------ a picture
    def paint(self, qimg, lines, typed, note=""):
        self.lines = list(lines)
        here = self.terms_here()                 # 4.56.0: a find taken off this page only is not drawn (as redraw does)
        self.gray = __import__("inkbox").gray_of(qimg) if lines else None      # 4.138.2: boxes on the find's own ink
        finds = [x for x in typed if x.get("term") in here] + AG.line_finds(lines, here, self.gray)
        finds = AG.with_drawn(finds, self.session.ws, self.key, here)       # SF18: a term added from a box keeps its box
        self.items = AG.resolve(finds, self.session.results, self.gone_here())
        self.items.sort(key=lambda x: (round(x["box"][1] / 12), x["box"][0]))
        self.view.set_picture(qimg, [])          # a new scene: the boxes drawn before are gone with it
        self._drawn = []; self._tags = []
        self.stack.setCurrentWidget(self.view)
        self.state = "picture"
        __import__("skqt.acrviewkeep", fromlist=["x"]).arrive(self)   # 4.187.7: fitted once, then his zoom (and place)
        self.draw_boxes()
        self.where.setText(self.key + (f"   {note}" if note else ""))
        self.left_lab.setText(f"{self.left_here()} to decide on this page")
        MV.loaded(self)                                    # 4.56.0: a move to this page selects its first find now
        return self.items

    def frame(self):
        """A page fills the width (its text readable), at the first find left to decide; a picture is shown whole."""
        v = self.view
        if v.pix is None:
            return None
        iw, ih = v.pix.pixmap().width(), v.pix.pixmap().height()
        if ih > iw * 1.1:
            sc = min(v.viewport().width() * 0.98 / max(1, iw), 1.5)
            v.resetTransform(); v.scale(sc, sc); v._room()
            first = next((x for x in self.items if not x.get("behind") and self.kind(x) in ("decide", "doubt")), None)
            cy = (first["box"][1] + first["box"][3]) / 2 if first is not None else 0
            v.centerOn(iw / 2, cy)
        else:
            v.fit()
        return v.transform().m11()

    def _reframe(self):
        try:
            if self.state == "picture":
                self.frame(); __import__("skqt.acrviewkeep", fromlist=["x"]).after_frame(self)
        except RuntimeError:                     # closed meanwhile
            pass

    def kind(self, x):
        if x.get("taken"):
            return "not"
        d = self.session.results.get(x["term"]) or {}
        st = AG.shown_state(d)                             # 4.317.0: one left out is not "added"
        if st == "tied":
            st = "list"
        if st == "list" and DB.held(self.session, self.key, x["term"]):      # 4.348.0 (HP-A): this place is held
            st = "decide"
        if st == "decide" and __import__("acrskiphere").has(self.session, self.key, x["term"]):    # SF18: skipped here
            return "skipped"
        if st == "decide" and x["term"] in LT.marks(self.session):           # 4.56.0: marked Later
            return "later"
        if st == "decide" and x.get("conf") is not None and x["conf"] < A.ocr_cutoff():
            st = "doubt"
        return st

    def draw_boxes(self):
        sc = self.view.scene_
        for it in getattr(self, "_drawn", []):
            if it.scene() is sc:
                sc.removeItem(it)
        self._drawn = []
        for i, x in enumerate(self.items):
            st = self.kind(x)
            if (st == "not" and not self.show_not and i not in self.sel) or _RB.hides(self, x):    # 4.316.0: its box is being drawn again
                continue
            col = AG.COLORS["sel"] if i in self.sel else AG.COLORS.get(st, "#9CA3AF")
            x0, y0, x1, y1 = _GR.box_of(self, x)      # RB-A: a box resized on its card
            it = QGraphicsRectItem(QRectF(x0 - 3, y0 - 3, (x1 - x0) + 6, (y1 - y0) + 6))
            qc = QColor(col)
            if self.sel and i not in self.sel and st != "decide":
                qc.setAlpha(90)                  # SF18: with a find selected, the decided ones fade back
            pen = QPen(qc); pen.setWidthF(3 if i in self.sel else 2); pen.setCosmetic(True)
            if i in self.sel:                    # SF18 (4.168.1; his words 2026-12-09: "The boxes for item being deducted
                for grow, c_, w_ in ((CC.RING * PD.big(self), "#FFFFFF", 7), (CC.RING * PD.big(self), "#D6008F", 4)):     # upon needs to be way more prominent"):
                    ring = QGraphicsRectItem(QRectF(x0 - grow, y0 - grow, (x1 - x0) + 2 * grow, (y1 - y0) + 2 * grow))
                    rp = QPen(QColor(c_)); rp.setWidthF(w_); rp.setCosmetic(True); ring.setPen(rp)   # a thick magenta
                    ring.setZValue(6); sc.addItem(ring); self._drawn.append(ring)                   # ring on white, on top
            if x.get("behind"):                  # the whole term behind a part still to decide: dashed
                pen = QPen(QColor(AG.COLORS["sel"] if any(self.items[j].get("whole") is not None and AG._within(self.items[j], x)
                                                          for j in self.sel) else AG.COLORS["decide"]))
                pen.setWidthF(2); pen.setCosmetic(True); pen.setStyle(Qt.DashLine)
                it.setPen(pen); it.setZValue(3); sc.addItem(it); self._drawn.append(it)
                continue
            if st == "not":
                pen.setStyle(Qt.DashLine)
            it.setPen(pen)
            fill = FILL["sel"] if i in self.sel else FILL.get(st)
            if fill:
                it.setBrush(QBrush(QColor(*fill, 50 if i in self.sel else 110)))
            it.setZValue(4)
            sc.addItem(it); self._drawn.append(it)
        for b in (self.new_boxes if self.new_area is not None else []):     # the words never found, selected
            it = QGraphicsRectItem(QRectF(b[0] - 3, b[1] - 3, b[2] - b[0] + 6, b[3] - b[1] + 6))
            pen = QPen(QColor(AG.COLORS["new"])); pen.setWidthF(2); pen.setCosmetic(True); it.setPen(pen)
            it.setBrush(QBrush(QColor(46, 123, 224, 40))); it.setZValue(4)
            sc.addItem(it); self._drawn.append(it)
        TG = __import__("skqt.acrtag", fromlist=["x"])      # 4.168.3 (VS1): the type tag on each find's box
        self._tags = TG.box_tags(sc, getattr(self, "_tags", None), [(_GR.box_of(self, x), x["term"]) for x in self.items if not x.get("behind") and not _RB.hides(self, x)
                                 and (self.show_not or self.kind(x) != "not")], TG.of_find(lambda: self.session))
        if self.drag_box is not None:                    # SF7 (4.167.4): the box dragged stays drawn while its card is open
            b = self.drag_box
            it = QGraphicsRectItem(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1]))
            pen = QPen(QColor(AG.COLORS["new"])); pen.setWidthF(2); pen.setCosmetic(True); pen.setStyle(Qt.DashLine)
            it.setPen(pen); it.setZValue(5); sc.addItem(it); self._drawn.append(it)
        _GR.draw(self)                                   # RB-A: handles on the selected find's box
        if self.state == "pages":
            WV.trim_tags(self)

    def visible(self, i):
        x = self.items[i]
        return not x.get("behind") and (self.kind(x) != "not" or self.show_not)

    def clicked(self, pt):
        hit = [i for i, x in enumerate(self.items) if self.visible(i)
               and x["box"][0] - 3 <= pt.x() <= x["box"][2] + 3 and x["box"][1] - 3 <= pt.y() <= x["box"][3] + 3]
        self.drag_box = None
        hit = hit or self.text.part_of(self, pt)          # 4.383.0 (D10): the dashed rest of a longer term selects its part
        if not hit:
            return self.select([])
        hit.sort(key=lambda k: (self.items[k]["box"][2] - self.items[k]["box"][0]))
        i = hit[0]                                       # SF7 (4.167.4): finds that overlap, a click again takes the next
        if not _mods() and len(hit) > 1 and len(self.sel) == 1 and self.sel[0] in hit:
            i = hit[(hit.index(self.sel[0]) + 1) % len(hit)]
        return self.select(sorted(set(self.sel) ^ {i}) if _mods() else [i])

    def dragged(self, box):
        """A box dragged on the picture: it is gone at once; what it held is selected."""
        if _RB.taken(self, box):                          # 4.316.0: the selected find's box, drawn again
            return self.bar
        self.drag_box = box                               # 4.135.0: its words, for a right-click
        got, rest = AG.area_pick([x for i, x in enumerate(self.items) if self.visible(i)], self.lines, box)
        idx = [self.items.index(g) for g in got]
        words = self.area_words()
        if _EF.take_selection(self, words) or self.keeps_card():   # EF1: into Edit the find's box; SF18 (4.276.0)
            self.draw_boxes()
            return self.bar
        whole = AG.combined(words, [g["term"] for g in got]) if idx and not _mods() else ""
        if whole:                                        # SF7 (4.167.4): OC-N dragged around a find of OC: OC-N is the term;
            self.sel = []                                # CB1 (4.233.0): 18 SDS around SDS too (spaces), Make one term
            self.new_text, self.new_area, self.part_terms = whole, box, sorted({g["term"] for g in got})
            self.new_boxes = [b for b, _t, _c in self.lines if AG.inside(b, box)]
            self.draw_boxes()
            return self.show_bar()
        if idx:
            return self.select(sorted(set(self.sel) | set(idx)) if _mods() else idx)
        self.sel = []
        self.new_text, self.new_area = rest, box
        seen = {g["line"] for g in got}
        self.new_boxes = [b for b, t, _c in self.lines if AG.inside(b, box) and t not in seen]
        self.draw_boxes()
        diag.activity("acronym_page_new_area")
        return self.show_bar()

    # ------------------------------------------------------------ typed text
    def show_text(self, path):
        try:                                                 # 4.187.7: a draft's place, by its passage
            text = dict(A.typed_chunks(path)).get(__import__("draftvols").chunk_label(path, self.key))
            why, listed = _none_here(self) if text is None else ("", False)
            text = why if listed else text                   # 4.356.0 (D55): the finds of the figures, each with its card
        except Exception:  # noqa: BLE001  4.212.0: a file that cannot be read says so (Decide always shows the page now)
            diag.swallowed(); text, why = None, "This file cannot be read here. Is it open in Word, moved or damaged?"
        if text is None:
            self.state = "none"
            return self.show_empty(why)
        self.src_text = text
        self.items = AG.resolve(_FB.spans_of(self, text), self.session.results, self.gone_here())
        self.state = "text"
        self.stack.setCurrentWidget(self.text)
        self.draw_text()
        self.left_lab.setText(f"{self.left_here()} to decide on this page")
        MV.loaded(self)                                    # 4.56.0: a move to this page selects its first find now
        return self.items

    def draw_text(self):
        text, k, out = self.src_text, 0, []
        for i, x in sorted(enumerate(self.items), key=lambda r: (r[1]["span"][0], -r[1]["span"][1])):
            if x.get("behind"):
                continue
            a, b = x["span"]
            if a < k:
                continue
            out.append(self.text.before(self, i, text, k))      # 4.383.0 (D10): with the longer term's start, dashed too
            st = "sel" if i in self.sel else self.kind(x)
            word = html.escape(text[a:b])
            if st == "not" and not self.show_not:
                out.append(word)
            else:
                big = "font-size:17px;text-decoration:underline;color:#9D0065;" if st == "sel" else "color:#111111;text-decoration:none;"
                out.append(f"<a href='f:{i}' style='{big}background-color:{TEXT_BG[st]};"       # SF18: the find selected stands out
                           f"font-weight:600'>{word}</a>")
            if x.get("whole") is not None and st != "not":    # the rest of the longer term, dashed
                end = x["whole"]["span"][1]
                out.append(self.text.rest(i, text[b:end]))
                b = end
            k = b
        out.append(html.escape(text[k:]))
        body = "".join(out).replace("\n", "<br>")
        y = self.text.verticalScrollBar().value()
        self.text.setHtml(f"<div style='font-family:Calibri,Carlito,Arial;font-size:14px;line-height:150%'>{body}</div>")
        self.text.verticalScrollBar().setValue(y)

    def link(self, href):
        if not href.startswith("f:"):
            return None
        i = int(href[2:])
        return self.select(sorted(set(self.sel) ^ {i}) if _mods() else [i])

    def text_selected(self):
        """Words selected in typed text: the finds inside are selected; words with no find can be added."""
        cur = self.text.textCursor()
        if self.state != "text" or not cur.hasSelection() or _EF.take_selection(self, cur.selectedText()):
            return None                                   # EF1 (4.221.0): with Edit the find open, the words go in its box
        if QApplication.mouseButtons() & Qt.LeftButton:  # CB1 (4.233.0): still selecting; a redraw now would undo it
            self._sel_timer.start()
            return None
        a, b = cur.selectionStart(), cur.selectionEnd()
        plain = self.text.toPlainText()
        idx = [i for i, x in enumerate(self.items) if self.visible(i) and self._pos(i) is not None
               and self._pos(i) < b and a < x["span"][1]]   # 4.276.0: any part of a find selects it (LMB of KLMB)
        if self.keeps_card():                            # SF18, 4.276.0: the meaning box in use; words to copy, card stays
            return None
        whole = AG.combined(plain[a:b], [self.items[i]["term"] for i in idx]) if idx else ""
        if whole:                                         # SF2 (4.167.4): OC-N selected around a find of OC: OC-N is the term;
            self.sel = []                                 # CB1 (4.233.0): a find and the words around it, Make one term
            self.new_text, self.new_area = whole, None
            self.part_terms = sorted({self.items[i]["term"] for i in idx})
            return self.show_bar()
        if idx:                                           # 4.225.0: the words stay highlighted for the right-click menu
            got = self.select(idx)
            c = self.text.textCursor(); c.setPosition(a); c.setPosition(b, QTextCursor.KeepAnchor)
            self.text.blockSignals(True); self.text.setTextCursor(c); self.text.blockSignals(False); self._sel_timer.stop()
            return got
        self.sel = []
        self.new_text, self.new_area = " ".join(plain[a:b].split()), None
        return self.show_bar()

    def area_words(self):
        """4.135.0: every reading inside the last box dragged, top to bottom, finds included (a longer term)."""
        if self.drag_box is None or self.state not in ("picture", "pages"):
            return ""
        return AG.area_text(self.lines, self.drag_box)    # 4.276.0: a long reading's words inside the box count too

    def add_selected(self, words, box=None):
        """4.135.0: the words selected, as a term at this page, in the effort's list (acrselbar.add_words)."""
        from . import acrselbar as SB
        pic = PD.pictured(self)
        return SB.add_words(self, words, read=words if pic else "", area=box if pic else None)

    def flag_selected(self, kind=None, note=None):
        """4.137.0: a flag on the selected find, at this page (acrflagui)."""
        sel = [i for i in self.sel if 0 <= i < len(self.items)]
        if not sel or not self.key:
            self.page.host.status("Select a find first (click its box), then right-click: Flag this place...")
            return None
        x = self.items[sel[0]]
        nth = sum(1 for y in self.items[:sel[0]] if y["term"] == x["term"] and not y.get("behind"))
        from . import acrflagui as FU
        from .acrcard import copies_dir
        return FU.flag_place(self.page, x["term"], self.key, self.page.path_of(parse_loc(self.key)[0]) or "", copies_dir(self.page),
                             nth, kind, note)

    def _pos(self, i):
        """Where find i starts in the text as shown (the passage is shown character for character)."""
        x = self.items[i]
        return x["span"][0] if "span" in x else None

    # ------------------------------------------------------------ the selection and its bar
    def select(self, idx):
        _GR.forget(self); PT.sweep(self, idx)            # RB-A: a resize goes with its card
        self.sel = [i for i in idx if 0 <= i < len(self.items)]
        self.new_text, self.new_area, self.part_terms = "", None, []
        if self.state in ("picture", "pages"):
            self.draw_boxes()
        elif self.state == "text":
            self.draw_text()
        got = self.show_bar() if self.sel else self.close_bar()
        CC.clear(self, covered=True)                     # CC-A: a find selected under the Decision Card slides clear of it
        return got

    def keeps_card(self):
        """SF18 (4.168.1), narrowed in 4.276.0 (his card "Drag always replaces the card"): a drag keeps a find's card
        only when its meaning box was in use; then the words are only selected, for Copy or Use as the meaning."""
        return _DK.keeps(self)

    def use_as_meaning(self, text):
        t = " ".join(str(text or "").replace("\u2029", " ").split())
        b = self.bar
        box = getattr(b, "typed", None) or getattr(b, "dfn", None) if b is not None else None
        if not t or box is None:
            self.page.host.status("Select the words of the meaning with a find's Decision Card open, then Use as the meaning.")
            return None
        box.setText(t); box.setFocus()
        if getattr(b, "typed", None) is box:
            b.picked = []
            __import__("skqt.decidecard", fromlist=["x"]).refresh(b)
        CM.peek(self)                                    # 4.296.0: a minimized card shows the meaning it was given
        diag.activity("acronym_meaning_from_page")
        return t

    def into_view(self, i):
        """SF18 (4.168.1; his words 2026-12-09: "I want the preview window to jump to the next item to make a decision on"):
        the find in the middle of the view, its zoom kept (a picture), or its line a third of the way down (text)."""
        try:
            x = self.items[i]
            if self.state == "pages":                # WP-A: a glide only when it is out of view
                return WV.into_view(self, i)
            if __import__("skqt.acrviewkeep", fromlist=["x"]).keeps(self):   # 4.187.7: Keep my zoom and place
                return self.place_bar() or CC.clear(self) or True
            if self.state == "picture" and self.view.pix is not None:
                b = x["box"]; self.view._room()
                at = self.view.mapFromScene((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) - self.view.viewport().rect().center()
                if not CC.go_to(self, i, self.view.horizontalScrollBar().value() + at.x(), self.view.verticalScrollBar().value() + at.y()):
                    CC.stop_glide(self.view); self.view.centerOn((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
                self.place_bar()
            elif self.state == "text":
                doc, want = self.text.document(), f"f:{i}"
                blk = doc.begin()
                while blk.isValid():
                    it = blk.begin()
                    while not it.atEnd():
                        fr = it.fragment()
                        if fr.isValid() and fr.charFormat().anchorHref() == want:
                            from PySide6.QtGui import QTextCursor
                            c = QTextCursor(doc); c.setPosition(fr.position())
                            r = self.text.cursorRect(c)
                            sb = self.text.verticalScrollBar()
                            y = sb.value() + r.top() - self.text.viewport().height() // 3
                            if not CC.go_to(self, i, 0, y):
                                CC.stop_glide(self.text); sb.setValue(y)
                            self.place_bar()
                            return True
                        it += 1
                    blk = blk.next()
        except (RuntimeError, IndexError, KeyError):
            return False
        return True

    def selected(self):
        return PT.items(self)                            # 4.297.0 (FP-A): as the lit tab's term

    def show_bar(self):
        from . import acrselbar as SB
        self.close_bar()
        if self.state in ("picture", "pages") and self.new_area is not None:
            self.draw_boxes()
        if not self.sel and not self.new_text and self.new_area is None:
            return None
        _DK.fresh(self)                                    # 4.276.0: a new card; a drag replaces it
        self.bar = SB.build(self, MG.host(self))           # 4.56.0: a child of the view, in its right margin
        self.bar.show(); _GR.draw(self)                 # RB-A: its find's handles
        self.place_bar(); CC.room(self)                  # CC-A: room to slide while the card is off its margin
        return self.bar

    def close_bar(self):
        if self.bar is not None:
            self.bar.hide(); self.bar.deleteLater()        # 4.30.4: it keeps its parent until Qt deletes it (no moment as a window of its own)
        self.bar = None; PT.closing(self); _GR.draw(self)                  # RB-A: no card, no handles
        __import__("skqt.quickbar", fromlist=["x"]).hide(self)    # CS-A: and no quick bar
        CC.closed(self)                                  # CC-A: the page back at its usual place, unless a card opens next
        return None

    def sel_rect(self):
        """The selection's rectangle in the view's viewport."""
        from PySide6.QtCore import QRect
        if self.state in ("picture", "pages"):
            boxes = [self.items[i]["box"] for i in self.sel] or ([self.new_area] if self.new_area else [])
            if not boxes:
                return None
            r = QRectF(min(b[0] for b in boxes), min(b[1] for b in boxes), 0, 0)
            r.setRight(max(b[2] for b in boxes)); r.setBottom(max(b[3] for b in boxes))
            return self.view.mapFromScene(r).boundingRect()
        rects = []
        for i in self.sel:
            p = self._pos(i)
            if p is not None:
                c = QTextCursor(self.text.document()); c.setPosition(p)
                rects.append(self.text.cursorRect(c))
        if not rects:
            c = self.text.textCursor()
            rects = [self.text.cursorRect(c)]
        out = QRect(rects[0])
        for r in rects[1:]:
            out = out.united(r)
        return out.adjusted(-2, -2, 60, 2)

    def place_bar(self):
        """4.56.0 (UX decisions 20 and 61): in the right margin, level with the first selected find (acrmargin)."""
        return MG.place(self)

    # ------------------------------------------------------------ after a decision
    def decided(self, msg="", undo=None, move=True, line=None):
        """Every decision ends here: one line with Undo, the page and the list drawn again, then the next find to decide
        (acrmove)."""
        return MV.decided(self, msg, undo, move, line)

    def undo_last(self):
        return MV.undo_last(self)

    def redraw(self):
        if self.state == "picture":
            here = self.terms_here()                       # 4.26.1: a find taken off this page only is not drawn here
            kept = [x for x in _PICS.get(self.key, (None, [], []))[2] if x.get("term") in here]
            finds = AG.with_drawn(kept + AG.line_finds(self.lines, here, getattr(self, "gray", None)), self.session.ws, self.key, here)
            self.items = AG.resolve(finds, self.session.results, self.gone_here())
            self.items.sort(key=lambda x: (round(x["box"][1] / 12), x["box"][0]))
            self.draw_boxes()
        elif self.state == "pages":
            self.items = WV.items_for(self, self.key); WV.draw(self)
        elif self.state == "text":
            self.items = AG.resolve(_FB.spans_of(self, self.src_text), self.session.results, self.gone_here())
            self.draw_text()

    def next_page(self):
        """Next page with finds (the tab's main button): the next page with finds to decide, its first find selected."""
        return MV.next_press(self)

    def show_term(self, term):
        """From The list: the first page the term is on, with its finds selected."""
        s = self.session
        locs = [AG.place_of(x) for x in (s.results.get(term) or {}).get("locations") or []]
        if not locs:
            return None
        held = [k for k in locs if DB.held(s, k, term)]   # 4.348.0: a term on the list with a doubtful place opens there
        only = getattr(self.page, "showing_box", None) or self.doc_pick
        mine = [k for k in locs if DB._doc(k) == only.currentData()]      # 4.350.0 (D48): with one document chosen, it stays there
        locs = [k for k in mine if k in held][:1] or mine or held[:1] or locs
        self.go(locs[0])
        if self.state == "reading":
            self.wait()
        idx = [i for i, x in enumerate(self.items) if x.get("term") == term]
        if idx:
            self.select(idx); self.into_view(idx[0])     # CC-A: the Term List's find in view, clear of the Decision Card
        return locs[0]

    def set_show_not(self, on):
        was, card, self.sel = [self.items[i] for i in self.sel if i < len(self.items)], self.bar is not None, []
        self.show_not = bool(on)
        if self.state == "pages" and PD.on(self) and not set(self.terms_here()) <= set(self.wp["lay"]["wants"].get(self.key) or []):
            self.go(self.key)                              # 4.317.0: its taken-out finds are not read on this page yet
        else:
            self.redraw()                                  # the finds may be others now: the one picked is found again
            same = [i for i, x in enumerate(self.items) if self.visible(i) and any(x["term"] == y["term"] and MV.order_of(x) == MV.order_of(y) for y in was)]
            if same or (was and card):
                self.select(same)
        return self.show_not

    def install_keys(self):
        """Keys while a card is open: Enter its main step (typing too), Esc closes what is open on it. 4.281.0 (his words
        2026-12-21: "I don't want them assigned by default"): no letter or number; the card's other actions take a key only
        when one is set on Settings > Keyboard shortcuts (acrkeys, made on the whole Acronyms page)."""
        from PySide6.QtGui import QKeySequence, QShortcut
        from . import acrselbar as SB
        from .acrlayout import _typing
        self.keys = []
        for seq in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape):
            sc = QShortcut(QKeySequence(seq), self); sc.setContext(Qt.WidgetWithChildrenShortcut)
            name = {Qt.Key_Return: "enter", Qt.Key_Enter: "enter", Qt.Key_Escape: "Escape"}.get(seq, seq)
            sc.activated.connect(lambda n=name: None if (self.bar is None or (n not in ("enter", "Escape") and _typing())) else SB.key(self, n))
            self.keys.append(sc)

