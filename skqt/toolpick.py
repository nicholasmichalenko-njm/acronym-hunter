"""Add from Documents... on a tool's own list (4.235.0, step NR2 of the Documents hub, call c; his card N1 of 2026-12-18
19:32 MT: "In each tool, suggested by type").

One window for Shred and Redlines (Acronyms' is Select a file, acrselect, which reads at once): the effort's documents
that are not on the tool's list yet, the ones whose type suggests the tool first, each with a box to tick. Add puts the
ticked ones on the list; nothing is read until the document is picked in the tool (Shred) or its row's button is
pressed (Redlines).

rows(host, tool) -> [(group, doc id, words)]     choose(page, tool, pick=None) -> the doc ids added
Plain Qt; rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QScrollArea, QVBoxLayout, QWidget

import diag
import toollists as TL
from . import design as D

SUGGESTED, OTHERS = "Suggested by type", "Other documents in this effort"


def rows(host, tool):
    ws = getattr(host, "ws", None)
    if ws is None:
        return []
    import docversions as DV
    import typemarks as T
    lib = DV.Library(ws.p("documents")).load()
    mine = set(TL.on(ws, tool))
    sugg = {d["id"] for d in TL.suggested(ws, lib, tool)} | {d["id"] for d in lib.all if d["id"] in TL.out(ws, tool)
                                                             and any(k in TL.SUGGESTS[tool] for k in T.of(lib, d))}
    out = []
    for d in lib.all:
        if not d.get("versions") or d["id"] in mine:
            continue
        v = d["versions"][-1]
        kind = ", ".join(T.names(lib, d)) or "No type"
        words = f"{d['name']}  ({os.path.basename(v.get('file', ''))}; {kind})"
        out.append((SUGGESTED if d["id"] in sugg else OTHERS, d["id"], words))
    return sorted(out, key=lambda r: (r[0] != SUGGESTED, r[2].casefold()))


def choose(page, tool, pick=None):
    """pick (tests): the doc ids to tick, with no window. Returns the doc ids added."""
    host = page.host
    got = rows(host, tool)
    if not got:
        host.status("Every document in this effort is on this list already. Add files on Documents.")
        return []
    if pick is None:
        dlg = QDialog(page); dlg.setWindowTitle(f"Add from Documents to {TL.NAMES[tool]}")
        v = QVBoxLayout(dlg)
        v.addWidget(D.label(f"Tick the documents {TL.NAMES[tool]} works on. Nothing is read until you pick one there.", "muted"))
        inner = QWidget(); iv = QVBoxLayout(inner)
        boxes, head = [], None
        for group, did, words in got:
            if group != head:
                iv.addWidget(D.label(group, "label")); head = group
            cb = QCheckBox(words); iv.addWidget(cb); boxes.append((cb, did))
        iv.addStretch(1)
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setWidget(inner); sc.setMinimumSize(520, 300)
        v.addWidget(sc, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Add")
        bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject); v.addWidget(bb)
        if dlg.exec() != QDialog.Accepted:
            return []
        pick = [did for cb, did in boxes if cb.isChecked()]
    ids = [did for _g, did, _w in got if did in set(pick or [])]
    if not ids:
        return []
    TL.add(host.ws, tool, ids)
    diag.activity("tool_list_added", tool=tool, n=len(ids))
    host.status(f"{len(ids)} document{'' if len(ids) == 1 else 's'} added to {TL.NAMES[tool]}. Nothing is read until you pick "
                + ("it" if len(ids) == 1 else "one") + " there.")
    try:
        if tool == "shred":
            page.load_files_keep()
        elif hasattr(page, "refresh"):
            page.refresh()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return ids
