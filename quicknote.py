"""Add a Note, from any page (3.63.0; 4.330.0: one list of notes, noteslist.py, and the note always stays): what a note is
sent to, by its words. A note with no place in mind waits under To Sort on Overview's Notes tab ("sort" on the note).
Rules only; nothing leaves the PC."""
import noteslist as NB
import notesend as NS


def inbox(rec):
    """The notes that wait, oldest first."""
    return NB.waiting(rec)[::-1]


def add(rec, text, who=None, name="", topics=(), config_dir=None):
    return NB.add(rec, text, name=name, topics=topics, who=who, config_dir=config_dir)


def targets(rec, sections=()):
    """[(key, label)]: kept as a note, and each place a note can go (4.331.0: notesend.py)."""
    import deliverables as DL
    out = [("effort", "Keep as a Note"), ("truth", "Wall of Truth"), ("checklist", "Submission Checklist"), ("custqa", "Customer Q&A"),
           ("task", "Tasks"), ("question", "An Open Question for Us")]
    out += [(f"deliverable:{d['id']}", f"Deliverable: {d['name']}") for d in DL.items(rec)]
    out += [(f"section:{s}", f"Section: {s}") for s in sections if s]
    return out


def send_from_inbox(rec, nid, target, who=None, part=""):
    """A note, or the part of it given, goes where it belongs; it stays, and no longer waits. Returns its id, or None."""
    if NB.get(rec, nid) is None:
        return None
    if target == "effort":
        NB.file(rec, nid)
        return nid
    return nid if NS.send(rec, nid, target, part, who=who) else None


def send(rec, text, target, who=None, name="", topics=(), config_dir=None):
    """A new note put where it belongs now. Returns its id, or None."""
    nid = add(rec, text, who, name, topics, config_dir)
    if nid and not send_from_inbox(rec, nid, target, who=who):
        NB.delete(rec, nid)
        return None
    return nid


def placed(rec, n):
    """[(kind, words)]: where a note went, each place once."""
    out = [(e["place"].get("kind"), NS.words(rec, e)) for e in NS.of_note(rec, n["id"])]
    if n.get("on") in ("section", "deliverable"):          # pointed there before 4.331.0
        out.append((n["on"], n.get("label") or ""))
    if n.get("question"):
        out.append(("question", "Open Question" if not n.get("resolved") else "Question, Answered"))
    return list(dict.fromkeys(out))


PLACES = NS.PLACES


def remove(rec, nid):
    return NB.delete(rec, nid)
