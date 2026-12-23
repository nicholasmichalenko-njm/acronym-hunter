"""Choices made on purpose, on First Use (4.315.0, BD-E; claude/stationkeeper-where-things-stand-direction.md, "Choices made on purpose";
his pick 2026-12-22 16:08 MT, "Warn before, catch after"). The rules are onpurpose.py's; this is what First Use shows.

- On Purpose... on a finding keeps the draft's words there with a short reason, and answers the finding (no change). Mark
  a Term... does the same for any place of any term, one the app found nothing wrong with too.
- The On Purpose chip lists what is kept, and what is no longer in the volume.
- A choice this draft undid is the first thing to decide: Put It Back (a tracked change in the copy, as every accepted fix)
  or Not on Purpose Anymore. The app's findings on that term wait for that answer.
- Copy with Comments: a Word comment on each choice the draft still has, for the person editing it. Copy without Them:
  a draft that came back with Stationkeeper's comments, cleaned; a person's own comments stay.
The draft is only read. Plain Qt; rules only (No AI); nothing leaves the PC."""
import html
import os

import acrfix as F
import diag
import firstusefix as FX
import firstuseplaces as FP
import onpurpose as ONP
from . import design as D
from .titlecase import keep

CHIP = "On Purpose"
UNDONE, KEPT, GONE = "undone", "kept", "gone"            # a choice's row among the findings
KINDS = (UNDONE, KEPT, GONE)
HEADS = {UNDONE: "Undone, but on purpose", KEPT: "Kept on purpose", GONE: "No longer in this volume"}
MARK, BACK, NOT = "On Purpose...", "Put It Back", "Not on Purpose Anymore"
HOW = {ONP.BOTH: "spelled out, with the acronym", ONP.TERM: "the acronym alone", ONP.WORDS: "the words alone"}


class Purpose:
    """The choices of the volume a DraftsCheck shows: rows among its findings, the line under the chips, the two copies."""

    def __init__(self, rv):
        self.rv, self.rows, self.left_in = rv, [], 0
        self.line = D.label("", "muted"); self.line.setWordWrap(True)
        self.line.linkActivated.connect(lambda h: {"mark": self.ask_term, "copy": self.copy_with_comments,
                                                   "clean": self.copy_without_comments}[h]())

    def _ws(self):
        return self.rv._ws()

    # ------------------------------------------------------------ the rows
    def load(self):
        """The volume's choices looked up in the draft just read, as rows among its findings."""
        import setupcomments as SC
        rv, self.rows = self.rv, []
        try:
            self.left_in = SC.count(rv.path)
            for r in ONP.check(ONP.choices(self._ws(), rv.vol()), rv.path):
                self.rows.append(self._row(r))
        except Exception:                                      # noqa: BLE001  the findings are shown without them
            diag.swallowed()
        rep = rv.report
        rep["findings"] = FX.ordered([f for f in rep["findings"] if f["kind"] not in KINDS] + self.rows)
        return self.rows

    def _row(self, r):
        c, kind = r["choice"], {ONP.UNDONE: UNDONE, ONP.KEPT: KEPT, ONP.GONE: GONE}[r["state"]]
        at = (r["para"], r["start"], r["end"]) if kind != GONE else None
        f = {"term": c["term"], "definition": c.get("meaning", ""), "kind": kind, "choice": c, "was": r["was"], "now": r["now"],
             "spelled": [], "para": r["para"] + 1 if at else 0, "where": r.get("sentence") or c["sentence"]}
        if at:
            f["first"] = at
        back = ONP.put_back(r)
        if back:
            f.update(changed=True, edits=back["edits"])
        return f

    def _over(self, f, rows):
        """The choices at the place a finding is about (its main place; every place it changes, for Spelled out again)."""
        at = FP.spots(f)
        at = at if f["kind"] == "again" else at[:1]
        hit = [next((c for c in rows if c.get("first") and c["first"][0] == i and c["first"][1] < b and a < c["first"][2]), None)
               for i, a, b in at]
        return hit if hit and all(hit) else []

    def touches(self, f):
        """The kept choices a finding's fix would also change."""
        kept = [c for c in self.rows if c["kind"] == KEPT and not self._gone(c)]
        return [c for c in kept if f["kind"] not in KINDS and any(c["first"][0] == i and c["first"][1] < b and a < c["first"][2]
                                                                   for i, a, b in FP.spots(f))]

    def _gone(self, c):
        return any(x is c for x in self.rv.left)

    def settle(self):
        """A finding at a kept choice is answered (no change); one at an undone choice waits for that answer."""
        rv = self.rv
        kept = [c for c in self.rows if c["kind"] == KEPT and not self._gone(c)]
        for f in [x for x in rv.report["findings"] if x["kind"] in FX.KINDS]:
            if self._over(f, kept) and not any(x is f for x in rv.taken + rv.left + rv.fixed):
                rv.left.append(f)
                FX.answer(self._ws(), rv.vol(), f, FX.LEAVE)

    def waits(self, f):
        """A finding on a term whose choice this draft undid waits for that answer: putting it back changes what is right."""
        return f["kind"] in FX.KINDS and any(c["kind"] == UNDONE and c["term"] == f["term"] and self.rv.state_of(c) == "To decide"
                                             for c in self.rows)

    def answer(self, f, what):
        """A choice's row answered: let go or kept again, and the app's findings at its place follow."""
        rv, ws = self.rv, self._ws()
        ONP.let_go(ws, rv.vol(), f["choice"], what == FX.LEAVE)
        for x in [x for x in rv.report["findings"] if x["kind"] in FX.KINDS and self._over(x, [f])]:
            for lst in (rv.taken, rv.left):
                lst[:] = [y for y in lst if y is not x]
            to = FX.LEAVE if (f["kind"] == KEPT and what != FX.LEAVE) or (f["kind"] == UNDONE and what == FX.FIX) else None
            if to:
                rv.left.append(x)
            FX.answer(ws, rv.vol(), x, to)

    def listed(self):
        """Under the chip: what is kept, then what is no longer in the volume."""
        return [f for k in (KEPT, GONE) for f in self.rows if f["kind"] == k and not self._gone(f)]

    def count(self):
        return sum(1 for f in self.rows if not self._gone(f))

    def share(self):
        """The macros' file and the board: what is kept, and how many undone ones are still to answer."""
        rv = self.rv
        done = {id(x) for x in rv.taken + rv.left}
        ONP.write_shared(getattr(rv.host, "effort_path", ""), self._ws(), rv.vol(), rv.path,
                         undone=sum(1 for f in self.rows if f["kind"] == UNDONE and id(f) not in done))

    # ------------------------------------------------------------ marking
    def mark(self, f=None, reason=None, who=None):
        """On Purpose... on a finding: its place is written so on purpose. reason None asks."""
        f = f or self.rv.current()
        at = FP.spots(f)[:1] if f is not None and f["kind"] in FX.KINDS else []
        if not at:
            return None
        if reason is None:
            reason = ask_reason(self.rv, f["term"], f.get("where", ""))
            if reason is None:
                return None
        i, a, b = at[0]
        return self._keep(f["term"], f["definition"], i, a, b, reason, who)

    def _entries(self):
        from .acrlayout import list_entries
        s = self.rv.page.session
        return dict(list_entries(s)) if s else {}

    def terms(self):
        """The list's terms this draft uses, as the acronym or in words, A to Z."""
        use = (self.rv.report or {}).get("use") or {}
        text = " ".join(F.show(F.draft_text(self.rv.path)).split()).casefold()
        return sorted((t for t, d in self._entries().items() if use.get(t) or any(m and m.casefold() in text for m in F.meanings(d))),
                      key=str.casefold)

    def places(self, term):
        return ONP.places(self.rv.path, term, self._entries().get(term, ""))

    def mark_place(self, term, place, reason="", who=None):
        return self._keep(term, self._entries().get(term, ""), place["para"], place["start"], place["end"], reason, who)

    def _keep(self, term, meaning, para, start, end, reason, who):
        rv, ws = self.rv, self._ws()
        if ws is None or not rv.path:
            return None
        c = ONP.mark(ws, rv.vol(), rv.path, term, meaning, para, start, end, reason, my_name() if who is None else who)
        if c is None:
            rv.host.status(f"{term} is not written there, so there is nothing to keep.")
            return None
        at = {"first": (para, start, end)}
        for f in [f for f in rv.report["findings"] if f["kind"] in FX.KINDS and self._over(f, [at])]:
            FX.answer(ws, rv.vol(), f, FX.LEAVE)               # a fix accepted there before gives way to the choice
        diag.activity("first_use_on_purpose", n=len(ONP.choices(ws, rv.vol())))
        rv.again()
        rv.host.status(f"{term} is kept as it is in paragraph {para + 1}. The next draft is checked for it.")
        return c

    def ask_term(self):
        """Mark a Term...: a term this draft uses, one of its places, and why."""
        if not self.rv.path or self.rv.report is None:
            return None
        got = ask_place(self.rv, self)
        return self.mark_place(*got) if got else None

    # ------------------------------------------------------------ what is shown
    def fill(self, on):
        """The line under the chips: only while On Purpose is picked."""
        self.line.setVisible(on)
        if not on:
            return
        n = sum(1 for f in self.listed() if f["kind"] == KEPT)
        back = self.count() - len(self.listed())
        says = ("Nothing is marked in this volume yet. Mark a term whose words here are a choice, so the next draft is checked for it."
                if not self.rows else f"{n} kept in this draft" + (f"; {back} undone, under To decide" if back else "") + ".")
        out = f"{says} &nbsp; <a href='mark'>Mark a Term...</a>" + (" &nbsp; <a href='copy'>Copy with Comments</a>" if n else "")
        if self.left_in:
            out += (f"<br>This draft still has {self.left_in} comment{'s' if self.left_in != 1 else ''} by Stationkeeper. "
                    "<a href='clean'>Copy without Them</a>")
        self.line.setText(out)

    def card(self, f):
        """A choice's card."""
        c, tk = f["choice"], D.tokens()
        esc = html.escape
        body = f"<h2>{esc(f['term'])}</h2><p><b>{HEADS[f['kind']]}</b></p>"
        if f["kind"] == GONE:
            body += f"<p>{esc(f['term'])} is no longer in this volume, or the words around it were cut. There is nothing to put back.</p>"
            body += f"<p style='color:gray'>It was in: {esc(c['sentence'])}</p>"
        else:
            body += f"<p style='color:gray'>{esc(f['where'])}</p>"
        if f["kind"] == UNDONE:
            body += (f"<p>Was: <span style='color:{tk['accent']}'>{esc(f['was'])}</span></p>"
                     f"<p>Now: <span style='color:{tk['crit']}'>{esc(f['now'])}</span></p>")
        elif f["kind"] == KEPT:
            body += f"<p>Kept as {HOW[c['how']]}: {esc(f['now'])}</p>"
        if c.get("reason"):
            body += f"<p>Why: {esc(c['reason'])}</p>"
        by = ", ".join(x for x in (c.get("who", ""), str(c.get("at", ""))[:10], c.get("draft", "")) if x)
        body += f"<p style='color:gray'>Marked: {esc(by)}</p>" if by else ""
        if f["kind"] == UNDONE:
            body += (f"<p style='color:gray'>{BACK} writes it as a tracked change in the exported copy. "
                     f"{NOT} keeps the draft's words.</p>")
        return body

    def note(self, f):
        """On a finding's card: On Purpose..., and a warning when its fix would change a choice."""
        if f["kind"] not in FX.KINDS or not FP.spots(f):
            return ""
        warn, hit = "", self.touches(f)
        back = next((c for c in self.rows if c["kind"] == UNDONE and c["term"] == f["term"] and any(x is c for x in self.rv.taken)), None)
        if self.rv.state_of(f) == "Denied":
            pass
        elif back is not None:
            warn = (f"<p><b>{html.escape(f['term'])} is being put back in paragraph {back['para']}</b>, as it was on purpose, so this may be "
                    f"right as it is. Deny leaves it.</p>")
        elif hit:
            warn = f"<p><b>Its fix also changes a place kept on purpose</b> (paragraph {', '.join(str(c['para']) for c in hit)}).</p>"
        return warn + f"<p><a href='purpose'>{MARK}</a> &nbsp; <span style='color:gray'>These words are a choice: keep them, and check the next draft for them.</span></p>"

    # ------------------------------------------------------------ the copies
    def _out(self, words):
        return f"{os.path.splitext(self.rv.path)[0]} ({words}).docx"

    def _copy(self, out, write, says):
        from .acrdrafts import open_in_word
        rv = self.rv
        try:
            n = write(out)
        except PermissionError:
            rv.host.status(f"{os.path.basename(out)} is open in Word. Close it, then try again.")
            return None
        except Exception as e:                                 # noqa: BLE001  a draft that does not read as Word
            diag.swallowed()
            rv.host.status(f"The copy was not written: {e}")
            return None
        open_in_word(out)
        rv.host.status(f"{os.path.basename(out)}: {n} comment{'s' if n != 1 else ''} {says}. The draft is not changed.")
        return out

    def copy_with_comments(self):
        """A copy of the draft with a Word comment on each choice it still has, for the person editing it."""
        rv = self.rv
        if not rv.path or not any(f["kind"] == KEPT for f in self.listed()):
            rv.host.status("Nothing is kept on purpose in this draft, so there is no copy to make.")
            return None
        return self._copy(self._out("on purpose"), lambda out: ONP.with_comments(rv.path, out, ONP.choices(self._ws(), rv.vol())), "added")

    def copy_without_comments(self):
        """A copy of the draft without Stationkeeper's own comments; a person's stay."""
        import shutil
        rv = self.rv
        if not rv.path:
            return None

        def write(out):
            shutil.copyfile(rv.path, out)
            return ONP.take_out(out)
        return self._copy(self._out("no Stationkeeper comments"), write, "by Stationkeeper taken out")


def my_name():
    from .modes import settings
    return ((settings() or {}).get("my_name") or "").strip()


def _reason_row(v):
    from PySide6.QtWidgets import QLineEdit
    v.addWidget(D.label("Why (it goes in the Word comment; may be left empty)", "muted"))
    e = QLineEdit(); e.setMaxLength(200); e.setPlaceholderText("A short reason"); v.addWidget(e)
    return e


def _buttons(d, v):
    from PySide6.QtWidgets import QDialogButtonBox
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText("Keep on Purpose")
    bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); v.addWidget(bb)
    return bb


def ask_reason(parent, term, where):
    """On Purpose...: why, or None when it is cancelled."""
    from PySide6.QtWidgets import QDialog, QVBoxLayout
    d = QDialog(parent); d.setWindowTitle(f"On Purpose: {term}"); d.resize(520, 180)
    v = QVBoxLayout(d)
    t = D.label(F.show(where)); t.setWordWrap(True); v.addWidget(t)
    e = _reason_row(v); _buttons(d, v)
    return e.text() if d.exec() == QDialog.Accepted else None


class PlaceDialog(__import__("PySide6.QtWidgets", fromlist=["x"]).QDialog):
    """Mark a Term...: the term, its places in this draft (the first use picked), and why."""

    def __init__(self, parent, pu):
        from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QListWidget, QVBoxLayout
        super().__init__(parent)
        self.pu = pu
        self.setWindowTitle("Mark a Term"); self.resize(680, 440)
        v = QVBoxLayout(self)
        v.addWidget(D.label("Pick a term, then the place whose words are a choice.", "muted"))
        self.term = QComboBox(); keep(self.term); self.term.addItems(pu.terms()); v.addWidget(self.term)
        self.at = QListWidget(); self.at.setWordWrap(True); v.addWidget(self.at, 1)
        self.why = _reason_row(v)
        self.ok = _buttons(self, v).button(QDialogButtonBox.Ok)
        self.term.currentTextChanged.connect(self.show_places)
        self.at.currentRowChanged.connect(lambda r: self.ok.setEnabled(r >= 0))
        self.show_places(self.term.currentText())

    def show_places(self, term):
        self.at.clear()
        self.found = self.pu.places(term) if term else []
        for p in self.found:
            self.at.addItem(f"Paragraph {p['para'] + 1}{', first use' if p['first'] else ''}: {p['sentence']}")
        first = next((i for i, p in enumerate(self.found) if p["first"]), 0)
        self.at.setCurrentRow(first if self.found else -1)
        self.ok.setEnabled(bool(self.found))

    def picked(self):
        r = self.at.currentRow()
        return (self.term.currentText(), self.found[r], self.why.text()) if 0 <= r < len(self.found) else None


def ask_place(parent, pu):
    d = PlaceDialog(parent, pu)
    return d.picked() if d.exec() == d.DialogCode.Accepted else None
