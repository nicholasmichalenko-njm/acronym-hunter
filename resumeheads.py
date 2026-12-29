"""The headings a resume should have (4.369.0, RP-1, open item 301; Nicholas's card of 2026-12-28 16:32 MT, "From your blank resume
template"; his words of 15:45 MT, "No changes to headings initially, mostly spacing changes"). One list for every effort, part of the
Global Standards: read once from the blank template (resumeread.headings_in), corrected by him, kept here. The template itself is
only read; no copy of it is kept.

load(config_dir) -> [{"id", "name"}] in order        writable(config_dir)       save(config_dir, rows) -> True when kept
with_ids(old, names) -> rows: a heading there already keeps its id, so what was marked under it stays
No Qt; rules only (No AI); nothing leaves the PC."""
import json
import os
import uuid

import resumeread as RR

FILE, FORMAT = "resume_headings.json", 1              # formats.py "resume headings"


def _read(config_dir):
    """The rows; [] when there is no list yet; None when the file can't be read or a newer version wrote it."""
    try:
        with open(os.path.join(config_dir, FILE), encoding="utf-8") as f:
            d = json.load(f)
        if int(d.get("format") or 0) > FORMAT:
            return None
        return [{"id": str(h["id"]), "name": " ".join(str(h["name"]).split())} for h in d["headings"] if h.get("id") and str(h.get("name") or "").strip()]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def load(config_dir):
    return _read(config_dir) or []


def writable(config_dir):
    return _read(config_dir) is not None


def with_ids(old, names):
    have, out, seen, used = {RR.norm(h["name"]): h["id"] for h in old}, [], set(), set()
    for n in names:
        n = " ".join(str(n).split())
        k = RR.norm(n)
        if k and k not in seen:
            seen.add(k)
            i = have.get(k)
            i = i if i and i not in used else uuid.uuid4().hex[:8]
            used.add(i)
            out.append({"id": i, "name": n})
    return out


def save(config_dir, rows):
    if not writable(config_dir):
        return False
    import workspace as W
    try:
        os.makedirs(config_dir, exist_ok=True)
        W.write_json(os.path.join(config_dir, FILE), {"format": FORMAT, "headings": rows})
    except OSError:
        import diag
        diag.swallowed()
        return False
    return True
