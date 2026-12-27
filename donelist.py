"""What complete means, job by job (4.299.0, BD-B; claude/stationkeeper-where-things-stand-direction.md): the ten jobs, each
one's lines, and where a job stands. The app ticks the lines it can count (donefacts.py for the effort's files,
workrecord.py for what a tool found on a draft); a person ticks the by-eye ones, with their name and the draft. The line
at the top of each tool (skqt/finishline.py) shows it; nothing here locks anything (call d).

status(job, facts, rec, place, out) -> {"job", "name", "lines", "done", "of", "part", "state", "says", "label", "last"}
    part (4.325.0): 0 to 1, how much is done, where a line half done counts as half
    last (4.329.0): {"label", "state", "part"}, where the last draft stood, while nothing is recorded on this one; else None
    word (4.341.0): what was done in Word since the draft was read, in words (techword.facts); it changes no count and no state
    facts {line: {"left", "total", "detail", "wait", "none", "parts", "says"}, "basis": {line: what a tick is given on}, "last": the last draft's own facts}
        left 0 is done; wait: how many are with other people; none: why the line does not apply (it is not counted);
        begun: the work was started, whatever is done; parts [{"key", "name", "basis", "marked"}]: one tick each (marked: when it was ticked on the tool's own page); says: what is wrong, in words. A line the facts do not name is read from the record.
    place: the document and draft (workrecord.where) for the jobs done draft by draft (BY_DRAFT); the others are the
        effort's (EFFORT)
Rules only (No AI); no Qt; nothing leaves the PC."""
import datetime

import worklines as WL

NOT_STARTED, IN_PROGRESS, LOOK_AGAIN, WAITING, COMPLETE = "Not started", "In progress", "Look again", "Waiting on others", "Complete"
STATES = (NOT_STARTED, IN_PROGRESS, LOOK_AGAIN, WAITING, COMPLETE)
BY_DRAFT = ("techedit", "formatting")
EFFORT = {"doc": "effort", "name": "The effort", "draft": "effort", "label": "", "file": "", "order": [], "ids": {}, "loose": "effort"}
OUT = "done_left_out"                                     # workspace key: {job: [line]} the proposal manager left out (call c)
OUT_SAYS = "Left out for this effort"
_eye = True

JOBS = (
    ("documents", "Documents", (
        ("typed", "Every file has a type", False),
        ("changes", "Changes in new versions are reviewed", False),
        ("sent", "We have everything the customer sent", _eye))),
    ("shred", "Shred", (
        ("resolved", "Pieces an amendment changed are marked again", False),
        ("questions", "No question to the customer is still open", False),
        ("read", "Each document is read to the end", _eye))),
    ("matrix", "Matrix", (
        ("placed", "Every requirement is placed", False),
        ("empty", "No section is empty", False),
        ("leads", "Every section has a lead", False),
        ("sense", "The placements make sense", _eye))),
    ("setup", "Outline and Setup", (
        ("made", "The setup is made", False),
        ("fresh", "Made again since the outline last changed", False))),
    ("acronyms", "Acronyms", (
        ("scanned", "The newest draft is scanned", False),
        ("decided", "Every find is decided", False),
        ("meaning", "Every term on the list has a meaning", False),
        ("firstuse", "First use is answered", False),
        ("exported", "The list is exported since the last change", False))),
    ("techedit", "Technical edit", tuple((line, words, False) for job, line, words, _r in WL.CHECKED if job == "techedit") + (
        ("reads", "Reads clearly start to finish", _eye),
        ("voice", "Sounds like one writer", _eye),
        ("figures", "Each figure and table matches the text", _eye),
        ("facts", "Facts and numbers agree section to section", _eye))),
    ("formatting", "Check a draft", (          # 4.313.0 (UF-2): named as the page it opens; Formatting is the standards page
        ("styles", "Only approved styles, nothing by hand on top", False),
        ("captions", "Captions numbered by fields, in order, on the right side", False),
        ("xrefs", next(w for _j, line, w, _r in WL.CHECKED if line == "xrefs"), False),
        ("headers", "Headers and footers follow the standard", False),
        ("numbering", "Page numbers present, right format, right restarts", False),
        ("toc", "Contents and lists of figures and tables follow the standard", False),
        ("pages", "Within the page limit", False),
        ("customer", "Fonts and spacing meet the customer's rules, in the body and in tables", False),
        ("fields", "Fields updated in Word, then page numbers and contents checked by eye", _eye))),
    ("graphics", "Graphics Review", (
        ("threads", "Every thread is resolved", False),
        ("approved", "The newest version of each graphic is approved", False))),
    ("redline", "Redlining", (
        ("prepared", "Every document to redline is prepared, its copy checked against the PDF", False),
        ("agreed", "The exceptions list is agreed", _eye))),
    ("submit", "Submit", (
        ("check", "Submission Check has no fails and ran after the last file change", False),
        ("deliverables", "Every deliverable is in", False),
        ("looked", "Final PDFs looked through page by page", _eye))))
NAME = {j: n for j, n, _l in JOBS}
_LINES = {j: ls for j, _n, ls in JOBS}


def lines(job):
    return _LINES[job]


# ------------------------------------------------------------------ the lines left out (call c)
def left_out(ws):
    got = ws.get(OUT, {}) if ws is not None else {}
    return {j: list(v) for j, v in (got.items() if isinstance(got, dict) else ()) if v}


def leave_out(ws, job, line, on=True):
    got = left_out(ws)
    now = [x for x in got.get(job, []) if x != line] + ([line] if on else [])
    got[job] = now
    ws.set(OUT, {j: v for j, v in got.items() if v})


# ------------------------------------------------------------------ the record
def _key(line, part=""):
    return f"{line}:{part}" if part else line


def tick(rec, job, line, on=True, place=None, basis=None, who=None, part=""):
    """A by-eye line ticked (or not) by a person. basis: what it was given on; when that changes the line says look again."""
    return rec.tick(job, place or EFFORT, _key(line, part), on, who, basis)


def remember(rec, job, s, place=None):
    """Keeps that the job was complete here, once, so later work on it reads Look again. True when it wrote."""
    place = place or EFFORT
    if s["state"] != COMPLETE or (rec.job(job, place) or {}).get("complete"):
        return False
    rec.note(job, place, {}, complete=True)
    return True


def day(at):
    try:
        d = datetime.datetime.fromisoformat(str(at))
    except ValueError:
        return ""
    return f"{d:%b} {d.day}"


# ------------------------------------------------------------------ where a job stands
def _count(f):
    if f.get("detail"):
        return f["detail"]
    left, total = f.get("left"), f.get("total")
    if left:
        return f"{left} left"
    return f"{total} of {total}" if left == 0 and total else "Done" if left == 0 else "Not yet"


def _ticked(e, basis, marked=""):
    """(done, look again, the words) for a by-eye tick. marked: ticked on the tool's own page, for what is there now."""
    if marked and (not e or e.get("basis") != basis):
        return True, False, day(marked) or "Done"
    if not e or not e.get("done"):
        return False, False, "Tick when checked"
    by = ", ".join(x for x in (e.get("by"), day(e.get("at"))) if x)
    if basis is not None and e.get("basis") != basis:
        return False, True, f"{by}. Changed since, look again"
    return True, False, by


def _share(r):
    """How much of one line is done, 0 to 1: what is left of its total, or of its documents."""
    if r["done"]:
        return 1.0
    if r.get("parts"):
        return sum(p["done"] for p in r["parts"]) / len(r["parts"])
    if not r.get("total") or r.get("left") is None:
        return 0.0
    return max(0.0, (r["total"] - r["left"] - r["wait"]) / r["total"])


def _last(job, facts, rec, place, was, out):
    """Where the draft worked on before this one stood, from its own record."""
    s = status(job, facts.get("last"), rec, dict(place, draft=was["draft"], label=was.get("label") or ""), out)
    return {"label": was.get("label") or "The last draft", "state": s["state"], "part": s["part"]} if s["of"] else None


def status(job, facts, rec, place=None, out=None):
    place = place or EFFORT
    facts, off = facts or {}, (out or {}).get(job) or []
    entry, basis = rec.job(job, place) or {}, facts.get("basis") or {}
    was = (rec.earlier(job, place) or {}) if job in BY_DRAFT else {}
    have, old = entry.get("lines") or {}, was.get("lines") or {}
    rows, begun = [], bool(have or old)
    for line, words, eye in lines(job):
        f, e, o = facts.get(line), have.get(line), old.get(line) or {}
        row = {"line": line, "words": words, "eye": eye, "counts": True, "done": False, "again": False, "wait": 0, "detail": "Not yet"}
        rows.append(row)
        if f and f.get("none"):
            row.update(counts=False, detail=f["none"])
        elif f and "parts" in f:
            row["parts"] = parts = []
            for p in f["parts"]:
                done, again, says = _ticked(have.get(_key(line, p["key"])), p.get("basis"), p.get("marked"))
                parts.append(dict(p, done=done, again=again, detail=says))
            n = sum(p["done"] for p in parts)
            row.update(done=bool(parts) and n == len(parts), again=any(p["again"] for p in parts),
                       detail=f"{n} of {len(parts)}" if parts else "Not yet")
        elif eye:
            done, again, says = _ticked(e, basis.get(line))
            if e is None and o.get("done"):
                again, says = True, f"Done on {was.get('label') or 'the last draft'}, look again"
            row.update(done=done, again=again, detail=says)
        else:
            f = f if f is not None else e
            if f is not None:
                row.update(done=f.get("left") == 0 and not f.get("wait"), wait=f.get("wait") or 0, detail=_count(f), left=f.get("left"), total=f.get("total"))
                begun = begun or bool(f.get("begun")) or (f.get("total") or 0) > (f.get("left") or 0)
            elif o:
                row.update(again=True, detail=f"{'Done' if o.get('done') else 'Checked'} on {was.get('label') or 'the last draft'}, look again")
        if f and f.get("says"):
            row["says"] = f["says"]
        if (facts.get("word") or {}).get(line):          # 4.341.0 (TW-3): said beside the line, never counted as done
            row["word"] = facts["word"][line]
        if line in off:
            row.update(counts=False, done=False, again=False, wait=0, detail=OUT_SAYS)
    mine = [r for r in rows if r["counts"]]
    n, of = sum(r["done"] for r in mine), len(mine)
    not_done = [r for r in mine if not r["done"]]
    if of and not not_done:
        state = COMPLETE
    elif not_done and all(r["wait"] and not r.get("left") for r in not_done):
        state = WAITING
    elif any(r["again"] for r in mine) or (of and entry.get("complete")) or (of and was.get("complete")):
        state = LOOK_AGAIN
    else:
        state = IN_PROGRESS if of and (n or begun) else NOT_STARTED
    label = place.get("label") or facts.get("label") or ""
    k = 0 if n else sum(max(0, (r.get("total") or 0) - (r.get("left") or 0) - r["wait"]) for r in mine if r.get("total") and r.get("left") is not None)
    answered = f", {k} answered so far" if k else ""              # 4.356.0 (E18): "0 of 10 done" after two answers
    says = f"{state}: {n} of {of} done{answered}" + (f" on {label}" if label else "") if of else f"{state}: no lines apply"
    return {"job": job, "name": NAME[job], "lines": rows, "done": n, "of": of, "part": sum(map(_share, mine)) / of if of else 0.0, "state": state, "says": says, "answered": answered, "label": label, "word": facts.get("word_says") or "",
            "last": _last(job, facts, rec, place, was, out) if was and not entry else None}
