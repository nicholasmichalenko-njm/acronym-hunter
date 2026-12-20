"""Cross-references: changes since the last draft (XR4; claude/stationkeeper-cross-references-direction.md, "Changes since
the last draft"; his card pick 2026-12-20 14:49 MT, "Three groups with counts").

With the kind Cross-references picked, Copy Review compares the draft with the earlier version of the same draft on
Documents (checking Draft 3 compares with Draft 2) and splits the list, each group with a count:
  New since Draft N   a problem this draft has that the earlier one did not (a new reference with a problem, or one
                      that was fine and is not now)
  Still there         a problem in both drafts
  Fixed since Draft N a problem the earlier draft had that is gone (fixed, or the reference was taken out); read only
  OK                  the references that are fine, last
A reference is matched across drafts by its sentence (the reference's own words left out, so a new number still
matches) and what it points to, never by its place; a reworded sentence counts as new. One skipped on the earlier draft
stays Skipped; one accepted on the earlier draft that is still a problem comes back To decide, saying so.

earlier(ws, path) -> dict or None      the earlier version on Documents: {"path", "label", "doc", "filed"}
accepted_keys(folder, old_path) -> set the keys accepted for Word on the earlier draft (xref_fixes.json)
compare(cur, old, skips, accepted) -> dict
Rules only (No AI); reads, changes nothing; nothing leaves the PC. No Qt."""
import datetime, json, os
from collections import Counter

import xrefreview as XR

NEW, STILL, FIXED, OK = "new", "still", "fixed", "ok"
ORDER = (NEW, STILL, FIXED, OK)


def heading(group, label):
    """The words of a group's heading (without its count)."""
    return {NEW: f"New since {label}", STILL: "Still there", FIXED: f"Fixed since {label}", OK: "OK"}[group]


def sig(f):
    """How a reference is known from one draft to the next: its sentence with its own words left out, and what it
    points to."""
    x = f.get("xref") or {}
    s, h = f.get("sentence") or "", f.get("hit") or ""
    if h:
        s = s.replace(h, "\u0000", 1)
    return " ".join(s.split()).casefold() + "|" + " ".join(str(x.get("points") or "").split()).casefold()


def _when(s):
    try:
        d = datetime.datetime.fromisoformat(str(s))
        return f"{d.day} {d.strftime('%b')}"
    except (TypeError, ValueError):
        return ""


def earlier(ws, path):
    """The version before this draft's file on Documents, when this file is one of a document's versions and the one
    before it is a Word file on this PC: {"path", "label", "doc", "filed"}. None otherwise (no earlier version, or a
    file picked with Add files that is not on Documents)."""
    if ws is None or not path:
        return None
    import docversions as DVS
    import draftvols as DVL
    lib = DVL._library(ws)
    if lib is None:
        return None
    got = lib.find_source(path)
    if got is None and os.path.isfile(path):
        got = lib.find_sha(DVS.sha256_cached(path))
    if got is None:
        return None
    d, v = got
    vs = d.get("versions") or []
    i = next((n for n, w in enumerate(vs) if w is v or w.get("id") == v.get("id")), -1)
    for w in reversed(vs[:max(i, 0)]):
        p = lib.path_of(w) or ""
        if p.lower().endswith(".docx") and os.path.isfile(p) and not DVS.same_path(p, path):
            return {"path": p, "label": w.get("label") or "the last draft", "doc": d.get("name") or "",
                    "filed": _when(w.get("added"))}
    return None


def accepted_keys(folder, old_path):
    """The keys of the references accepted for Word on the earlier draft (its entry in xref_fixes.json)."""
    try:
        with open(os.path.join(folder, XR.FILE), encoding="utf-8") as fh:
            data = json.load(fh)
        rows = ((data.get("drafts") or {}).get(os.path.basename(old_path)) or {}).get("fixes") or []
        return {r.get("key") for r in rows if isinstance(r, dict)}
    except (OSError, ValueError, AttributeError):
        return set()


def compare(cur, old, skips=(), accepted=()):
    """cur, old: the two drafts' cross-reference findings (xrefreview.findings). skips: finding keys skipped (the style
    sheet's); accepted: keys accepted for Word on the earlier draft. Returns {"groups": {group: [finding]}, "of": {key:
    group} for this draft's, "skipped": {key}, "accepted_before": {key}, "how": {old key: "fixed" | "taken out"}}; fixed findings are the
    earlier draft's."""
    cur = [f for f in cur if f.get("xref")]
    old = [f for f in old if f.get("xref")]
    skips, accepted = set(skips or ()), set(accepted or ())
    old_bad = {}
    for f in old:
        if f["level"] != XR.OK:
            old_bad.setdefault(sig(f), []).append(f)
    left = Counter({k: len(v) for k, v in old_bad.items()})
    groups = {g: [] for g in ORDER}
    of, skipped, before = {}, set(), set()
    for f in cur:
        s = sig(f)
        if f["level"] == XR.OK:
            g = OK
        elif left[s] > 0:
            g = STILL
            o = old_bad[s][len(old_bad[s]) - left[s]]
            left[s] -= 1
            if o["key"] in skips:
                skipped.add(f["key"])
            elif o["key"] in accepted:
                before.add(f["key"])
        else:
            g = NEW
        groups[g].append(f)
        of[f["key"]] = g
    cur_all = Counter(sig(f) for f in cur)
    how = {}
    for s, fs in old_bad.items():
        for o in fs[len(fs) - left[s]:] if left[s] > 0 else []:
            groups[FIXED].append(o)                   # (its key is the earlier draft's: not in "of")
            how[o["key"]] = "fixed" if cur_all[s] > 0 else "taken out"
    groups[FIXED].sort(key=lambda o: (o["para"], o["start"]))
    return {"groups": groups, "of": of, "skipped": skipped, "accepted_before": before, "how": how}


def summary(cmp, label):
    g = cmp["groups"]
    return f"{len(g[NEW])} new, {len(g[STILL])} still there, {len(g[FIXED])} fixed since {label}"
