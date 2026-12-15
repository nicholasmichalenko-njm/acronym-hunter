"""A form of... (4.168.3, NT6; Nicholas 2026-12-09 10:27 MT: "I need to be able to say one is a form of the other and in
the outputted list, needs to include in the same cell"; card T12: "One A form of... that asks which").

One action on the list's row and on the card. It asks which kind: the same term written differently (the term joins the
other's Alt forms, and every list shows "DEV (Dev)" in one cell: acrmore.make_alt) or the term plus a number or code
(FY27 as FY: the session's set_form). Another way of writing... was the first kind under its own name; undoing either
stays on the row. LO2: when the other term is left out always, the form joins that entry (acrskip.add_form) and nothing
goes into the effort's list. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QRadioButton, QVBoxLayout
import acrmore as AM, acrskip as SK
import diag
from . import design as D

SAME, PLUS = "same", "plus"
KINDS = ("The same term, written differently", "The term plus a number or code")
NAME = "A form of..."


def dialog(page, term):
    """The one question: which kind, and of which term. Opens on the likelier kind with its likeliest term."""
    s = page.session
    dlg = QDialog(page)
    dlg.setWindowTitle(NAME)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label(f"{term} is a form of another term. Which kind?", "label"))
    dlg.r_same, dlg.r_plus = QRadioButton(KINDS[0]), QRadioButton(KINDS[1])
    dlg.r_same.setToolTip("DEV and Dev: one row, and lists show both in one cell, DEV (Dev)")
    dlg.r_plus.setToolTip("FY27 and FY: define FY once; FY27 stays found and tied to it")
    v.addWidget(dlg.r_same); v.addWidget(dlg.r_plus)
    v.addWidget(D.label("Of which term", "label"))
    dlg.other = QComboBox(); dlg.other.setEditable(True)
    dlg.other.setAccessibleName("Of which term")
    dlg.other.addItems(AM.alt_candidates(s, term)[:300])
    v.addWidget(dlg.other)
    guess = s.form_guess(term)
    if guess:
        dlg.r_plus.setChecked(True); dlg.other.setCurrentText(guess)
    else:
        dlg.r_same.setChecked(True)
    row = QHBoxLayout(); v.addLayout(row); row.addStretch(1)
    row.addWidget(D.button("Cancel", "ghost", dlg.reject))
    ok = D.button("Save", "primary", dlg.accept); ok.setDefault(True)
    row.addWidget(ok)
    dlg.kind = lambda: SAME if dlg.r_same.isChecked() else PLUS
    return dlg


def ask(page, term, kind=None, other=None):
    """term is a form of other, of the kind given; with no kind, the question is asked. True when it was done."""
    s = page.session
    if s is None or not term:
        return False
    if kind is None or other is None:
        dlg = dialog(page, term)
        if dlg.exec() != QDialog.Accepted:
            return False
        kind, other = dlg.kind(), dlg.other.currentText()
    other = " ".join(str(other or "").split())
    if not other or other == term:
        return False
    if SK.entry_of(other):                              # LO2: a form of a left-out term is left out with it
        try:
            if not SK.add_form(other, term):
                return False
        except PermissionError:                         # 4.188.0 (EL1): Exclusion Lists.xlsx open in Excel
            page.host.status(__import__("exclusionlists").LOCKED)
            return False
        SK.apply(s.results); s.save()
        diag.activity("acronym_left_out_form")
        page.host.toast(f"{term}: left out always with {SK.entry_of(other)}, in every effort.")
        page.fill()
        return True
    if kind == SAME:
        if s.effort is None:
            page.host.toast("Open an effort to keep two writings of a term in one row.")
            return False
        ok = AM.make_alt(s, term, other)
        page.fill(); page.select(term)
        if ok:
            page.host.toast(f"{term} is another way of writing {other}: lists show \"{other} ({term})\".")
        return ok
    ok = s.set_form(term, other)
    if ok:
        diag.activity("acronym_form_set")
        page.host.toast(f"{term}: a form of {other}. Define {other} once; {term} stays found and tied to it.")
        page.fill(); page.select(other)
    return ok
