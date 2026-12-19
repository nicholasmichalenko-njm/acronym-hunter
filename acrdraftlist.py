"""A draft checked against the effort's list, not against the last draft (4.230.0, step DL1 of
claude/stationkeeper-acronyms-direction.md; his words 2026-12-18 19:21 MT: "it makes more sense for assigning something
as a draft and having it compare against the existing effort list"; his cards DL-Q1 to DL-Q5, 19:22 to 19:32 MT).

The list is the memory. Each volume's newest reading (acrchecks) is checked against that volume's part of the list: the
terms whose Used in volumes holds it, and the terms no volume holds (a customer's term, one added by hand).
  green  (GREEN)  found in the draft, not in the list, not excluded: Add to the list, or Open on Decide
  red    (RED)    in the volume's part of the list, found nowhere in the draft (text or figure): Take out, or Keep
  plain  (IN)     the rest of the list
check(ws, rows, only=None, listed=None, customer=None, custlist=None, skip=None) -> {"drafts": [(volume, reading)],
    "green": {term: [volumes]}, "red": {term: [volumes]}, "differs": {term: the draft's words}}
count(got) -> green plus red (the Lists tab's count: what is left to decide)
keep(ws, volume, term, on=True) / kept(ws, volume): Keep holds a red term plain until that volume's next draft is read
    (kept in the effort's settings under KEY, tied to the reading's version, or its time when it has none)
take_out(L, term, volumes) -> True when no volume holds the term any more (the caller takes it off the list)
put_volumes(L, term, volumes): the volumes back on the term (Undo, and a term added from a green row)
Rules only (No AI); nothing leaves the PC."""
import acrchecks as AK

GREEN, RED, IN = "Not in the list yet", "No longer found", "In the list"
KEY = "acr_list_keeps"                # {volume: {"of": the newest reading's version or time, "terms": [...]}}
WRITTEN_PREFIX = "Written out in "
OFF = ("Not a term", "Written out")    # decided: never red, never green


def _parts(text):
    return [v.strip() for v in str(text or "").split(";") if v.strip()]


def vols_of(row):
    return [v for v in _parts((row or {}).get("Used in volumes")) if not v.startswith(WRITTEN_PREFIX)]


def _has_marks(row):
    return any(v.startswith(WRITTEN_PREFIX) for v in _parts((row or {}).get("Used in volumes")))


def _of(reading):
    return str(reading.get("version") or reading.get("at") or "")


def _newest(ws, volume):
    h = AK.history(ws, volume)
    return h[-1] if h else None


def kept(ws, volume):
    if getattr(ws, "get", None) is None:
        return set()
    cur = _newest(ws, volume)
    e = (ws.get(KEY, {}) or {}).get(volume) or {}
    return set(e.get("terms") or []) if cur is not None and e.get("of") == _of(cur) else set()


def keep(ws, volume, term, on=True):
    cur = _newest(ws, volume)
    if cur is None or getattr(ws, "set", None) is None:
        return False
    mine = kept(ws, volume)
    (mine.add if on else mine.discard)(term)
    all_ = dict(ws.get(KEY, {}) or {})
    all_[volume] = {"of": _of(cur), "terms": sorted(mine)}
    ws.set(KEY, all_)
    return True


def _differs(cur, listed, customer, custlist):
    if not listed:
        return {}
    return {c["term"]: c["said"] for c in AK.changes(None, cur, listed, customer, custlist) if c["kind"] == AK.DIFFER}


def check(ws, rows, only=None, listed=None, customer=None, custlist=None, skip=None):
    out = {"drafts": [], "green": {}, "red": {}, "differs": {}}
    if ws is None:
        return out
    try:
        vols = AK.volumes(ws)
    except Exception:  # noqa: BLE001  no reading kept yet
        __import__("diag").swallowed()
        return out
    rows, skip = rows or {}, (set() if skip is None else skip)       # anything with `in` (exclusionlists.leaves_out)
    for v in vols:
        if only is not None and v not in only:
            continue
        cur = _newest(ws, v)
        if cur is None:
            continue
        out["drafts"].append((v, cur))
        found = set(cur.get("terms") or {})
        held = kept(ws, v)
        for t in sorted(found):
            if t not in rows and t not in skip:
                out["green"].setdefault(t, []).append(v)
        for t, r in rows.items():
            if r.get("Status") in OFF or t in found or t in held:
                continue
            vs = vols_of(r)
            if v in vs or (not vs and not _has_marks(r)):
                out["red"].setdefault(t, []).append(v)
        for t, said in _differs(cur, listed, customer, custlist).items():
            out["differs"].setdefault(t, said)
    return out


def count(got):
    return len(got.get("green") or {}) + len(got.get("red") or {})


def take_out(L, term, volumes):
    """The volumes off the term's Used in volumes. True when no volume holds it any more."""
    row = L.rows.get(term) if L is not None else None
    if row is None:
        return False
    left = [v for v in _parts(row.get("Used in volumes")) if v not in volumes]
    row["Used in volumes"] = "; ".join(left)
    return not [v for v in left if not v.startswith(WRITTEN_PREFIX)]


def put_volumes(L, term, volumes):
    row = L.rows.get(term) if L is not None else None
    if row is None:
        return False
    have = _parts(row.get("Used in volumes"))
    row["Used in volumes"] = "; ".join(have + [v for v in volumes if v not in have])
    return True
