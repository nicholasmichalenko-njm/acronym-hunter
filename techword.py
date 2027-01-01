"""Copy Review and Word's Technical Edit window, both ways (4.341.0, TW-3; claude/stationkeeper-technical-editing-direction.md,
"One Technical Edit window in Word"). Two files in the effort's Stationkeeper Data folder, each with one writer; their shape is
agreed on claude/stationkeeper-column-lists-for-both-tools.md, "Technical edit, both ways":

tech_edit_open.json   the app writes it: a draft's findings nobody has answered that no macro fixes, listed By Hand in Word
tech_edit_word.json   Word writes it: what the window found, fixed and left. Counts only, never the document's words

FIXES {rule: the kind the window lists it under}
write_open(folder, path, place, level, found, status, copy, reviewed) -> True when written
word_of(folder, path, place) -> {"at", "by", "app", "lines": {line: {"found", "fixed", "left"}}} or None
facts(folder, job, path, place) -> {"word": {line: words}, "word_says": words} for donelist.status, {} with nothing to say

A deck (4.367.0, LD-2) uses the same two files, its lines carrying the slide and the shape (techdeck.py). Done in Word never completes a line: the line is done when Copy Review reads the next draft (his pick 2026-12-23 20:30 MT,
"Word reports, the app rechecks"). A file that is damaged, newer or being written is read as not there. Rules only (No AI);
no Qt; nothing leaves the PC."""
import datetime
import json
import os

import figspell as FSP
import worklines as WL
import xrefreview as XR

OPEN, WORD, FORMAT = "tech_edit_open.json", "tech_edit_word.json", 1
FIXES = {r: r for r in ("doubled", "spaces", "space_punct", "quotes", "feet_inches", "serial_comma", "numbers_small", "numbers_large", "dash_break", "range_from",
         "range_dash", "eg_comma", "quote_punct", "us_form", "prefix_closed", "ly_hyphen", "compound_mod", "unit_symbol", "unit_numeral",
         "data_rate", "unit_power", "unit_space", "keep_together", "capitals", "names", "list_lead", "list_caps", "list_punct", "heading_case", "banned")}
LINE = {r: (job, line) for job, line, _w, rules in WL.CHECKED for r in rules}


def by_hand(f):
    """No macro fixes it, so a person does. On a slide (4.367.0, LD-2) that is also any word in a chart or a picture."""
    return f["rule"] not in FIXES or f.get("in") in ("chart", "picture")


def _read(folder, name):
    """{draft file: entry}; {} when the file is not there, damaged, being written or newer than this version reads."""
    try:
        with open(os.path.join(folder, name), encoding="utf-8-sig") as fh:
            got = json.load(fh)
        if got.get("format") != FORMAT:
            return {}
        return {k: v for k, v in got["drafts"].items() if isinstance(v, dict)}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _newer(folder):
    try:
        with open(os.path.join(folder, OPEN), encoding="utf-8-sig") as fh:
            return int(json.load(fh).get("format") or 0) > FORMAT
    except (OSError, ValueError, TypeError, AttributeError):
        return False


# ------------------------------------------------------------------ to Word
def _row(f):
    figure = f["rule"] == FSP.RULE                        # its words are in a picture: Word can only name it
    fix = f.get("fix") or ""
    row = {"rule": f["rule"], "title": f.get("title") or f["rule"], "hit": "" if figure else f.get("hit") or "",
           "sentence": "" if figure else f.get("sentence") or "", "para": max(0, f.get("para") or 0), "fix": fix}
    if f.get("slide"):                                    # 4.367.0 (LD-2): a deck's place, by PowerPoint's own ids
        row.update({k: f[k] for k in ("slide", "slide_id", "shape", "in", "row", "col") if k in f}, para=f["at"], **({"hidden": True} if f.get("hidden") else {}))
    return row


def _answered(f, status):
    """An answered finding is off the list; one accepted on a deck stays, since no copy of a deck is written here."""
    st = status.get(f["key"])
    return st == "Skipped" if f.get("slide") else bool(st)


def write_open(folder, path, place, level, found, status, copy="", reviewed=False):
    """found: this draft's findings; status {key: "Accepted" | "Skipped"}; copy: the edited copy just made ("" keeps the one
    written before); reviewed: Copy Review read the draft now (else the time it did stays)."""
    if _newer(folder):
        return False
    drafts, name = _read(folder, OPEN), os.path.basename(path)
    was = drafts.get(name) or {}
    if was.get("draft") != place["draft"]:
        was = {}
    now = datetime.datetime.now()
    entry = {"draft": place["draft"], "reviewed": was.get("reviewed") if was.get("reviewed") and not reviewed else f"{now:%Y-%m-%d %H:%M:%S}",
             "level": level, "copy": os.path.basename(copy) or was.get("copy") or "",
             "open": [_row(f) for f in sorted(found, key=lambda f: (f.get("para") or 0, f.get("start") or 0))
                      if by_hand(f) and not _answered(f, status) and f["level"] != XR.OK]}
    if entry == was:
        return True
    drafts[name] = entry
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, OPEN)
    with open(p + ".tmp", "w", encoding="utf-8") as fh:
        json.dump({"format": FORMAT, "drafts": drafts}, fh, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)
    return True


# ------------------------------------------------------------------ from Word
def _time(at):
    try:
        return datetime.datetime.fromisoformat(str(at))
    except ValueError:
        return None


def _n(x):
    return x if isinstance(x, int) and not isinstance(x, bool) and x > 0 else 0


def word_of(folder, path, place):
    """Word's last report of this draft (or of its edited copy); None once Copy Review has read the draft after it."""
    name, sent = os.path.basename(path).casefold(), _read(folder, OPEN)
    entry = next((e for k, e in sent.items() if k.casefold() == name), {})
    names = {name, str(entry.get("copy") or "").casefold()} - {""}
    best = None
    for k, e in _read(folder, WORD).items():
        at = _time(e.get("at"))
        if at is None or not (k.casefold() in names or (e.get("draft") and e["draft"] == place["draft"])):
            continue
        read = _time(entry.get("reviewed"))
        if read is not None and at < read:
            continue
        if best is None or at > best[0]:
            best = (at, e)
    if best is None:
        return None
    lines = {}
    for x in best[1].get("kinds") if isinstance(best[1].get("kinds"), list) else ():
        where = LINE.get(x.get("rule")) if isinstance(x, dict) and isinstance(x.get("rule"), str) else None
        if where is None or not _n(x.get("found")):
            continue
        got = lines.setdefault(where, {"found": 0, "fixed": 0, "left": 0})
        for c in got:
            got[c] += _n(x.get(c))
    return {"at": best[0], "by": str(best[1].get("by") or ""), "app": "PowerPoint" if best[1].get("app") == "PowerPoint" else "Word", "lines": lines} if lines else None


def _says(c):
    return f"{c['fixed']} fixed, {c['left']} left" if c["fixed"] else f"{c['left']} left"        # 4.378.0 (D42 ah): nothing fixed, so only what is left


def facts(folder, job, path, place):
    got = word_of(folder, path, place) if folder and path and place else None
    mine = {line: c for (j, line), c in got["lines"].items() if j == job and (c["fixed"] or c["left"])} if got else {}
    if not mine:
        return {}
    day = f"{got['at']:%b} {got['at'].day}" + (f", by {got['by'][:40]}" if got["by"].strip() else "")
    total = {c: sum(x[c] for x in mine.values()) for c in ("fixed", "left")}
    return {"word": {line: (f"Done in {got['app']}, {day}: {_says(c)}." if c["fixed"] else f"{c['left']} left in {got['app']}, {day}.") + " Copy Review checks it on the next draft." for line, c in mine.items()},
            "word_says": f"In {got['app']}, {day}: {_says(total)}."}
