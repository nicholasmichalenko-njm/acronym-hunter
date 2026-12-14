"""A new effort made in a folder that already holds one (4.187.8; Nicholas 2026-12-14: "delete an effort and point to an
existing effort folder ... repointing to an effort folder that already has the document folders made, I need it to
know"). The folder's Effort List and its app data hold the effort's documents and every decision made in it. A new list
beside them would start blank and offer every file again, so New effort says what is there first and offers to open it.

other_here(path)            the Effort List already in the new list's folder (not the new list itself), or ""
before_new(host, path, values)  asks; None goes on making the new effort, a name means that effort was opened, False stops
Rules only; nothing leaves the PC; nothing in the folder is changed by asking."""
import os

import diag

OPEN, NEW, CANCEL = "open", "new", "cancel"


def other_here(path):
    """An effort's list in the same folder as path (the workbook with its app data beside it), other than path."""
    import effortrelink as ER
    import workspace as W
    folder = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(folder):
        return ""
    me = os.path.normcase(os.path.abspath(path))
    found = []
    for n in sorted(os.listdir(folder)):
        p = os.path.join(folder, n)
        if n.endswith(W.DATA_SUFFIX) and os.path.isdir(p):
            p = os.path.join(folder, n[:-len(W.DATA_SUFFIX)] + ".xlsx")
        elif not n.lower().endswith(".xlsx"):
            continue
        if os.path.normcase(os.path.abspath(p)) != me and p not in found and ER._is_list(p):
            found.append(p)
    found.sort(key=lambda p: (not p.endswith(ER.LIST_TAIL), p.lower()))
    return found[0] if found else ""


def _registered(host, path):
    k = os.path.normcase(os.path.abspath(path))
    return next((n for n in host.efforts.names()
                 if os.path.normcase(os.path.abspath((host.efforts.get(n) or {}).get("path") or "")) == k), "")


def _ask(host, text, can_new):
    from PySide6.QtWidgets import QMessageBox
    box = QMessageBox(QMessageBox.Question, "This folder already holds an effort", text, parent=host)
    op = box.addButton("Open it", QMessageBox.AcceptRole)
    new = box.addButton("Start a new effort here", QMessageBox.DestructiveRole) if can_new else None
    no = box.addButton(QMessageBox.Cancel)
    box.setDefaultButton(op); box.setEscapeButton(no)
    box.exec()
    c = box.clickedButton()
    return OPEN if c is op else NEW if new is not None and c is new else CANCEL


def before_new(host, path, values):
    """Before a new effort's list is made at path. values["existing"] (tests) answers: open, new or cancel."""
    try:
        same = _registered(host, path)
        if same:
            host.status(f"That Effort List is {same}'s. Pick {same} in the Effort box.")
            return False
        other = other_here(path)
        if not other:
            return None
        known = _registered(host, other)
        name = known or os.path.splitext(os.path.basename(other))[0].replace("_Effort_List", "")
        text = (f"{os.path.dirname(other)} already holds the effort {name}: its documents, its folders and every decision "
                "made in it are kept beside its Effort List.\n\nOpen it to carry on where it was. " +
                ("" if known else "A new effort here starts blank and offers its files again to add."))
        answer = values.get("existing") or _ask(host, text, not known)
    except Exception:  # noqa: BLE001  never a reason not to make the effort
        diag.swallowed()
        return None
    if answer == NEW and not known:
        diag.activity("effort_new_beside_another")
        return None
    if answer != OPEN:
        if answer == NEW:
            host.status(f"{name} is on the effort list and keeps this folder. Open it from the Effort box, or pick another folder.")
        return False
    diag.activity("effort_reopened_not_made")
    if known:
        host.open_effort(known)
        host.effort_box.setCurrentText(known)
        return known
    from .effortfind import open_from_folder
    return open_from_folder(host, other) or False
