"""An effort's notes, as one list (4.330.0, NT-1 of claude/stationkeeper-overview-direction.md, "Notes"; open item 259).
Every note has a name (typed, or its first words), who wrote it and when, and any number of topics (notetopics.py). One
saved with no place in mind waits under To Sort until it is sent or kept as a note. Kept in the effort record's "notes",
beside what a note always had; "sort" marks the ones that wait, "name" and "topics" are optional.

carry(data): the old Notes to Sort list ("inbox", 3.63.0) comes in, each once; Record.load calls it.
Rules only (No AI); no Qt; nothing leaves the PC."""

WORDS = 48                                # a name made of the first words is no longer than this
NO_TOPIC, NO_PLACE = "No Topic", "Not Sent"


def carry(data):
    old = [n for n in data.pop("inbox", None) or [] if isinstance(n, dict) and n.get("id") and str(n.get("text") or "").strip()]
    have = {n.get("id") for n in data["notes"] if isinstance(n, dict)}
    for n in old:
        if n["id"] not in have:
            data["notes"].append({"id": n["id"], "at": n.get("at", ""), "who": n.get("by", ""), "on": "effort", "on_id": "", "label": "",
                                  "text": n["text"], "question": False, "resolved": "", "stage": "", "sort": True})


def _all(rec):
    return [n for n in rec.data.get("notes", []) if isinstance(n, dict) and n.get("id")]


def _new_first(notes):
    """Newest first; of the same minute, the last written first."""
    return [n for _k, n in sorted(enumerate(notes), key=lambda x: (str(x[1].get("at") or ""), x[0]), reverse=True)]


def get(rec, nid):
    return next((n for n in _all(rec) if n["id"] == nid), None)


def waiting(rec):
    return _new_first([n for n in _all(rec) if n.get("sort")])


def rest(rec):
    return _new_first([n for n in _all(rec) if not n.get("sort")])


def name_of(n):
    """The name typed, or the note's first words."""
    if n.get("name"):
        return n["name"]
    t = " ".join(str(n.get("text") or "").split())
    if len(t) <= WORDS:
        return t
    return t[:WORDS + 1].rsplit(" ", 1)[0].rstrip(" ,;:.") + "..." if " " in t[:WORDS + 1] else t[:WORDS] + "..."


def _topics(rec, n, ids, config_dir):
    import notetopics as NT
    look = NT.book(rec, config_dir)
    n["topics"] = [i for i in dict.fromkeys(ids or ()) if i in look]
    NT.remember(rec, n["topics"], look)


def add(rec, text, name="", topics=(), who=None, sort=True, config_dir=None, **about):
    """A note. sort: it waits under To Sort. about: on, on_id, label, question, as effortrec.add_note takes them. Returns its id."""
    nid = rec.add_note(text, who=who, **about)
    if nid is None:
        return None
    n = get(rec, nid)
    if sort:
        n["sort"] = True
    n["name"] = " ".join((name or "").split())
    _topics(rec, n, topics, config_dir)
    rec.save()
    return nid


def edit(rec, nid, text=None, name=None, topics=None, who=None, config_dir=None):
    """Change a note's words, name or topics. False when nothing changed; a note is never left with no words."""
    n = get(rec, nid)
    if n is None or (text is not None and not text.strip()):
        return False
    was = (n.get("text"), n.get("name") or "", list(n.get("topics") or []))
    if text is not None:
        rec.update_note(nid, text=text, who=who)
    if name is not None:
        n["name"] = " ".join(name.split())
    if topics is not None:
        _topics(rec, n, topics, config_dir)
    if (n.get("text"), n.get("name") or "", list(n.get("topics") or [])) == was:
        return False
    rec.save()
    return True


def file(rec, nid):
    """It no longer waits: sent, or kept as a note."""
    n = get(rec, nid)
    if n is None:
        return False
    if n.pop("sort", None):
        rec.save()
    return True


def delete(rec, nid):
    __import__("notesend").forget(rec, nid)         # 4.331.0: what was sent stays, with the name the note had
    return rec.remove_note(nid)


# ------------------------------------------------------------------ find, filter, group
def find(rec, notes, words, config_dir=None):
    """The notes that have every word typed, in any order: in their words, name, who, topics or what they are about."""
    import notetopics as NT
    want = (words or "").casefold().split()
    if not want:
        return list(notes)
    look = NT.book(rec, config_dir)

    def hay(n):
        return " ".join([str(n.get("text") or ""), n.get("name") or "", n.get("who") or "", n.get("label") or "", n.get("answer") or ""]
                        + [look[t]["name"] for t in n.get("topics") or [] if t in look]).casefold()
    return [n for n in notes if all(w in hay(n) for w in want)]


def only(rec, notes, who="", topic="", place="", first="", last="", placed=None):
    """The notes by one person, with one topic ("-": none), in one place (placed(n) -> the kinds of place it went), between
    two days (ISO, both counted)."""
    out = []
    for n in notes:
        day = str(n.get("at") or "")[:10]
        if who and (n.get("who") or "") != who or topic == "-" and n.get("topics") or topic and topic != "-" and topic not in (n.get("topics") or []):
            continue
        if first and day < first or last and day > last or place and place not in (placed(n) if placed else ()):
            continue
        out.append(n)
    return out


def groups(rec, notes, by, config_dir=None, placed=None, place_names=None):
    """[(heading, [note])]. by: topic (a note is under each of its topics), person, date (newest day first), place."""
    import notetopics as NT
    if by == "topic":
        look = NT.book(rec, config_dir)
        keys = {k: v["name"] for k, v in look.items()}
        of, last = (lambda n: [t for t in n.get("topics") or [] if t in look]), NO_TOPIC
    elif by == "place":
        keys = dict(place_names or {})
        of, last = (lambda n: placed(n) if placed else []), NO_PLACE
    elif by == "person":
        keys = {w: w for w in sorted({n.get("who") or "" for n in notes} - {""}, key=str.casefold)}
        of, last = (lambda n: [n["who"]] if n.get("who") else []), "No Name"
    else:
        keys = {d: d for d in sorted({str(n.get("at") or "")[:10] for n in notes} - {""}, reverse=True)}
        of, last = (lambda n: [str(n["at"])[:10]] if n.get("at") else []), "No Date"
    out = [(keys[k], [n for n in notes if k in of(n)]) for k in keys]
    out.append((last, [n for n in notes if not of(n)]))
    return [(k, xs) for k, xs in out if xs]
