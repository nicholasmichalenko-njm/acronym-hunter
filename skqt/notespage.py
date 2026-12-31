"""Notes, the last tab of Overview (4.330.0, NT-1 of claude/stationkeeper-overview-direction.md, "Notes"; open item 259): every
note of the effort in one list. To Sort is on top, what nobody has sent or kept yet; then every other note. Each says its
name, topics (by name, with their color), who, when and where it went. Find looks in the words; Filter and Group By take
topic, person, date or place. The note picked is beside the list, to read, change, send, keep or delete.

A change is kept when the note is left. noteslist.py, notetopics.py and quicknote.py hold the rules (No AI); nothing leaves
the PC."""
import datetime

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QScrollArea, QSplitter,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import diag
import effortrec as R
import noteslist as NB
import notetopics as NT
import ideanotes as IN
import notesend as NS
import quicknote as QN
from saydate import day as say_day, moment as say_moment
from . import design as D, quicknote as QNV
from .notetopicsview import Topics, open_topics
from .titlecase import keep

COLS = ("Name", "Topics", "Who", "When", "Sent To")
GROUPS = (("", "Not Grouped"), ("topic", "Topic"), ("person", "Person"), ("date", "Date"), ("place", "Place"))
DAYS = (("Today", 0), ("Last 7 Days", 6), ("Last 30 Days", 29))
TO_SORT, THE_REST = "To Sort", "Notes"


class SentRow(QWidget):
    """One place a note was sent to: where, by whom and when, and the way back."""
    def __init__(self, page, rec, e):
        super().__init__()
        self.entry = e
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
        kind = e["place"].get("kind")
        where = NS.words(rec, e)
        where = f"{NS.NAMES[kind]}: {where}" if kind in ("section", "deliverable", "heading") else where
        self.words = keep(D.label(f"{where}, by {e.get('who', '')}, {say_day(str(e.get('at') or '')[:10])}")); self.words.setTextFormat(Qt.PlainText)
        self.words.setToolTip("What was sent: " + e.get("text", "")[:600]); v.addWidget(self.words)
        r = QHBoxLayout(); r.setSpacing(D.SPACE["xs"]); v.addLayout(r)
        self.changed = D.Pill("Changed Since Sent", "warn"); r.addWidget(self.changed)
        self.again = D.button("Send Again", "ghost", lambda: page.again(e), "Sends the note's words now in place of what was sent"); r.addWidget(self.again)
        self.back = D.button("Take Back", "ghost", lambda: page.take_back(e), "Takes it out of there. The note stays"); r.addWidget(self.back)
        for b, what in ((self.again, "Send Again"), (self.back, "Take Back")):
            b.setAccessibleName(f"{what}: {where}")
        r.addStretch(1)
        is_new = NS.changed(rec, e)
        self.changed.setVisible(is_new); self.again.setVisible(is_new and kind != "heading" and (kind != "section" or bool(e["place"].get("id"))))
        if kind == "heading":                               # 4.363.0: the heading is the outline's now
            self.back.setToolTip("The note no longer lists it. The heading stays on Outline")


class NotesPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host, self.shown, self.now, self.by, self.only, self._filling = host, [], None, "", {}, False
        self.sent_rows = []
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        self.empty = D.EmptyState("No notes yet", "Add a Note, at the top right of every page, catches what you heard, decided or need to remember. "
                                  "It lands here.", "Add a Note", lambda: self.host.note_btn.click())
        v.addWidget(self.empty, 1)
        self.body = QWidget(); b = QVBoxLayout(self.body); b.setContentsMargins(0, 0, 0, 0); b.setSpacing(D.SPACE["m"]); v.addWidget(self.body, 1)
        top = QHBoxLayout(); top.setSpacing(D.SPACE["s"]); b.addLayout(top)
        self.search = QLineEdit(); self.search.setPlaceholderText("Find in the notes"); self.search.setClearButtonEnabled(True); self.search.setMaximumWidth(280)
        self.search.textChanged.connect(lambda _t: self.fill()); top.addWidget(self.search, 1)
        self.filter_btn = D.button("Filter", None, None, "Only the notes with a topic, by a person, from some days or sent to a place")
        self.filter_menu = QMenu(self.filter_btn); self.filter_menu.aboutToShow.connect(self.fill_filter); self.filter_btn.setMenu(self.filter_menu)
        keep(self.filter_btn); top.addWidget(self.filter_btn)
        self.clear_btn = D.button("Show All", "ghost", self.show_all); top.addWidget(self.clear_btn)
        lab = D.label("Group By", "muted", wrap=False); self.group = QComboBox(); lab.setBuddy(self.group); self.group.setAccessibleName("Group By")
        for k, n in GROUPS:
            self.group.addItem(n, k)
        self.group.activated.connect(lambda _i: self.set_group(self.group.currentData())); top.addWidget(lab); top.addWidget(self.group)
        top.addStretch(1)
        self.topics_btn = D.button("Topics...", None, lambda: self.open_topics(), "Name, color, add or remove topics"); top.addWidget(self.topics_btn)
        self.split = QSplitter(Qt.Horizontal); self.split.setChildrenCollapsible(False); b.addWidget(self.split, 1)
        left = QWidget(); lv = QVBoxLayout(left); lv.setContentsMargins(0, 0, 0, 0)
        self.tree = QTreeWidget(); self.tree.setHeaderLabels(COLS); self.tree.setRootIsDecorated(False); self.tree.setIndentation(D.SPACE["m"])
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection); self.tree.setEditTriggers(QAbstractItemView.NoEditTriggers); self.tree.setAccessibleName("Notes")
        h = self.tree.header(); h.setStretchLastSection(False); h.setSectionResizeMode(0, QHeaderView.Stretch); h.setSectionResizeMode(4, QHeaderView.Interactive)
        for i, wd in ((1, 130), (2, 76), (3, 64), (4, 130)):
            self.tree.setColumnWidth(i, wd)
        self.tree.currentItemChanged.connect(lambda it, _was: self._picked(it)); lv.addWidget(self.tree, 1)
        self.none = D.label("No note matches.", "muted"); lv.addWidget(self.none)
        self.split.addWidget(left); self.split.addWidget(self._side()); self.split.setStretchFactor(0, 3); self.split.setStretchFactor(1, 2); self.split.setSizes([720, 400])

    def _side(self):
        self.side = QFrame(); self.side.setObjectName("card"); self.side.setMinimumWidth(340)
        s = QVBoxLayout(self.side); s.setContentsMargins(*(D.SPACE["m"],) * 4); s.setSpacing(D.SPACE["s"])
        self.name = QLineEdit(); self.name.setAccessibleName("Name"); self.name.setToolTip("The note's name. Left empty, it is the first words"); s.addWidget(self.name)
        self.by_line = keep(D.label("", "muted")); self.by_line.setTextFormat(Qt.PlainText); s.addWidget(self.by_line)
        self.text = QPlainTextEdit(); self.text.setAccessibleName("The note"); self.text.setTabChangesFocus(True); s.addWidget(self.text, 1)
        self.topics = Topics(self.host); self.topics.changed.connect(lambda ids: self._topics(ids)); s.addWidget(self.topics)
        box = QWidget(); self.sent = QVBoxLayout(box); self.sent.setContentsMargins(0, 0, 0, 0); self.sent.setSpacing(D.SPACE["xs"])
        self.sent_area = QScrollArea(); self.sent_area.setWidgetResizable(True); self.sent_area.setFrameShape(QFrame.NoFrame); self.sent_area.setWidget(box)
        self.sent_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); s.addWidget(self.sent_area)
        self.sent_says = keep(D.label("", "muted")); self.sent_says.hide(); s.addWidget(self.sent_says)
        r = QHBoxLayout(); r.setSpacing(D.SPACE["s"]); s.addLayout(r)
        self.send_btn = D.button("Send To", None, None, "Where the note is also needed. The note stays here and says where it went")
        self.send_m = QMenu(self.send_btn); self.send_m.aboutToShow.connect(lambda: QNV.send_menu(self.send_m, self.host, self.send)); self.send_btn.setMenu(self.send_m)
        keep(self.send_btn); self.text.selectionChanged.connect(self._say_send)
        self.keep_btn = D.button("Keep as a Note", None, lambda: self.keep_it(), "Nothing more to do with it: it leaves To Sort and stays under Notes")
        self.del_btn = D.button("Delete", "ghost", lambda: self.delete())
        r.addWidget(self.send_btn); r.addWidget(self.keep_btn); r.addStretch(1); r.addWidget(self.del_btn)
        for x in (self.name, self.text):
            x.installEventFilter(self)
        return self.side

    # ------------------------------------------------------------------ the record
    @property
    def rec(self):
        h = self.host
        return R.Record(h.ws.root) if getattr(h, "ws", None) is not None else None

    def refresh(self):
        """The page is shown, or a note was added."""
        root = self.host.ws.root if self.rec is not None else None
        if root != getattr(self, "_root", None):               # another effort: nothing of the last one stays
            self._root, self.now, self.only = root, None, {}
            self.search.blockSignals(True); self.search.clear(); self.search.blockSignals(False)
        self.keep_changes()
        return self.fill()

    def fill(self, pick=None):
        rec = self.rec
        some = rec is not None and bool(NB.waiting(rec) or NB.rest(rec))
        self.empty.setVisible(not some); self.body.setVisible(some)
        if not some:
            self.now = None
            return 0
        cfg = self.host.config_dir
        look = NT.book(rec, cfg)
        placed = {n["id"]: QN.placed(rec, n) for n in NB.waiting(rec) + NB.rest(rec)}

        def kinds(n):
            return list(dict.fromkeys(k for k, _w in placed[n["id"]]))
        got = [NB.only(rec, NB.find(rec, xs, self.search.text(), cfg), placed=kinds, **self.only) for xs in (NB.waiting(rec), NB.rest(rec))]
        rest = NB.groups(rec, got[1], self.by, cfg, placed=kinds, place_names=dict(QN.PLACES)) if self.by else [(THE_REST, got[1])]
        self.shown = [(k, xs) for k, xs in [(TO_SORT, got[0])] + rest if xs]
        want = pick or self.now
        self._filling = True
        self.tree.clear()
        first = hit = None
        for head, xs in self.shown:
            g = QTreeWidgetItem([f"{head} ({len(xs)})"]); g.setFlags(Qt.ItemIsEnabled); f = g.font(0); f.setBold(True); g.setFont(0, f)
            self.tree.addTopLevelItem(g); g.setFirstColumnSpanned(True)
            for n in xs:
                ts = NT.of(rec, cfg, n, look)
                it = QTreeWidgetItem([NB.name_of(n), ", ".join(t["name"] for t in ts), n.get("who") or "", say_day(n["at"][:10]) if n.get("at") else "",
                                      ", ".join(w for _k, w in placed[n["id"]])])
                it.setData(0, Qt.UserRole, n["id"]); it.setIcon(0, D.dot_icon(ts[0]["color"] if ts else "#00000000")); it.setToolTip(0, n["text"][:600]); it.setSizeHint(0, QSize(0, 28))
                for c in (1, 4):
                    it.setToolTip(c, it.text(c))
                g.addChild(it)
                first = first or it
                hit = hit or (it if n["id"] == want else None)
        self.tree.expandAll()
        self.none.setVisible(not self.shown); self.side.setVisible(bool(self.shown))
        self.clear_btn.setVisible(bool(self.only or self.search.text()))
        self._say_filter(look)
        self._filling = False
        if hit or first:
            self.tree.setCurrentItem(hit or first)
        else:
            self.now = None
        return sum(len(xs) for _h, xs in self.shown)

    def item_of(self, nid):
        for i in range(self.tree.topLevelItemCount()):
            g = self.tree.topLevelItem(i)
            for k in range(g.childCount()):
                if g.child(k).data(0, Qt.UserRole) == nid:
                    return g.child(k)
        return None

    def select(self, nid):
        it = self.item_of(nid)
        if it is None:
            return False
        self.tree.setCurrentItem(it); self.tree.scrollToItem(it)
        return True

    def open_note(self, nid):
        """From a place a note was sent to: this note, whatever was filtered."""
        self.show_all()
        return self.select(nid)

    # ------------------------------------------------------------------ the note beside the list
    def _picked(self, it):
        if self._filling or it is None or not it.data(0, Qt.UserRole):
            return
        nid = it.data(0, Qt.UserRole)
        self.keep_changes()
        self.now = nid
        self.show_note()

    def show_note(self):
        n = NB.get(self.rec, self.now) if self.now else None
        if n is None:
            return
        self._loaded = (n["id"], n["text"], n.get("name") or "")
        self.name.setText(n.get("name") or ""); self.name.setPlaceholderText(NB.name_of(n))
        self.text.setPlainText(n["text"])
        said = ", ".join(x for x in (n.get("who") or "", say_moment(n["at"]) if n.get("at") else "") if x)
        self.by_line.setText(said                                                            # 4.378.0 (D82, 2): "6:24 a.m." has its period
                             + (("" if said.endswith(".") else ".") + f" From {IN.came_from(n)}" if IN.came_from(n) else ""))      # 4.363.0: the customer's words
        self.topics.set_ids(n.get("topics") or [])
        self.keep_btn.setVisible(bool(n.get("sort")))
        while self.sent.count():
            w = self.sent.takeAt(0).widget()
            if w is not None:
                w.hide(); w.deleteLater()
        self.draw_sent(n)

    def draw_sent(self, n):
        """4.331.0 (NT-2): a row for each place it was sent to; what an earlier version pointed it at has no way back."""
        rec = self.rec
        got = NS.of_note(rec, n["id"])
        self.sent_rows = [SentRow(self, rec, e) for e in got]
        for r in self.sent_rows:
            self.sent.addWidget(r)
        mine = {(e["place"].get("kind"), NS.words(rec, e)) for e in got}
        old = [w for k, w in QN.placed(rec, n) if (k, w) not in mine]
        for w in old:
            self.sent.addWidget(keep(D.label("Sent to: " + w, "muted")))
        self.sent_area.setVisible(bool(got or old))
        for i in range(self.sent.count()):
            self.sent.itemAt(i).widget().ensurePolished()
        tall = sum(self.sent.itemAt(i).widget().sizeHint().height() + D.SPACE["xs"] for i in range(self.sent.count()))
        self.sent_area.setFixedHeight(min(260, tall + D.SPACE["s"]))      # past that it scrolls: the note keeps its room
        self.sent_says.hide()
        self._say_send()

    # ------------------------------------------------------------------ all of it, or the words highlighted
    def picked(self):
        return self.text.textCursor().selectedText().replace("\u2029", "\n").replace("\u2028", "\n").strip()

    def _say_send(self):
        self.send_btn.setText("Send Highlighted To" if self.picked() else "Send To")

    def _say(self, words):
        self.sent_says.setText(words); self.sent_says.setVisible(bool(words))

    def again(self, e):
        """Send Again: the note's words now, in place of what was sent: all of them, or for a part the words highlighted now."""
        self.keep_changes()
        part = "" if e.get("whole") else self.picked()
        if not e.get("whole") and not part:
            self._say("Highlight the words to send, then press Send Again.")
            return None
        if e["place"].get("kind") == "truth":
            got = QNV.send(self.host, self.now, "truth", part)
            stays = got and NS.take_back(self.rec, e["id"], who=self._who()) == "stays"
        else:
            stays = NS.stays(self.rec, e)
            got = NS.again(self.rec, e["id"], part, who=self._who())
        if got:
            self._after("The first one was changed there since, so it stays too." if stays else "")
        return got

    def take_back(self, e):
        self.keep_changes()
        got = NS.take_back(self.rec, e["id"], who=self._who())
        self._after("Somebody has changed it there since, so it stays there. The note no longer lists it." if got == "stays" else "")
        return got

    def _after(self, words=""):
        QNV.told(self.host)
        self.fill(self.now)
        self._say(words)

    def keep_changes(self):
        """The words and the name typed are kept. True when something changed."""
        was = getattr(self, "_loaded", None)
        if not was or was[0] != self.now or self.rec is None:
            return False
        text, name = self.text.toPlainText(), " ".join(self.name.text().split())
        if (text, name) == was[1:]:
            return False
        if not text.strip():                                # a note is never emptied by accident: Delete is the way
            text = was[1]
            self.text.setPlainText(text)                    # shown again, or the page would say the note is empty
            if name == was[2]:
                return False
        self._loaded = (was[0], text, name)
        ok = NB.edit(self.rec, was[0], text=text, name=name, who=self._who())
        if ok:
            diag.activity("note_edited")
            it, n = self.item_of(was[0]), NB.get(self.rec, was[0])
            if it is not None:                              # its row says the new name; the list is not drawn again under a click
                it.setText(0, NB.name_of(n)); it.setToolTip(0, n["text"][:600])
            self.name.setPlaceholderText(NB.name_of(n))
        return ok

    def eventFilter(self, o, e):
        if QEvent is not None and e.type() == QEvent.FocusOut and o in (self.name, self.text):
            self.keep_changes()
        return False

    def hideEvent(self, e):
        self.keep_changes()
        super().hideEvent(e)

    @staticmethod
    def _who():
        from . import sharedfacts as SF
        return SF.who() or None

    def _topics(self, ids):
        self.keep_changes()
        NB.edit(self.rec, self.now, topics=ids, who=self._who(), config_dir=self.host.config_dir)
        self.fill(self.now)

    def send(self, target, _words="", answer=None):
        part = self.picked()
        self.keep_changes()
        got = QNV.send(self.host, self.now, target, part, answer)
        if got:
            diag.activity("note_sent")
            self._after()
        return got

    def keep_it(self):
        self.keep_changes()
        NB.file(self.rec, self.now)
        self.fill(self.now)

    def delete(self):
        n = NB.get(self.rec, self.now)
        if n is None or QMessageBox.question(self, "Delete the Note", self.delete_words(n)) != QMessageBox.Yes:
            return False
        self._loaded = None
        NB.delete(self.rec, n["id"])
        self.now = None
        self.fill()
        return True

    def delete_words(self, n):
        went = list(dict.fromkeys(NS.words(self.rec, e) for e in NS.of_note(self.rec, n["id"])))
        return f"Delete \"{NB.name_of(n)}\"?" + (f"\n\nIt was sent to: {', '.join(went)}. What was sent stays there, with this note's name as its source." if went else "")

    # ------------------------------------------------------------------ filter and group
    def set_group(self, by):
        self.by = by or ""
        self.group.setCurrentIndex(max(0, self.group.findData(self.by)))
        self.fill()

    def set_filter(self, **which):
        """topic, who, place, first (a day), one or more; "" takes one off."""
        self.only = {k: v for k, v in dict(self.only, **which).items() if v}
        self.fill()

    def show_all(self):
        self.only = {}
        self.search.blockSignals(True); self.search.clear(); self.search.blockSignals(False)
        self.fill()

    def _say_filter(self, look):
        o, says = self.only, []
        if o.get("topic"):
            says.append(NB.NO_TOPIC if o["topic"] == "-" else look.get(o["topic"], {}).get("name", ""))
        says += [o.get("who") or "", dict(QN.PLACES).get(o.get("place"), "")]
        if o.get("first"):
            back = (datetime.date.today() - datetime.date.fromisoformat(o["first"])).days
            says.append(next((n for n, d in DAYS if d == back), "Since " + o["first"]))
        says = [s for s in says if s]
        self.filter_btn.setText(("Filter: " + ", ".join(says)).replace("&", "&&") if says else "Filter")

    def fill_filter(self):
        m, rec, o = self.filter_menu, self.rec, self.only
        m.clear()
        notes, look = NB.waiting(rec) + NB.rest(rec), NT.book(rec, self.host.config_dir)
        used = {t for n in notes for t in n.get("topics") or []}

        def sub(title, key, rows):
            s = m.addMenu(title); s.setEnabled(bool(rows))
            for words, val, icon in rows:
                a = s.addAction(words.replace("&", "&&")); a.setCheckable(True); a.setChecked(o.get(key) == val)
                if icon:
                    a.setIcon(D.dot_icon(icon))
                a.triggered.connect(lambda on, val=val: self.set_filter(**{key: val if on else ""}))
        sub("Topic", "topic", [(t["name"], i, t["color"]) for i, t in look.items() if i in used] + [(NB.NO_TOPIC, "-", "")])
        sub("Person", "who", [(x, x, "") for x in sorted({n.get("who") or "" for n in notes} - {""}, key=str.casefold)])
        today = datetime.date.today()
        sub("Date", "first", [(x, (today - datetime.timedelta(days=d)).isoformat(), "") for x, d in DAYS])
        went = {k for n in notes for k, _w in QN.placed(rec, n)}
        sub("Sent To", "place", [(w, k, "") for k, w in QN.PLACES if k in went])
        return m

    def open_topics(self, run=True):
        d = open_topics(self.host, self, run)
        if run:
            self.fill(self.now)
        return d
