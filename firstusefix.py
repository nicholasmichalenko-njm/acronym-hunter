"""First use, reviewed in reading order and kept (4.155.0, FU1; claude/stationkeeper-acronyms-direction.md, "First use
(his point 3): find, review, fix").

His words, 2026-12-07 10:44 MT: "That process cannot automatically edit a live doc but give the user the option to do so.
First use also means making sure that the acronym is used from the point on after the first use is found. I dont have a
good thought on how to review these and fix them across the doc. I also dont know if the macro set could help accomplish
this in the doc and if macros could work together with the app."

Each finding gets one answer, Fix or Leave as it is, kept for the volume (workspace "first_use_answers"), so the next
draft's check asks only what is new or changed. The answers are written for the macros, in the effort's Stationkeeper
Data folder (first_use_fixes.json, format 1): the app decides, the macro applies, one shared file between them. The app
never opens or writes the live draft.

key(f) -> text                     a finding's identity across drafts: kind, term and the words around it
ordered(findings) -> [findings]    reading order (paragraph, then place in it)
answers(ws, volume) / answer(ws, volume, f, "fix" | "leave" | None)
write_shared(effort_path, ws, volume, draft, findings) -> path  the macros' file (every volume's answered fixes)
Rules only (No AI); nothing leaves the PC."""
import datetime, json, os, re

KEY = "first_use_answers"
FILE = "first_use_fixes.json"
FORMAT = 1
FIX, LEAVE = "fix", "leave"
KINDS = ("before", "again", "once")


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


def answer(ws, volume, f, what):
    if ws is None:
        return None
    allv = dict(ws.get(KEY, {}) or {})
    mine = dict(allv.get(volume or "", {}) or {})
    if what in (FIX, LEAVE):
        mine[key(f)] = what
    else:
        mine.pop(key(f), None)
    allv[volume or ""] = mine
    ws.set(KEY, allv)
    return what


def path(effort_path):
    import effortdata as ED
    return os.path.join(ED.folder(effort_path), FILE)


def write_shared(effort_path, ws, volume, draft, findings):
    """The macros' file: for each volume, the draft checked and its findings answered Fix, each with its edits. Other
    volumes' entries are kept. Returns the path, or "" with no effort folder."""
    if not effort_path:
        return ""
    p = path(effort_path)
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        data = {"format": FORMAT, "volumes": {}}
    got = answers(ws, volume)
    fixes = [{"term": f["term"], "definition": f.get("definition", ""), "kind": f["kind"], "para": f.get("para", 0),
              "where": f.get("where", ""), "edits": f.get("edits") or []}
             for f in ordered(findings) if f.get("kind") in KINDS and got.get(key(f)) == FIX]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    data.setdefault("volumes", {})[volume or os.path.splitext(os.path.basename(draft or ""))[0]] = {
        "draft": os.path.basename(draft or ""), "checked": now, "fixes": fixes}
    data["written"] = now
    import effortdata as ED
    ED._write(p, json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8"))
    return p
