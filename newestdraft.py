"""4.313.0 (UF-2, G13 of claude/stationkeeper-user-flows.md): a page that held a draft when its next draft came in goes on to
the new one. Check a Draft, Formatting and the others kept Draft 1 until the app was opened again.

follow(ws, path, seen) -> the file the page shows now. seen is the page's own {document: newest version when last shown}, so
an earlier draft picked on purpose stays picked. older(ws, paths) -> the paths that are an earlier version of a draft.
Standard library only; rules only (No AI); nothing leaves the PC."""
import os

import draftvols as DV


def _held(lib, path):
    """(document, version) of a draft's file on Documents, or None."""
    import docversions as DVS
    if lib is None or not path:
        return None
    try:
        got = lib.find_source(path) or (lib.find_sha(DVS.sha256_cached(path), ours=True) if os.path.isfile(path) else None)
    except OSError:
        return None
    return got if got and got[0].get("draft") else None


def follow(ws, path, seen, lib=None):
    if ws is None or not path:
        return path
    lib = lib or DV._library(ws)
    got = _held(lib, path)
    if got is None:
        return path
    d, v = got
    new = lib.latest(d)
    before, seen[d["id"]] = seen.get(d["id"]), new["id"]
    if before in (None, new["id"]) or v["id"] != before:
        return path
    p = lib.path_of(new)
    return p if p and os.path.isfile(p) and os.path.splitext(p)[1].lower() == os.path.splitext(path)[1].lower() else path


def older(ws, paths):
    lib = DV._library(ws) if ws is not None else None
    out = set()
    for p in paths:
        got = _held(lib, p)
        if got and lib.latest(got[0])["id"] != got[1]["id"]:
            out.add(p)
    return out
