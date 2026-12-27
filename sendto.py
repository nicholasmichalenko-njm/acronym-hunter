"""Where a thing's words were sent (4.321.0; agreed with "Make notes useful across the app"): a customer's answer, a note, and what
comes later, sent to a requirement, the Wall of Truth, a section. One way, so each place shows what came to it and each
source shows where it went.

Kept in the effort record ("sent_to"), one entry per send:
  {"id", "from": {"kind", "id", "words": the source as people know it}, "text": the words as sent (the source is never changed),
   "place": {"kind", "id", "label"}, "made": the id of what was made there, "who", "at"}
A caller can keep keys of its own on an entry. A kind this version does not know is kept and shown.

send(...) -> the entry's id           take_back(rec, id): and what it made, when nobody changed that since
received(rec, kind, id) -> what came to a place        went(rec, kind, id) -> where a source went
relabel(rec, {old: new}): a section renamed, or taken out ("")
Rules only (No AI); no Qt; nothing leaves the PC."""
import datetime
import getpass
import uuid

KEY = "sent_to"
REQUIREMENT, SECTION, TRUTH = "requirement", "section", "truth"
IN_OUTLINE = (SECTION, "heading")                  # 4.363.0: a heading made from a note follows its renames too


def items(rec):
    return [x for x in rec.data.get(KEY, []) if isinstance(x, dict) and isinstance(x.get("from"), dict) and isinstance(x.get("place"), dict)]


def get(rec, sid):
    return next((x for x in items(rec) if x.get("id") == sid), None)


def send(rec, kind, source, words, text, place, to="", label="", made="", who=None, save=True, **more):
    """The words `text` of the source (kind, its id, and `words`, as people know it) go to a place. Returns the entry's id."""
    e = dict(more, id=uuid.uuid4().hex[:10], place={"kind": place, "id": to, "label": label or to}, text=text, made=made,
             who=who or getpass.getuser(), at=datetime.datetime.now().isoformat(timespec="minutes"))
    e["from"] = {"kind": kind, "id": source, "words": words}
    rec.data.setdefault(KEY, []).append(e)
    if save:
        rec.save()
    return e["id"]


def take_back(rec, sid, who=None, save=True):
    """The send goes, and the fact it made on the Wall of Truth, unless someone changed that since."""
    e = get(rec, sid)
    if e is None:
        return False
    if e["place"].get("kind") == TRUTH and e.get("made"):
        import walloftruth as WT
        t = WT.get(rec, e["made"])
        if t is not None and not t.get("old") and (t["label"], t["value"]) == (e["place"].get("label"), e["text"]):
            WT.remove(rec, e["made"], who=who)
    rec.data[KEY] = [x for x in rec.data[KEY] if x is not e]
    if save:
        rec.save()
    return True


def received(rec, kind, to):
    return [x for x in items(rec) if x["place"].get("kind") == kind and x["place"].get("id") == to]


def went(rec, kind, source):
    return [x for x in items(rec) if x["from"].get("kind") == kind and x["from"].get("id") == source]


def relabel(rec, mapping):
    """What was sent to a section follows it; a section taken out leaves the entry with no section, its old name kept."""
    n = 0
    for x in items(rec):
        p = x["place"]
        if p.get("kind") in IN_OUTLINE and p.get("id") in mapping:
            new = mapping[p["id"]] or ""
            p["id"] = new
            p["label"] = new or p.get("label", "")
            n += 1
    if n:
        rec.save()
    return n
