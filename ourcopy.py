"""A solicitation file that is also our deliverable (4.377.0; steps CD-1 to CD-3 of
claude/stationkeeper-documents-hub-direction.md; Nicholas 2026-12-30: "lots of files are the effort solicition files at
first but they turn into deliverables. That doesnt change their status as a solicition file, though. I need to be able to
manage that"; his picks: "Keep theirs, work in a linked copy", "When adding, or later on Documents").

The customer's file stays a Customer Doc and is never changed. What goes back is a copy: a document of ours, linked to
the customer's file and to the version it was made from by its "made_from" key. We Return It says how, on a Customer Doc:
HOWS, "" for No. Redline It makes no copy (Redlining leaves the customer's file alone, and its export is ours).

can(lib, d) / choice(lib, d)              a Customer Doc of an effort / how it goes back
make(lib, doc_id, how, volume, place, who, blank)   our copy, made or its type changed; raises Cannot, or Changed when the
    customer's file is not as it was read (blank: the customer's file again; what was filled in becomes ours)
link(d) / source(lib, d) / copy_of(lib, doc_id)     the link, from either end
state(lib, d) / newer(lib, d) / line(lib, d)        "same" or "work" / the two versions' names / what its row says
fresh(lib, d)                             a new version of ours from the customer's newest
tile(rec, lib, d, did) / let_go(rec, lib, d)        its deliverable, with both files / back to No, our copy kept
both(lib, d)                              an older effort's file marked both ways: left alone, and offered a copy
together(lib, ids) / moved(lib, ends)     the two go to another effort together, and are linked there again
Rules only; nothing leaves the PC. Standard library only."""
import os, shutil

HOWS = (("", "No"), ("fill", "Fill It In"), ("draft", "Write from It"), ("redline", "Redline It"), ("submit", "Send As Is"))
COPIES = ("fill", "draft", "submit")               # the choices that make a copy
KEY, OURS = "made_from", "Ours: "
FIRST = "the first issue"


class Cannot(Exception):
    """Why no copy was made, in words for the person."""


class Changed(Cannot):
    """The customer's file is not the one that was read: the blank is gone."""


# ---------------------------------------------------------------------------------------------- the link
def link(d):
    got = (d or {}).get(KEY)
    return got if isinstance(got, dict) and got.get("doc") else {}


def source(lib, d):
    """The customer's document our copy was made from, or None (it was deleted)."""
    return lib.doc(link(d).get("doc")) if lib is not None and link(d) else None


def copy_of(lib, doc_id):
    """Our copy of a customer's document, or None."""
    return next((d for d in lib.all if link(d).get("doc") == doc_id), None) if lib is not None and doc_id else None


def can(lib, d):
    """We Return It is asked of a Customer Doc of an effort (a program has none)."""
    if lib is None or not d or not d.get("versions"):
        return False
    import typemarks as T
    return T.side(lib) == "effort" and d.get("category", "customer") == "customer" and lib.role_of(d) == "matrix" and not link(d)


def how_of(lib, d):
    """How our copy goes back, read from the type it has now."""
    if d.get("draft"):
        return "draft"
    return next((k for k in ("fill", "submit") if k in lib.returns_of(d)), "")


def choice(lib, d):
    """We Return It on a customer's document: "", fill, draft, redline or submit."""
    ours = copy_of(lib, d["id"])
    if ours is not None:
        return how_of(lib, ours)
    return "redline" if "redline" in lib.returns_of(d) else ""


def both(lib, d):
    """A customer's file marked as ours to return in an effort from before 4.377.0, with no copy of ours."""
    return can(lib, d) and any(k in lib.returns_of(d) for k in ("fill", "submit")) and copy_of(lib, d["id"]) is None


def is_blank(d, v):
    """This version of ours holds the customer's own bytes."""
    return bool(link(d)) and v.get("sha256") == link(d).get("sha")


def split(docs):
    """(docs without the copies whose customer's document is among them, {that document's id: our copy})."""
    here = {d["id"] for d in docs}
    ours = {link(d)["doc"]: d for d in docs if link(d) and link(d)["doc"] in here}
    return [d for d in docs if ours.get(link(d).get("doc")) is not d], ours


def first(cands, band):
    """docversions.suggest's list, in place: a form come back filled in is offered first as a version of our copy, before
    the customer's blank it was made from."""
    for x in [x for x in cands if link(x[0])]:
        at = next((i for i, y in enumerate(cands) if y[0]["id"] == link(x[0])["doc"]), None)
        if at is not None and at < cands.index(x) and band(x[1]):
            cands.remove(x)
            cands.insert(at, (x[0], cands[at][1], x[2]))


# ---------------------------------------------------------------------------------------------- where it goes
def default_place(lib, how):
    """The folder our copy starts in: the first that gives its type, else the volumes' folder (01_Proposal). In an effort
    that keeps its own folders: the one picked for our copies (skqt/ownplaces asks once)."""
    import docfolders as F
    import effortfolders as EF
    import typemarks as T
    import workspace as W
    data = os.path.abspath(lib.data_dir)
    path = data[:-len(W.DATA_SUFFIX)] + ".xlsx" if data.endswith(W.DATA_SUFFIX) else ""
    own = EF.own_layout(path)
    if own:
        kept = EF.own_places(path).get("copies")
        if kept is not None and os.path.isdir(F.path(lib, kept) or ""):
            return kept
    got = next((p for p in F.places(lib) if p and T.gives(lib, p) == how), None)
    if got is None and not own:
        got = next(iter(F.role_places(lib, ("volumes",))), None)
    return got or ""


def _free(folder, name, beside=""):
    """The customer's file name, with (Ours) at its end in the customer's folder or where the name is taken."""
    base, ext = os.path.splitext(name)
    if not os.path.exists(os.path.join(folder, name)) and os.path.normcase(os.path.abspath(folder)) != os.path.normcase(os.path.abspath(beside or os.sep)):
        return os.path.join(folder, name)
    n, got = 1, f"{base} (Ours){ext}"
    while os.path.exists(os.path.join(folder, got)):
        n += 1
        got = f"{base} (Ours {n}){ext}"
    return os.path.join(folder, got)


def _copy(src, folder, beside=""):
    """A copy that can be written, whatever the customer's file allows. Returns its path."""
    dest = ""
    try:
        os.makedirs(folder, exist_ok=True)
        dest = _free(folder, os.path.basename(src), beside)
        shutil.copyfile(src, dest)
    except OSError as e:
        _gone(dest)
        raise Cannot(f"{os.path.basename(src)} could not be copied ({e.strerror or type(e).__name__}).") from e
    return dest


def _gone(p):
    """A file only half made here is taken away again."""
    try:
        if p and os.path.isfile(p):
            os.remove(p)
    except OSError:
        pass


def _put(src, dest):
    """src's bytes as the file dest, all or nothing: written beside it, then put in its place, so dest is never half written."""
    import workspace as W
    fd, part = W.temp_file(os.path.dirname(dest), "~sk", ".tmp")      # a name nothing there has; a folder that refuses says so at once
    os.close(fd)
    try:
        shutil.copyfile(src, part)
        os.chmod(dest, 0o666)
        os.replace(part, dest)
    except OSError:
        _gone(part)
        raise


def _file(lib, d, v):
    """The customer's file, as it was read. Raises when it is not here, or is not that file any more."""
    import docversions as DV
    p = lib.path_of(v) or ""
    if not p or not os.path.isfile(p):
        raise Cannot(f"The file of {d['name']} is not on this PC, so no copy was made.")
    try:
        now = DV.sha256(p)
    except OSError as e:
        raise Cannot(f"{os.path.basename(p)} could not be read ({e.strerror or type(e).__name__}). Close it and try again.") from e
    if v.get("sha256") and now != v["sha256"]:
        raise Changed(f"{os.path.basename(p)} was changed after it was added, so the customer's blank is gone.")
    return p


def _is_blank_file(lib, v, path):
    import docintake as DI
    import docversions as DV
    if DV.sha256(path) == v.get("sha256"):
        return True
    return bool(v.get("text_sha")) and DV.text_print(DI.read(path)) == v["text_sha"]


# ---------------------------------------------------------------------------------------------- the copy
def make(lib, doc_id, how, volume="", place=None, who=None, blank=None):
    """We Return It, set to how (not No: let_go). Returns our copy, or None for Redline It."""
    d = lib.doc(doc_id)
    if d is None or not d.get("versions") or how not in dict(HOWS) or not how:
        return None
    v, ours = d["versions"][-1], copy_of(lib, doc_id)
    if how == "redline":
        lib.set_returns(doc_id, ["redline"])
        return None
    if how == "draft":
        import draftvols as DVL
        if not DVL.can_draft(((ours or d)["versions"][-1]).get("file") or lib.path_of(v)):
            raise Cannot(f"{DVL.WHAT}, so {d['name']} cannot be written from.")
    if ours is None:
        ours = _new(lib, d, v, how, place, who, blank)
    _type(lib, ours, how, volume)
    lib.set_returns(doc_id, [])                    # it goes back as our copy: the customer's file is a Customer Doc only
    return ours


def _new(lib, d, v, how, place, who, blank):
    import docfolders as F
    import docversions as DV
    folder = F.path(lib, default_place(lib, how) if place is None else place)
    if not folder:
        raise Cannot("The effort's folder is not on this PC, so no copy was made.")
    try:
        src, theirs = _file(lib, d, v), None
    except Changed:
        if blank is None:
            raise
        if not _is_blank_file(lib, v, blank):
            raise Cannot(f"{os.path.basename(blank)} is not the file that was added as {d['name']}, so nothing was changed.") from None
        src = theirs = lib.path_of(v)
    dest = _copy(src, folder, os.path.dirname(src))
    sha = DV.sha256(dest)
    if theirs:                                     # what was filled in is ours now; the customer's file is itself again
        if sha != DV.sha256(theirs):
            _gone(dest)
            raise Cannot(f"{os.path.basename(src)} changed while it was copied. Close it and try again.")
        try:
            _put(blank, theirs)
        except OSError as e:
            _gone(dest)                            # the filled-in file is still where it was, whole: no second one is left
            raise Cannot(f"{os.path.basename(theirs)} could not be replaced ({e.strerror or type(e).__name__}). Close it and try again.") from e
        v["sha256"] = DV.sha256(theirs)
        import docintake as DI
        sents = DI.read(dest)
    else:
        sents = lib.text(v)
    ours, _v = lib.add(dest, sents, doc_name=OURS + d["name"], sha=sha, who=who, category="ours", role="reference", save=False)
    ours[KEY] = _made_from(d, v)
    return ours


def _made_from(d, v):
    return {"doc": d["id"], "version": v["id"], "sha": v.get("sha256", ""), "name": d["name"], "label": _label(d, v)}


def _label(d, v):
    """The version our copy was made from, in words."""
    return FIRST if d["versions"].index(v) == 0 and v.get("label") in ("", "Original", None) else v.get("label") or v.get("file", "")


def _type(lib, ours, how, volume):
    import draftof as DO
    import draftvols as DVL
    if how == "draft":
        ours.pop("returns", None)
        if volume or "volume" not in ours:
            DO.set_volume(lib, ours, volume or DO.WHOLE, save=False)
        DVL.set_draft(lib, ours, True)
        return
    if ours.get("draft"):
        DVL.set_draft(lib, ours, False)
        ours.pop("volume", None)
    lib.set_returns(ours["id"], [how])


def fresh(lib, d, who=None):
    """The customer's newest version as a new version of ours. The one there now stays, as an earlier version. Returns it."""
    import docversions as DV
    src = source(lib, d)
    if src is None:
        raise Cannot(f"The customer's document {d['name']} was made from was deleted.")
    v = src["versions"][-1]
    p = _file(lib, src, v)
    folder = os.path.dirname(lib.path_of(d["versions"][-1]) or "") or p
    dest = _copy(p, folder, os.path.dirname(p))
    _d, got = lib.add(dest, lib.text(v), doc_id=d["id"], sha=DV.sha256(dest), who=who, save=False)
    d[KEY] = _made_from(src, v)
    lib.save()
    return got


# ---------------------------------------------------------------------------------------------- where it stands
def state(lib, d):
    """"same" (as the customer sent it) or "work"; "" when its file is not here."""
    import docversions as DV
    p = lib.path_of(d["versions"][-1]) if d.get("versions") else ""
    if not p or not os.path.isfile(p):
        return ""
    try:
        return "same" if DV.sha256_cached(p) == link(d).get("sha") else "work"
    except OSError:                                # held by Word: what was read of it
        return "same" if is_blank(d, d["versions"][-1]) else "work"


STATE = {"same": "Same as Received", "work": "In Work", "": "Its file is not here"}


def newer(lib, d):
    """(the version it was made from, the customer's newest) when the customer sent a newer one, else None."""
    src = source(lib, d)
    v = src["versions"][-1] if src is not None and src.get("versions") else None
    if v is None or v["id"] == link(d).get("version") or v.get("sha256") == link(d).get("sha"):
        return None
    return link(d).get("label") or FIRST, v.get("label") or v.get("file", "")


def newer_words(lib, d):
    got = newer(lib, d)
    return f"{got[1]} is newer; made from {got[0]}" if got else ""      # what to do first: the column cuts the end


def line(lib, d):
    """(words, tone) for its row on Documents."""
    words = newer_words(lib, d)
    if words:
        return words, "warn"
    st = state(lib, d)
    if source(lib, d) is None:
        return f"{STATE[st]}. The customer's file was deleted", "muted"
    return STATE[st] + (f", made from {link(d).get('label') or FIRST}" if st == "work" else ""), "muted"


# ---------------------------------------------------------------------------------------------- its deliverable
def _volumes(rec, ours):
    """The Document We Write of the draft's volume, or None."""
    import deliverables as DL
    import delivnext as DN
    import draftof as DO
    import subreq as SR
    vol = DO.label(ours.get("volume"))
    if not vol or ours.get("volume") == DO.WHOLE:
        return None
    return next((x for x in DL.items(rec) if DN.kind_key(x) == "write"
                 and any(w and (w.casefold() == vol.casefold() or SR.match_volume(vol, w)) for w in (x.get("name"), x.get("volume")))), None)


def held(rec, d):
    """The deliverable that has our copy as its file, or None."""
    import deliverables as DL
    return next((x for x in DL.items(rec) if x.get("our_doc") == d["id"]), None)


def _shreds(x):
    return bool(x.get("shred_kind") or x.get("from_shred") or x.get("req_key") or x.get("pieces"))


def tile(rec, lib, d, did=None, who=None):
    """The deliverable of our copy, holding the customer's file and ours: the one picked (did), the one it has, the one the
    customer's file had, or a new one. A draft goes on its volume's when there is one. Returns it, or None."""
    import deliverables as DL
    import delivnext as DN
    how, src = how_of(lib, d), source(lib, d)
    if not how or src is None:
        return None
    t = held(rec, d)
    kind = {"fill": "form", "submit": "file", "draft": "write"}[how]
    want = DL.get(rec, did) if did and did != "new" else None
    if t is not None and (want not in (None, t) or DN.kind_key(t) != kind and (how == "draft" or _shreds(t) or DN.kind_key(t) == "write")):
        _off(rec, t, who)
        t = None
    t = want or t
    if t is None and how == "draft":
        t = _volumes(rec, d)
        if t is None:
            return None
    if t is None:                                  # the one the customer's file had, from before
        t = next((x for x in DL.items(rec) if src["id"] in (x.get("doc_id"), x.get("our_doc")) and DN.kind_key(x) == kind), None)
    if t is None:
        nid = DL.add(rec, src["name"], owner="", who=who)
        t = DL.get(rec, nid) if nid else None
        if t is None:
            return None
    if how != "draft" and not _shreds(t) and DN.kind_key(t) != kind:
        t["kind"] = {"fill": "Customer file", "submit": "Attachment"}[how]
    now = {"doc_id": src["id"], "our_doc": d["id"], "form_version": link(d)["version"], "returns": "fill" if how == "fill" else None}
    if any(t.get(k) != x for k, x in now.items()):
        t.update({k: x for k, x in now.items() if x is not None})
        if now["returns"] is None:
            t.pop("returns", None)
        t.pop("file_wanted", None)
        rec.log("deliverable", f"{t['name']}: our copy is its file", ref={"deliverable": t["id"]}, who=who)
        rec.save()
    return t


def _off(rec, t, who=None):
    """The deliverable lets go of both files; one that only the choice made leaves the list."""
    import deliverables as DL
    import delivnext as DN
    if _shreds(t) or DN.kind_key(t) == "write":
        t.update(doc_id="", our_doc="", form_version=""); t.pop("returns", None)
        rec.log("deliverable", f"{t['name']}: no file yet (We Return It was changed on Documents)", ref={"deliverable": t["id"]}, who=who)
        rec.save()
    else:
        DL.remove(rec, t["id"], who=who)


def drop(rec, d, who=None):
    """Our copy is going: its deliverable goes too, or lets go of its files."""
    t = held(rec, d)
    if t is not None:
        _off(rec, t, who)
    return t is not None


def let_go(rec, lib, d):
    """Back to No, our copy kept: a document of ours like any other. Its deliverable keeps it."""
    if d.pop(KEY, None) is None:
        return False
    t = held(rec, d) if rec is not None else None
    if t is not None:
        t["doc_id"] = t["form_version"] = ""
        rec.save()
    lib.save()
    return True


# ---------------------------------------------------------------------------------------------- to another effort
def together(lib, ids):
    """The documents to move, each customer's file followed by our copy, whichever of the two was picked."""
    out = []
    for i in ids:
        d = lib.doc(i)
        if d is None:
            continue
        src = source(lib, d) or d
        ours = copy_of(lib, src["id"])
        out += [x["id"] for x in (src, ours) if x is not None and x["id"] not in out]
    return out


def moved(lib, ends):
    """{the document's id before: (its id here, {version before: version here})}: the copies that came point at the
    customer's document here."""
    n = 0
    for d in lib.all:
        got = ends.get(link(d).get("doc"))
        if got and d["id"] in {x[0] for x in ends.values()}:
            d[KEY] = dict(link(d), doc=got[0], version=got[1].get(link(d).get("version"), link(d).get("version")))
            n += 1
    if n:
        lib.save()
    return n
