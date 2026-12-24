"""Which meaning wins (4.167.5, SF17).

His words, 2026-12-08 (sign-off of acronyms), on a database or a customer's list added part way through: "have a way to
decide what meanings they carry", and his "Yes" to making the choice explicit. 4.167.4 applied a late list at once and
listed the decided terms whose meaning differs; choosing still meant opening each term. Now one window lists every
decided term whose meaning in the effort's list is none the customer's lists or the Acronym Database give: the term,
your meaning, theirs (a choice when there are several, each named by where it is from), and Keep mine, Use theirs or Keep both (one row, both meanings, "a; b") on
the row; Keep all mine and Use all theirs for the lot; Apply. A Keep mine is remembered with the meaning it was kept
against, so the same difference is not asked again; a new meaning from a list is.

It opens by itself after a late list or database is read in, when there is something to decide, and from The list's
More menu: Which meaning wins.... Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel,
                               QRadioButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import diag
from . import design as D
from counted import s as _pl

TITLE = "Which meaning wins"
MORE = "Which meaning wins..."
KEPT = "meanings_kept"                      # in the effort's workspace: {term: [the meanings it was kept against, keyed]}


def _key(x):
    import acrcustlist as CL
    return CL._key(x)


def _kept(s):
    try:
        got = s.ws.get(KEPT) if s is not None and s.ws is not None else None
        return dict(got) if isinstance(got, dict) else {}
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return {}


def rows(s):
    """[{"term", "mine", "theirs": [{"definition", "from"}]}], A to Z: every decided term whose meaning in the effort's
    list is none of the customer's lists' or the database's, leaving out a difference already answered Keep mine."""
    if s is None or s.effort is None:
        return []
    import acrcustlist as CL, acrsuggest as AS
    res, lrows, kept = s.results or {}, s.effort.rows or {}, _kept(s)
    db = AS.differs_from_database(res)
    out = []
    for t, r in lrows.items():
        if str(r.get("Status", "")) == "Not a term":
            continue
        mine = " ".join(str(r.get("Definition", "") or "").split())
        if not mine or mine.startswith("["):
            continue
        d = res.get(t) or {}
        import acrfix as F
        theirs, seen = [], {_key(m) for m in F.meanings(mine)}     # a term kept with both meanings holds each
        if CL.against(d, mine) == "differs":
            for m in CL._meanings(d):
                if _key(m) not in seen:
                    seen.add(_key(m)); theirs.append({"definition": m, "from": CL.says(CL.names(d, m))})
        if t in db:
            for m in db[t][1]:
                if _key(m) not in seen:
                    seen.add(_key(m)); theirs.append({"definition": m, "from": "Your database"})
        if not theirs:
            continue
        if {_key(x["definition"]) for x in theirs} <= set(kept.get(t) or []):
            continue                                   # answered Keep mine against these very meanings
        out.append({"term": t, "mine": mine, "theirs": theirs})
    return sorted(out, key=lambda x: x["term"].casefold())


def decide(s, choices):
    """choices: {term: None (keep mine), the meaning to use, or ("both", the meaning to add)}. Uses the chosen meanings; remembers each Keep mine with
    the meanings it was kept against. Returns (used, kept)."""
    if s is None:
        return 0, 0
    by = {r["term"]: r for r in rows(s)}
    kept_now, used, kept = _kept(s), 0, 0
    for t, pick in choices.items():
        if t not in by:
            continue
        if isinstance(pick, tuple) and pick[0] == "set":   # Choose meanings...: any number, chosen in Meanings
            if s.list_definition(t, pick[1]):
                used += 1
            kept_now.pop(t, None)
        elif isinstance(pick, tuple):                    # Keep both (4.167.5; his words: "Efforts will sometimes have
            if s.list_definition(t, f"{by[t]['mine']}; {pick[1]}"):   # multiple definitions for the same acronym")
                used += 1
            kept_now.pop(t, None)
        elif pick:
            if s.list_definition(t, pick):
                used += 1
            kept_now.pop(t, None)
        else:
            kept_now[t] = sorted(set(kept_now.get(t) or []) | {_key(x["definition"]) for x in by[t]["theirs"]})
            kept += 1
    try:
        s.ws.set(KEPT, kept_now)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    s.save()
    diag.activity("meaning_wins_decided", n=used + kept)
    return used, kept


class Window(QDialog):
    def __init__(self, page, parent=None):
        super().__init__(parent or page)
        self.page, self.s = page, page.session
        self.setWindowTitle(TITLE)
        self.resize(860, 480)
        v = QVBoxLayout(self)
        self.items = rows(self.s)
        v.addWidget(D.label(f"{len(self.items)} term{_pl(len(self.items))} in your list have a meaning the customer's lists or your database "
                            "do not give. Choose which wins for each; nothing changes until Apply.", "muted"))
        self.resize(980, 480)
        t = self.table = QTableWidget(len(self.items), 4)
        t.setHorizontalHeaderLabels(["Term", "Your meaning", "Their meaning", "Which wins"])
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.NoSelection)
        hh = t.horizontalHeader()
        hh.setSectionResizeMode(1, QHeaderView.Stretch); hh.setSectionResizeMode(2, QHeaderView.Stretch)
        self.combos, self.groups = {}, {}
        for i, r in enumerate(self.items):
            t.setItem(i, 0, QTableWidgetItem(r["term"]))
            t.setItem(i, 1, QTableWidgetItem(r["mine"]))
            c = QComboBox()
            for x in r["theirs"]:
                c.addItem(f"{x['definition']}  ({x['from']})", x["definition"])
            t.setCellWidget(i, 2, c)
            box = QWidget(); h = QHBoxLayout(box); h.setContentsMargins(4, 0, 4, 0)
            g = QButtonGroup(box)
            mine, theirs, both = QRadioButton("Keep mine"), QRadioButton("Use theirs"), QRadioButton("Keep both")
            both.setToolTip("Both meanings on the term's row (Program Manager; Project Management); Check the drafts "
                            "takes either as the spelled-out first use")
            mine.setChecked(True)
            g.addButton(mine, 0); g.addButton(theirs, 1); g.addButton(both, 2)
            h.addWidget(mine); h.addWidget(theirs); h.addWidget(both)
            ch = QRadioButton("Choose...")                    # 4.167.5: more than two, a database one, or a new one
            ch.setToolTip("Tick any number of meanings: yours, the customer's, your database's, or a new one")
            g.addButton(ch, 3); h.addWidget(ch)
            ch.clicked.connect(lambda _c=False, r=r: self.choose(r["term"]))
            t.setCellWidget(i, 3, box)
            t.setRowHeight(i, 36)
            self.combos[r["term"]], self.groups[r["term"]] = c, g
        v.addWidget(t, 1)
        b = QHBoxLayout()
        b.addWidget(D.button("Keep all mine", "ghost", lambda: self.all(0)))
        b.addWidget(D.button("Use all theirs", "ghost", lambda: self.all(1)))
        b.addStretch(1)
        b.addWidget(D.button("Cancel", "ghost", self.reject))
        self.b_apply = D.button("Apply", "primary", self.apply)
        b.addWidget(self.b_apply)
        v.addLayout(b)

    def choose(self, term, run=True):
        from . import meanpick as MP
        r = next(x for x in self.items if x["term"] == term)
        self.chosen = getattr(self, "chosen", {})

        def done(text):
            self.chosen[term] = text
            self.groups[term].button(3).setText(f"Chosen: {text}" if len(text) < 40 else "Chosen")
            self.groups[term].button(3).setChecked(True)
        w = MP.Window(self.page, term, r["mine"], parent=self, on_done=done)
        for c in w.boxes:                                # theirs, ticked too, so a third is one tick away
            if any(c.meaning == x["definition"] for x in r["theirs"]):
                c.setChecked(True)
        if run:
            w.open()
        return w

    def all(self, which):
        for g in self.groups.values():
            g.button(which).setChecked(True)

    def choices(self):
        def one(t, g):
            k = g.checkedId()
            if k == 3 and getattr(self, "chosen", {}).get(t):
                return ("set", self.chosen[t])
            return self.combos[t].currentData() if k == 1 else (("both", self.combos[t].currentData()) if k == 2 else None)
        return {t: one(t, g) for t, g in self.groups.items()}

    def apply(self):
        used, kept = decide(self.s, self.choices())
        try:
            self.page.host.toast(f"Which meaning wins: {used} changed (their meaning, or both), {kept} keep yours.")
            for p in (getattr(self.page.host, "acronym_page", None), getattr(self.page.host, "acrlist_page", None)):
                if p is not None and hasattr(p, "fill"):
                    p.fill()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        self.accept()
        return used, kept


def open_window(page, run=True):
    """The window, when there is a difference to decide (else a toast says so). Returns the window or None."""
    s = getattr(page, "session", None)
    if not rows(s):
        try:
            page.host.toast("Every meaning in your list agrees with the customer's lists and your database, or you kept it.")
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return None
    w = Window(page)
    page.meanwins = w
    if run:
        w.open()                                    # not modal to the scan: the page stays usable behind it
    return w
