"""Acronyms > Changes (4.123.0; AC3 of claude/stationkeeper-acronyms-direction.md): what changed between two drafts.

4.179.0 (step DC3 of the drafts design; his card P3, 2026-12-11 11:15 MT: "One draft at a time, by kind"): Draft picks
a volume's draft and opens on the draft read last; Compare lists that draft with each draft before it in Documents'
words (Draft 3 with Draft 2); Also changed names the other drafts with changes, and a click picks one. The changes sit
under headings New, Gone, Meaning differs, First use moved, In a figure and Flags sent to authors (acrbydraft.HEADS),
each with its count, each folding. The bar is Go to next change (main) and Read this draft again. A volume with one
draft says it is the first, with Open on Decide. One reading of each draft is kept (acrchecks; a draft is read when it
is filed on Documents, skqt/draftreader.py). It counts and lists; nothing is marked done (Question 8). A double-click
opens the term where it is decided (List, or Decide for a term not in the list; a figure's line opens its row on
Drafts > Graphics).

4.180.0 (step DC4; his card P4, 11:15 MT: "On Changes, where it is shown"): picking a line shows the term's place in
the draft beside the list, a New line with its decision card (skqt/acrchangeplace.py); a line says what was decided and
offers its actions on the line itself, by right-click and by the Menu key (acrchangeact.py, skqt/acrchangerow.py).
Rules only (No AI); nothing leaves the PC."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QSplitter,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import acrbydraft as BD
import acrchangeact as CA
import acrchecks as AK
import acrflags as FL
import diag
from . import design as D
from . import acrchangerow as CR
from .commandbar import CommandBar

COLS = ["Term", "What changed"]
TONE = {AK.NEW: "accent", AK.GONE: "faint", AK.DIFFER: "warn", AK.MOVED: "warn", AK.ONLY_FIG: "warn",
        AK.FIG_CHANGED: "accent", AK.UNREAD: "warn", FL.FIXED: "ok", FL.STILL: "crit"}
ROW = Qt.UserRole + 1


class AcrChangesPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.rows, self.folded, self._counts = [], set(), {}
        v = QVBoxLayout(self)
        v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        bar = self.bar = CommandBar()
        self.b_next = bar.primary("Go to next change", lambda: self.next_change(), "The next line, heading by heading")
        self.b_again = bar.add("Read this draft again", lambda: self.read_again(), "Reads the draft picked below again, "
                               "text and figures, and keeps the new reading in place of the old one")
        v.addWidget(bar)                                    # 4.176.0 (DC1; his card P1): a draft is filed on Documents and
        from .draftoffers import Line                       # read there; the offer shows here
        self.offer = Line(host, lambda: self.fill())
        v.addWidget(self.offer)
        self.f_draft = QComboBox(); self.f_draft.setAccessibleName("Draft")
        self.f_draft.setToolTip("The draft whose changes are shown")
        self.f_draft.currentIndexChanged.connect(lambda _i: self._draft_picked())
        self.f_base = QComboBox(); self.f_base.setAccessibleName("Compare")   # WF3 (4.167.2): "from draft to draft"
        self.f_base.setToolTip("The two drafts compared")
        self.f_base.currentIndexChanged.connect(lambda _i: self.fill())
        self.l_draft, self.l_base = D.label("Draft:", "muted", wrap=False), D.label("Compare:", "muted", wrap=False)
        self.l_draft.setBuddy(self.f_draft); self.l_base.setBuddy(self.f_base)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"])
        for x in (self.l_draft, self.f_draft):
            row.addWidget(x)
        row.addSpacing(D.SPACE["l"])
        for x in (self.l_base, self.f_base):
            row.addWidget(x)
        row.addStretch(1)
        v.addLayout(row)
        self.also = QLabel(""); self.also.setProperty("role", "muted"); self.also.setWordWrap(True)
        self.also.setTextFormat(Qt.RichText)
        self.also.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.also.linkActivated.connect(lambda href: self.pick_draft(self._links.get(href, "")))
        self._links = {}
        v.addWidget(self.also)
        self.said = D.label("", "muted"); v.addWidget(self.said)
        t = self.tree = QTreeWidget(); t.setColumnCount(len(COLS)); t.setHeaderLabels(COLS)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setRootIsDecorated(True); t.setAccessibleName("Changes in the draft picked")
        t.header().setSectionResizeMode(1, QHeaderView.Stretch); t.setColumnWidth(0, 190)
        t.itemDoubleClicked.connect(lambda _it, _c: self.open_current())   # where the term is kept (List, Decide, Graphics)
        CR.keys(self)                                       # Enter: the card when one is open, else as a double-click
        t.itemCollapsed.connect(lambda it: self.folded.add(it.data(0, ROW)))
        t.itemExpanded.connect(lambda it: self.folded.discard(it.data(0, ROW)))
        t.currentItemChanged.connect(lambda _a, _b: self._picked())
        t.setContextMenuPolicy(Qt.CustomContextMenu)        # the line's actions again, for the keyboard (the Menu key)
        t.customContextMenuRequested.connect(lambda pt: CR.menu(self, pt))
        self.place = None                                   # DC4: the place in the draft and the card, beside the list
        self.side = QWidget(); sl = QVBoxLayout(self.side); sl.setContentsMargins(0, 0, 0, 0)
        self.split = QSplitter(Qt.Horizontal); self.split.addWidget(t); self.split.addWidget(self.side)
        self.split.setChildrenCollapsible(False); self.split.setStretchFactor(0, 2); self.split.setStretchFactor(1, 3)
        self.side.setVisible(False)
        t.setMinimumWidth(420); self.side.setMinimumWidth(480)
        self.split.setSizes([520, 760])
        v.addWidget(self.split, 1)
        self.first = QFrame()                               # P5: a volume's first draft is worked on Decide
        fv = QVBoxLayout(self.first); fv.setContentsMargins(0, D.SPACE["l"], 0, 0); fv.setSpacing(D.SPACE["s"])
        self.first_say = D.label("", None); fv.addWidget(self.first_say)
        fr = QHBoxLayout(); fr.addWidget(D.button("Open on Decide", "primary", lambda: self.open_decide(),
                                                  "Decide, showing the finds from our drafts")); fr.addStretch(1)
        fv.addLayout(fr); fv.addStretch(1)
        v.addWidget(self.first, 1)
        self.empty = D.EmptyState("No draft yet", "File a draft on Documents and it is read and compared here: what is "
                                                  "New, Gone or different since the draft before.",
                                  "Open Documents", lambda: self.host.go("library"))
        v.addWidget(self.empty)

    def session(self):
        return self.host.draftacr_page.session() if getattr(self.host, "draftacr_page", None) is not None else None

    def refresh(self):
        """The page opened, or a draft was just read: it shows the draft read last."""
        self.setEnabled(self.host.ws is not None)
        self.offer.refresh()
        self._open = True
        self.fill()

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)

    def _lists(self):
        s = self.session()
        listed, customer = {}, {}
        if s is not None:
            from .acrlayout import list_entries
            listed = {t: d for t, d in list_entries(s) if t}
            customer = {t: list(d.get("customer_definitions") or []) for t, d in (s.results or {}).items()
                        if d.get("customer_definitions")}
        return listed, customer

    def _custlist(self):
        """4.151.0 (CL1): {term: [(meaning, "Customer's list: name")]} from the customer's own lists."""
        import acrcustlist as CL
        s = self.session()
        return {t: [(m, CL.says(CL.names(d, m))) for m in d.get("client_definitions") or []]
                for t, d in ((s.results or {}) if s is not None else {}).items() if d.get("client_definitions")}

    # ------------------------------------------------------------ the two choosers
    def _set(self, box, items, keep=None):
        """The chooser filled when its items changed; the one picked kept, else the first. Returns the data picked."""
        had = box.currentData() if keep is None else keep
        if [(box.itemText(i), box.itemData(i)) for i in range(box.count())] != items:
            box.blockSignals(True); box.clear()
            for say, data in items:
                box.addItem(say, data)
            box.blockSignals(False)
        i = box.findData(had)
        box.blockSignals(True); box.setCurrentIndex(i if i >= 0 else 0 if items else -1); box.blockSignals(False)
        return box.currentData()

    def _draft_picked(self):
        self.f_base.blockSignals(True); self.f_base.clear(); self.f_base.blockSignals(False)   # the new draft's own pairs
        self.folded = set()
        self.fill()

    def pick_draft(self, volume):
        i = self.f_draft.findData(volume)
        if i >= 0:
            self.f_draft.setCurrentIndex(i)
        return self.f_draft.currentData()

    def fill(self):
        ws = self.host.ws
        listed, customer = self._lists()
        custlist = self._custlist()
        vols = BD.drafts(ws)
        import acrreadings as AR
        nums = AR.numbers(ws) if vols else {}
        was = self.f_draft.currentData()
        vol = self._set(self.f_draft, [(v, v) for v in vols], keep=vols[0] if vols and getattr(self, "_open", False) else None)
        self._open = False
        if vol != was:
            self.folded = set()
        prs = BD.pairs(ws, vol, nums) if vol else []
        base = self._set(self.f_base, prs) or AK.BEFORE
        self.rows = BD.rows(ws, vol, base, listed, customer, custlist) if vol and prs else []
        if self.rows or (vol and prs and CA.acts(ws, vol)):                       # DC4: what each line says and offers
            self.rows = CA.dress(ws, self.session(), vol, self.rows, listed, customer, custlist)
        self._counts = BD.counts(ws, listed, customer, custlist)
        self._tree()
        self._also(vol, vols)
        one = bool(vol) and not prs
        if one:
            self.first_say.setText(self._first_words(vol, nums))
        both = prs[self.f_base.currentIndex()][0] if prs and self.f_base.currentIndex() >= 0 else ""
        two = both.replace(" with ", " and ", 1)
        self._none = ("" if self.rows or not both else "Nothing changed between "
                      + ("the" + two[3:] if two.startswith("The ") else two) + ".")
        self.say_line()
        self.empty.setVisible(not vols)
        for x in (self.l_draft, self.f_draft):
            x.setVisible(bool(vols))
        for x in (self.l_base, self.f_base):
            x.setVisible(bool(prs))
        self.split.setVisible(bool(prs)); self.first.setVisible(one)
        CR.ready(self) if self.rows else None
        if self.current() is None or not self.current().get("place"):
            CR.put_away(self)                               # another draft, or a line with no place: no stale place
        self.b_again.setEnabled(bool(vol)); self.b_next.setEnabled(bool(self.rows))
        from . import acrtabcount as TC
        TC.refresh(self.host, {"acrchanges": sum(self._counts.values())})
        return self.rows

    def _tree(self):
        t = self.tree
        cur = self.current()
        t.blockSignals(True); t.clear()
        order, pick = [], None
        for head, rws in BD.grouped(self.rows):
            top = QTreeWidgetItem([f"{head} ({len(rws)})", ""])
            top.setData(0, ROW, head); top.setFlags(Qt.ItemIsEnabled)
            f = top.font(0); f.setBold(True); top.setFont(0, f)
            t.addTopLevelItem(top)
            for r in rws:
                it = QTreeWidgetItem([r["term"], r.get("shown") or r["said"]])
                it.setData(0, ROW, len(order)); it.setToolTip(1, r.get("shown") or r["said"])
                it.setForeground(0, D.color(TONE.get(r["kind"], "accent")))
                top.addChild(it)
                CR.dress(self, it, len(order), r)           # DC4: its actions on the line, its meanings under it
                if cur is not None and (cur["kind"], cur["term"]) == (r["kind"], r["term"]):
                    pick = it
                order.append(r)
            top.setExpanded(head not in self.folded)
        self.rows = order                                  # in the order shown
        t.blockSignals(False)
        if pick is not None:
            self._quiet = True                              # the line stays picked; its place and card stay as they are
            t.setCurrentItem(pick)
            self._quiet = False

    def _also(self, vol, vols):
        self._links = {}
        more = [v for v in vols if v != vol and self._counts.get(v)]
        none = [v for v in vols if v != vol and not self._counts.get(v) and len(AK.history(self.host.ws, v)) > 1]
        ink = D.tokens()["accent"]
        bits = []
        if more:
            links = []
            for i, v in enumerate(more):
                self._links[f"#d{i}"] = v
                links.append(f'<a href="#d{i}" style="color: {ink};">' + html.escape(f"{v} ({self._counts[v]})") + "</a>")
            bits.append("Also changed: " + ", ".join(links) + ".")
        if none:
            bits.append("No change: " + html.escape(", ".join(none)) + ".")
        self.also.setText(" ".join(bits))
        self.also.setVisible(bool(bits))

    def _first_words(self, vol, nums):
        import draftvols as DV
        s = self.session()
        n = 0
        if s is not None:
            try:
                n = sum(1 for t in DV.pending(s) if vol in ((s.results.get(t if isinstance(t, str) else t.get("term")) or {}).get("from_drafts") or []))
            except Exception:  # noqa: BLE001  the count is a courtesy
                diag.swallowed()
        lead = f"{BD.name(self.host.ws, vol, nums) or 'This reading'} is the first draft of {vol}."
        return lead + (f" Its {n} find{'' if n == 1 else 's'} to decide {'is' if n == 1 else 'are'} on Decide." if n else
                       " There is nothing to compare it with yet; its finds are on Decide.")

    # ------------------------------------------------------------ the lines
    def _items(self):
        out = {}
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            for j in range(top.childCount()):
                out[top.child(j).data(0, ROW)] = top.child(j)
        return out

    def current(self):
        it = self.tree.currentItem()
        i = it.data(0, ROW) if it is not None and it.parent() is not None else None
        return self.rows[i] if isinstance(i, int) and 0 <= i < len(self.rows) else None

    def select(self, i):
        it = self._items().get(i)
        if it is None:
            return None
        it.parent().setExpanded(True)
        same = self.tree.currentItem() is it
        self.tree.setCurrentItem(it); self.tree.scrollToItem(it)
        if same:
            self._picked()                                  # picked again: its place and card open again
        return self.rows[i]

    def next_change(self):
        if not self.rows:
            return None
        cur = self.current()
        i = self.rows.index(cur) if cur is not None else -1
        diag.activity("acronym_change_next")
        return self.select((i + 1) % len(self.rows))

    def say_line(self):
        """Above the list: that nothing changed, or the picked line's sentence in full (the list cuts a long one)."""
        r = self.current() if self.rows else None
        self.said.setText(getattr(self, "_none", "") or (f"{r['term']}: {r.get('shown') or r['said']}" if r is not None else ""))
        self.said.setVisible(bool(self.said.text()))

    def _picked(self):
        self.say_line()
        return CR.picked(self)

    def enter_line(self):
        return CR.enter(self)

    def actions(self, r):
        """[(what it says, what it does)] for a line: the actions it offers itself (acrchangerow)."""
        return CR.actions(self, r)

    def act(self, label):
        return CR.act(self, label)

    def row_links(self, i):
        return CR.links_of(self, i)

    def meaning_links(self, i):
        return CR.meaning_links(self, i)

    def meanings_of(self, i):
        return CR.meanings_of(self, i)

    def use_meaning(self, i, meaning):
        return CR.use_meaning(self, self.rows[i], meaning)

    def menu_labels(self):
        return [a for a, _f in CR.menu_items(self)]

    def read_again(self):
        """Read this draft again: the draft picked, read as Read again reads, its reading kept in place of the old one."""
        vol = self.f_draft.currentData()
        fp = getattr(self.host, "draftacr_page", None)
        if not vol or fp is None:
            return None
        fp.check(only=[vol])
        diag.activity("acronym_change_read_again")
        return self.fill()

    def open_decide(self):
        """P5: the first draft's finds, on Decide (4.212.0, AM3: no Showing; every find is there to decide)."""
        self.host.go("acronyms")
        return "acronyms"

    def open_current(self):
        r = self.current()
        if r is None:
            return None
        listed, _c = self._lists()
        if r["kind"] in (AK.FIG_CHANGED, AK.UNREAD):              # 4.124.0: a figure's line opens its row on Graphics
            self.host.go("graphics")
            gp = getattr(self.host, "graphics_page", None)
            if gp is not None:
                gp.search.setText(r["term"]); gp.fill()
            return "graphics"
        if r["term"] in listed:
            self.host.go("acrlist")
            lp = self.host.acrlist_page
            lp.f_search.setText(r["term"]); lp.fill(); lp.select([r["term"]])
            return "acrlist"
        self.host.go("acronyms")                          # 4.169.0 (NT4): a term not in the list is decided on Decide
        ap = self.host.acronym_page                       # 4.212.0 (AM3): opened at its find, with the card
        if getattr(ap, "one_view", False) and r["term"] in ((ap.session.results if ap.session is not None else {}) or {}):
            __import__("skqt.acrdecidetab", fromlist=["x"]).go_term(ap, r["term"])
        return "acronyms"
