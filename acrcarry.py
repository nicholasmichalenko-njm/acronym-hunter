"""An Acronym Finder list moved into an effort (4.95.0; UX decision 114; the Quick tools row of
claude/stationkeeper-direction-for-build-sessions.md; Nicholas 2026-11-30 17:52 "go"). Send the list to an effort
(4.23.0) carried the terms only, so the effort's Acronyms page looked empty though the work was done. This carries all
of it: the documents the list was scanned from, every find with its places, every decision (in the list, Not a term,
part of a longer term, a plural, a form, a fixed read), the Later marks with their reasons, and the pictures' readings.
The acronym scan is not run again. A find not yet decided stays to decide (D19).

How the two meet:
  documents  by content. A document the effort already has is used: no second copy. A new one is read once for
             Documents (its text, as any added file) and copied where the effort keeps that kind.
  the list   by the merge's rules (effortmerge.merge_rows, 2026-11-06): a new term comes in with its decision; the same
             meaning fills what ours lacks; another meaning keeps ours and is listed for review.
  the finds  a term the effort has not found is added with its places; a term it has found gains the places it lacks.
             The effort's own choice for a term always stays.

holds(folder, list_path) only reads. carry(...) changes the effort, which must not be open anywhere. retire(...) takes
the Finder's list away once a copy of it is kept. Rules only (No AI); nothing leaves the PC. Standard library plus the
effort modules.
"""
import copy, os, shutil, zipfile
from counted import s as _pl

# what the window offers for "What they are": (key, the words, Documents' category, Documents' purpose)
WHAT = (("customer", "Customer document", "customer", "matrix"),
        ("reference", "Reference", "customer", "reference"),
        ("ours", "One of our drafts", "ours", "reference"))
KEEP = {"lists", "last_list.txt"}                       # of the Finder's own folder: the other lists, and which was open
LAID = ("manual_items", "session_decisions", "plurals", "forms", "omitted", "parts", "first_use_set", "pictures")
SETTINGS = ("acronym_later", "picked_definitions", "seen_terms", "acr_held_places", "acr_ordinary_kept")   # acrdoubt.KEY, acrordinary.KEY


def _json(path, default=None):
    import workspace as W
    return W.read_json(path, default)


def paths_of(folder):
    """The files the list was last scanned from: (those still there, how many are gone)."""
    s = _json(os.path.join(folder, "session.json"), None) or {}
    got = [p for p in ((s.get("last_scan") or {}).get("paths") or []) if p]
    here = [p for p in got if os.path.isfile(p)]
    return here, len(got) - len(here)


def holds(folder, list_path):
    """What a Finder list holds: {"documents", "missing", "listed", "not", "decide", "later", "names"}."""
    import acrpages as AG
    import effort as E
    here, missing = paths_of(folder)
    out = {"documents": len(here), "missing": missing, "listed": 0, "not": 0, "decide": 0, "later": 0,
           "names": [os.path.basename(p) for p in here]}
    try:
        L = E.EffortList(list_path).load() if E.present(list_path) else None
    except Exception:  # noqa: BLE001
        L = None
    for r in (L.rows.values() if L is not None else ()):
        out["not" if r.get("Status") == "Not a term" else "listed"] += 1
    s = _json(os.path.join(folder, "session.json"), None) or {}
    later = (_json(os.path.join(folder, "settings.json"), None) or {}).get("acronym_later") or {}
    for t, d in (s.get("results") or {}).items():
        if str(t).startswith("[") or not isinstance(d, dict) or AG.state_of(d) != "decide":
            continue
        out["later" if t in later else "decide"] += 1
    return out


def holds_text(h):
    """'2 documents, 14 decisions, 9 still to decide, 2 for later' or 'nothing yet'."""
    parts = []
    if h["documents"]:
        parts.append(f"{h['documents']} document" + ("" if h["documents"] == 1 else "s"))
    n = h["listed"] + h["not"]
    if n:
        parts.append(f"{n} decision" + ("" if n == 1 else "s"))
    if h["decide"]:
        parts.append(f"{h['decide']} still to decide")
    if h["later"]:
        parts.append(f"{h['later']} for later")
    return ", ".join(parts) if parts else "nothing yet"


def empty(h):
    return not (h["documents"] or h["listed"] or h["not"] or h["decide"] or h["later"])


# ---------------------------------------------------------------- the documents
class Closed(Exception):
    """4.193.0 (DV2): Add documents was closed, so nothing is added."""


def add_documents(dst_info, paths, what="customer", name="", who=None, reader=None, ask=None, drafts=None):
    """The files into the effort's Documents, as the kind picked. Returns ({"documents", "same"}, {their file name:
    ours}, {ours: its path}). A file the effort already has (the same content, or the same words) is used.
    ask(lib, entries) (4.193.0, DV2; his card V1 of 2026-12-14: "Hand it to Add documents"): one of our drafts goes
    through the effort's Add documents window, which answers the plan (Draft of, folder, type) or None (Closed: nothing
    is added). drafts: filled with {their file name: the name its draft goes by}."""
    import docintake as DI
    import docversions as DV
    import effortfolders as EF
    import workspace as W
    _k, _w, cat, role = next((x for x in WHAT if x[0] == what), WHAT[0])
    lib = DV.Library(os.path.join(W.data_dir_for(dst_info["path"]), "documents")).load()
    try:
        import effortlib as EL
        EL.attach(lib, dst_info["path"])
    except Exception:  # noqa: BLE001  a library that does not know its effort keeps the file in its own data
        pass
    entries = DI.plan(lib, list(paths), reader=reader or DI.read, category=cat, by_likeness=False)
    for e in entries:
        if e.get("dup"):
            continue
        e["choice"], e["doc"], e["role"] = "new", None, role
        if name and len(paths) == 1:
            e["name"] = name
    if ask is not None:
        entries = ask(lib, entries)
        if entries is None or not any(e.get("choice") in ("new", "version") for e in entries) and not any(e.get("dup") for e in entries):
            raise Closed()
    made = DI.apply(lib, entries, customer_dir=dst_info.get("customer_dir") or EF.folder(dst_info["path"], "customer"))
    if ask is not None:
        DI.settle(lib, entries)                         # its marks and folders, as Add documents on Documents sets them
    n = {"documents": len(made), "same": 0}
    files, where = {}, {}
    by_doc = {e.get("made_doc"): e for e in entries if e.get("made_doc")}
    for d, v in made:
        e = by_doc.get(d["id"])
        if e is not None and v.get("file"):
            files[os.path.basename(e["path"])] = v["file"]
            where[v["file"]] = lib.path_of(v) or ""
    for e in entries:
        if not e.get("dup"):
            continue
        d, v = e["dup"][0], e["dup"][1]
        v = v or (lib.latest(lib.doc(d["id"])) if d.get("id") and lib.doc(d["id"]) else None)
        if v is not None and v.get("file"):
            n["same"] += 1
            files[os.path.basename(e["path"])] = v["file"]
            where[v["file"]] = lib.path_of(v) or ""
    if what == "ours" and ask is None:         # 4.149.1 (his card 2026-12-07): one of our drafts is read as a draft (draftvols.marked)
        ids = [d["id"] for d, _v in made] + [e["dup"][0].get("id") for e in entries if e.get("dup")]
        for i in ids:
            d = lib.doc(i) if i else None
            if d is not None:
                d["draft"] = True
                __import__("versionlabel").draft_labels(d)     # 4.203.0: its versions read Draft N
        lib.save()
    if drafts is not None:
        import draftof as DO
        for e in entries:
            d = lib.doc(e.get("made_doc") or "") if e.get("made_doc") else (lib.doc(e["dup"][0].get("id")) if e.get("dup") and e["dup"][0].get("id") else None)
            if d is not None and d.get("draft"):
                drafts[os.path.basename(e["path"])] = DO.name_of(lib, d)
    return n, files, where


# ---------------------------------------------------------------- the finds
def _rename(loc, files):
    """A place as the effort names its file: the place starts with the file's name."""
    s = str(loc)
    for a in sorted(files, key=len, reverse=True):
        if a != files[a] and s.startswith(a):
            return files[a] + s[len(a):]
    return loc


def _places(obj, files):
    if isinstance(obj, dict):
        return {(_rename(k, files) if isinstance(k, str) else k): _places(v, files) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_places(x, files) for x in obj]
    return _rename(obj, files) if isinstance(obj, str) else obj


def lay(ours, theirs):
    """Theirs laid into ours: ours always stays; what it lacks is added. Returns how many values were added."""
    n = 0
    for k, v in (theirs or {}).items():
        o = ours.get(k)
        if o in (None, "", [], {}):
            if v not in (None, "", [], {}):
                ours[k] = copy.deepcopy(v); n += 1
        elif isinstance(o, dict) and isinstance(v, dict):
            n += lay(o, v)
        elif isinstance(o, list) and isinstance(v, list):
            for x in v:
                if x not in o:
                    o.append(copy.deepcopy(x)); n += 1
    return n


def lay_finds(ours, theirs, files):
    """Their results into ours (both {term: find}). Returns {"added", "joined"}."""
    n = {"added": 0, "joined": 0}
    for t, d in (theirs or {}).items():
        if not isinstance(d, dict):
            continue
        d = dict(d, locations=[_rename(x, files) for x in d.get("locations") or []])
        if d.get("spelled"):                                    # 4.348.0 (HP-A): the places a meaning is spelled out
            d["spelled"] = [dict(x, where=_rename(x.get("where"), files)) for x in d["spelled"]]
        if d.get("phrases"):                                    # 4.348.0 (HP-C): the phrases that match its letters
            d["phrases"] = [dict(x, where=_rename(x.get("where"), files)) for x in d["phrases"]]
        if d.get("read_conf"):                                  # 4.348.0 (HP-B): how sure the reader was at each place
            d["read_conf"] = {_rename(k, files): v for k, v in d["read_conf"].items()}
        o = ours.get(t)
        if o is None:
            ours[t] = copy.deepcopy(d); n["added"] += 1
            continue
        have = list(o.get("locations") or [])
        new = [x for x in d["locations"] if x not in have]
        if new:
            o["locations"] = have + new
            o["count"] = int(o.get("count") or 0) + len(new)
            n["joined"] += 1
        if d.get("spelled"):
            TX = __import__("acrtextdef")
            for x in d["spelled"]:
                TX.spell(o, x["definition"], x["where"])
        if d.get("phrases"):
            __import__("acrphrase").keep(o, d["phrases"])
        if d.get("read_conf"):
            o["read_conf"] = dict(o.get("read_conf") or {}, **copy.deepcopy(d["read_conf"]))
        defs = list(o.get("definitions") or [])
        o["definitions"] = defs + [x for x in d.get("definitions") or [] if x not in defs]
        for k in ("selected_definition", "plural_of", "form_of", "part_of", "alt_of"):
            if d.get(k) and not o.get(k):
                o[k] = d[k]
        o.pop("gone", None)
    return n


def lay_session(src, dst, files, where, pics_to=None):
    """The Finder list's kept work (its folder src) into the effort's app data (dst). pics_to (4.295.0): where the
    pictures' readings go when that is not dst (a program keeps them for all its documents)."""
    import workspace as W
    s = _json(os.path.join(src, "session.json"), None) or {}
    d = _json(os.path.join(dst, "session.json"), None) or {}
    if not isinstance(d.get("results"), dict):
        d["results"] = {}
    n = lay_finds(d["results"], s.get("results") or {}, files)
    for k in LAID:
        got = d.get(k) if isinstance(d.get(k), dict) else {}
        lay(got, _places(s.get(k) or {}, files))
        d[k] = got
    ls = d.get("last_scan") if isinstance(d.get("last_scan"), dict) else {}
    paths = [p for p in ls.get("paths") or [] if p]
    seen = {os.path.normcase(os.path.abspath(p)) for p in paths}
    for p in where.values():
        if p and os.path.normcase(os.path.abspath(p)) not in seen:
            paths.append(p); seen.add(os.path.normcase(os.path.abspath(p)))
    d["last_scan"] = {"paths": paths, "folder": ls.get("folder")}
    W.Workspace(dst).save_session(d)
    for name in ("choices.json", "excluded_instances.json"):
        theirs = _json(os.path.join(src, name), None)
        if isinstance(theirs, dict) and theirs:
            mine = _json(os.path.join(dst, name), None)
            mine = mine if isinstance(mine, dict) else {}
            if lay(mine, _places(theirs, files)):
                W.write_json(os.path.join(dst, name), mine)
    sset, dset = _json(os.path.join(src, "settings.json"), None) or {}, _json(os.path.join(dst, "settings.json"), None) or {}
    changed = 0
    for k in SETTINGS:
        if isinstance(sset.get(k), dict) and sset[k]:
            got = dset.get(k) if isinstance(dset.get(k), dict) else {}
            changed += lay(got, _places(sset[k], files) if k == "acr_held_places" else sset[k]); dset[k] = got
    if changed:
        W.write_json(os.path.join(dst, "settings.json"), dset)
    pics_to = pics_to or dst
    pics = _json(os.path.join(src, "picture_readings.json"), None) or {}
    if isinstance(pics.get("pictures"), dict) and pics["pictures"]:
        mine = _json(os.path.join(pics_to, "picture_readings.json"), None) or {}
        rows = mine.get("pictures") if isinstance(mine.get("pictures"), dict) else {}
        k0 = len(rows)
        for k, v in pics["pictures"].items():
            rows.setdefault(k, v)
        if len(rows) != k0:
            W.write_json(os.path.join(pics_to, "picture_readings.json"), {"format": pics.get("format", 1), "pictures": rows})
    return n


# ---------------------------------------------------------------- all of it
def carry(registry, target, folder, list_path, source, what="customer", name="", who=None, reader=None, ask=None):
    """The Finder list kept in folder (its workbook at list_path, known as source) laid into the effort named target,
    which is closed. Returns {"ok": False, "why"} or {"ok": True, "documents", "files", "list", "finds", "holds",
    "review", "moved_files", "drafts"}. ask: see add_documents (Add documents closed: nothing changes). The effort's list is tried for writing first: held open in Excel, E.ListLocked is raised
    before anything has changed. Moving again adds nothing twice."""
    import effort as E
    import effortmerge as EM
    import effortrec as R
    import workspace as W
    dst = registry.get(target) or {}
    if not dst.get("path") or not E.present(dst["path"]):
        return {"ok": False, "why": f"{target} is not on this PC."}
    ddata = W.data_dir_for(dst["path"])
    try:                                                # held open in Excel: stop before anything changes
        open(E.store(dst["path"]), "r+b").close()
    except OSError:
        raise E.ListLocked(dst["path"]) from None
    h = holds(folder, list_path)
    if empty(h):
        return {"ok": False, "why": "Nothing to move yet: scan files first."}
    paths, _gone = paths_of(folder)
    import programdocs as PD                            # 4.295.0 (PB-B): in a program each document has a list of its own
    prog = PD.program_at(ddata)
    if prog:
        if not paths:
            return {"ok": False, "why": f"In {target} each document has an acronym list of its own, and this list's files are "
                                        "not on this PC any more, so there is no document to save it with."}
        PD.check_lists(ddata)
    drafts = {}
    try:
        docs, files, where = add_documents(dst, paths, what, name, who, reader, ask, drafts)
    except Closed:
        return {"ok": False, "why": "Add documents was closed, so nothing moved.", "closed": True}
    except Exception as e:  # noqa: BLE001  a file marked above what this PC may hold, or one that cannot be read
        import diag
        diag.swallowed()
        return {"ok": False, "why": f"The documents could not be added to {target} ({type(e).__name__}), so nothing moved."}
    out = {"ok": True, "documents": docs, "files": files, "holds": h, "moved_files": list(dict.fromkeys(files.values())), "review": [],
           "drafts": drafts}
    out["list"] = {"added": 0, "filled": 0, "same": 0}
    if prog:
        PD.lay_job(registry, target, folder, list_path, source, files, where, out)
    elif E.present(list_path):
        S = E.EffortList(list_path).load()
        T = E.EffortList(dst["path"], target).load()
        n = EM.merge_rows(T, [S.rows[t] for t in S.order], f"Acronym Finder: {source}")
        out["review"] = n.pop("review")
        out["list"] = n
        if n["added"] or n["filled"] or out["review"]:
            T.pending = True
            T.save()                                    # E.ListLocked when Excel holds it: the caller says so
    if not prog:
        out["finds"] = lay_session(folder, ddata, files, where)
    rec = R.Record(ddata)
    import datetime
    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    rec.data.setdefault("merge_review", []).extend(dict(r, source=f"Acronym Finder: {source}", when=when) for r in out["review"])
    rec.log("effort", f"Moved in from the Acronym Finder ({source}): {docs['documents']} document{_pl(docs['documents'])} added, {docs['same']} already here; "
            f"{out['list']['added']} term{_pl(out['list']['added'])} added to the list, {out['list']['filled']} filled in; {out['finds']['added']} find{_pl(out['finds']['added'])} added", who=who)
    rec.save()
    return out


def moved_text(source, target, out):
    """The notice after a move: what moved, in one short line."""
    return f"{source} saved to {target}: {holds_text(out['holds'])}."     # QF1 (4.145.0): Save to an effort


def more_text(target, out):
    """The status line after a move: what the effort already had, what is to review, what could not come."""
    s = ""
    k = out["documents"].get("same", 0)
    if k:
        s += f"{target} already had {'that document' if k == 1 else f'{k} of the documents'}: no second copy. "
    if out["review"]:
        n = len(out["review"])
        s += f"{n} term{'' if n == 1 else 's'} had another meaning in {target}: its own kept, {n} to review. "
    m = out["holds"].get("missing", 0)
    if m:
        s += f"{m} scanned file{'' if m == 1 else 's'} could not be found, so {'it is' if m == 1 else 'they are'} not in Documents. "
    return s.strip()


# ---------------------------------------------------------------- the Finder's list afterwards
def retire(folder, first, keep_zip):
    """The Finder's list goes once a copy of it is kept in keep_zip. A named list's folder is removed; the first list
    (the Finder's own folder) is emptied, its other lists untouched. With no copy, nothing goes. Returns True when gone."""
    if not folder or not os.path.isdir(folder):
        return False
    try:
        os.makedirs(os.path.dirname(keep_zip), exist_ok=True)
        n = 0
        with zipfile.ZipFile(keep_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for d, subs, fs in os.walk(folder):
                if first and os.path.normcase(d) == os.path.normcase(folder):
                    subs[:] = [s for s in subs if s not in KEEP]
                    fs = [f for f in fs if f not in KEEP]
                for f in fs:
                    p = os.path.join(d, f)
                    z.write(p, os.path.relpath(p, folder)); n += 1
        if not os.path.isfile(keep_zip):
            return False
        if not first:
            shutil.rmtree(folder)
            return True
        for nm in os.listdir(folder):
            if nm in KEEP:
                continue
            p = os.path.join(folder, nm)
            if os.path.isdir(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
        return True
    except Exception:  # noqa: BLE001
        import diag
        diag.swallowed()
        return False
