"""The person's own document types (4.337.0; step AD-1 of claude/stationkeeper-documents-hub-direction.md; Nicholas's cards of
2026-12-23: "Six types plus your own labels" for an effort, "Short list plus your own labels" for a program; his words:
"I just want to be able to add docs and label them as needed").

Two lists, one for efforts and one for programs, each offered in every effort or program on this PC. An effort's holds
only what was typed, beside the app's six (typemarks.TYPES); a program's starts with a short list, and every name on it
can be renamed or removed. No tool depends on any of them. A document keeps the name it was given ("own_type"); a rename
is kept here (each entry's "was"), so documents given the old name read the new one, in every effort or program. A name
taken off the list stays here marked "off", so its documents still read by its last name.

SIDES                         "effort", "program"
apply(config_dir)             the lists are this folder's own_types.json from now on
names(side)                   the names offered, in order
now(side, name)               the name as it reads now
find(side, name)              the name on the list this one is, in any case, or ""
add(side, name) / rename(side, old, new) / remove(side, name)      True when it changed
Standard library only; nothing leaves the PC."""
import json
import os

import diag

FILE = "own_types.json"
FORMAT = 1
SIDES = ("effort", "program")
PROGRAM_TYPES = ("ECN Report", "Engineering Report", "Test Document", "Specification", "Briefing", "Reference")
LONGEST = 40
_AT = {"dir": ""}


def _fresh():
    return {"effort": [], "program": [{"name": n, "was": []} for n in PROGRAM_TYPES]}


_LISTS = _fresh()


def clean(name):
    """A name as it is kept: single spaces, no comma (a row lists its types with commas), 40 letters at most."""
    return " ".join(str(name or "").replace(",", " ").split())[:LONGEST].strip()


def apply(config_dir):
    _AT["dir"] = config_dir or ""
    _LISTS.update(_fresh())
    try:
        with open(os.path.join(config_dir, FILE), encoding="utf-8") as f:
            got = json.load(f)
    except FileNotFoundError:
        return
    except (OSError, ValueError):
        diag.swallowed()
        return
    for side in SIDES:
        rows = got.get(side) if isinstance(got, dict) else None
        if not isinstance(rows, list):
            continue
        out = []
        for x in rows:
            n = clean(x.get("name")) if isinstance(x, dict) else ""
            if n and n.casefold() not in {y["name"].casefold() for y in out}:
                out.append(dict({"name": n, "was": [clean(w) for w in x.get("was") or [] if clean(w)]}, **({"off": True} if x.get("off") else {})))
        _LISTS[side] = out


def _save():
    if not _AT["dir"]:
        return
    path = os.path.join(_AT["dir"], FILE)
    try:
        os.makedirs(_AT["dir"], exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(dict({"format": FORMAT}, **_LISTS), f, indent=1, ensure_ascii=False)
        os.replace(path + ".tmp", path)
    except OSError:
        diag.swallowed()


def names(side):
    return [x["name"] for x in _LISTS[side] if not x.get("off")]


def find(side, name):
    n = clean(name).casefold()
    return next((x for x in names(side) if x.casefold() == n), "")


def now(side, name):
    """The name on the list, else the name it was renamed to, else the name itself (from another PC)."""
    n = clean(name).casefold()
    return find(side, name) or next((x["name"] for x in _LISTS[side] if n in {w.casefold() for w in x["was"]}), "") or clean(name)


def _taken(side, name):
    import typemarks as T
    return bool(find(side, name)) or (side == "effort" and name.casefold() in {n.casefold() for n in T.NAMES.values()})


def add(side, name):
    name = clean(name)
    if not name or _taken(side, name):
        return False
    for x in _LISTS[side]:                                   # an old name used again is its own type from now on
        x["was"] = [w for w in x["was"] if w.casefold() != name.casefold()]
    x = next((x for x in _LISTS[side] if x["name"].casefold() == name.casefold()), None)
    if x is not None:                                        # taken off before: back on the list, as typed now
        x.pop("off", None)
        x["name"] = name
    else:
        _LISTS[side].append({"name": name, "was": []})
    _save()
    return True


def rename(side, old, new):
    new = clean(new)
    x = next((x for x in _LISTS[side] if x["name"] == (find(side, old) or None)), None)
    if x is None or not new or new == x["name"] or (new.casefold() != x["name"].casefold() and _taken(side, new)):
        return False
    _LISTS[side] = [y for y in _LISTS[side] if y is x or y["name"].casefold() != new.casefold()]    # one of that name taken off before
    x["was"] = [w for w in x["was"] if w.casefold() != new.casefold()] + [x["name"]]
    x["name"] = new
    _save()
    return True


def remove(side, name):
    x = next((x for x in _LISTS[side] if x["name"] == (find(side, name) or None)), None)
    if x is None:
        return False
    x["off"] = True
    _save()
    return True
