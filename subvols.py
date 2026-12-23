"""The newest drafts Submission Check could read (4.312.0; UF-1, G2 of claude/stationkeeper-user-flows.md): the page asked
for volumes the effort already has on Documents.

offers(ws, M, have) -> [{"volume", "file", "instead"}]: each volume's newest draft that is not in the check. instead: the
earlier version of the same draft that is in it, "" when the volume is not in the check at all. A volume in the check
from somewhere else is his choice: nothing is offered for it. Nothing is added here; the page adds what he picks.
Rules only (No AI); standard library only; nothing leaves the PC."""
import os
import re

import draftvols as DV

_NUM = re.compile(r"(?<![a-z])vol(?:ume)?[\s_.-]*(viii|vii|vi|iv|v|iii|ii|i|[1-8])(?![a-z0-9])", re.I)


def _key(p):
    return os.path.normcase(os.path.abspath(p))


def number(name):
    """The volume number a name says (Vol II, VolII, Volume 2), or 0."""
    import subreq as SR
    m = _NUM.search(name or "")
    return (int(m.group(1)) if m.group(1).isdigit() else SR.ROMAN[m.group(1).lower()]) if m else 0


def _stem(p):
    return os.path.splitext(os.path.basename(p))[0]


def offers(ws, M, have):
    if ws is None:
        return []
    import programs as PG
    if PG.holds(ws):
        return []
    lib = DV._library(ws)
    docs = {d["id"]: d for d in (lib.all if lib is not None else [])}
    mine = {_key(p): p for p in have or ()}
    out = []
    for r in DV.drafts(ws, M):
        p = r.get("file")
        if not p or _key(p) in mine:
            continue
        older = [q for q in DV._word_files(lib, docs.get(r.get("doc")) or {}) if _key(q) in mine]
        n = number(r["volume"]) or number(_stem(p))
        if not older and any((n and n == number(_stem(q))) or _stem(q).casefold() == r["volume"].casefold() for q in mine.values()):
            continue
        out.append({"volume": r["volume"], "file": p, "instead": mine[_key(older[-1])] if older else ""})
    return out


def words(got):
    """'Volume I: Gold team.docx is newer than Red team.docx, which is in the check.'"""
    newer = [f"{os.path.basename(o['file'])} is newer than {os.path.basename(o['instead'])}" for o in got if o["instead"]]
    new = [os.path.basename(o["file"]) for o in got if not o["instead"]]
    bits = ["; ".join(newer[:4]) + ", which is in the check." if newer else "",
            "On Documents and not in the check: " + ", ".join(new[:5]) + (" ..." if len(new) > 5 else "") + "." if new else ""]
    return " ".join(b for b in bits if b)
