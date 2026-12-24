"""Submission Check > Outline: a row for each tagged section the draft renamed or moved, with Accept and Keep Ours on it (HT-3 of
open item 274; his pick of 2026-12-24 15:55 MT, "List it, I accept or keep ours"). Accept renames or moves it in our outline, one
Undo step; Keep Ours leaves it on the list as a heading to fix in the draft. The other volumes' Outline lines are read again
too, because their numbers can follow. The draft is never changed."""
from PySide6.QtWidgets import QHBoxLayout, QTreeWidgetItem, QWidget

import diag
import finalcheck as FC
import sectionaccept as SA
import subsections as SUB
from . import design as D

KEY = "outline_kept"
STEP = "accept the draft's "


def kept(page):
    ws = page._ws()
    return (ws.get(KEY, {}) or {}) if ws is not None else {}


def add(page, line_item, x):
    """The rows under the Outline line."""
    for row in x.get("sections") or []:
        said = "The draft reads \u201c" + row["draft"] + "\u201d" if row["what"] != SA.MOVED else "The draft has it in another place"
        said += ", in another place." if row["what"] == SA.BOTH else "" if said.endswith(".") else "."
        it = QTreeWidgetItem([row["ours"], "To fix in the draft" if row["kept"] else row["what"], said, ""])
        it.setForeground(1, D.color("warn" if row["kept"] else "crit")); it.setToolTip(0, row["ours"]); it.setToolTip(2, said)
        line_item.addChild(it)
        if page.host.review is None:                                 # nothing to accept into
            continue
        box = QWidget(); h = QHBoxLayout(box); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(4)
        h.addWidget(D.button("Accept", "ghost", lambda _=False, r=row: accept(page, r), "Our outline takes the draft's name or place. Undo puts it back."))
        if not row["kept"]:
            h.addWidget(D.button("Keep Ours", "ghost", lambda _=False, r=row: keep(page, r), "Our outline stays, and this is listed as a heading to fix in the draft."))
        h.addStretch(1)
        page.tree.setItemWidget(it, 3, box)
    line_item.setExpanded(True)


def accept(page, row):
    R = page.host.review
    if R is None:
        return None
    twin = SA.taken(R.M, row)
    if twin:
        page.host.status(f"Our outline already has {twin}. Rename one of them first.")
        return None
    R.snap(STEP + ("place" if row["what"] == SA.MOVED else "name") + f" for {row['ours']}")
    new = SA.accept(R.M, row)
    if new is None:
        R.undo.pop()
        page.host.status("Our outline has changed since the check. Check now reads it again.")
        return None
    if new != row["ours"]:
        try:                                                         # library context follows the section's new name
            import ctxdocs as CX
            CX.Store(page.host.ws.root).load().rename_section(row["ours"], new)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    diag.activity("section_accepted")
    page.host.changed()
    again(page)
    page.host.toast(f"Our outline has {new} now. Undo (Ctrl+Z) puts it back.")
    return new


def keep(page, row):
    page._ws().set(KEY, SA.keep(kept(page), row))
    diag.activity("section_kept")
    again(page)
    page.host.status(f"{row['ours']} stays. It is listed as a heading to fix in the draft.")


def again(page):
    """Every volume's Outline lines read again; the rest of the report stays as of the last check."""
    M = page.host.review.M if page.host.review is not None else None
    vols = [r for r in page.reports if not r.get("whole")]
    ctx = {"matrix": M, "n_volumes": len(vols), "outline_kept": kept(page)}
    for r in vols:
        at = [i for i, x in enumerate(r["lines"]) if x["section"] == "Outline"]
        if not at:
            continue
        try:
            new = SUB.outline_lines({"name": r["volume"], "docx": r["docx"]}, ctx)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            continue
        r["lines"][at[0]:at[-1] + 1] = new
        r["counts"] = {s: sum(1 for x in r["lines"] if x["status"] == s) for s in FC.STATUSES}
    if page.last and page._ws() is not None:
        page.last = dict(page.last, reports=page.reports)
        page._ws().set("final_last", page.last)
    page.fill()


def undo_text(page):
    """Only what was accepted here: a step made on another page is undone there."""
    R = page.host.review
    t = R.undo_label() if R is not None else ""
    return t if t.startswith(STEP) else ""


def undo(page):
    got = undo_text(page)
    if not got or not page.host.review.undo_last():
        page.host.status("Nothing to undo on this page.")
        return None
    page.host.changed()
    again(page)
    page.host.status(f"Undone: {got}")
    return got
