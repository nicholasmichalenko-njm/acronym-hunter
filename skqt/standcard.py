"""The board "Where things stand" on the Overview (4.302.0, BD-C; claude/stationkeeper-where-things-stand-direction.md): a switch, By
Job or By Document; each row says its count, its state in words and its percentage (4.325.0), with a bar, and has one button; a row with rows under it
opens to them. The one orange button goes to where the person stopped. What the rows are: standboard.py. Nothing leaves
the PC.

StandCard(host): fill(board, stop), open_next(), toggle(key), by(view); go_to(host, row, stop): opens a row's tool on its document."""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy, QVBoxLayout, QWidget

import diag
import donelist as DL
import jobpeople as JP
import standboard as SB
from . import design as D
from .titlecase import keep, tc

TITLE, SAYS = "Where Things Stand", "Every job of the effort. Click a name to open its row"
VIEWS = (("jobs", "By Job"), ("docs", "By Document"))
WHOS = (("me", "Mine"), ("all", "Everyone"))             # 4.314.0 (BD-D, call a): whose rows are shown
WHOSE_KEY = "board_whose"                                # the person's own setting; Everyone until they pick
VIEW_KEY = "board_view"                                  # the person's own setting
TONE = {DL.COMPLETE: "ok", DL.IN_PROGRESS: "warn", DL.LOOK_AGAIN: "accent", DL.WAITING: "muted", DL.NOT_STARTED: "muted"}

JOBS = frozenset(DL.NAME.values()) | {SB.WHOLE_NAME}
HIGH = 50                                                # a row: a name and a line under it
WIDE = 176                                               # the state, its percentage and the bar
IN = 14                                                  # where the words start, past the arrow


class Line(QLabel):
    """One line of text, cut with an ellipsis where the row ends; the whole of it is the hover."""
    def __init__(self, text, color, bold=False):
        super().__init__(text)
        self.setTextFormat(Qt.PlainText); self.setToolTip(text); keep(self)
        D.themed(self, lambda t: f"color:{t[color]};" + ("font-weight:600;" if bold else ""))
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setPen(self.palette().color(self.foregroundRole()))
        r = self.contentsRect()
        p.drawText(r, Qt.AlignLeft | Qt.AlignVCenter, self.fontMetrics().elidedText(self.text(), Qt.ElideRight, r.width()))


class Name(QPushButton):
    """A row's name that opens it: the arrow and the name, cut with an ellipsis where the row ends."""
    def __init__(self, arrow, name):
        super().__init__((arrow + name).replace("&", "&&"))
        self.words = arrow + name

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.setText(self.fontMetrics().elidedText(self.words, Qt.ElideRight, self.width() - 4).replace("&", "&&"))


class Row(QFrame):
    def __init__(self, card, r, under=False):
        super().__init__()
        self.key, self.r = r["key"], r
        self.setObjectName("standRow"); self.setFixedHeight(HIGH)
        D.themed(self, lambda t: f"QFrame#standRow{{border:none;border-top:1px solid {t['border']};background:{t['surface2'] if under else 'transparent'};}}")
        g = QGridLayout(self); g.setContentsMargins(D.SPACE["xl"] if under else 0, 5, D.SPACE["s"], 5)
        g.setHorizontalSpacing(D.SPACE["m"]); g.setVerticalSpacing(1); g.setColumnStretch(0, 1)
        shown = tc(r["name"]) if r["name"] in JOBS else r["name"]     # a job's name is a title; a document's is as written
        kids, on = bool(r["kids"]), r["key"] in card.opened
        if kids:
            self.name = Name("▾  " if on else "▸  ", shown); self.name.setObjectName("standName"); self.name.setFlat(True)
            self.name.setCursor(Qt.PointingHandCursor); self.name.setToolTip(f"{shown}\nClick to {'close' if on else 'open'} the row")
            self.name.setAccessibleName(f"{r['name']}, {'open' if on else 'closed'}")
            D.themed(self.name, lambda t: f"QPushButton#standName{{border:none;min-height:0;background:transparent;text-align:left;padding:0;font-weight:600;color:{t['text']}}}"
                                          f"QPushButton#standName:hover{{text-decoration:underline}}QPushButton#standName:focus{{border-bottom:2px solid {t['accent']}}}")
            self.name.clicked.connect(lambda _c=False: card.toggle(self.key))
        else:
            self.name = Line(shown, "text", True)
        keep(self.name)                                  # a document's name, as written
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); self.name.setFixedHeight(20)
        if not kids and not under:
            self.name.setContentsMargins(IN, 0, 0, 0)
        g.addWidget(self.name, 0, 0)
        name = JP.own(card.given, r["key"])              # 4.314.0: given to a person; a draft that follows its job does not repeat it
        self.who = D.label(name, "muted", wrap=False); keep(self.who); self.who.setToolTip(f"Given to {name}"); self.who.setVisible(bool(name))
        g.addWidget(self.who, 0, 1, Qt.AlignRight | Qt.AlignVCenter)
        says = " ".join(x for x in (card.stop_words(r), r["says"]) if x)
        self.says = Line(says, "muted"); self.says.setFixedHeight(18); self.says.setContentsMargins(0 if under else IN, 0, 0, 0)
        g.addWidget(self.says, 1, 0)
        self.pages = D.label(r["pages"].split(" (")[0].split(",")[0], None, wrap=False); keep(self.pages)   # 33 of 30 pages
        self.pages.setToolTip(r["pages"])
        D.themed(self.pages, lambda t, k="warn" if r["over"] else "muted": f"color:{t[k]}")
        self.pages.setVisible(bool(r["pages"])); g.addWidget(self.pages, *((1, 1, 1, 1) if name else (0, 1, 2, 1)), Qt.AlignRight | Qt.AlignVCenter)
        tone = TONE[r["state"]]
        self.state = D.label(("✓ " if r["state"] == DL.COMPLETE else "") + r["state"], None, wrap=False)
        D.themed(self.state, lambda t: f"color:{t[tone]};font-weight:600"); self.state.setFixedWidth(WIDE); g.addWidget(self.state, 0, 2)
        n = SB.percent(r)
        self.pct = D.label(f"{n}%", "muted", wrap=False); g.addWidget(self.pct, 0, 2, Qt.AlignRight)
        self.bar = QProgressBar(); self.bar.setRange(0, 100); self.bar.setValue(n); self.bar.setTextVisible(False)
        self.bar.setFixedSize(WIDE, 6); self.bar.setAccessibleName(f"{r['name']}: {self.bar.value()} percent")
        D.themed(self.bar, lambda t: f"QProgressBar{{background:{t['border']};border:none;border-radius:3px;}}QProgressBar::chunk{{background:{t[tone]};border-radius:3px;}}")
        g.addWidget(self.bar, 1, 2)
        go = card.orange(r)
        words = ("Continue" if r["state"] in (DL.IN_PROGRESS, DL.NOT_STARTED) and go["key"] == card.stop_key() else go["button"] if go["button"] != "Open" else "Continue") \
            if go is not None else r["button"]
        self.btn = D.button(words, "primary" if go is not None else None, lambda: card.go(go or r))
        self.btn.setAccessibleName(f"{words}: {r['name']}"); self.btn.setMinimumWidth(104)
        g.addWidget(self.btn, 0, 3, 2, 1, Qt.AlignVCenter)


class StandCard(D.Card):
    def __init__(self, host):
        from .modes import settings
        self.host, self.board, self.shown, self.stop, self.next, self.opened, self.rows, self.given = host, None, None, None, "", set(), {}, {}
        self.view = (settings() or {}).get(VIEW_KEY) or "jobs"
        self.whose = (settings() or {}).get(WHOSE_KEY) or "all"
        self.tabs, seg = self._switch(VIEWS, self.view, self.by)
        self.whos, seg2 = self._switch(WHOS, self.whose, self.of)
        self.give_link = self._link("Whose jobs", "Give a job, or one document of it, to a person", self.give)
        self.settings_link = self._link("Effort settings", "What the effort is, who works on it, its stages, and where its files are", lambda: host.go("record"))   # 4.61.0
        super().__init__(TITLE, SAYS, actions=[self.give_link, self.settings_link], key=True)
        row = QWidget(); h = QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
        h.addWidget(seg2); h.addWidget(seg); h.addStretch(1); self.add(row)
        self.none = D.label("", "muted"); self.none.hide(); self.add(self.none)
        self.box = QWidget(); QVBoxLayout(self.box); self.add(self.box)

    def _switch(self, choices, now, pick):
        out, grp, seg = {}, QButtonGroup(self.host), QWidget()
        h = QHBoxLayout(seg); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(0)
        for k, words in choices:
            b = QPushButton(words); b.setCheckable(True); b.setObjectName("standView"); b.setCursor(Qt.PointingHandCursor); b.setChecked(k == now)
            D.themed(b, lambda t: f"QPushButton#standView{{border:1px solid {t['border_strong']};padding:3px 12px;background:{t['surface']};color:{t['text']};border-radius:0}}"
                                  f"QPushButton#standView:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}"
                                  f"QPushButton#standView:focus{{border:2px solid {t['accent']}}}")
            b.clicked.connect(lambda _c=False, k_=k: pick(k_)); grp.addButton(b); h.addWidget(b); out[k] = b
        return out, seg

    @staticmethod
    def _link(words, tip, does):
        b = QPushButton(words); b.setObjectName("link"); b.setFlat(True); b.setCursor(Qt.PointingHandCursor); b.setToolTip(tip)
        b.clicked.connect(lambda _c=False: does())
        return b

    # ------------------------------------------------------------ what the rows ask
    def stop_key(self):
        if not self.stop:
            return ""
        k = f"{self.stop['job']}|{self.stop.get('doc')}" if self.stop.get("doc") else self.stop["job"]
        return k if k in SB.every(self.board) else self.stop["job"]

    def stop_words(self, r):
        return SB.stop_says(self.stop) if self.stop and r["key"] == self.stop_key() and r["state"] != DL.COMPLETE else ""

    def orange(self, r):
        """The row this row's button goes to when it is the orange one: itself, or the one under it while it is closed."""
        if not self.next:
            return None
        if r["key"] == self.next:
            return r
        return None if r["key"] in self.opened else next((k for k in r["kids"] if k["key"] == self.next), None)

    # ------------------------------------------------------------ showing it
    def fill(self, board, stop=None):
        import roleaccess as RA
        from . import whosejobs as WJ
        from .modes import settings
        self.board, self.stop = board, stop
        prof, me = self.host.profile()[0], ((settings() or {}).get("my_name") or "").strip()
        may = lambda page: RA.allowed(prof, page)
        self.given = JP.given(self.host.ws) if board else {}
        self.give_link.setVisible(bool(board) and WJ.may_give(self.host))
        mine = SB.pick(board, lambda k: JP.mine(self.given, k, me, may)) if board else None
        self.shown = mine if self.whose == "me" else board
        self.next = SB.next_key(mine, stop) or (SB.next_key(board, stop, may) if self.whose != "me" else "") if board else ""
        words = ""
        if board and self.whose == "me":
            words = ("Put your name in Settings to see the jobs given to you." if not me else
                     "" if self.shown["jobs"] else "No job here is yours. Everyone shows them all.")
        elif board and not self.shown["jobs"]:
            words = "Every line of every job is left out."
        self.none.setText(words)
        self.none.setVisible(bool(self.none.text()))
        self.draw()
        return self.next

    def draw(self):
        v = self.box.layout(); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
        had = next((k for k, w in self.rows.items() if w.name.hasFocus()), None)
        while v.count():                                 # the name just clicked is in one: let its click finish first
            w = v.takeAt(0).widget()
            w.hide(); w.deleteLater()
        self.rows, seen = {}, False
        for r in (self.shown or {}).get(self.view) or []:
            for x, under in [(r, False)] + [(k, True) for k in r["kids"] if r["key"] in self.opened]:
                w = Row(self, x, under)
                if w.btn.property("kind") == "primary":
                    if seen:                             # one orange button, whatever the view repeats
                        w.btn.setProperty("kind", None)
                    seen = True
                v.addWidget(w); self.rows[x["key"]] = w
        if had in self.rows:
            self.rows[had].name.setFocus()
        return list(self.rows)

    def by(self, view):
        from .modes import save
        self.view = view
        for k, b in self.tabs.items():
            b.setChecked(k == view)
        save(**{VIEW_KEY: view})
        return self.draw()

    def of(self, whose):
        from .modes import save
        self.whose = whose
        for k, b in self.whos.items():
            b.setChecked(k == whose)
        save(**{WHOSE_KEY: whose})
        self.fill(self.board, self.stop)
        return list(self.rows)

    def give(self):
        from . import whosejobs as WJ
        if WJ.ask(self.host):
            self.fill(self.board, self.stop)

    def toggle(self, key):
        self.opened ^= {key}
        return self.draw()

    # ------------------------------------------------------------ what it does
    def go(self, r):
        diag.activity("board_row_opened")
        return go_to(self.host, r, self.stop if self.stop and r["key"] == self.stop_key() else None)

    def open_next(self):
        r = SB.every(self.board).get(self.next) if self.board and self.next else None
        return self.go(r) if r else self.host.go("library")


def go_to(host, r, stop=None):
    """Opens the row's tool, on its document when it has one and it is still there. stop: where the person was in it."""
    page, path = r["go"]["page"], r["go"].get("path") or ""
    if stop and (stop.get("page") or stop.get("term")) and r["state"] != DL.NOT_STARTED:
        page = SB.PAGE.get(stop.get("job"), page)            # back to the page or the term he stopped at
    ok = host.go(page)
    if ok is False:
        return ok
    try:
        if page == "techedit" and os.path.isfile(path):
            _pick_draft(host.techedit_page, path)
        elif page == "audit" and os.path.isfile(path):
            host.audit_page.show_file(path)
        elif page == "assign":
            _shred(host, r["go"].get("doc") or (stop or {}).get("doc"), stop or {})
            if r["go"].get("line") == "resolved" and not stop:              # 4.313.0 (G11): the passage itself
                __import__("skqt.reshredbar", fromlist=["x"]).open_next(host.assign_page)
        elif page == "acronyms":
            _acronyms(host.acronym_page, r["go"].get("volume"), (stop or {}).get("term"))
    except Exception:  # noqa: BLE001  the tool is open; the place in it is a help, not a need
        diag.swallowed()
    host.finish_line.refresh()
    return ok


def _pick_draft(pg, path):
    i = next((i for i in range(pg.draft.count()) if os.path.normcase(pg.draft.itemData(i) or "") == os.path.normcase(path)), -1)
    pg.draft.setCurrentIndex(i) if i >= 0 else pg.add_files([path])


def _shred(host, doc, stop):
    import donefacts as DF
    pg, want = host.assign_page, stop.get("file") or ""
    if not want and doc:
        lib = DF._lib(host.ws)
        d = lib.doc(doc)
        want = os.path.basename(lib.path_of(lib.latest(d)) or "") if d else ""
    i = pg.files.findText(want) if want else -1
    if i < 0 or want in pg.extract_entries:              # not read in yet: Shred says so; nothing starts by itself
        return False
    if pg.file != want:
        pg.files.setCurrentIndex(i)
    n = int(stop.get("page") or 0)
    if 1 < n <= len(pg.tops):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, lambda: pg.file == want and n <= len(pg.tops) and pg.view.verticalScrollBar().setValue(
            pg.view.mapFromScene(0, pg.tops[n - 1]).y() + pg.view.verticalScrollBar().value()))
    return True


def _acronyms(pg, volume, term):
    import draftvols as DV
    box = getattr(pg, "showing_box", None)
    if volume and box is not None:
        i = box.findData(f"{DV.FROM}: {volume}")
        if i >= 0:
            box.setCurrentIndex(i)
    return pg.select(term) if term else False


def place(host, step):
    """Where the person is in the tool now, kept with what they worked on last: {"doc", "file", "page", "term"}."""
    out = {}
    try:
        if step == "assign":
            pg = host.assign_page
            if pg.file:
                out["file"] = pg.file
                if pg.pdf and pg.tops:
                    out["page"] = pg._page_of(pg.view.mapToScene(pg.view.viewport().rect().center()).y()) + 1
        elif step == "acronyms":
            out["term"] = host.acronym_page.current() or ""
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return {k: v for k, v in out.items() if v}
