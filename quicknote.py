"""Add a Note, from any page (3.63.0; 4.330.0: one list of notes, notebook.py, and the note always stays): what a note is
sent to, by its words. A note with no place in mind waits under To Sort on Overview's Notes tab ("sort" on the note).
Rules only; nothing leaves the PC."""
import notebook as NB


def inbox(rec):
    """The notes that wait, oldest first."""
    return NB.waiting(rec)[::-1]


def add(rec, text, who=None, name="", topics=(), config_dir=None):
    return NB.add(rec, text, name=name, topics=topics, who=who, config_dir=config_dir)


def targets(rec, sections=()):
    """[(key, label)]: a note of the effort, an open question, each deliverable, and (3.83.0) each section of the structure."""
    import deliverables as DL
    out = [("effort", "Keep as a Note"), ("question", "An Open Question for Us")]
    out += [(f"deliverable:{d['id']}", f"Deliverable: {d['name']}") for d in DL.items(rec)]
    out += [(f"section:{s}", f"Section: {s}") for s in sections if s]
    return out


def send_from_inbox(rec, nid, target, who=None):
    """A note goes where it belongs; it stays, and no longer waits. Returns its id, or None."""
    n = NB.get(rec, nid)
    kind, _sep, to = (target or "").partition(":")
    if n is None:
        return None
    if kind == "question":
        rec.update_note(nid, question=True, who=who)
    elif kind == "section" and to:                 # 3.83.0: a note pointed at a section of the structure
        n["on"], n["on_id"], n["label"] = "section", to, to
    elif kind == "deliverable":
        import deliverables as DL
        import delivmore as DM
        if not DM.post(rec, to, n["text"], who=who):
            return None
        n["on"], n["on_id"], n["label"] = "deliverable", to, DL.get(rec, to)["name"]
    elif kind != "effort":
        return None
    n.pop("sort", None)
    rec.save()
    return nid


def send(rec, text, target, who=None, name="", topics=(), config_dir=None):
    """A new note put where it belongs now. Returns its id, or None."""
    nid = add(rec, text, who, name, topics, config_dir)
    if nid and not send_from_inbox(rec, nid, target, who=who):
        NB.delete(rec, nid)
        return None
    return nid


def placed(rec, n):
    """[(kind, words)]: where a note went."""
    out = [(n["on"], n.get("label") or "")] if n.get("on") in ("section", "deliverable") else []
    return out + ([("question", "Open Question" if not n.get("resolved") else "Question, Answered")] if n.get("question") else [])


PLACES = (("section", "Section"), ("deliverable", "Deliverable"), ("question", "Open Question"))


def remove(rec, nid):
    return NB.delete(rec, nid)
