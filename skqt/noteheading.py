"""Ideas are notes (4.363.0, LU-4 of claude/stationkeeper-little-used-features-direction.md): what the idea tray did, from the
notes and from Shred. ideanotes.py holds the rules.

carry(host)                 an effort opens: the idea tray's ideas not on the outline become notes, once
from_pieces(page)           Shred: a note from each piece selected, with the customer's words and where they came from
add(host, nid, part)        a note's Send To > New Heading: its title, and the heading it follows; one Undo step
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLineEdit

import diag
import ideanotes as IN
import noteslist as NB
import outline_ops as O
from counted import s as _pl
from . import design as D

LAST = "At the end"


def _rec(host):
    import effortrec as RR
    return RR.Record(host.ws.root) if getattr(host, "ws", None) is not None else None


def _who():
    from . import sharedfacts as SF
    return SF.who() or None


def carry(host):
    try:
        rec = _rec(host)
        n = IN.carry(rec, host.review.M, _who(), host.config_dir) if rec is not None else 0
        if n:
            diag.activity("ideas_noted", n=n)
            host.status(f"{n} idea{_pl(n)} from the idea tray {_pl(n, 'are', 'is')} now under Overview, Notes.")
        return n
    except Exception:  # noqa: BLE001  the effort opens all the same
        diag.swallowed()
        return 0


def from_pieces(page):
    rows = page.selected() if getattr(page, "R", None) is not None and page.cx is None else []
    rec = _rec(page.host)
    if not rows or rec is None:
        page.host.status("Select a piece of the customer's text first.")
        return []
    made = [x for x in (IN.from_piece(rec, page.R.M, it, _who(), page.host.config_dir) for it in rows) if x]
    if made:
        diag.activity("piece_note", n=len(made))
        page.host.toast(f"{len(made)} note{_pl(len(made))} saved. {_pl(len(made), 'They are', 'It is')} under To Sort on Overview, Notes")
        __import__("skqt.quicknote", fromlist=["x"]).told(page.host)
    return made


class HeadingDialog(QDialog):
    def __init__(self, host, title, labels, after=""):
        super().__init__(host)
        self.setWindowTitle("New Heading"); self.setMinimumWidth(480)
        f = QFormLayout(self); f.setHorizontalSpacing(D.SPACE["m"]); f.setVerticalSpacing(D.SPACE["s"])
        self.title = QLineEdit(title); f.addRow("Heading", self.title)
        self.after = QComboBox(); self.after.addItem(LAST, "")
        for x in labels:
            self.after.addItem(x, x)
        self.after.setCurrentIndex(max(0, self.after.findData(after))); f.addRow("After", self.after)
        f.addRow(D.label("The section's author sees the note in the author's packet.", "muted"))
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        self.ok = bb.button(QDialogButtonBox.Ok); self.ok.setText("Add the Heading"); f.addRow(bb)
        self.title.textChanged.connect(lambda t: self.ok.setEnabled(bool(t.strip()))); self.ok.setEnabled(bool(title.strip()))
        self.title.selectAll()

    def answer(self):
        return {"title": self.title.text(), "after": self.after.currentData() or ""}


def add(host, nid, part="", answer=None):
    """The note's id once the heading is in the outline, or None. answer (tests): {"title", "after"}."""
    rec, R = _rec(host), host.review
    n = NB.get(rec, nid) if rec is not None and R is not None else None
    if n is None:
        return None
    if answer is None:
        title = " ".join((part or "").split())[:160] or NB.name_of(n)
        d = HeadingDialog(host, title.removesuffix("...").rstrip(), O.labels(R.M), host.setups_page.builder.sel or "")
        if d.exec() != QDialog.Accepted:
            return None
        answer = d.answer()
    b = host.setups_page.builder
    lab = b._change("heading from a note", lambda: IN.heading(_rec(host), R.M, nid, answer.get("title", ""), answer.get("after", ""), _who()))
    if not lab:
        return None
    diag.activity("note_heading")
    host.toast(f"{lab} is on Outline. Undo there takes it out")
    return nid
