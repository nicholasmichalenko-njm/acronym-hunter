"""One reading per draft (4.178.0, step DC2 of the Acronyms drafts design; his card P2, 2026-12-11 11:15 MT: "Drafts,
one reading per draft").

A reading (acrchecks' snapshot) is kept against a version of the draft's document on Documents: it carries "doc" and
"version". Reading a version again replaces its reading. This module ties the checks kept before this step (format 1,
one per check) to their versions, and names a reading as Documents names its draft.

upgrade(ws, d) -> d in format 2: each check of a volume whose draft is on Documents is tied to the version whose file
    it read (by the file's name: the last version of that name added before the check); a version with several
    checks keeps the newest; a check whose file is not on Documents, or made before its file was there, stays as it
    was, tied to nothing. None when
    the effort's Documents could not be read (nothing is changed, and it is tried again next time)
numbers(ws) -> {version id: its draft's number, as Documents counts the document's versions}
label(c, volume, nums) -> "Draft 2 of Technical Volume", or "An earlier reading, 2026-12-01 10:00:00: volume (file)"
A program's documents are read by Read again and stay one reading per check. Rules only (No AI); nothing leaves the PC."""
import os

FORMAT = 2


def _docs(ws):
    """{volume: its draft's document} as Drafts names them (draftvols.drafts), whether or not the files are on this PC.
    None when Documents could not be read."""
    import draftvols as DV
    import programs as PG
    lib = DV._library(ws)
    if lib is None:
        return None
    if PG.holds(ws):
        return {}
    by, names = {}, set()
    for d in lib.all:
        if not d.get("draft"):
            continue
        name = __import__("draftof").label(d.get("volume")) or DV._first_name(lib, d, "")   # 4.193.0 (DV2)
        while name in names:
            name += " (Documents)"
        names.add(name)
        by[name] = d
    return by


def _file(v):
    return os.path.normcase(os.path.basename(str(v.get("file") or v.get("path") or "")))


def version_for(d, snap):
    """The version of document d whose file this check read, or None."""
    want = os.path.normcase(os.path.basename(str(snap.get("file") or "")))
    got = [v for v in d.get("versions") or [] if want and _file(v) == want]
    at = str(snap.get("at") or "")[:16]
    older = [v for v in got if not at or str(v.get("added") or "")[:16] <= at]
    return older[-1] if older else None                    # a check older than the file on Documents read another file


def upgrade(ws, d):
    docs = _docs(ws)
    if docs is None:
        return None
    vols = {}
    for volume, h in (d.get("volumes") or {}).items():
        h = [dict(c) for c in h or [] if isinstance(c, dict)]
        doc = docs.get(volume)
        if doc is not None:
            best = {}
            for i, c in enumerate(h):
                v = version_for(doc, c)
                if v is None:
                    continue
                c["doc"], c["version"] = doc["id"], v["id"]
                if v["id"] not in best or str(c.get("at") or "") >= str(h[best[v["id"]]].get("at") or ""):
                    best[v["id"]] = i
            h = [c for i, c in enumerate(h) if not c.get("version") or best.get(c["version"]) == i]
        vols[volume] = h
    return dict(d, format=FORMAT, volumes=vols)


def numbers(ws):
    import draftvols as DV
    try:
        lib = DV._library(ws)
    except Exception:  # noqa: BLE001
        lib = None
    out = {}
    for d in (lib.all if lib is not None else []):
        for i, v in enumerate(d.get("versions") or [], 1):
            out[v.get("id")] = i
    return out


def when(c):
    return str(c.get("at", ""))[:19].replace("T", " ")


def draft(c, nums):
    """"Draft 2" for a reading tied to a version still on Documents, else ""."""
    n = (nums or {}).get(c.get("version")) if c.get("version") else None
    return f"Draft {n}" if n else ""


def label(c, volume, nums):
    d = draft(c, nums)
    return f"{d} of {volume}" if d else f"An earlier reading, {when(c)}: {volume} ({os.path.basename(c.get('file', '') or '')})"
