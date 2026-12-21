"""4.116.0 (M2 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT): who writes
each section, set on the matrix. One lead per section, kept once: the value the outline has always held for a section
(setupdoc.set_people, the one Authors reads). Setting it here writes that value and keeps the section's contributors.
A subsection with no lead of its own shows its parent's. The cell is a list of the effort's people (the author list),
with + Add a person...; it is never typed. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QStyledItemDelegate

import diag
import setupdoc as SD


def lead_of(M, label):
    """The section's lead, or its nearest parent's; '' when nobody leads it."""
    return SD.section_people(M, label).get("lead", "") if (M is not None and label) else ""


def inherited(node, col, M, label):
    """MP5 (4.261.0; Matrix walk 1, item 7): a tree row whose section has no lead of its own shows its parent's, in grey,
    with where it comes from. Returns the name shown ('' when the row has its own or there is none)."""
    if node.text(col) or M is None:
        return ""
    got = SD.section_people(M, label)
    if not got.get("lead") or got.get("from") == label:
        return ""
    from PySide6.QtGui import QColor
    from . import design as D
    node.setText(col, got["lead"]); node.setForeground(col, QColor(D.tokens()["muted"]))
    node.setToolTip(col, f"Leads it through {got['from']}. Set a lead on this section to give it its own.")
    return got["lead"]


def set_lead(M, label, lead):
    """The section's own lead becomes lead (its contributors kept). Returns True when it changed."""
    if M is None or not label:
        return False
    own = SD.setup_of(M)["owners"].get(label) or {}
    lead = " ".join((lead or "").split())
    if lead == own.get("lead", ""):
        return False
    SD.set_people(M, label, lead, own.get("with", ""))
    M.pending = True
    diag.activity("matrix_lead_set")
    return True


class LeadCell(QStyledItemDelegate):
    """The Lead cell's editor: the effort's people. label_of(index) gives the row's section ('' when it has none, and
    the cell does not open); done(label, name) keeps the choice."""
    def __init__(self, view, host, label_of, done):
        super().__init__(view)
        self.host, self.label_of, self.done = host, label_of, done

    def createEditor(self, parent, _opt, index):
        lab = self.label_of(index)
        if not lab:
            self.host.status("Give the row a section first: the lead is the section's.")
            return None
        from .people import name_combo
        cb = name_combo(self.host, lead_of(getattr(getattr(self.host, "review", None), "M", None), lab))
        cb.setParent(parent)
        return cb

    def setEditorData(self, cb, _index):
        cb.showPopup()

    def setModelData(self, cb, _model, index):
        from .people import combo_name
        lab = self.label_of(index)
        if lab:
            self.done(lab, combo_name(cb))
