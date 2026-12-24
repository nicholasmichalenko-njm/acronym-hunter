"""Wrong form of... and Correct the term... (4.248.0, WT2 and TF-A of claude/stationkeeper-acronyms-direction.md; his
cards W5 "One button, reason worked out" and TF2 "Card and List, one window"; his card of 2026-12-20 on the team Style
Sheet).

One window, two ways in: Wrong form of... on the Decide card (a find written wrong: POP for PoP) and Correct the term...
on Lists' right-click (a term already on the list: LEOPs to LEOps). He types or keeps the right form; the reason is
worked out (Incorrect letter case, Misspelling). On Save:
- the rule goes on this effort's Wall of Truth (it was found here) and, ticked, on the Global Wall of Truth;
- ticked (shown only when his database holds the old letters), his database row is corrected in place;
- the effort list's row of the old form, if any, becomes the right one;
- the scan's finds are tied again (acrwrong.apply): the wrong form is never a row of its own, and its places in our
  drafts and graphics are Flagged on the right term's row.
Undo takes the wall's rule, the list row and the database back; the Global Wall of Truth's row stays (delete it there).
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLineEdit, QVBoxLayout

import acrwrong as WR
import diag
from . import design as D

WRONG = "Wrong form of..."
CORRECT = "Correct the term..."
TEAM = "Also on the Global Wall of Truth"
TEAM_TIP = "Every effort reads the Global Wall of Truth; the rule reaches an effort's Wall of Truth once it is found there"
TEAM_ON = True                      # his card 2026-12-20 (the Global Wall of Truth ticked by default)


def suggest(s, term):
    """The right form the window opens on: a term on the effort list with the same letters in other capitals; else ''."""
    rows = getattr(getattr(s, "effort", None), "rows", None) or {}
    for t in rows:
        if t != term and t.casefold() == term.casefold():
            return t
    try:
        import acrlook
        got = acrlook.suggest(term, list(rows))
        return got[0] if got else ""
    except Exception:  # noqa: BLE001  no look-alike rule yet
        return ""


def dialog(page, term, mode=WRONG):
    import acrdb
    s = page.session
    dlg = QDialog(page)
    dlg.setWindowTitle(mode)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label(f"{term} is written wrong. Write it as:" if mode == WRONG else f"Correct {term} to:", "label"))
    dlg.right = QLineEdit(suggest(s, term) if mode == WRONG else term)
    dlg.right.setAccessibleName("Write it as")
    v.addWidget(dlg.right)
    dlg.why = D.label("", "muted")
    v.addWidget(dlg.why)
    dlg.team = QCheckBox(TEAM); dlg.team.setToolTip(TEAM_TIP); dlg.team.setChecked(TEAM_ON)
    v.addWidget(dlg.team)
    dlg.db = QCheckBox()
    dlg.db.setChecked(True)
    has = False
    try:
        has = acrdb.has_term(term)
    except Exception:  # noqa: BLE001  no database: no line
        diag.swallowed()
    dlg.db.setVisible(has)
    v.addWidget(dlg.db)
    row = QHBoxLayout(); v.addLayout(row); row.addStretch(1)
    row.addWidget(D.button("Cancel", "ghost", dlg.reject))
    dlg.ok = D.button("Save", "primary", dlg.accept); dlg.ok.setDefault(True)
    row.addWidget(dlg.ok)

    def said():
        right = " ".join(dlg.right.text().split())
        ok = bool(right) and right != term
        dlg.ok.setEnabled(ok)
        dlg.why.setText(f"{WR.reason(term, right)}: {term} is flagged in our drafts and graphics" if ok else "")
        dlg.db.setText(f"{term} becomes {right or '...'} in the Acronym Database (every effort on this PC)")
    dlg.right.textChanged.connect(lambda _t: said())
    said()
    return dlg


def ask(page, term, mode=WRONG, right=None, team=None, db=None, suggested=None):
    """The window (or its answers given). Returns (line, undo) when done, else None."""
    s = page.session
    if s is None or not term or s.ws is None:
        if s is not None and s.ws is None:
            page.host.toast("Open an effort: the rule goes on its Wall of Truth.")
        return None
    if right is None:
        dlg = dialog(page, term, mode)
        if suggested:
            dlg.right.setText(suggested)
        if dlg.exec() != QDialog.Accepted:
            return None
        right, team = dlg.right.text(), dlg.team.isChecked()
        db = dlg.db.isChecked() and dlg.db.isVisibleTo(dlg)
    right = " ".join(str(right or "").split())
    if not right or right == term:
        return None
    return apply(page, term, right, bool(team if team is not None else TEAM_ON), bool(db))


def apply(page, term, right, team, db):
    """Saves the effort list first (nothing else changes when Excel holds it), then the wall, the Global Wall of Truth and the
    database. The undo puts back exactly what was there: the list's two rows and order, the database's rows of both
    writings, the wall's truths."""
    import copy
    import acrdb, effort as E, effortrec as R, walloftruth as WT
    s = page.session
    L = s.effort
    listed = L is not None and term in L.rows
    if listed:
        was_rows = {k: copy.deepcopy(L.rows[k]) for k in (term, right) if k in L.rows}
        was_order = list(L.order)
        L.rename(term, right)
        try:
            L.save()
        except (E.ListLocked, PermissionError):
            L.rows.pop(right, None)
            L.rows.update(was_rows)
            L.order[:] = was_order
            page.host.status(f"{L.name}'s acronym list is open in Excel. Close it there and try again: nothing was changed.")
            return None
    rec = R.Record(s.ws.root)
    before = [dict(t) for t in WT.items(rec)]
    try:
        line = WR.mark(rec, right, term, team=team, kind=_kind(s, term), added_from=_effort_name(page))
    except PermissionError:
        page.host.status(__import__("teamsheet").LOCKED)
        line = f"{term} is a wrong form of {right}: on this effort's Wall of Truth (the Global Wall of Truth is open in Excel)"
    db_was = None
    if db:
        import app_gui as A
        fo, fn = A.fold(term), A.fold(right)
        try:
            snap = [copy.deepcopy(r) for r in A.read_db_rows() if A.fold(r[0]) in (fo, fn)]
            got = acrdb.correct_term(term, right)
            if got in ("changed", "merged"):
                db_was = snap
                line += f"; {term} is {right} in your database"
        except PermissionError:
            page.host.status(A.DB_LOCKED_MSG)
    WR.apply(s)
    s.save()
    diag.activity("acronym_wrong_form", n=1, rows=int(bool(listed)), added=int(bool(team)), terms=int(db_was is not None))

    def undo():
        r2 = R.Record(s.ws.root)
        r2.data["truths"] = before
        r2.save()
        if db_was is not None:
            import app_gui as A
            rows = [r for r in A.read_db_rows() if A.fold(r[0]) not in (A.fold(term), A.fold(right))]
            A.write_db_rows(rows + db_was)
        if listed:
            L.rows.pop(right, None)
            L.rows.update(copy.deepcopy(was_rows))
            L.order[:] = was_order + [t for t in L.order if t not in was_order]
            L.order[:] = [t for t in L.order if t in L.rows]
            L.save()
        WR.apply(s)
        s.save()
    return line + ".", undo


def _kind(s, term):
    d = (getattr(s, "results", None) or {}).get(term) or {}
    c = str(d.get("category") or "")
    return "Acronym" if c.startswith(("Acronym", "Abbrev")) else "Term"


def _effort_name(page):
    try:
        return page.host.effort_name or ""
    except Exception:  # noqa: BLE001
        return ""


def on_card(op, term):
    """Wrong form of... on the Decide card."""
    got = ask(op.page, term, WRONG)
    if got is None:
        return ""
    line, undo = got
    return op.decided("", undo=undo, line=line)


def quick(op, term):
    """WT3 (design 3): the one-press choice on the card, "Misspelling of CDRL?" or "Wrong letter case of PoP?", when a
    term on the effort list is one letter off, two letters swapped or the same letters in other capitals. [] or
    [(label, press)]."""
    import acrlook
    rows = getattr(getattr(op.session, "effort", None), "rows", None) or {}
    got = acrlook.suggest(term, list(rows))
    if not got:
        return []
    right = got[0]

    def press():
        # 4.249.0 (code review): the window opens with the suggestion filled in, so a guess never changes the Global Wall of Truth
        # sheet or the database without a look; Save is the second press.
        done = ask(op.page, term, WRONG, suggested=right)
        return op.decided("", undo=done[1], line=done[0]) if done else ""
    return [(acrlook.label(term, right), press)]


def on_list(page, term):
    """Correct the term... on Lists' right-click. page: the Lists page (its session is the acronym session)."""
    got = ask(page, term, CORRECT)
    if got is None:
        return ""
    page.host.toast(got[0])
    try:
        page.fill()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return got[0]
