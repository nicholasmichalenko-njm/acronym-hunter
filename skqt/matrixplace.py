"""What Place did, on Matrix, By Requirement (4.363.0, LU-4 of claude/stationkeeper-little-used-features-direction.md; his
card of 2026-12-27, "Let it go"): Enter takes the suggested section and goes on to the next row; Put in a Section, for
the rows picked; Leave Out of the Matrix, with a reason kept on the piece, and Put Back; Send the Rest of a customer
heading there too; Show on the Customer's Page; a row's key point put in a section; the cross-reference table.
Mixed into assignview.AssignView; assignlinks, leaveout and homesuggest hold the rules (No AI); nothing leaves the PC."""
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLineEdit

import assignlinks as AL
import diag
import homesuggest as HS
import leaveout as LO
from counted import s as _pl


class ReasonDialog(QDialog):
    def __init__(self, parent, n):
        super().__init__(parent)
        self.setWindowTitle("Leave Out of the Matrix")
        f = QFormLayout(self)
        self.reason = QComboBox(); self.reason.addItems(LO.REASONS)
        self.note = QLineEdit(); self.note.setPlaceholderText("Optional; needed for Other")
        f.addRow(f"Why {n} row{_pl(n)} {_pl(n, 'stay', 'stays')} out of the matrix", self.reason)
        f.addRow("Note", self.note)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        f.addRow(bb)

    def values(self):
        return self.reason.currentText(), self.note.text()


class Placing:
    def _items(self):
        """The pieces picked, in the list's order."""
        import setupdoc as SD
        M = self._M()
        by = SD.by_id(M) if M is not None else {}
        return [by[i] for i in self.picked() if i in by]

    # ------------------------------------------------------------------ Enter
    def eventFilter(self, o, e):
        if o is self.table and e.type() == QEvent.KeyPress and e.key() in (Qt.Key_Return, Qt.Key_Enter) \
                and self.table.state() != QAbstractItemView.EditingState:
            self.enter()
            return True
        return super().eventFilter(o, e)

    def enter(self):
        """Enter: the rows picked go to the section suggested for each, and the next row not assigned is picked."""
        rows = sorted(i.row() for i in self.table.selectionModel().selectedRows())
        ids = [self.data[r]["id"] for r in rows if r < len(self.data) and self.data[r]["suggested"]]
        if not ids:
            self.host.status("No section is suggested for this row. Double-click its Section cell to pick one." if rows else "Pick a row first.")
            return 0
        after = [d["id"] for d in self.data[rows[-1] + 1:]]
        n = self._step("take the suggestion", lambda: AL.take_suggestions(self._M(), ids))
        self._done(n, f"{n} placed in the section suggested." if n else "No piece has a suggested section.")
        self._pick_next(after)
        return n

    def _pick_next(self, after):
        """The first row still not assigned among the ones that followed, else the first one in the list."""
        left = [r for r, d in enumerate(self.data) if not d["sections"]]
        want = set(after)
        r = next((r for r in left if self.data[r]["id"] in want), left[0] if left else None)
        if r is not None:
            self.table.selectRow(r); self.table.scrollToItem(self.table.item(r, 1))

    # ------------------------------------------------------------------ one section for the rows picked
    def put_in(self, sec=None):
        ids = self.picked()
        if ids and not sec:
            sec = self.ask_section("Put in a Section")
        if not ids or not sec:
            return 0
        return self.assign(sec)

    # ------------------------------------------------------------------ left out of the matrix
    def leave_out(self, answer=None):
        """answer (tests): (reason, note). Returns how many were left out."""
        its = self._items()
        if not its:
            return 0
        if answer is None:
            d = ReasonDialog(self, len(its))
            if not d.exec():
                return 0
            answer = d.values()
        if answer[0] == "Other" and not (answer[1] or "").strip():
            self.host.status("Other needs a note: say why.")
            return 0
        M = self._M()

        def go():
            AL.take_out(M, [it["id"] for it in its])
            return LO.leave_out(M, its, answer[0], answer[1], M.log)
        n = self._step("leave out of the matrix", go)
        diag.activity("left_out", n=n)
        return self._done(n, f"{n} left out of the matrix.")

    def put_back(self):
        its = self._items()
        n = self._step("put back in the matrix", lambda: LO.put_back(self._M(), its, self._M().log))
        return self._done(n, f"{n} back in the matrix, not assigned." if n else "Not left out.")

    # ------------------------------------------------------------------ the rest of the customer's heading
    def rest_of(self):
        """The offer for the row picked: the other pieces under its customer heading that could follow it, or None."""
        its = self._items()
        if len(its) != 1 or not its[0].get("map"):
            return None
        M, it = self._M(), its[0]
        num, title = HS.heading_of(it)
        if not num:
            return None
        ids = {p["id"] for p in AL.pieces(M)}
        rest = [i for i in HS.rest_of(M, it) if i in ids]
        return {"num": num, "title": title, "label": it["map"], "rest": rest} if rest else None

    def send_rest(self):
        """The heading is matched to the row's section, and its other pieces not assigned go there. Returns how many."""
        off = self.rest_of()
        if not off:
            return 0
        M = self._M()
        n = self._step(f"the rest of {off['num']}", lambda: HS.take_offer(M, off, "place", lambda ids, lab: AL.assign(M, ids, lab)))
        return self._done(n, f"{off['num']} goes to {off['label']}: {n} more placed.")

    # ------------------------------------------------------------------ the page, and a key point
    def show_page(self):
        ids = self.picked()
        if not ids or self.host.go("assign") is False:
            return False
        self.host.assign_page.select(ids[0])
        return True

    def key_points(self):
        """The key points marked on the rows picked."""
        import excerpts as EX
        rec = self._rec()
        got = {}
        for i in self.picked() if rec is not None else ():
            got.update({x["id"]: x for x in EX.of_sentence(rec, i) if x.get("bin") == "keypoint"})
        return list(got.values())

    def key_point_in(self, sec=None):
        """The key points of the rows picked are in sec too: its setup and its author's packet carry them."""
        import excerpts as EX
        xs = self.key_points()
        if xs and not sec:
            sec = self.ask_section("Put a Key Point in a Section")
        if not xs or not sec:
            return 0
        n = EX.place(self._rec(), {x["id"] for x in xs}, sec)
        diag.activity("key_point_placed", n=n)
        self.host.status(f"{n} key point{_pl(n)} in {sec}." if n else f"Already in {sec}.")
        return n

    def place_menu(self, m):
        """The row's menu: what the page did, for the rows picked."""
        out = any(LO.is_out(it) for it in self._items())
        if out:
            m.addAction("Put Back in the Matrix", lambda: self.put_back())
        else:
            m.addAction("Put in a Section...", lambda: self.put_in())
            m.addAction("Also in This Section...", lambda: self.also())
            off = self.rest_of()
            if off:
                k = len(off["rest"])
                m.addAction(f"Send the Rest of {off['num']} There Too ({k})".replace("&", "&&"), lambda: self.send_rest())
            m.addAction("Take Out", lambda: self.take_out())
            m.addAction("Leave Out of the Matrix...", lambda: self.leave_out())
        m.addSeparator()
        n = len(self.key_points())
        if n:
            m.addAction("Put Its Key Point in a Section..." if n == 1 else "Put Its Key Points in a Section...", lambda: self.key_point_in())
        m.addAction("Show on the Customer's Page", lambda: self.show_page())
        return out


def export_crossref(page, path=None):
    """The cross-reference table: each customer heading, its title, and where we answer it."""
    M = getattr(page.host.review, "M", None) if page.host.review is not None else None
    if M is None:
        return ""
    if path is None:
        path, _f = QFileDialog.getSaveFileName(page, "Cross-Reference Table", "Cross-reference table.xlsx", "Excel (*.xlsx)")
        if not path:
            return ""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook(); ws = wb.active; ws.title = "Cross-reference"
    ws.append(["Customer heading", "Title", "Where we answer it"])
    for c in ws[1]:
        c.font = Font(bold=True)
    for row in HS.crossref_rows(M):
        ws.append(list(row))
    for col, wdt in zip("ABC", (18, 48, 48)):
        ws.column_dimensions[col].width = wdt
    try:
        wb.save(path)
    except OSError:
        page.host.status("The table was not written. Is it open in Excel?")
        return ""
    diag.activity("crossref_exported")
    page.host.status("Cross-reference table written.")
    return path
