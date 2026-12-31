"""The customer's own acronym list, seen on Documents and offered to Acronyms (4.312.0; UF-1, G4 of
claude/stationkeeper-user-flows.md: a glossary was in the effort and Acronyms said 0 customer lists). A customer
document counts when its name says glossary, acronyms or abbreviations, or when it holds a table of terms and meanings
(listtables). It is offered, never added by itself, and once he says no it is not offered again.

offers(ws) -> [{"doc", "version", "name", "path", "instead"}]: instead: the name of the older version's list in use.
no(ws, offers): not offered again (a newer version of it is). words(offers). Rules only (No AI); nothing leaves the PC."""
import os
import re

import listtables as LT

NAMED = re.compile(r"\b(?:glossary|acronyms?|abbreviations?)\b", re.I)
NO = "client_lists_no"                          # version ids he said are not lists for this effort
KINDS = (".docx", ".pdf", ".xlsx", ".csv", ".tsv", ".txt")
FEW = 5                                         # a table of fewer terms than this is an example, not the customer's list


_COUNTED = {}                                   # version id -> its table cells: a version's text never changes


def _cells(lib, v):
    try:
        if v["id"] not in _COUNTED:
            _COUNTED[v["id"]] = sum(1 for s in lib.text(v) if LT.is_label(s.get("l", "") or ""))
        return _COUNTED[v["id"]]
    except Exception:  # noqa: BLE001  a text copy that cannot be read holds no table
        return 0


def _is_list(lib, d, v):
    """By its name; by its table only when the document is typed as the customer's: a file with no type may be our own draft
    with its own acronym table (4.378.0, E36)."""
    name = re.sub(r"[_\-.]+", " ", f"{d.get('name', '')} {v.get('file', '')}")
    return bool(NAMED.search(name)) or lib.role_of(d) == "matrix" and _cells(lib, v) >= 2 * FEW + 2


def _in_use(lib, d, lists):
    """(version id, the list's name) of the newest version of the document among the effort's lists, or None. A list he
    added from a file is known by the file's name."""
    for v in reversed(d.get("versions") or []):
        file = os.path.basename(lib.path_of(v) or v.get("file") or "").casefold()
        for x in lists:
            if x.get("version") == v["id"] or not x.get("version") and file and str(x.get("name") or "").casefold() == file:
                return v["id"], x.get("name") or ""
    return None


def offers(ws):
    if ws is None:
        return []
    import draftvols as DV
    import programs as PG
    if PG.holds(ws):
        return []
    lib = DV._library(ws)
    lists = ws.get("client_lists", []) or []
    no, out = set(ws.get(NO, []) or []), []
    for d in (lib.all if lib is not None else []):
        if d.get("draft") or d.get("category", "customer") != "customer":
            continue
        v = lib.latest(d)
        p = lib.path_of(v) if v else ""
        if not p or os.path.splitext(p)[1].lower() not in KINDS or not os.path.isfile(p) or v["id"] in no:
            continue
        used = _in_use(lib, d, lists)
        if used and used[0] == v["id"] or not _is_list(lib, d, v):
            continue
        out.append({"doc": d["id"], "version": v["id"], "name": d.get("name") or os.path.basename(p), "path": p, "instead": used[1] if used else ""})
    return out


def no(ws, got):
    ws.set(NO, sorted(set(ws.get(NO, []) or []) | {o["version"] for o in got}))


def words(got):
    if not got:
        return ""
    if len(got) == 1:
        o = got[0]
        return (f"{o['name']} has a newer version than the customer's list in use." if o["instead"] else
                f"{o['name']} on Documents looks like the customer's acronym list. Its meanings would come first.")
    return f"{len(got)} customer documents look like acronym lists: " + ", ".join(o["name"] for o in got[:4]) + (" ..." if len(got) > 4 else "") + "."
