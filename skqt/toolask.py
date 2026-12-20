"""The question asked when a document leaves a tool (4.236.0, step NR3 of the Documents hub; his card N2 of 2026-12-18
20:04 MT: "Ask, listing what goes"; calls e and f). The words and the work are toolout's; this asks and does.

take_out(host, tool, doc_id, answer=None): Take out of this tool... (Shred's document list, Acronyms' Document list,
    Redlining's row): asks Remove them / Keep them when the tool holds something of it; Cancel leaves it as it was.
type_changed(host, doc_ids, before, answer=None): Documents changed a type; for each tool whose list holds the document
    and that its types no longer suggest, the same question; Keep them leaves it in the tool.
menu_on(combo, host, tool, doc_of): a right-click on a tool's document list with Take out of <tool>...
answer (tests): "remove", "keep" or None (Cancel), with no window.
Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMenu, QMessageBox

import diag
import toollists as TL
import toolout as TO

REMOVE, KEEP = "remove", "keep"


def _parts(host):
    import docversions as DV
    ws = host.ws
    lib = DV.Library(ws.p("documents")).load()
    R = getattr(host, "review", None)
    ap = getattr(host, "acronym_page", None)
    return ws, lib, (R.M if R is not None else None), (ap.session if ap is not None else None)


def _ask(host, info, type_change, answer):
    if answer is not None:
        return answer
    parent = host if hasattr(host, "isWindow") else None
    if not info["words"] and info["tool"] != "redline":
        return REMOVE
    box = QMessageBox(QMessageBox.Question, f"Take out of {TL.NAMES[info['tool']]}", TO.question(info, type_change), parent=parent)
    if info["tool"] == "redline":
        rm = box.addButton("Take it off", QMessageBox.AcceptRole); kp = box.addButton("Leave it", QMessageBox.RejectRole)
    else:
        rm = box.addButton("Remove them", QMessageBox.DestructiveRole); kp = box.addButton("Keep them", QMessageBox.AcceptRole)
    cancel = box.addButton(QMessageBox.Cancel)
    box.setDefaultButton(kp); box.setEscapeButton(cancel)
    box.exec()
    return REMOVE if box.clickedButton() is rm else KEEP if box.clickedButton() is kp else None


def _after(host, tool):
    try:
        if tool == "shred":
            if getattr(host, "review", None) is not None:
                host.changed()
            host.assign_page.load_files_keep()
        elif tool == "acronyms":
            ap = host.acronym_page
            ap.fill()
            ap._docs_key = None
            __import__("skqt.acrdecidetab", fromlist=["x"]).docs_again(ap, force=True)
        elif tool == "redline":
            host.redline_page.refresh()
    except Exception:  # noqa: BLE001
        diag.swallowed()


def take_out(host, tool, doc_id, answer=None):
    """Returns "remove", "keep" or None (nothing changed)."""
    if getattr(host, "ws", None) is None:
        return None
    ws, lib, M, s = _parts(host)
    info = TO.goes(ws, lib, M, s, tool, doc_id)
    if info is None:
        return None
    got = _ask(host, info, False, answer)
    if got is None:
        return None
    if got == REMOVE and tool != "redline":
        res = TO.remove(ws, lib, M, s, tool, doc_id)
        host.status(f"{info['name']} is out of {TL.NAMES[tool]}" + (f"; {info['words']} removed" if info["words"] else "") + "."
                    + (" The pieces are in the Trash." if res.get("trash") else ""))
    else:
        TL.take_out(ws, tool, doc_id)
        host.status(f"{info['name']} is off {TL.NAMES[tool]}'s list" + ("; what was found stays." if info["words"] else "."))
    if got == REMOVE:
        diag.activity("tool_take_out_removed")
    else:
        diag.activity("tool_take_out_kept")
    _after(host, tool)
    return got


def type_changed(host, doc_ids, before, answer=None):
    """before: {doc id: its types before the change}. Returns {(tool, doc id): answer}."""
    if getattr(host, "ws", None) is None:
        return {}
    ws, lib, M, s = _parts(host)
    out = {}
    for i in doc_ids or []:
        d = lib.doc(i)
        if d is None:
            continue
        for tool in TO.leaving(lib, d, before.get(i)):
            if not TL.has(ws, tool, i):
                continue
            info = TO.goes(ws, lib, M, s, tool, i)
            if not info["words"] and tool != "redline":
                TL.take_out(ws, tool, i)                       # nothing of it there: off the list, nothing asked
                out[(tool, i)] = REMOVE
                continue
            got = _ask(host, info, True, answer)
            out[(tool, i)] = got
            if got == REMOVE:
                if tool == "redline":
                    TL.take_out(ws, tool, i)
                else:
                    TO.remove(ws, lib, M, s, tool, i)
                _after(host, tool)
    if out:
        diag.activity("tool_type_changed_asked", n=len(out))
    return out


def menu_on(combo, host, tool, doc_of):
    """doc_of() -> the doc id of the document picked in the list, or None."""
    combo.setContextMenuPolicy(Qt.CustomContextMenu)

    def show(pos):
        did = doc_of()
        if not did:
            return
        m = QMenu(combo)
        m.addAction(f"Take out of {TL.NAMES[tool]}...", lambda: take_out(host, tool, did))
        m.exec(combo.mapToGlobal(pos))
    combo.customContextMenuRequested.connect(show)
