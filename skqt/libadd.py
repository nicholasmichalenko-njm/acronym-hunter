"""Add... on Page Layout and the other library screens (4.175.0, RA1 of
claude/stationkeeper-the-record-and-the-app-direction.md, 5c; Claude's call 5: "Add on Page Layout starts from the
Global values"). With an item selected, a copy of it under a new name, to change. With none, a new item that starts
from the values the Global Standards hold for that category. A new item is a Draft until someone approves it.
Rules only (No AI); nothing leaves the PC."""
import copy

import diag
import effortset as ES
import libcats as LC
import templatelib as TL


def start_from(page):
    """(kind, name, values, tags, summary) to start a new item from: the selected item, else the Global Standards' first
    approved item of the category in view. None when the category holds nothing anywhere."""
    cur = page.current()
    if cur is not None:
        return cur["kind"], page.lib.base_of(cur), page.lib.values(cur), cur.get("tags") or {}, cur.get("summary") or ""
    with ES.as_global():
        g = TL.Library(page.host.config_dir)
        rows = LC.items_in(g, page.library, page.category())
        rows = [i for i in rows if LC.status(i) == "approved"] or [i for i in rows if LC.status(i) != "retired"]
        if not rows:
            return None
        i = rows[0]
        return i["kind"], g.base_of(i), g.values(i), i.get("tags") or {}, i.get("summary") or ""


def free_name(lib, kind, name):
    """The name, or the name with a number, that no item of the kind has yet."""
    taken = {i["name"].casefold() for i in lib.items if i["kind"] == kind}
    out, n = name, 2
    while out.casefold() in taken:
        out, n = f"{name} ({n})", n + 1
    return out


def add(page, name=None):
    """Returns the new item, or None when nothing was made (and says why)."""
    src = start_from(page)
    if src is None:
        page.host.status("This category holds nothing to start from yet. Bring one in from a Word file.")
        return None
    kind, base, values, tags, summary = src
    if not isinstance(values, dict):
        page.host.status("That item's values could not be read, so no copy was made.")
        return None
    if name is None:
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(page, "Add", "A name for the new one. It starts with the values of "
                                        + (f"{base}." if page.current() is not None else f"the Global Standards' {base}."),
                                        text=f"{base} copy")
        if not ok:
            return None
    name = " ".join(str(name or "").split())
    if not name:
        page.host.status("It needs a name.")
        return None
    it = page.lib.add_copy(kind, free_name(page.lib, kind, name), copy.deepcopy(values), tags, summary)
    it["status"] = "draft"
    page.lib.save()
    diag.activity("library_item_added")
    page.fill_cats()
    page.select(it["id"])
    page.host.status(f"Added {it['name']} as a Draft. Change its values at the right, then set its status to Approved.")
    return it
