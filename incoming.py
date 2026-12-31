"""What a draft that was just added is missing (4.358.0, ID-1 and ID-2; claude/stationkeeper-documents-hub-direction.md,
"When a new draft comes in: lost edits and old pictures"): edits an earlier draft had (draftlost.py) and pictures older
than the one approved in Graphics Review (oldpics.py). It only compares; the drafts are never written to.

One draft is live at all times: the document's newest version. The Word copy with both put right (putback.py) is a
working file whose name says it is not the current draft; no tool takes it for a draft (editednext.is_working) until it is
made the next version.

arrived(ws, lib, d) -> a result or None: the check after an add, with what it found kept for the draft's row
check(ws, lib, d) -> {"doc", "version", "label", "made_from", "edits", "pictures", "reads", "names", "path"} or None
    an edit also has "from": the label of the draft that made it. Only looks: note(ws, r) keeps it.
make_copy(ws, r) -> the Word copy's path      left(copy) -> {"changes", "comments"} still waiting in it
make_next(ws, lib, doc_id, copy) -> the version it became, or None      settle(ws, d, r): not said again
row_words(ws, d) / headline(r) / copy_of(ws, d) / picture_line(q): the words shown.
An edit settled for one draft is not said again for the same source; the same edit lost once more from a later draft is.
Rules only (No AI); nothing leaves the PC. No Qt."""
import contextlib, datetime, os, re, shutil, zipfile

from lxml import etree

import diag
import draftlost as DL
import draftoffer as DO
import editednext as EN
import onpurpose as OP
import setupcomments as SC
import workspace as W

KEY = "incoming_drafts"


# ------------------------------------------------------------------ what is kept: {doc: {"versions": {id: {...}}, "settled": {key: id}}}
def _state(ws, d):
    got = (ws.get(KEY, {}) or {}).get(d["id"]) or {}
    return {"versions": dict(got.get("versions") or {}), "settled": dict(got.get("settled") or {})}


@contextlib.contextmanager
def _change(ws, d):
    """What is kept for a document, to change: read and saved as one step, since a check saves on its own thread."""
    with W.saving(ws.p("settings.json")):
        st = _state(ws, d)
        yield st
        all_ = dict(ws.get(KEY, {}) or {})
        if st["versions"] or st["settled"]:
            all_[d["id"]] = st
        else:
            all_.pop(d["id"], None)
        ws.set(KEY, all_)


def _mine(ws, d):
    v = (d.get("versions") or [{}])[-1]
    return _state(ws, d)["versions"].get(v.get("id")) if ws is not None and v.get("id") else None


# ------------------------------------------------------------------ the check
def _word_versions(lib, d):
    """[(version, path)]: the draft's Word versions on this PC, oldest first."""
    out = []
    for v in d.get("versions") or []:
        p = lib.path_of(v) or ""
        if p.lower().endswith(".docx") and os.path.isfile(p):
            out.append((v, p))
    return out


def _said_elsewhere(ws, lib, d, r, edits):
    """The edits less those that only undo a choice made on purpose: that check says them itself."""
    chosen = OP.choices(ws, DO.name_of(lib, d))
    undone = [x for x in OP.check(chosen, r["path"]) if x["state"] == OP.UNDONE] if chosen else []
    if not undone:
        return edits
    out = []
    for e in edits:
        s = r["sents"][e["n"]] if e["n"] is not None and e["kind"] == DL.CHANGED else None
        here = [x for x in undone if s and x["para"] == s["para"] and s["a"] <= x["start"] and x["end"] <= s["b"]]
        if here:
            t = here[0]["text"]
            text, at = "", s["a"]
            for x in sorted(here, key=lambda x: x["start"]):
                text += t[at:x["start"]] + x["was"]
                at = x["end"]
            if DL.key_of(text + t[at:s["b"]]) == DL.key_of(e["new"]):
                continue
        out.append(e)
    return out


def check(ws, lib, d):
    if ws is None or lib is None or not d or not d.get("draft") or not d.get("versions"):
        return None
    have = _word_versions(lib, d)
    last = d["versions"][-1]
    if not have or have[-1][0]["id"] != last["id"]:
        return None                                       # the newest version is no Word file, or is not on this PC
    st = _state(ws, d)
    reads, vs = [], []
    for v, p in have:
        try:
            reads.append(DL.read(p)); vs.append(v)
        except Exception:  # noqa: BLE001  a file that cannot be read is left out; the newest one ends the check
            diag.swallowed()
            if v is last:
                return None
    at = {v["id"]: i for i, v in enumerate(vs)}
    open_ = [at[i] for i, k in st["versions"].items() if i in at and i != last["id"] and not k.get("settled") and (k.get("edits") or k.get("pictures"))]
    got = DL.lost(reads, open_)
    settled = {k: at[i] for k, i in st["settled"].items() if i in at}      # settled for a draft: what drafts before it had
    edits = [e for e in got["edits"] if not (e["key"] in settled and e["leaf"] < settled[e["key"]])]
    edits = _said_elsewhere(ws, lib, d, reads[-1], edits)
    names = [v.get("label") or f"Draft {i + 1}" for i, v in enumerate(vs)]
    for e in edits:
        e["from"] = names[e["draft"]]
    pics = [q for q in _pictures(ws, have[-1][1]) if _pic_key(q) not in st["settled"]]
    if not edits and not pics:
        return None
    return {"doc": d["id"], "name": DO.name_of(lib, d), "version": last["id"], "label": names[-1], "path": have[-1][1], "edits": edits, "pictures": pics,
            "made_from": names[got["made_from"]] if got["made_from"] is not None else "", "reads": reads, "names": names}


def _pictures(ws, path):
    folder = ws.p("graphics_review")
    if not os.path.isdir(folder):
        return []
    import oldpics
    try:
        return oldpics.old(path, folder)
    except Exception:  # noqa: BLE001  the edits are still said
        diag.swallowed()
        return []


def _pic_key(q):
    return f"picture {q['pid']} {q['is']} {q['approved']}"


def arrived(ws, lib, d):
    if ws is None or lib is None or not d or not d.get("draft"):
        return None
    vs = d.get("versions") or []
    if vs and EN.is_working(vs[-1].get("file") or ""):     # the working copy, added by hand: it is the answer
        settle(ws, d)
        return None
    r = check(ws, lib, d)
    if r is not None:
        return r if note(ws, r) else None                 # answered while it was being checked
    if vs and _mine(ws, d):
        copy = copy_of(ws, d)
        with _change(ws, d) as st:
            was = st["versions"].pop(vs[-1]["id"], None) or {}
            if copy and not was.get("settled"):            # 4.378.0 (D79): nothing is missing now, and the Word copy still waits
                st["versions"][vs[-1]["id"]] = {"edits": 0, "pictures": 0, "copy": copy, "keys": [], "pics": []}
    return r


def note(ws, r, copy=None):
    """Keep what a check found. False when all of it was answered while it ran."""
    keys, pics = [e["key"] for e in r["edits"]], [_pic_key(q) for q in r["pictures"]]
    with _change(ws, {"id": r["doc"]}) as st:
        was = st["versions"].get(r["version"]) or {}
        if was.get("settled") and all(k in st["settled"] for k in keys + pics):
            return False
        st["versions"][r["version"]] = {"edits": len(keys), "pictures": len(pics), "copy": copy or was.get("copy", ""),
                                        "keys": keys, "pics": pics}
    return True


def settle(ws, d, r=None, pictures=True):
    """What was found for this document's drafts so far is answered. r: the result at hand, when it was not noted."""
    if r is not None:
        note(ws, r)
    order = [v["id"] for v in d.get("versions") or []]
    with _change(ws, d) as st:
        for i, k in st["versions"].items():
            if k.get("settled"):
                continue
            k["settled"] = True
            for key in k.get("keys") or []:
                old = st["settled"].get(key)
                if old not in order or i not in order or order.index(old) < order.index(i):
                    st["settled"][key] = i
            if pictures:
                st["settled"].update({key: i for key in k.get("pics") or []})


# ------------------------------------------------------------------ the Word copy, and the next draft
def _beside(path, stem):
    """A name nothing has yet, beside the file."""
    folder, when = os.path.dirname(path), datetime.datetime.now()
    while True:
        out = os.path.join(folder, f"{stem} - not the current draft {when:%Y-%m-%d %H%M}.docx")
        if not os.path.exists(out):
            return out
        when += datetime.timedelta(minutes=1)


def make_copy(ws, r):
    import putback
    out = _beside(r["path"], os.path.splitext(os.path.basename(r["path"]))[0])
    putback.write(r["path"], out, r["reads"], r["edits"], r["names"], r["pictures"])
    note(ws, r, copy=out)
    return out


def left(copy):
    """Stationkeeper's own marks still in the copy: tracked changes neither accepted nor rejected, and comments."""
    import putback
    w = SC.W
    with zipfile.ZipFile(copy) as z:
        root = etree.fromstring(z.read("word/document.xml"), parser=SC._parser())
    return {"changes": sum(1 for x in root.iter(w + "ins", w + "del") if x.get(w + "author") == putback.AUTHOR), "comments": SC.count(copy)}


def make_next(ws, lib, doc_id, copy):
    """The working copy as the document's next version: his file as he saved it, less Stationkeeper's comments."""
    d = lib.doc(doc_id)
    if d is None or not os.path.isfile(copy):
        return None
    before = lib.path_of(d["versions"][-1])
    stem = re.sub(r" Draft \d+$", "", os.path.splitext(os.path.basename(before))[0])
    folder, n = os.path.dirname(copy), len(d["versions"]) + 1
    clean = os.path.join(folder, f"{stem} Draft {n}.docx")
    k = 1
    while os.path.exists(clean):
        k += 1
        clean = os.path.join(folder, f"{stem} Draft {n} ({k}).docx")
    shutil.copy2(copy, clean)
    try:
        SC.strip(clean)
        entry = DO.plan_one(lib, clean)
        if entry is not None and entry.get("dup_how"):     # the same words as the draft before (only a picture changed): his pick stands
            entry["dup"] = None
        got = DO.file_draft(lib, clean, doc_id, entry) if entry is not None else None
    except Exception:
        os.remove(clean)
        raise
    if got is None or got[1] != "added":
        os.remove(clean)
        return None
    d = lib.doc(doc_id)
    DO._to_its_folder(lib, d, DO.default_place(lib, {"doc": doc_id}))
    v = d["versions"][-1]
    filed = lib.path_of(v) or ""
    settle(ws, d, pictures=False)
    still = {_pic_key(q) for q in (_pictures(ws, filed) if filed else [])}
    with _change(ws, d) as st:
        asked = {key for x in st["versions"].values() for key in x.get("pics") or []}
        st["settled"].update({key: v["id"] for key in still & asked})      # a picture he put back is his choice
    gone = [copy] + ([clean] if os.path.normcase(os.path.abspath(filed)) != os.path.normcase(os.path.abspath(clean)) else [])
    for p in gone:
        try:
            os.remove(p)
        except OSError:                                    # open somewhere: it stays, and no tool lists it
            diag.swallowed()
    return v


# ------------------------------------------------------------------ the words
def _n(n, one, many):
    return f"{n} {one if n == 1 else many}"


def copy_of(ws, d):
    p = (_mine(ws, d) or {}).get("copy") or ""
    return p if p and os.path.isfile(p) else ""


COPY_WAITS = "a Word copy of it is not the next draft yet"


def row_words(ws, d):
    k = _mine(ws, d)
    if not k or k.get("settled"):
        return ""
    bits = [_n(k["edits"], "lost edit", "lost edits")] if k.get("edits") else []
    bits += [_n(k["pictures"], "old picture", "old pictures")] if k.get("pictures") else []
    if not copy_of(ws, d):
        return ", ".join(bits)
    return ", ".join(bits + ["in a Word copy"]) if bits else COPY_WAITS


def settled_pictures(ws):
    """The pictures somebody said are fine as they are, in any draft (4.361.0: Submission Check leaves them alone)."""
    return {k for st in (ws.get(KEY, {}) or {}).values() for k in (st.get("settled") or {}) if k.startswith("picture ")} if ws is not None else set()


def old_pictures(path, folder, settled=()):
    """The lines of the pictures in a Word file older than the approved ones; none when there is no Graphics Review."""
    import oldpics
    return [picture_line(q) for q in oldpics.old(path, folder) if _pic_key(q) not in settled] if folder else []


def picture_line(q):
    return f"{q['name']} is version {q['is']}. Version {q['approved']} is approved."


def headline(r):
    if not r["edits"]:
        return f"{r['label']} has " + _n(len(r["pictures"]), "picture older than the approved one", "pictures older than the approved ones")
    from_ = list(dict.fromkeys(e["from"] for e in r["edits"]))
    whose = from_[0] if len(from_) == 1 else ", ".join(from_[:-1]) + " and " + from_[-1]
    return f"{r['label']} is missing {_n(len(r['edits']), 'edit', 'edits')} from {whose}"


def edit_lines(e, label):
    """(what the earlier draft did, what this one says) for one edit; the second may be empty."""
    q = "\u201c{}\u201d".format
    if e["state"] == DL.BOTH:
        now = f"{label} changed it to: {q(e['now'])}" if e["now"] else f"{label} no longer has it."
        did = f"{e['from']} cut: {q(e['old'])}" if e["kind"] == DL.CUT else f"{e['from']} changed it to: {q(e['new'])}"
        return f"Both drafts changed this. {did}", f"{now} The Word copy keeps {label}'s words and shows both in a comment."
    if e["kind"] == DL.CUT:
        return f"{e['from']} cut: {q(e['old'])}", f"It is back in {label}."
    if e["kind"] == DL.ADDED:
        return f"{e['from']} added: {q(e['new'])}", "It may have been cut on purpose." if e["state"] == DL.MAYBE else ""
    return f"{e['from']} changed it to: {q(e['new'])}", f"{label} still says: {q(e['now'] or e['old'])}"
