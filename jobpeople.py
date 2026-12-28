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


def _same(name, person):
    return " ".join(name.split()).casefold() == " ".join((person or "").split()).casefold()


def who(g, key):
    """The name on this row, else on its job."""
    return g.get(key) or g.get(key.split("|", 1)[0], "")


ROLE_BY = {"formatting": "checks"}       # 4.363.0: every role opens Check a Draft; the job stays with the roles that check formatting


def role_page(job):
    """The page whose roles have the job when no name is on it."""
    return ROLE_BY.get(job) or SB.PAGE[job]


def mine(g, key, me, opens):
    """me: the person's name in Settings. opens(page): their role opens that page."""
    name = who(g, key)
    if name:
        return _same(name, me)
    return opens(role_page(key.split("|", 1)[0]))


def named(ws, effort_path, person, M=None):
    """[(key, words, state)] of what is given to this person by name and not complete, for My Work. M: the effort's matrix;
    without it, Matrix and Outline and Setup are listed with no state."""
    keys = [k for k, v in given(ws).items() if _same(v, person) and k.split("|", 1)[0] in DL.NAME]
    if not keys:
        return []
    rows, out = SB.every(SB.board(ws, effort_path, M)), []
    for job, name, _l in DL.JOBS:
        for k in [k for k in keys if k.split("|", 1)[0] == job]:
            r = rows.get(k)
            if r is None and "|" in k:                    # that document is gone
                continue
            state = "" if r is None or (M is None and job in ("matrix", "setup")) else r["state"]
            if state != DL.COMPLETE:
                out.append((k, name + (f": {r['name']}" if "|" in k else ""), state))
    return out
