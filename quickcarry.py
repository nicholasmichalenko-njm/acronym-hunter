"""Quick work moved into an effort that already exists (4.94.0; the Quick tools row of
claude/stationkeeper-direction-for-build-sessions.md and open item 52 (h); Nicholas 2026-11-30 12:41 "go"). The merge
of 3.70.0 (effortmerge) carries documents, acronyms, files and the record. This carries the rest, so the effort's Shred
opens on the work and no page looks empty: the matrix's pieces with every type and mark, the matrix's setup (the three
passes' marks, customer headings, heading lines, the idea tray, pieces sent to Outline), the outline headings a mark
made, and the marks on the page. Nothing is read again. 4.106.0: and the Word files made from the work's PDFs (its
Redlines folder), with each document's Redline to return mark.

How the two meet:
  documents  by content, as the merge does. A document the effort already has is used: no second copy.
  pieces     the same sentence of the same document is one piece. A piece the effort has already marked keeps the
             effort's mark; a piece it has not marked takes the quick work's. Pieces of a document the effort had not
             extracted are added, with a new number where theirs is taken.
  the rest   everything the quick work kept by a piece's number, a document's or a file's name is rewritten to the
             effort's, then laid in: the effort's own value always stays, and what it lacks is added.

plan(...) only reads. carry(...) writes the effort's matrix first (a matrix open in Excel stops it before anything else
changed), then the record and the page marks. Moving twice adds nothing twice. Rules only (No AI); nothing leaves the PC;
the quick work's own files are only read. Standard library plus the effort modules.
"""
import copy, os, shutil, zipfile
from counted import s as _pl

MARKS = ("decision", "map", "owner", "status", "notes", "response_page", "context_for", "draft", "draft_cf", "context",
         "orig_text", "lm", "type", "piece", "left_out", "hlevel", "base", "cl")
SAID = ("decision", "draft", "piece", "left_out", "hlevel", "cl", "map", "notes", "owner", "orig_text")   # a person did this
SKIP_SETUP = {"exports", "matrix_design", "matrix_design_left", "ideas_n", "ideas", "outline_auto"}       # the effort's own, or laid in by hand below
SKIP_ZIP = {"backups", "recovery", "page copies", "trash"}


def marked(it):
    return any(it.get(k) not in (None, "", [], {}) for k in SAID)


def _same_mark(a, b):
    return all((a.get(k) or "") == (b.get(k) or "") for k in ("decision", "piece", "hlevel", "left_out"))


# ---------------------------------------------------------------- the documents' names and numbers
def doc_maps(src_data, dst_data):
    """After the documents are merged: {their file name: ours}, and {their document or version id: ours}, by content."""
    import docversions as DV
    sl = DV.Library(os.path.join(src_data, "documents")).load()
    dl = DV.Library(os.path.join(dst_data, "documents")).load()
    by_sha = {}
    for d in dl.all:
        for v in d["versions"]:
            if v.get("sha256"):
                by_sha.setdefault((v["sha256"], bool(d.get("made_from"))), (d, v))      # 4.377.0: our copy is not the customer's file
    files, ids, paths = {}, {}, {}
    for d in sl.all:
        for v in d["versions"]:
            hit = by_sha.get((v.get("sha256"), bool(d.get("made_from"))))
            if not hit:
                continue
            od, ov = hit
            if v.get("file") and ov.get("file"):
                files.setdefault(v["file"], ov["file"])
                paths[ov["file"]] = dl.path_of(ov) or ""
            if v.get("id") and ov.get("id") and v["id"] != ov["id"]:
                ids[v["id"]] = ov["id"]
            if d.get("id") and od.get("id") and d["id"] != od["id"]:
                ids.setdefault(d["id"], od["id"])
    return files, ids, paths


# ---------------------------------------------------------------- rewriting their names to ours
def remap(obj, ids, files=None):
    """Their piece, document and version numbers and file names, wherever they are a key or a whole value, as ours. A
    heading line's key ("@<file>|<place>") follows its file."""
    files = files or {}

    def one(s):
        if s in ids:
            return ids[s]
        if s in files:
            return files[s]
        if s.startswith("@") and "|" in s:
            f, rest = s[1:].split("|", 1)
            if f in files:
                return f"@{files[f]}|{rest}"
        for lead in ("tm:",):                           # a To mark card is named by its piece
            if s.startswith(lead) and s[len(lead):] in ids:
                return lead + ids[s[len(lead):]]
        return s
    if isinstance(obj, dict):
        return {one(k) if isinstance(k, str) else k: remap(v, ids, files) for k, v in obj.items()}
    if isinstance(obj, list):
        return [remap(x, ids, files) for x in obj]
    if isinstance(obj, str):
        return one(obj)
    return obj


def lay(ours, theirs):
    """Theirs laid into ours: ours always stays; what it lacks is added. Returns how many values were added."""
    n = 0
    for k, v in theirs.items():
        o = ours.get(k)
        if o in (None, "", [], {}):
            if v not in (None, "", [], {}):
                ours[k] = copy.deepcopy(v); n += 1
        elif isinstance(o, dict) and isinstance(v, dict):
            n += lay(o, v)
        elif isinstance(o, list) and isinstance(v, list):
            have = {x.get("id") for x in o if isinstance(x, dict) and x.get("id")}
            for x in v:
                if (isinstance(x, dict) and x.get("id") in have) or x in o:
                    continue
                o.append(copy.deepcopy(x)); n += 1
    return n


# ---------------------------------------------------------------- the matrix
def plan(S, T, files=None):
    """S: the quick work's matrix; T: the effort's (both loaded; T is changed in memory only). Returns
    {"ids", "added", "matched", "filled", "kept"}: their piece numbers as ours, and what happened to the pieces."""
    import compliance as C
    import setupdoc as SD
    files = files or {}
    by = {}
    for it in T.items:
        by.setdefault((it.get("file", ""), it.get("key", "")), []).append(it)
    used = {it["id"] for it in T.items if it.get("id")} | {c.get("id") for c in SD.setup_of(T)["context"]}
    ids, taken, new, renum = {}, set(), [], []
    out = {"added": 0, "matched": 0, "filled": 0, "kept": 0}
    for it in S.items:
        f = files.get(it.get("file", ""), it.get("file", ""))
        o = next((x for x in by.get((f, it.get("key", "")), []) if id(x) not in taken), None)
        if o is not None:
            taken.add(id(o)); out["matched"] += 1
            if it["id"] != o["id"]:
                ids[it["id"]] = o["id"]
            if marked(it) and not marked(o):
                for k in MARKS:
                    if it.get(k) not in (None, "", [], {}):
                        o[k] = copy.deepcopy(it[k])
                if it.get("orig_text"):
                    o["text"] = it["text"]
                o["_from_quick"] = True
                out["filled"] += 1
            elif marked(it) and marked(o) and not _same_mark(it, o):
                out["kept"] += 1
            continue
        n = copy.deepcopy(it)
        n["file"] = f
        n["_from_quick"] = True
        if n["id"] in used:
            renum.append((n["id"], n)); n["id"] = ""
        else:
            used.add(n["id"])
        new.append(n); out["added"] += 1
    T.items.extend(new)
    C.assign_ids(T.items)
    for old, n in renum:
        ids[old] = n["id"]
    for c in SD.setup_of(S)["context"]:                 # context paragraphs share the pieces' numbers
        if c.get("id") in used and c not in SD.setup_of(T)["context"]:
            k, cand = 2, f"{c['id']}-q"
            while cand in used:
                cand = f"{c['id']}-q{k}"; k += 1
            ids[c["id"]] = cand; used.add(cand)
    for it in T.items:                                  # the references a carried piece holds to other pieces
        if it.pop("_from_quick", None):
            for k in ("context_for", "draft_cf", "links"):
                if it.get(k):
                    it[k] = C.join_ids([ids.get(i, i) for i in C.cf_ids(it[k])])
    out["ids"] = ids
    return out


def _outline(S, T, ids, files):
    """The headings the quick work's marks made that our outline lacks, added after ours in their order. With no
    outline of ours, theirs is taken whole."""
    import compliance as C
    theirs = remap(S.outline, ids, files)
    if not T.outline:
        T.outline = theirs
        return len(theirs)
    have = {C.outline_label(o).casefold() for o in T.outline} | {(o.get("title") or "").casefold() for o in T.outline}
    add = [o for o in theirs if (o.get("req") or o.get("idea") or o.get("ideas"))
           and C.outline_label(o).casefold() not in have and (o.get("title") or "").casefold() not in have]
    T.outline.extend(add)
    return len(add)


def _ideas(S, T, ids, files):
    """Our own cards of the idea tray: a card the effort lacks is added under the next number."""
    import setupdoc as SD
    ss, ts = SD.setup_of(S), SD.setup_of(T)
    mine = ts.setdefault("ideas", [])
    same = {(c.get("title"), c.get("note"), c.get("src")) for c in mine}
    n, renamed = 0, {}
    for c in remap(ss.get("ideas") or [], ids, files):
        if (c.get("title"), c.get("note"), c.get("src")) in same:
            continue
        k = int(ts.get("ideas_n") or 0) + 1
        ts["ideas_n"] = k
        renamed[c.get("id")] = f"i{k}"
        mine.append(dict(c, id=f"i{k}")); n += 1
    return n, renamed


def lay_matrix(S, T, files=None, paths=None):
    """Everything of the quick work's matrix laid into the effort's, in memory. Returns plan()'s report with
    "headings" and "ideas" added."""
    import setupdoc as SD
    files, paths = files or {}, paths or {}
    out = plan(S, T, files)
    ids = out["ids"]
    n_ideas, cards = _ideas(S, T, ids, files)
    ids2 = dict(ids); ids2.update({k: v for k, v in cards.items() if k})
    out["headings"] = _outline(S, T, ids2, files)
    theirs = remap({k: v for k, v in SD.setup_of(S).items() if k not in SKIP_SETUP}, ids2, files)
    lay(SD.setup_of(T), theirs)
    out["ideas"] = n_ideas
    have = {r[0] for r in T.sources if r}
    for r in S.sources:
        f = files.get(r[0], r[0]) if r else ""
        if f and f not in have:
            T.sources.append([f, r[1], r[2], paths.get(f) or r[3]]); have.add(f)
    seen = {(h.get("num"), h.get("title"), h.get("file")) for h in T.headings}
    for h in S.headings:
        h2 = dict(h, file=files.get(h.get("file", ""), h.get("file", "")))
        if (h2.get("num"), h2.get("title"), h2.get("file")) not in seen:
            T.headings.append(h2)
    T.log("matrix", f"Quick work moved in from {S.name}: {out['added']} piece{_pl(out['added'])} added, {out['filled']} mark{_pl(out['filled'])} laid on our pieces, "
                    f"{out['kept']} kept as ours")
    T.pending = True
    return out


# ---------------------------------------------------------------- a copy from before
def keep_copy(dst_info, matrix_path, dest_zip):
    """The effort's own data from before the move, in one zip in its backups: its app data (not the backups, the
    page copies or the trash), its list and its matrix. Returns the zip's path, or '' when nothing was written."""
    import workspace as W
    data = W.data_dir_for(dst_info["path"])
    os.makedirs(os.path.dirname(dest_zip), exist_ok=True)
    n = 0
    with zipfile.ZipFile(dest_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for extra in (dst_info["path"], matrix_path):
            if extra and os.path.isfile(extra):
                z.write(extra, os.path.basename(extra)); n += 1
        for d, subs, fs in os.walk(data):
            if os.path.normcase(d) == os.path.normcase(data):
                subs[:] = [s for s in subs if s.lower() not in SKIP_ZIP]
            for f in fs:
                if f == "lock.json":
                    continue
                p = os.path.join(d, f)
                z.write(p, os.path.join("app data", os.path.relpath(p, data))); n += 1
    return dest_zip if n else ""


# ---------------------------------------------------------------- all of it
def carry(registry, target, quick, matrix_path, who=None):
    """The quick work named quick laid into the effort named target, whose matrix is (or will be) at matrix_path. Both
    are closed. Returns {"ok", "why"} or {"ok": True, "documents", "had", "pieces", "review", ...}."""
    import compliance as C
    import effortmerge as EM
    import effortrec as R
    import workspace as W
    dst = registry.get(target) or {}
    if not dst.get("path"):
        return {"ok": False, "why": f"{target} is not on this PC."}
    src = EM.resolve(registry, quick)
    if src is None:
        return {"ok": False, "why": f"{quick} could not be found."}
    ddata = W.data_dir_for(dst["path"])
    sset = W.read_json(os.path.join(src["data"], "settings.json"), {}) or {}
    sp = sset.get("compliance_path") or ""
    S = C.Matrix(sp).load() if sp and os.path.isfile(sp) else None
    out = {"ok": True, "source": src["name"], "review": []}
    out["documents"] = EM.merge_documents(src, dst, who)
    files, ids, paths = doc_maps(src["data"], ddata)
    out["moved_files"] = list(dict.fromkeys(files.values()))        # as the effort names them, to open Shred on
    files = {a: b for a, b in files.items() if a != b}
    out["pieces"] = {"added": 0, "matched": 0, "filled": 0, "kept": 0, "headings": 0, "ideas": 0, "ids": {}}
    if S is not None:
        T = C.Matrix(matrix_path, target).load() if os.path.isfile(matrix_path) else C.Matrix(matrix_path, target)
        fresh = not os.path.isfile(matrix_path)
        out["pieces"] = lay_matrix(S, T, files, paths)
        os.makedirs(os.path.dirname(matrix_path) or ".", exist_ok=True)
        T.save()                                        # a matrix open in Excel stops here: C.Locked, nothing else changed
        if fresh or not (W.read_json(os.path.join(ddata, "settings.json"), {}) or {}).get("compliance_path"):
            d = W.read_json(os.path.join(ddata, "settings.json"), {}) or {}
            d["compliance_path"] = matrix_path
            W.write_json(os.path.join(ddata, "settings.json"), d)
    ids = dict(ids); ids.update(out["pieces"].pop("ids"))
    out["acronyms"] = EM.merge_acronyms(src, dst, target)
    out["review"] += out["acronyms"].pop("review")
    import acrcarry as AC                               # 4.144.2: the Acronyms page's finds and decisions too, not only the
    fm, _ids, fp = doc_maps(src["data"], ddata)         # list (a scan's finds were left behind; the Finder's move lays them)
    out["finds"] = AC.lay_session(src["data"], ddata, fm, fp)
    out["files"] = EM.merge_files(src, dst)
    out["word_files"] = word_files(src["list"], dst["path"], doc_maps(src["data"], ddata)[0])   # 4.106.0: every document's name there
    out["returns"] = lay_returns(src["data"], ddata)
    theirs = remap(W.read_json(os.path.join(src["data"], "record.json"), None) or {}, ids, files)
    theirs = _without_tiles(theirs, ddata)
    out["record"] = EM.merge_record(src, ddata, who, theirs=theirs)
    out["review"] += out["record"].pop("review")
    try:                                                # a document that goes back has its deliverable (docreturn)
        import docreturn as DR
        import docversions as DV
        DR.sync(R.Record(ddata), DV.Library(os.path.join(ddata, "documents")).load())
    except Exception:  # noqa: BLE001  the mark and the Word file are there; the tile is made when the document is next marked
        pass
    marks = remap(sset.get("page_marks") or {}, ids, files)
    if marks:
        d = W.read_json(os.path.join(ddata, "settings.json"), {}) or {}
        mine = d.setdefault("page_marks", {})
        for sid, kinds in marks.items():
            got = mine.setdefault(sid, [])
            got.extend(k for k in kinds if k not in got)
        W.write_json(os.path.join(ddata, "settings.json"), d)
    out["checks"] = lay_checks(sset, ddata)                  # 4.108.0: the Submission Check's volumes and last report
    rec = R.Record(ddata)
    import datetime
    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    rec.data.setdefault("merge_review", []).extend(dict(r, source=src["name"], when=when) for r in out["review"])
    rec.log("effort", f"Moved in from Quick tools ({src['name']}): " + EM.summary(out) + f"; {out['pieces']['added']} piece{_pl(out['pieces']['added'])} added, "
            f"{out['pieces']['filled']} mark{_pl(out['pieces']['filled'])} laid on our pieces, {out['pieces']['kept']} kept as ours", who=who)
    rec.save()
    return out


# ---------------------------------------------------------------- the Submission Check on one file (4.108.0)
def _k(p):
    return os.path.normcase(os.path.abspath(p))


def lay_checks(sset, dst_data):
    """The quick work's Submission Check (its volumes, each volume's PDF and pages that do not count, and the last report;
    sset: its settings) laid into the effort's. A volume the effort has keeps its own PDF and pages; one it lacks is added
    with the quick work's. The last report: with none in the effort, the quick work's; else the quick work's report of each
    volume the effort's has none for joins it, under the earlier of the two times, so it never says it is newer than it is.
    The volumes are Word files by their paths, as in any effort: nothing is copied. Returns how many volumes were added."""
    import workspace as W
    vols = [p for p in (sset.get("submission_volumes") or []) if p]
    last = sset.get("final_last") or None
    if not vols and not last:
        return 0
    st = os.path.join(dst_data, "settings.json")
    d = W.read_json(st, {}) or {}
    have = list(d.get("submission_volumes") or [])
    keys = {_k(p) for p in have}
    add = [p for p in vols if _k(p) not in keys]
    d["submission_volumes"] = have + add
    for key in ("final_pdfs", "final_exclude"):
        mine = dict(d.get(key) or {})
        for p, v in (sset.get(key) or {}).items():
            if not any(_k(p) == _k(q) for q in mine) and v:
                mine[p] = v
        if mine:
            d[key] = mine
    if last:
        ours = d.get("final_last") or None
        if not ours:
            d["final_last"] = last
        else:
            got = {_k(r.get("docx")) for r in ours.get("reports") or [] if r.get("docx")}
            theirs = [r for r in last.get("reports") or [] if r.get("docx") and _k(r["docx"]) not in got
                      and not r.get("lead") and not r.get("whole")]
            if theirs:
                ours = dict(ours, reports=list(ours.get("reports") or []) + theirs,
                            files=dict(last.get("files") or {}, **(ours.get("files") or {})),
                            at=min(x for x in (ours.get("at"), last.get("at")) if x) if (ours.get("at") or last.get("at")) else "")
                d["final_last"] = ours
    W.write_json(st, d)
    return len(add)


# ---------------------------------------------------------------- the Word files made from PDFs (4.106.0)
def lay_returns(src_data, dst_data):
    """How a document goes back to the customer (Redline to return, Form to fill in, File to submit), laid on the
    effort's own document of the same content: a mark it lacks is added, and nothing of its own is changed (a Customer
    document stays one). Returns the effort's ids of the documents that gained a mark."""
    import docversions as DV
    sl = DV.Library(os.path.join(src_data, "documents")).load()
    dl = DV.Library(os.path.join(dst_data, "documents")).load()
    ours = {(v["sha256"], bool(d.get("made_from"))): d["id"] for d in dl.all for v in d["versions"] if v.get("sha256")}
    got = []
    for d in sl.all:
        marks = sl.returns_of(d)
        oid = next((ours[k] for k in ((v.get("sha256"), bool(d.get("made_from"))) for v in d["versions"]) if k in ours), None)
        if not marks or oid is None:
            continue
        have = dl.returns_of(dl.doc(oid))
        if [m for m in marks if m not in have]:
            dl.set_returns(oid, have + [m for m in marks if m not in have])
            got.append(oid)
    return got


def word_files(src_list, dst_list, files=None):
    """The quick work's Redlines folder (the Word files Make a Word file from a PDF made, each with its sidecar, and
    anything else kept there) into the effort's. A file the effort has under that name stays the effort's. files:
    {their document's file name: ours}, so a sidecar names the document as the effort keeps it and Redlining shows it
    prepared. Returns {"copied", "same", "kept"}."""
    import json
    import effortfolders as EF
    import redlinecopy as RC
    from effortmerge import _sha
    n = {"copied": 0, "same": 0, "kept": 0}
    sdir = EF.folder(src_list, "redlines", make=False)
    if not sdir or not os.path.isdir(sdir):
        return n
    ddir = EF.folder(dst_list, "redlines")
    for f in sorted(os.listdir(sdir)):
        sp, tp = os.path.join(sdir, f), os.path.join(ddir, f)
        if f.startswith("~$") or f.endswith(RC.SIDE) or not os.path.isfile(sp):      # a sidecar goes with its Word file
            continue
        if os.path.exists(tp):
            n["same" if _sha(tp) == _sha(sp) else "kept"] += 1
            continue
        shutil.copy2(sp, tp)
        n["copied"] += 1
        side = RC.sidecar(sp)
        if side is not None:
            side["source"] = (files or {}).get(side.get("source"), side.get("source"))
            with open(tp + RC.SIDE, "w", encoding="utf-8") as fh:
                json.dump(side, fh, indent=1, ensure_ascii=False)
    return n


def _without_tiles(theirs, dst_data):
    """Their record without a deliverable that only stands for a document the effort's own list already has one for
    (the same PDF made a Word file of twice): the effort's stays, and nothing is listed to review for it."""
    import docreturn as DR
    import effortrec as R
    rec = R.Record(dst_data)
    rows = theirs.get("deliverables")
    if isinstance(rows, list):
        theirs["deliverables"] = [x for x in rows if not (isinstance(x, dict) and x.get("doc_id") and not x.get("shred_kind")
                                                          and DR.tile_of(rec, x["doc_id"], x.get("returns") or None) is not None)]
    return theirs


def moved_text(quick, target, had, pieces, review=0, holds=""):
    """The notice after a move into an effort that exists: what moved, what the effort already had, what stayed its own."""
    s = f"{quick} moved into {target}" + (f": {holds}." if holds and holds != "nothing yet" else ".")
    if had:
        s += f" {target} already had {'that document' if had == 1 else f'{had} of the documents'}: no second copy."
    k = pieces.get("kept") or 0
    if k:
        s += f" {k} piece{'' if k == 1 else 's'} {target} had already marked kept {'its' if k == 1 else 'their'} mark."
    if review:
        s += f" {review} to review."
    return s
