"""First use, reviewed in reading order and kept (4.155.0, FU1; claude/stationkeeper-acronyms-direction.md, "First use
(his point 3): find, review, fix").

His words, 2026-12-07 10:44 MT: "That process cannot automatically edit a live doc but give the user the option to do so.
First use also means making sure that the acronym is used from the point on after the first use is found. I dont have a
good thought on how to review these and fix them across the doc. I also dont know if the macro set could help accomplish
this in the doc and if macros could work together with the app."

Each finding gets one answer, Fix or Leave as it is, kept for the volume (workspace "first_use_answers"), so the next
draft's check asks only what is new or changed. The answers are written for the macros, in the effort's Stationkeeper
Data folder (first_use_fixes.json): the app finds, and the answers are given in the app or in Word. The app never opens
or writes the live draft.

4.197.0 (FU4, his answer FUD1 "Either place, one set of answers", 2026-12-14 18:47 MT): format 2 holds every finding
of a volume with its key, its answer ("fix", "leave", "fixed" or "" for none yet) and the time it was given, written
as answers change. The Word form (Stationkeeper Macros 1.36.0) writes its answers to first_use_word.json beside it
(format 1: {"format": 1, "volumes": {volume: {"answers": {key: {"answer", "at"}}}}}), so neither side writes the
other's file; merge_word reads it and the later answer wins. "fixed" is Fixed in Word. A format 1 file is read once:
its fixes become findings answered Fix, and the file as it was is kept beside it (.before-format-2).

key(f) -> text                     a finding's identity across drafts: kind, term and the words around it
ordered(findings) -> [findings]    reading order (paragraph, then place in it)
answers(ws, volume) / answer(ws, volume, f, "fix" | "leave" | None)
write_shared(effort_path, ws, volume, draft, findings) -> path  the macros' file (every volume's findings, answered)
merge_word(ws, effort_path, volume) -> n   the Word form's newer answers taken in
Rules only (No AI); nothing leaves the PC."""
import datetime, json, os, re

KEY = "first_use_answers"
WHEN = "first_use_answered"                 # 4.197.0 (FU4): {volume: {key: "YYYY-MM-DD HH:MM:SS"}}
FILE = "first_use_fixes.json"
WORD_FILE = "first_use_word.json"
FORMAT = 2
FIX, LEAVE, FIXED = "fix", "leave", "fixed"
WORDS = {FIX: "Fix", LEAVE: "Leave as it is", FIXED: "Fixed in Word"}
KINDS = ("before", "again", "once", "few", "differs")   # FT-A: below the number, spelled out differently


def _norm(s):
    return " ".join(re.sub(r"[^\w\s()]", " ", str(s or "")).casefold().split())


def key(f):
    return f"{f.get('kind', '')}|{f.get('term', '')}|{_norm(f.get('where', ''))}"


def ordered(findings):
    def at(f):
        if f.get("kind") == "again" and f.get("spelled"):
            return tuple(f["spelled"][0][:2])
        first = f.get("first") or (f.get("para", 1) - 1, 0, 0)
        return tuple(first[:2])
    return sorted(findings, key=at)


def answers(ws, volume):
    return dict(((ws.get(KEY, {}) if ws is not None else {}) or {}).get(volume or "", {}) or {})


def answered(ws, volume):
    """When each answer of the volume was given: {key: time}."""
    return dict(((ws.get(WHEN, {}) if ws is not None else {}) or {}).get(volume or "", {}) or {})


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _put(ws, volume, k, what, at):
    allv, when = dict(ws.get(KEY, {}) or {}), dict(ws.get(WHEN, {}) or {})
    mine, mw = dict(allv.get(volume or "", {}) or {}), dict(when.get(volume or "", {}) or {})
    if what in WORDS:
        mine[k], mw[k] = what, at
    else:
        mine.pop(k, None); mw.pop(k, None)
    allv[volume or ""], when[volume or ""] = mine, mw
    ws.set(KEY, allv); ws.set(WHEN, when)


def answer(ws, volume, f, what):
    if ws is None:
        return None
    _put(ws, volume, key(f), what, _now())
    return what


CHANGED = "first_use_changed"            # FT-B (FT5): {volume: {key: [edit]}}, a fix he changed


def changed(ws, volume):
    return dict(((ws.get(CHANGED, {}) if ws is not None else {}) or {}).get(volume or "", {}) or {})


def set_changed(ws, volume, f, edits):
    """Change the fix...: his edits for the finding (kept by its key, so by its sentence); None: the suggested fix again."""
    if ws is None:
        return None
    allv = dict(ws.get(CHANGED, {}) or {})
    mine = dict(allv.get(volume or "", {}) or {})
    if edits:
        mine[key(f)] = [dict(e) for e in edits]
    else:
        mine.pop(key(f), None)
    allv[volume or ""] = mine
    ws.set(CHANGED, allv)
    return edits


def apply_changed(ws, volume, findings):
    """The findings with each changed fix in place: edits his, "changed" True, "suggested" the app's own."""
    got = changed(ws, volume)
    for f in findings:
        mine = got.get(key(f))
        if mine and f.get("kind") in KINDS:
            if not f.get("changed"):
                f["suggested"] = f.get("edits") or []
            f["edits"], f["changed"] = [dict(e) for e in mine], True
        elif f.get("changed"):
            f["edits"] = f.pop("suggested", f.get("edits"))
            f.pop("changed", None)
    return findings


def word_path(effort_path):
    return os.path.join(os.path.dirname(path(effort_path)), WORD_FILE)


def merge_word(ws, effort_path, volume):
    """The Word form's answers for the volume that are newer than the app's: taken in. Returns how many."""
    if ws is None or not effort_path:
        return 0
    try:
        with open(word_path(effort_path), encoding="utf-8") as fh:
            data = json.load(fh)
        got = ((data.get("volumes") or {}).get(volume or "") or {}).get("answers") or {}
    except (OSError, ValueError, AttributeError):
        return 0
    have, when, n = answers(ws, volume), answered(ws, volume), 0
    for k, a in (got.items() if isinstance(got, dict) else []):
        if not isinstance(a, dict) or a.get("answer") not in WORDS:
            continue
        at = str(a.get("at") or "")
        if have.get(k) == a["answer"] or (when.get(k) and at <= when[k]):
            continue
        _put(ws, volume, k, a["answer"], at)
        n += 1
    return n


def path(effort_path):
    import effortdata as ED
    return os.path.join(ED.folder(effort_path), FILE)


def _read(p):
    """The shared file as format 2. A format 1 file's fixes become findings answered Fix; it is kept as it was once."""
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {"format": FORMAT, "volumes": {}}
    if not isinstance(data, dict):
        return {"format": FORMAT, "volumes": {}}
    if data.get("format") == FORMAT:
        return data
    if isinstance(data.get("format"), int) and data["format"] > FORMAT:   # a newer app's file: kept as it is, never dropped
        return data
    vols = {}
    if data.get("format") == 1:
        if not os.path.exists(p + ".before-format-2"):
            import shutil
            shutil.copyfile(p, p + ".before-format-2")
        for v, e in (data.get("volumes") or {}).items():
            vols[v] = {"draft": e.get("draft", ""), "checked": e.get("checked", ""),
                       "findings": [dict(x, key=key(x), answer=FIX, answered=e.get("checked", "")) for x in e.get("fixes") or []]}
    return {"format": FORMAT, "volumes": vols}


def write_shared(effort_path, ws, volume, draft, findings):
    """The macros' file: for each volume, the draft checked and every finding with its answer and edits. Other
    volumes' entries are kept. Returns the path, or "" with no effort folder."""
    if not effort_path:
        return ""
    p = path(effort_path)
    data = _read(p)
    got, when = answers(ws, volume), answered(ws, volume)
    rows = [{"key": key(f), "term": f["term"], "definition": f.get("definition", ""), "kind": f["kind"],
             "para": f.get("para", 0), "where": f.get("where", ""), "edits": f.get("edits") or [],
             "answer": got.get(key(f), ""), "answered": when.get(key(f), "") if got.get(key(f)) else ""}
            for f in ordered(findings) if f.get("kind") in KINDS]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    data.setdefault("volumes", {})[volume or os.path.splitext(os.path.basename(draft or ""))[0]] = {
        "draft": os.path.basename(draft or ""), "checked": now, "findings": rows}
    data["written"] = now
    import effortdata as ED
    ED._write(p, json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8"))
    return p
