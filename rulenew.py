"""The rules changed on the Global Standards that an open effort has not taken (4.371.0, D90). An effort's rules are its own
copy from the day it started (effortset; his ST4 of 2026-11-14: "that set of standards becomes the effort standards
independent of the global standards"), so a change made for every effort waits on the effort's Rules page until someone on
the effort takes it: one rule, or all of them. A value set for this effort only stays on top of what is taken.

What is compared is rules.json, where the Rules page keeps On and Off, a writing rule's value, Slides, Required, the
page-limited values and rules of your own. The formatting and graphics values are the formatting file's: Formatting lists those.

changes(config_dir, ws)           -> {rule id: {"said", "parts", "row"}}; "row" is a Global rule the effort does not have
take(config_dir, ws, ids=None)    -> how many rules were taken (ids None: every one)
Rules only (No AI); nothing leaves the PC."""
import copy
import os

import effortset as ES
import rulebook as RB
import ruleguard as RG
import ruleset as RS

NEW = "new:"                                     # the id a Global rule of your own has on an effort without it
WHERE_FORMAT, WHERE_RULES = "Formatting", "Rules"


def _bytes(p):
    if not os.path.isfile(p):
        return b""
    with open(p, "rb") as f:
        return f.read()


def _sides(config_dir, ws):
    """((the effort's rules.json, its rows), (the Global one, its rows)), or None when the files are the same."""
    if ws is None or not ES.has(ws.root):
        return None
    try:
        a, b = (_bytes(os.path.join(p, RB.FILE)) for p in (ES.set_dir(ws.root), config_dir))
    except OSError:
        return None
    if a == b:
        return None
    with ES.as_effort(ws.root):
        mine = RB.load(config_dir), RG.every(config_dir, None, [])
    with ES.as_set(ES.starts(config_dir, ws.root)):
        theirs = RB.load(config_dir), RG.every(config_dir, None, [])
    return mine, theirs


def _own(d):
    return {" ".join(r["text"].split()).casefold(): r for r in d["own"]}


def _said(r, parts):
    """The Global side of a rule, in a few words: only what differs."""
    say = {"on": lambda: "On" if r["on"] else "Off", "value": lambda: RS._show(r["value"]),
           "slides": lambda: "Slides " + ("Yes" if r["slides"] else "No"), "strength": lambda: r["strength"],
           "pl_value": lambda: f"{RS._show(r['pl_value'])} when page-limited"}
    return ", ".join(say[p]() for p in parts)


def _in_file(r, part):
    """Whether rules.json keeps this part of this rule (the look and graphics values are the formatting file's)."""
    if part == "value":
        return r["tab"] == RS.WRITING
    return part != "on" or r["tab"] == RS.WRITING or r["id"][:1] == "R" or r["id"] == "C-cui_banner"


def changes(config_dir, ws):
    got = _sides(config_dir, ws)
    if got is None:
        return {}
    (md, mine), (td, theirs) = got
    have, glob = {r["id"]: r for r in mine}, _own(td)
    ours, out = _own(md), {}
    gids = {"R" + g["id"]: k for k, g in glob.items()}
    for r in theirs:
        rid = r["id"]
        if rid in gids:                                  # a rule of your own: the same words, whatever its number here
            k = gids[rid]
            if k not in ours:
                out[NEW + rid] = {"said": "New on the Global Standards", "parts": ["own"], "row": dict(r, id=NEW + rid)}
                continue
            m = have["R" + ours[k]["id"]]
        else:
            m = have.get(rid)
        if m is None:
            continue
        parts = [p for p in ("on", "value", "slides", "strength", "pl_value") if m.get(p) != r.get(p) and _in_file(r, p)]
        if parts:
            out[m["id"]] = {"said": _said(r, parts), "parts": parts, "row": None, "global_id": rid}
    return out


def _put(mine, theirs, name, key):
    """One entry of a {key: value} part taken over: the Global value, or none when it keeps none."""
    if key in theirs[name]:
        mine[name][key] = copy.deepcopy(theirs[name][key])
    else:
        mine[name].pop(key, None)


def _list(mine, theirs, name, key, was):
    mine[name] = [x for x in mine[name] if x != key] + ([key] if was in theirs[name] else [])


def _strength(mine, theirs, rid, was):
    s, t = dict(mine["guard"].get("strength") or {}), theirs["guard"].get("strength") or {}
    s.pop(rid, None)
    if was in t:
        s[rid] = t[was]
    mine["guard"] = {k: v for k, v in dict(mine["guard"], strength=s).items() if v}


def take(config_dir, ws, ids=None):
    todo = {k: v for k, v in changes(config_dir, ws).items() if ids is None or k in ids}
    if not todo:
        return 0
    with ES.as_set(ES.starts(config_dir, ws.root)):
        theirs = RB.load(config_dir)
    with ES.as_effort(ws.root):
        mine = RB.load(config_dir)
        for rid, c in todo.items():
            if c["parts"] == ["own"]:
                was = rid[len(NEW):]
                r = copy.deepcopy(next(x for x in theirs["own"] if "R" + x["id"] == was))
                if any(x["id"] == r["id"] for x in mine["own"]):          # the number is taken by a rule of this effort's
                    r["id"] = str(1 + max(int(x["id"]) for x in mine["own"] + theirs["own"] if str(x["id"]).isdigit()))
                mine["own"].append(r)
                _list(mine, theirs, "off", r["id"], was[1:])
                _strength(mine, theirs, "R" + r["id"], was)
                continue
            was = c["global_id"]
            for part in c["parts"]:
                if part == "on":
                    look = rid[:1] == "R"
                    for name in ("off", "on"):
                        _list(mine, theirs, name, rid[1:] if look else rid, was[1:] if look else was)
                elif part == "value":
                    _put(mine, theirs, "values", rid)
                elif part == "slides":
                    _put(mine, theirs, "slides", rid)
                elif part == "strength":
                    _strength(mine, theirs, rid, was)
                else:
                    key = RG.RULE_PRESET[rid]
                    kept, new = dict(mine["presets"].get("page_limited") or {}), theirs["presets"].get("page_limited") or {}
                    kept.pop(key, None)
                    if key in new:
                        kept[key] = new[key]
                    mine["presets"] = {k: v for k, v in dict(mine["presets"], page_limited=kept).items() if v}
        RB.save(config_dir, mine)
    RS.save_effort(ws, RS.effort(ws))                      # the effort's workbook follows
    return len(todo)


def saved_words(r):
    """What the Rules page says after a change made for every effort: an effort already started keeps its own until the
    change is taken, on the page that lists it."""
    where = WHERE_FORMAT if r is not None and (r["id"][:2] in ("L-", "G-")) else WHERE_RULES
    return f"Saved for new efforts. An effort already started keeps its own until you take the change on its {where} page."
