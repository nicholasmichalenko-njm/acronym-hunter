"""Sending a note, or part of it, where it counts (4.331.0, NT-2 of claude/stationkeeper-overview-direction.md, "Notes"; open
item 259). The note stays as it is; each send is an entry of sendto.py (kind "note"), so the note lists where it went and
each place says who added it and from which note.

A target is "section:<label>", "checklist", "custqa", "task", "question", "deliverable:<id>"; "truth" goes through the
wall's own form (prefill, then truth once it is saved), and "heading" (4.363.0: New Heading, a heading of our outline made
from the note) asks which heading it follows (ideanotes.heading, then to_heading).
An entry keeps two things more: "part", the note's words that were sent, and "whole", when they were all of it. That is
how changed() knows the note is no longer what was sent. "as" is what was made there, so take_back leaves alone what a
person has changed since.

send(rec, nid, target, part, who) -> the entry's id       again(rec, sid, part, who): taken back and sent anew
take_back(rec, sid) -> "gone", "stays" (somebody changed what it made) or ""
by_section(rec), checklist(rec), lines(rec): what the places show. Only what is sent to a section reaches an author.
Rules only (No AI); no Qt; nothing leaves the PC."""
import noteslist as NB
import sendto as ST
from saydate import day as say_day

KIND = "note"
CHECK, ASK, TASK, QUESTION, DELIV, HEADING = "checklist", "custqa", "task", "question", "deliverable", "heading"
PLACES = ((ST.TRUTH, "Wall of Truth"), (CHECK, "Submission Checklist"), (ST.SECTION, "Section"), (ASK, "Customer Q&A"), (TASK, "Tasks"),
          (QUESTION, "Open Question"), (DELIV, "Deliverable"), (HEADING, "New Heading"))
NAMES = dict(PLACES)
TITLE = 60                                             # a task's title is no longer than this; the rest is in its notes


def _flat(t):
    return " ".join(str(t or "").split())


def _line(name, who, at):
    return f"From {name}, added by {who}, {say_day(str(at or '')[:10])}"


def name(rec, e):
    """The note's name now; once it is deleted, the name it had."""
    n = NB.get(rec, e["from"].get("id"))
    return NB.name_of(n) if n else e["from"].get("words") or "a note"


def source(rec, e):
    return _line(name(rec, e), e.get("who", ""), e.get("at"))


def of_note(rec, nid):
    return ST.went(rec, KIND, nid)


def _now(who):
    import datetime
    import getpass
    return who or getpass.getuser(), datetime.date.today().isoformat()


# ------------------------------------------------------------------ what a place makes of the words
def _make(rec, n, kind, to, text, whole, who):
    """(made, as, label) in the place, or None when it cannot take it. "as": the fields as they were made."""
    line = _line(NB.name_of(n), *_now(who))
    if kind == ST.SECTION:
        return ("", {}, to) if to else None
    if kind == CHECK:
        return "", {}, NAMES[CHECK]
    if kind == ASK:
        import custqa as CQ
        qid = CQ.add(rec, text, who=who)
        CQ.update(rec, qid, who=who, note=line)             # the line that is never exported
        q = CQ.get(rec, qid)
        return qid, {k: q.get(k) for k in ("question", "note", "status", "answer", "owner")}, NAMES[ASK]
    if kind == TASK:
        words = _flat(text)
        title = words if len(words) <= TITLE else words[:TITLE - 2].rsplit(" ", 1)[0].rstrip(" ,;:.") + "..."
        tid = rec.add_task(title, notes=(text.strip() + "\n" if title != words else "") + line, who=who)
        t = rec.task(tid)
        return tid, {k: t.get(k) for k in ("title", "notes", "status", "owner", "due")}, NAMES[TASK]
    if kind == QUESTION:
        if whole:                                          # the note is the question, as it always was
            was = bool(n.get("question"))
            rec.update_note(n["id"], question=True, who=who)
            return n["id"], {"was": was}, NAMES[QUESTION]
        nid = NB.add(rec, text, name=NB.name_of(n), topics=(), who=who, sort=False, question=True)
        return nid, {"text": NB.get(rec, nid)["text"], "resolved": NB.get(rec, nid).get("resolved")}, NAMES[QUESTION]
    if kind == DELIV:
        import deliverables as DL
        import delivmore as DM
        d = DL.get(rec, to)
        words = f"{text.strip()}\n({line})"
        eid = DM.post(rec, to, words, who=who) if d else None
        return (eid, {"text": words}, d["name"]) if eid else None
    return None


def _made(rec, e):
    """What the send made, as it is now; None when it is gone or it made nothing."""
    kind, made = e["place"].get("kind"), e.get("made")
    if not made:
        return None
    if kind == ST.TRUTH:
        import walloftruth as WT
        return WT.get(rec, made)
    if kind == ASK:
        import custqa as CQ
        return CQ.get(rec, made)
    if kind == TASK:
        return rec.task(made)
    if kind == QUESTION:
        return NB.get(rec, made)
    if kind == DELIV:
        import deliverables as DL
        d = DL.get(rec, e["place"].get("id")) or {}
        return next((x for x in d.get("discussion", []) if x.get("id") == made), None)
    return None


def stays(rec, e):
    """Whether a person changed what the send made there, so taking the send back leaves it."""
    now, kind = _made(rec, e), e["place"].get("kind")
    if now is None:
        return False
    if kind == ST.TRUTH:                                   # the same test as sendto.take_back
        return bool(now.get("old")) or (now["label"], now["value"]) != (e["place"].get("label"), e["text"])
    if kind == QUESTION and e.get("made") == e["from"].get("id"):
        return bool(now.get("resolved") or now.get("answer"))
    return any((now.get(k) or "") != (v or "") for k, v in (e.get("as") or {}).items())


def _unmake(rec, e, who):
    """True when it went; False when it stays."""
    kind, made, now = e["place"].get("kind"), e.get("made"), _made(rec, e)
    if now is None or stays(rec, e):
        return now is None
    if kind == ST.TRUTH:                                   # sendto takes the fact off
        return True
    if kind == QUESTION and made == e["from"].get("id"):
        now["question"] = bool((e.get("as") or {}).get("was"))      # one that was a question already still is
        return True
    if kind == ASK:
        import custqa as CQ
        CQ.remove(rec, made, who=who)
    elif kind == TASK:
        rec.remove_task(made, who=who)
    elif kind == QUESTION:
        NB.delete(rec, made)
    elif kind == DELIV:
        import delivmore as DM
        DM.remove_post(rec, e["place"].get("id"), made)
    return True


# ------------------------------------------------------------------ send, send again, take back
def _part(n, part):
    """(the words, whether they are all of the note)."""
    whole = not (part or "").strip() or part.strip() == n["text"].strip()
    return (n["text"] if whole else part.strip()), whole


def _kept(rec, n, place, to, label, made, text, part, whole, who, **more):
    n.pop("sort", None)
    return ST.send(rec, KIND, n["id"], NB.name_of(n), text, place, to, label, made, who, part=part, whole=whole, **more)


def send(rec, nid, target, part="", who=None):
    """The note, or the part of it given, goes to one place. The entry's id; the one it has when the same words are there
    already; None when the place cannot take it."""
    n = NB.get(rec, nid)
    kind, _s, to = (target or "").partition(":")
    if n is None or kind not in NAMES or kind in (ST.TRUTH, HEADING):
        return None
    words, whole = _part(n, part)
    for e in of_note(rec, nid):
        if (e["place"].get("kind"), e["place"].get("id")) == (kind, to) and e.get("part") == words:
            return e["id"]
    got = _make(rec, n, kind, to, words, whole, who)
    if got is None:
        return None
    made, was, label = got
    return _kept(rec, n, kind, to, label, made, words, words, whole, who, **{"as": was})


def prefill(rec, nid, part="", who=None):
    """The wall's form, filled in: the words, and the note as the source. What the fact is about is the person's to say."""
    import walloftruth as WT
    n = NB.get(rec, nid)
    if n is None:
        return None
    words = _flat(_part(n, part)[0])
    return {"label": "", "kind": "Number" if WT.reads_as_number(words) else "Fact", "value": words, "source": _line(NB.name_of(n), *_now(who))}


def truth(rec, nid, tid, part="", who=None):
    """The fact made from the note is saved on the effort's wall: the note says so."""
    import walloftruth as WT
    n, t = NB.get(rec, nid), WT.get(rec, tid)
    if n is None or t is None:
        return None
    words, whole = _part(n, part)
    return _kept(rec, n, ST.TRUTH, tid, t["label"], tid, t["value"], words, whole, who)


def to_heading(rec, n, label, cid, who=None):
    """The heading made from the note is in the outline: the note says so. cid: what the outline keeps of the note."""
    waited = bool(n.get("sort"))
    return _kept(rec, n, HEADING, label, label, cid, n["text"], n["text"], True, who, waited=waited)


def changed(rec, e):
    """The note no longer has the words that were sent."""
    n = NB.get(rec, e["from"].get("id"))
    if n is None or "part" not in e:
        return False
    return n["text"].strip() != e["part"].strip() if e.get("whole") else e["part"].strip() not in n["text"]


def take_back(rec, sid, who=None):
    e = ST.get(rec, sid)
    if e is None:
        return ""
    went = _unmake(rec, e, who)
    ST.take_back(rec, sid, who=who)
    return "gone" if went else "stays"


def again(rec, sid, part="", who=None):
    """What was sent is taken back and the note's words now go in its place: all of it, or the part given."""
    e = ST.get(rec, sid)
    if e is None or NB.get(rec, e["from"].get("id")) is None or e["place"].get("kind") in (ST.TRUTH, HEADING):
        return None
    p = e["place"]
    if p.get("kind") == ST.SECTION and not p.get("id"):
        return None                                        # that section is gone
    if p.get("kind") == DELIV and not __import__("deliverables").get(rec, p.get("id")):
        return None                                        # and so is that deliverable
    take_back(rec, sid, who=who)
    return send(rec, e["from"]["id"], p["kind"] + (":" + p["id"] if p.get("id") else ""), part, who=who)


def forget(rec, nid):
    """The note is deleted: what was sent stays, with the name the note had."""
    n = NB.get(rec, nid)
    for e in of_note(rec, nid) if n else []:
        e["from"]["words"] = NB.name_of(n)


# ------------------------------------------------------------------ what the places show
def _rows(rec, kind):
    return [{"id": e["id"], "nid": e["from"].get("id") if NB.get(rec, e["from"].get("id")) else "", "to": e["place"].get("id"), "text": e["text"],
             "line": source(rec, e), "at": e.get("at", ""), "who": e.get("who", "")}
            for e in ST.items(rec) if e["from"].get("kind") == KIND and e["place"].get("kind") == kind]


def checklist(rec):
    return _rows(rec, CHECK)


def by_section(rec):
    """{section: [row]}, in the order they were sent."""
    out = {}
    for r in _rows(rec, ST.SECTION):
        if r["to"]:
            out.setdefault(r["to"], []).append(r)
    return out


def lines(rec):
    """{section: [one line each]}: "From Site visit call, added by R. Diaz, Dec 23: Badges take ten days." """
    return {k: [f"{r['line']}: {_flat(r['text'])}" for r in xs] for k, xs in by_section(rec).items()}


def in_matrix(got, design, ctx):
    """The matrix's rows (items, values) with each section's notes, a line each, once: on the section's own row under its
    Section L content, or, with a row for each RFP piece, under the words of the section's first row."""
    items, data = got
    notes = (ctx or {}).get("notes") or {}
    keys = [c["key"] for c in design["columns"]]
    col = next((k for k in (("l_content", "text") if design.get("layout") == "outline" else ("text", "l_content")) if k in keys), None)
    if not notes or col is None:
        return got
    at, done = keys.index(col), set()
    for it, vals in zip(items, data):
        lab = it.get("map") or ""
        if lab in notes and lab not in done:
            done.add(lab)
            vals[at] = "\n".join([x for x in (str(vals[at] or ""),) if x] + notes[lab])
    return items, data


class Line(str):
    """A line that knows its note: .nid ("" once the note is deleted) and .source, the words it starts with."""
    nid = source = ""


def line(r):
    out = Line(f"{r['line']}: {_flat(r['text'])}")
    out.nid, out.source = r.get("nid", ""), r["line"]
    return out


def words(rec, e):
    """Where it went, as the note lists it: the section or deliverable by its name."""
    p = e["place"]
    if p.get("kind") == ST.SECTION:
        return p["id"] or f"{p.get('label')} (no longer a section)"
    if p.get("kind") == HEADING:
        return p["id"] or f"{p.get('label')} (no longer a heading)"
    if p.get("kind") == QUESTION and (_made(rec, e) or {}).get("resolved"):
        return "Question, Answered"
    return p.get("label") or "" if p.get("kind") == DELIV else NAMES.get(p.get("kind"), p.get("label") or "")
