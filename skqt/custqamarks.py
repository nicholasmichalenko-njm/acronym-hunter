"""A requirement an answer changed, on the Answers view (4.322.0, QA-3; his card 2026-12-23 "Use it now, flagged until amended"): until an
amendment has it, it is marked; when one comes in, it is named here with its closest words, and a person clears the mark. The app
decides nothing. The rules: qachanges.py. Nothing leaves the PC.

due(host, rec) -> qachanges.due for this effort's Documents        MarkBox(view): show(mark, due, lib, may)"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

import diag
import qachanges as QC
from . import design as D
from .titlecase import keep


def due(host, rec, lib=None):
    if rec is None or host.ws is None or not QC.marks(rec):          # Documents are not opened for nothing
        return []
    from . import custqaanswers as CA
    return QC.due(rec, lib or CA._lib(host))


class MarkBox(QWidget):
    def __init__(self, view):
        super().__init__()
        self.view, self.mark, self.against = view, None, ("", "")
        v = QVBoxLayout(self); v.setContentsMargins(0, D.SPACE["s"], 0, 0); v.setSpacing(D.SPACE["xs"])
        self.title = D.label(QC.FLAG, "label"); v.addWidget(self.title)
        self.says = keep(D.label("")); v.addWidget(self.says)
        self.near = keep(D.label("")); self.near.setTextFormat(Qt.PlainText); self.near.setTextInteractionFlags(Qt.TextSelectableByMouse); v.addWidget(self.near)
        self.btns = {}
        for how, name, tip in QC.HOW:
            b = D.button(name, None, lambda _=False, h=how: self.clear(h), tip); self.btns[how] = b; v.addWidget(b, 0, Qt.AlignLeft)
        self.back = D.button("Mark It Again", None, self.unclear, "It is not in the amendment after all"); v.addWidget(self.back, 0, Qt.AlignLeft)
        self.hide()

    def show_mark(self, mark, amended, lib, may):
        """mark: this answer's, or None; amended: qachanges.due; lib: the effort's Documents."""
        self.mark = mark
        self.setVisible(mark is not None)
        if mark is None:
            return
        state, where = QC.state_of(mark), mark["place"].get("label") or "The requirement"
        ask = next((a for a in reversed(amended) if any(e["id"] == mark["id"] for e in a["marks"])), None)
        known = QC.amendments(lib)
        self.against = (ask["key"], ask["name"]) if ask else known[-1][:2] if known else ("", "")
        near = QC.closest(lib, ask["key"], mark["text"]) if ask else ""
        done = mark.get("cleared") or {}
        self.title.setText(QC.FLAG if state == "open" else "In the amendment" if state == QC.IN else "The amendment says otherwise")
        self.says.setText(f"{ask['name']} is in. Does it change {where}?" if ask else
                          f"{where} stays marked until an amendment has it." if state == "open" else
                          f"{done.get('name') or 'Cleared'}, checked by {done.get('who', '')}")
        self.near.setVisible(bool(ask))
        self.near.setText(f"Its closest words: {near}" if near else "No words close to the new direction were found in it. Read it before you answer.")
        for how, b in self.btns.items():
            b.setVisible(state == "open" and bool(self.against[0]) and (bool(ask) or how != QC.NOT_IN)); b.setEnabled(may)
        self.back.setVisible(state != "open"); self.back.setEnabled(may)

    def clear(self, how):
        from . import sharedfacts as SF
        if self.mark is not None and QC.clear(self.view.page.rec(), self.mark["id"], how, *self.against, who=SF.who() or None):
            diag.activity("qa_mark_cleared", how=how)
            self.view.after_mark()

    def unclear(self):
        from . import sharedfacts as SF
        if self.mark is not None and QC.unclear(self.view.page.rec(), self.mark["id"], who=SF.who() or None):
            self.view.fill()
