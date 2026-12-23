"""Whose job each one is (4.314.0, BD-D; claude/stationkeeper-where-things-stand-direction.md; his card 2026-12-22 "Role first, then assign
by name"): on an effort any job, or one document of it, is given to a person by name; with no name on it, it belongs to the
roles that open its tool (roleaccess.py). Kept in the effort's settings, no text of a document. Rules only; nothing leaves the PC.

given(ws) -> {key: name}; give(ws, key, name): key is a job ("techedit") or one document of it ("techedit|<doc id>"), as the board's
rows are (standboard.py); who, own (named on that row itself), mine(given, key, me, opens)."""
import donelist as DL
import standboard as SB

KEY = "job_people"                                       # workspace key


def given(ws):
    got = ws.get(KEY, {}) if ws is not None else {}
    return {str(k): v.strip() for k, v in (got.items() if isinstance(got, dict) else ()) if isinstance(v, str) and v.strip()}


def give(ws, key, name):
    """name "": nobody by name. Returns the name it had."""
    got = given(ws)
    was = got.pop(key, "")
    if (name or "").strip():
        got[key] = " ".join(name.split())
    ws.set(KEY, got)
    return was


def own(g, key):
    return g.get(key, "")


def who(g, key):
    """The name on this row, else on its job."""
    return g.get(key) or g.get(key.split("|", 1)[0], "")


def mine(g, key, me, opens):
    """me: the person's name in Settings. opens(page): their role opens that page."""
    name = who(g, key)
    if name:
        return bool(me) and name.casefold() == me.strip().casefold()
    return opens(SB.PAGE[key.split("|", 1)[0]])


def named(ws, effort_path, person):
    """[(key, words, state)] of what is given to this person by name and not complete, for My Work."""
    g, p = given(ws), (person or "").strip().casefold()
    keys = [k for k, v in g.items() if p and v.casefold() == p and k.split("|", 1)[0] in DL.NAME]
    if not keys:
        return []
    rows, out = SB.every(SB.board(ws, effort_path)), []
    for job, name, _l in DL.JOBS:
        for k in [k for k in keys if k.split("|", 1)[0] == job]:
            r = rows.get(k)
            if r is None and "|" in k:                    # that document is gone
                continue
            state = "" if r is None or job in ("matrix", "setup") else r["state"]    # those two need the matrix, which is not read here
            if state != DL.COMPLETE:
                out.append((k, name + (f": {r['name']}" if "|" in k else ""), state))
    return out
