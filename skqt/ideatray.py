"""The idea tray on the Outline page (4.89.0; step S6 of claude/stationkeeper-shred-structure-and-customer-facts-
direction-2026-11-24.md). A pane at the right of the Outline tab, opened by the Idea tray button above the outline (it
says how many cards are not yet placed). Cards come from Shred (Send to idea tray, K, in the three passes), from + Idea
(typed), and from More (the evaluation factors, the customer headings marked in Shred). Key points captured before and
pieces sent with Send to Outline show here too (ideas.py).

Drag a card between two headings of the outline: it becomes a heading there. Drop it on a heading: a writing note for
that section, in the setup with its source. Select two or more and right-click > Make one heading from these. Each is
one Undo step (Ctrl+Z on the Outline page). Right-click also has Park, Edit... and Back to the tray; double-click
edits a card of our own, opens the marking for a To mark card, and Shred for a key point. Rules only (No AI)."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLineEdit,
                               QListWidget, QListWidgetItem, QMenu, QPlainTextEdit, QVBoxLayout, QFormLayout)

import diag
import ideas as I
from . import design as D

TITLE = "Idea tray"
WIDTH = 340


def rec_of(host):
    try:
        import effortrec as RR
        return RR.Record(host.ws.root) if host.ws is not None else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


class CardList(QListWidget):
    def __init__(self, tray):
        super().__init__()
        self.tray = tray
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setDragEnabled(True); self.setDragDropMode(QAbstractItemView.DragOnly)
        self.setWordWrap(True); self.setSpacing(2)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda pos: tray.menu(run=True, at=self.viewport().mapToGlobal(pos)))
        self.itemDoubleClicked.connect(lambda it: tray.open_card(it.data(Qt.UserRole)))


class _Drops(QObject):
    """On the outline tree's viewport: a card dragged from the tray. Above or below a heading (the top or bottom
    quarter of its row): a heading there; on it: a writing note."""
    def __init__(self, tray, tree):
        super().__init__(tree)
        self.tray, self.tree = tray, tree

    def eventFilter(self, obj, e):
        t = e.type()
        if t in (QEvent.DragEnter, QEvent.DragMove, QEvent.Drop) and getattr(e, "source", lambda: None)() is self.tray.list:
            if t == QEvent.Drop:
                lab, where = self.target(e.position().toPoint())
                e.setDropAction(Qt.CopyAction); e.accept()
                self.tray.dropped(self.tray.selected(), lab, where)
            else:
                e.setDropAction(Qt.CopyAction); e.accept()
            return True
        return False

    def target(self, pt):
        it = self.tree.itemAt(pt)
        if it is None:
            return None, "after"
        lab = it.data(0, Qt.UserRole)
        con = it.data(0, Qt.UserRole + 1)
        if not lab and con:                                  # a placed item: into its section
            return con[2], "into"
        r = self.tree.visualItemRect(it)
        y = pt.y() - r.top()
        return lab, ("before" if y < r.height() / 4 else "after" if y > r.height() * 3 / 4 else "into")


class IdeaDialog(QDialog):
    def __init__(self, parent, c=None):
        super().__init__(parent)
        self.setWindowTitle("Idea")
        f = QFormLayout(self)
        self.title = QLineEdit((c or {}).get("title", "")); self.title.setPlaceholderText("A short title")
        f.addRow("Title:", self.title)
        self.note = QPlainTextEdit((c or {}).get("note", "")); self.note.setPlaceholderText("Optional: what to say, or why")
        self.note.setFixedHeight(90)
        f.addRow("Note:", self.note)
        self.tag = QComboBox(); self.tag.addItems(list(I.OWN_TAGS))
        self.tag.setCurrentIndex(max(0, self.tag.findText((c or {}).get("tag", "Theme"))))
        f.addRow("Tag:", self.tag)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        f.addRow(bb)

    def answer(self):
        return {"title": self.title.text(), "note": self.note.toPlainText(), "tag": self.tag.currentText()}


class IdeaTray(QFrame):
    def __init__(self, op):
        super().__init__()
        self.op, self.host = op, op.host
        self.setObjectName("card")
        self.setMinimumWidth(260)
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["m"], D.SPACE["m"], D.SPACE["m"], D.SPACE["m"]); v.setSpacing(D.SPACE["s"])
        v.addWidget(D.label(TITLE, "h3"))
        self.state = D.label("", "muted"); v.addWidget(self.state)
        self.list = CardList(self); v.addWidget(self.list, 1)
        self.hint = D.label("Drag a card between two headings to make it a heading, or onto a heading to make it a writing "
                            "note. Right-click for more.", "muted")
        v.addWidget(self.hint)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); v.addLayout(row)
        self.b_add = D.button("+ Idea", "primary", lambda: self.add(), "Type an idea: a title, a note and a tag")
        row.addWidget(self.b_add)
        self.b_more = D.button("More", "ghost", None, "Cards in one step")
        m = self.more_menu = QMenu(self.b_more)
        m.addAction("Add the evaluation factors", lambda: self.add_factors())
        m.addAction("Add the customer headings", lambda: self.add_heads())
        self.b_more.setMenu(m)
        row.addWidget(self.b_more); row.addStretch(1)
        self._drops = None

    # ------------------------------------------------------------------ what it holds
    def M(self):
        return self.op.M()

    def hook(self):
        """Once the outline tree exists: take the tray's cards dropped on it."""
        try:
            t = self.op.builder().btree
            if self._drops is None or self._drops.tree is not t:
                self._drops = _Drops(self, t)
                t.viewport().installEventFilter(self._drops)
        except Exception:  # noqa: BLE001
            diag.swallowed()

    def refresh(self):
        M = self.M()
        self.list.clear()
        if M is None:
            return {}
        rec = rec_of(self.host)
        for c in I.cards(M, rec):
            where = "; ".join(c["labels"]) if c["labels"] else ""
            line2 = " · ".join(x for x in (c["tag"], c["source"], c["status"] + (f": {where}" if where else "")) if x)
            it = QListWidgetItem(c["title"] + "\n" + line2)
            it.setData(Qt.UserRole, c["id"])
            it.setToolTip((c["note"] + "\n\n" if c["note"] else "") + line2)
            if c["status"] != I.NOT_PLACED:
                it.setForeground(Qt.gray)
            self.list.addItem(it)
        n = I.counts(M, rec)
        self.state.setText(f"{n[I.NOT_PLACED]} not yet placed · {n[I.PLACED]} placed · {n[I.PARKED]} parked" if self.list.count()
                           else "No ideas yet. Type one with + Idea, or send words from Shred (K).")
        self.hint.setVisible(bool(self.list.count()))
        return n

    def selected(self):
        return [it.data(Qt.UserRole) for it in self.list.selectedItems()]

    def pick(self, cids):
        self.list.clearSelection()
        for i in range(self.list.count()):
            it = self.list.item(i)
            if it.data(Qt.UserRole) in cids:
                it.setSelected(True)

    # ------------------------------------------------------------------ changes: one Undo step each
    def _do(self, what, fn, outline=False):
        R = self.host.review
        M = self.M()
        if R is None or M is None:
            return None
        if outline:                                          # the outline tree's own step: Setup and the tree follow
            got = self.op.builder()._change(what, lambda: fn(M) or None)
        else:
            R.snap(what)
            got = fn(M)
            if not got and R.undo:
                R.undo.pop()
            elif got:
                self.host.changed()
        self.refresh(); self.op.refresh_tray_button()
        try:
            self.host.refresh_undo()
        except Exception:  # noqa: BLE001
            diag.swallowed()
        return got

    def add(self, answer=None):
        if answer is None:
            d = IdeaDialog(self)
            if d.exec() != QDialog.Accepted:
                return None
            answer = d.answer()
        if not " ".join((answer.get("title") or "").split()):
            self.host.status("An idea needs a title.")
            return None
        c = self._do("idea added", lambda M: I.add(M, answer["title"], answer.get("note", ""), answer.get("tag", "Theme")))
        if c:
            diag.activity("idea_added")
            self.host.status(f"Idea added: {c['title']}. Drag it onto the outline when it has a place.")
        return c

    def add_factors(self):
        n = self._do("evaluation factors as ideas", lambda M: I.add_factors(M, rec_of(self.host)))
        self.host.status(f"{n} evaluation factor{'s' if n != 1 else ''} added as cards." if n else
                         "No evaluation factor to add: they are set on Matrix (By requirement), or in the tray already.")
        return n or 0

    def add_heads(self):
        n = self._do("customer headings as ideas", lambda M: I.add_heads(M))
        self.host.status(f"{n} customer heading{'s' if n != 1 else ''} added as cards." if n else
                         "No customer heading to add: mark them in Shred (H), or they are in the tray already.")
        return n or 0

    def edit(self, cid, answer=None):
        M = self.M()
        c = I.own(M, cid) if M is not None else None
        if c is None:
            return None
        if answer is None:
            d = IdeaDialog(self, c)
            if d.exec() != QDialog.Accepted:
                return None
            answer = d.answer()
        return self._do("idea changed", lambda M: I.edit(M, cid, answer.get("title"), answer.get("note"), answer.get("tag")))

    def park(self, cids, on=True):
        n = self._do("ideas parked" if on else "ideas back from parked", lambda M: sum(1 for c in cids if I.park(M, c, on)))
        return n

    def remove(self, cids):
        own = [c for c in cids if not c.startswith(("kp:", "tm:"))]
        return self._do("ideas removed", lambda M: sum(1 for c in own if I.remove(M, c)), outline=True)

    def back(self, cids):
        rec = rec_of(self.host)
        n = self._do("ideas back to the tray", lambda M: sum(I.unplace(M, rec, c) for c in cids), outline=True)
        if n:
            self.host.status("Back in the tray. A heading made from a card stays in the outline.")
        return n

    def heading(self, cids, target=None, where="after", title=None):
        """A heading from the cards: after the heading picked in the outline (or the target), else at the end of the
        volume."""
        cids = [c for c in cids if not c.startswith("tm:")]
        if not cids:
            self.host.status("A piece to mark is marked on From the customer's document: double-click it.")
            return None
        b = self.op.builder()
        if target is None and b.sel and b.sel not in __import__("outline_ops").volume_heads(self.M()):
            target = b.sel
        parent = None if target else (b.sel or b.volume or None)
        if title is None and len(cids) > 1:
            from PySide6.QtWidgets import QInputDialog
            c = I.card(self.M(), rec_of(self.host), cids[0])
            title, ok = QInputDialog.getText(self, "One heading", "Title of the heading:", text=(c or {}).get("title", ""))
            if not ok:
                return None
        if title is None and cids[0].startswith("kp:"):
            title = (I.card(self.M(), rec_of(self.host), cids[0]) or {}).get("title")
        lab = self._do(f"heading from {'ideas' if len(cids) > 1 else 'an idea'}",
                       lambda M: I.make_heading(M, cids, target, where, title, parent), outline=True)
        if lab:
            diag.activity("idea_heading", n=len(cids))
            self.host.status(f"{lab}: a heading of the outline, from the tray. Ctrl+Z undoes it.")
        return lab

    def note(self, cids, label):
        cids = [c for c in cids if not c.startswith("tm:")]
        if not cids or not label:
            if not cids:
                self.host.status("A piece to mark is marked on From the customer's document: double-click it.")
            return None
        rec = rec_of(self.host)
        n = self._do(f"writing note under {label}", lambda M: sum(1 for c in cids if I.attach(M, rec, c, label)), outline=True)
        if n:
            diag.activity("idea_note", n=n)
            self.host.status(f"{n} writing note{'s' if n != 1 else ''} under {label}, in the setup. Ctrl+Z undoes it.")
        return n

    def dropped(self, cids, label, where):
        if not cids:
            return None
        if where == "into" and label:
            return self.note(cids, label)
        if len(cids) > 1:                                    # several: one heading each, in the tray's order
            got = None
            for c in cids:
                got = self.heading([c], label or got, "after" if got else where) or got
            return got
        return self.heading(cids, label, where)

    # ------------------------------------------------------------------ the right-click and double-click
    def open_card(self, cid):
        if not cid:
            return None
        if cid.startswith("tm:"):
            self.host.go("structpass")
            try:
                self.host.assign_page.select(cid[3:])
            except Exception:  # noqa: BLE001
                diag.swallowed()
            return "mark"
        if cid.startswith("kp:"):
            import excerpts as EX
            x = EX.get(rec_of(self.host), cid[3:]) if rec_of(self.host) is not None else None
            sid = next((p.get("sid") for p in (x or {}).get("parts", []) if p.get("sid")), None)
            if sid:
                self.host.go("assign")
                try:
                    self.host.assign_page.select(sid)
                except Exception:  # noqa: BLE001
                    diag.swallowed()
            return "source"
        return self.edit(cid)

    def menu(self, run=False, at=None):
        cids = self.selected()
        m = QMenu(self)
        if not cids:
            m.addAction("+ Idea...", lambda: self.add())
        else:
            M = self.M()
            rec = rec_of(self.host)
            cs = [I.card(M, rec, c) for c in cids]
            cs = [c for c in cs if c]
            sel = self.op.builder().sel
            if len(cids) > 1:
                m.addAction("Make one heading from these", lambda: self.heading(cids))
            m.addAction("Make it a heading" + (f" after {sel}" if sel else "") if len(cids) == 1 else "Make each a heading",
                        lambda: self.dropped(cids, sel, "after"))
            a = m.addAction("Add to " + (sel if sel else "the selected section") + " as a writing note", lambda: self.note(cids, sel))
            a.setEnabled(bool(sel))
            m.addSeparator()
            if len(cids) == 1 and cs and cs[0]["kind"] == "own":
                m.addAction("Edit...", lambda: self.edit(cids[0]))
            if any(c["status"] == I.PLACED for c in cs):
                m.addAction("Back to the tray", lambda: self.back(cids))
            parked = all(c["parked"] for c in cs)
            m.addAction("Not parked" if parked else "Park", lambda: self.park(cids, not parked))
            if any(c["kind"] == "own" for c in cs):
                m.addAction("Remove", lambda: self.remove(cids))
        if run:
            m.exec(at) if at is not None else m.exec()
        return m


# ------------------------------------------------------------------ from Shred
def send(page):
    """Send to idea tray (K) in Shred's three passes: a card for each selected piece; nothing opens and the shred goes
    on. A second press takes back the cards not placed yet."""
    R = getattr(page, "R", None)
    M = R.M if R is not None else None
    rows = page.selected() if M is not None and page.cx is None else []
    if not rows:
        page.host.status("Select a piece of the customer's text first.")
        return None
    have = [I.for_piece(M, it["id"]) for it in rows]
    to = not all(have)
    with R.group():
        R.snap("Send to idea tray" if to else "Send to idea tray, taken back")
        for it, c in zip(rows, have):
            if to and c is None:
                I.from_piece(M, it)
            elif not to and c is not None and not I.placed_in(M, c["id"]):
                I.remove(M, c["id"])
    n = I.counts(M, rec_of(page.host))[I.NOT_PLACED]
    __import__("skqt.comppass", fromlist=["x"]).done(
        page, (f"Sent to the idea tray. {n} card{'s' if n != 1 else ''} not yet placed there, on the Outline page." if to else
               "Taken back from the idea tray."))
    diag.activity("idea_sent", n=len(rows)) if to else None
    return to
