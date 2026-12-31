"""Add from Documents... on a tool's own list (4.235.0, step NR2 of the Documents hub, call c; his card N1 of 2026-12-18
19:32 MT: "In each tool, suggested by type").

One window for Shred and Redlines (Acronyms' is Select a file, acrselect, which reads at once): the effort's documents
that are not on the tool's list yet, the ones whose type suggests the tool first, each with a box to tick. Add puts the
ticked ones on the list; nothing is read until the document is picked in the tool (Shred) or its row's button is
pressed (Redlines).

rows(host, tool) -> [(group, doc id, words)]     choose(page, tool, pick=None) -> the doc ids added
Plain Qt; rules only (No AI); nothing leaves the PC."""
import diag
import toollists as TL
from .docpicker import FIRST as SUGGESTED, REST as OTHERS


def _rows(host, tool):
    """4.338.0 (AD-3): docchoice's rows not on the tool's list yet; one taken out of the tool is offered again."""
    import docchoice as DC
    ws = getattr(host, "ws", None)
    mine = set(TL.on(ws, tool)) if ws is not None else set()
    return [r for r in DC.rows(ws, tool) if r.id not in mine]


def rows(host, tool):
    import docchoice as DC
    return [(SUGGESTED if r.suggested else OTHERS, r.id, DC.words(r)) for r in _rows(host, tool)]


def choose(page, tool, pick=None):
    """pick (tests): the doc ids to tick, with no window. Returns the doc ids added."""
    from . import docpicker as DP
    host = page.host
    got = rows(host, tool)
    if not got and pick is not None:
        return []
    if pick is None:
        pick = [r.id for r in DP.choose(page, tool, rows=_rows(host, tool), then=lambda ids: put(page, tool, ids),      # 4.378.0 (D107, 5)
                                        line=f"Tick the documents {TL.NAMES[tool]} works on. Nothing is read until you pick one there.")]
    ids = [did for _g, did, _w in got if did in set(pick or [])]
    return put(page, tool, ids) if ids else []


def put(page, tool, ids):
    """These documents on the tool's own list, and the page showing them."""
    host = page.host
    TL.add(host.ws, tool, ids)
    diag.activity("tool_list_added", n=len(ids))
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
