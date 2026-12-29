"""What the App lines of "Complete means" hold now (4.299.0, BD-B): the counts behind donelist.py, read from the effort's own
files each time a page opens, and what a by-eye tick is given on (basis), so a tick says look again when that changed.
A part that cannot be read, or that has nothing in it yet, is left out: it is not done, and never counted as done.

facts(job, ws, effort_path, M, L) -> {line: {"left", "total", "detail", "wait", "none", "parts"}, "basis": {}, "label": ""}
    for documents, shred, matrix, setup, acronyms, graphics, redline and submit; Technical edit and Formatting are
    read from the work record, where Copy Review and Audit write them (by_draft adds the page limit)
    L: the effort's acronym list when it is open already (reading a long one from its workbook takes half a second)
shred_pieces(ws, M) -> {document id: (decided, total)}; shredded(...), mark_shredded(...): one tick says a document is read (4.325.0)
exported(rec, ws, effort_path, who, L), decided(rec, n, total, who, by): what the Acronyms pages tell the record
Rules only (No AI); no Qt; nothing leaves the PC."""
import hashlib, json, os

import donelist as DL


def _sig(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def _n(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def facts(job, ws, effort_path="", M=None, L=None):
    fn = _JOBS.get(job) if job != "acronyms" else lambda *a: _acronyms(*a, L=L)
    if ws is None or fn is None:
        return {}
    try:
        return fn(ws, effort_path, M)
    except Exception:  # noqa: BLE001  not known is not done
        import diag
        diag.swallowed()
        return {}


def _lib(ws):
    import draftvols as DV
    lib = DV._library(ws)                                # with the effort's own folder, so a file is found where it is kept
    if lib is None:
        raise OSError("the effort's Documents could not be read")
    return lib


def customer_rows(ws):
    """What the customer requires, as Shred holds it."""
    import subreq as SR
    return SR.Register(_lib(ws)).rows()


# ------------------------------------------------------------------ the customer's side
def _documents(ws, effort_path, M):
    import navsteps as NS
    lib = _lib(ws)
    docs = [d for d in lib.all if d.get("versions")]
    if not docs:
        return {}
    unsure = {d["id"] for d in lib.undecided()}
    left = sum(1 for d in docs if d["id"] in unsure)
    changes = NS.changes_left(ws)
    more = sum(len(d["versions"]) - 1 for d in lib.docs)
    return {"typed": {"left": left, "total": len(docs)},
            "changes": {"left": changes, "detail": f"{_n(changes, 'change')} left" if changes else "Done"} if more else {"none": "No new versions"},   # 4.313.0 (G11)
            "basis": {"sent": _sig(sorted(v["id"] for d in docs if d in lib.docs for v in d["versions"]))}}


def _shred_docs(ws):
    import toollists as TL
    lib, mine = _lib(ws), TL.on(ws, "shred")
    return [d for d in lib.all if d["id"] in mine and d.get("versions")]


def shred_pieces(ws, M):
    """{document id: (its pieces decided, its pieces)}, or None when the matrix is not open. A piece a new version changed
    stays under the old file until Changes decides it, so a document's versions count together, as Shred's total does."""
    if M is None:
        return None
    import compliance as C
    per = {d["file"]: (d["decided"], d["total"]) for d in C.progress(M.items)["files"]}
    out = {}
    for d in _shred_docs(ws):
        got = [per[f] for f in {v.get("file") for v in d["versions"]} if f in per]
        out[d["id"]] = (sum(a for a, _t in got), sum(t for _a, t in got))
    return out


MARKED = "assign_reviewed"                                # workspace key: {file: when}, Shred's own check box (2.96.0)


def shredded(rec, ws, file, on, who=None):
    """Shred's check box on a document: the same tick as "Each document is read to the end"."""
    d = next((d for d in _shred_docs(ws) if d["versions"][-1].get("file") == file), None)
    return DL.tick(rec, "shred", "read", on, None, d["versions"][-1]["id"], who, part=d["id"]) if d else False


def mark_shredded(ws, doc_id, on):
    """... and the other way: the line's tick sets Shred's check box."""
    import datetime
    d = next((d for d in _shred_docs(ws) if d["id"] == doc_id), None)
    if d is None:
        return False
    file, got = d["versions"][-1].get("file"), dict(ws.get(MARKED) or {})
    if on:
        got[file] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    else:
        got.pop(file, None)
    ws.set(MARKED, got)
    return True


def _shred(ws, effort_path, M):
    import custqa as Q
    import effortrec as R
    import reshred as RS
    docs, marked = _shred_docs(ws), ws.get(MARKED) or {}
    if not docs:
        return {}
    queue = RS.Queue(ws.root).load()
    back = queue.open_items()
    rec = R.Record(ws.root)
    qs = Q.items(rec)
    new, wait = len(Q.unsent(rec)), len(Q.waiting(rec))   # 4.320.0 (QA-1, call i): one with the customer waits on others
    came = len(__import__("qaanswers").to_review(rec))     # 4.321.0 (QA-2): an answer nobody reviewed is ours to do
    # 4.313.0 (G11): a line with nothing to do is not counted, so Shred is not 2 of 3 done before it is opened
    return {"resolved": {"left": len(back), "detail": f"{len(back)} left" if back else "None left", "begun": True} if queue.items else {"none": "No amendment changed a marked piece"},
            "questions": {"left": new + came, "wait": wait, "detail": ", ".join(x for x in (f"{new} to send" if new else "", f"{_n(came, 'answer')} to review" if came else "", f"{wait} with the customer" if wait else "") if x) or "None open", "begun": True} if qs or came else {"none": "No question asked"},
            "read": {"parts": [{"key": d["id"], "name": d["name"], "basis": d["versions"][-1]["id"],
                                "marked": marked.get(d["versions"][-1].get("file")) or ""} for d in docs]}}


# ------------------------------------------------------------------ the response's structure
def _filled(M):
    """{section label: it, or a section under it, holds a piece}"""
    import setupdoc as SD
    held = {lab for it in SD.all_items(M) for lab in SD.item_sections(M, it)} & set(SD.labels(M))
    up = {p for lab in held for p in SD._parents(M, lab)}
    return {lab: lab in held or lab in up for lab in SD.labels(M)}


def _matrix(ws, effort_path, M):
    import setupdoc as SD
    if M is None:
        return {}
    out = {}
    keeps = [it for it in M.items if it.get("decision") == "Keep"]
    if keeps:
        out["placed"] = {"left": sum(1 for it in keeps if not it.get("map")), "total": len(keeps)}
    if getattr(M, "outline", None):
        full = _filled(M)
        if keeps:
            out["empty"] = {"left": sum(1 for x in full.values() if not x), "total": len(full)}
        out["leads"] = {"left": sum(1 for lab in full if not SD.section_people(M, lab)["lead"]), "total": len(full)}
    if keeps:
        out["basis"] = {"sense": _sig([[it["id"], sorted(SD.item_sections(M, it))] for it in keeps])}
    return out


def _setup(ws, effort_path, M):
    import navsteps as NS
    import setupdoc as SD
    if M is None or not getattr(M, "outline", None):
        return {}
    if not NS.made(M):
        return {"made": {"left": 1, "detail": "Not made yet"}, "fresh": {"left": 1, "detail": "Not made yet"}}
    last = (SD.setup_of(M).get("exports") or [None])[-1]
    same = last is not None and list(last.get("blocks") or {}) == SD.labels(M)
    return {"made": {"left": 0, "detail": "Made"},
            "fresh": {"left": 0 if same else 1, "detail": "Same outline" if same else "The outline changed" if last else "Make it again"}}


# ------------------------------------------------------------------ acronyms
def _list_rows(effort_path, L=None):
    import programdocs as PD
    if L is None and effort_path:
        L = PD.merged(effort_path)
    return [r for r in (L.rows.values() if L is not None else ()) if (r.get("Status") or "In the list") != "Not a term"]


def _list_sig(rows):
    return _sig(sorted([str(r.get("Term") or ""), str(r.get("Definition") or "").strip()] for r in rows))


def _first_use_files(effort_path):
    """{volume: the draft's file its first use was last checked on}"""
    import firstusefix as FX
    kept = FX._read(FX.path(effort_path)).get("volumes", {}) if effort_path else {}
    return {v: (e or {}).get("draft") for v, e in kept.items()}


def _readings(ws, effort_path, drafts, newest):
    """({volume: (this draft is scanned, its first use is checked)}, {volume: its first uses, None: never checked})"""
    import acrchecks as AK
    import firstusefix as FX
    kept, reads, vols = FX._read(FX.path(effort_path)).get("volumes", {}) if effort_path else {}, {}, {}
    for r in drafts:
        v, h, base = newest.get(r.get("doc")) or {}, AK.history(ws, r["volume"]), os.path.basename(r["file"])
        e = kept.get(r["volume"]) or None
        reads[r["volume"]] = (any(c.get("version") == v.get("id") if c.get("version") else c.get("file") == base for c in h[-1:]),
                              bool(e) and e.get("draft") == base)
        vols[r["volume"]] = None if e is None else ([f for f in e.get("findings") or [] if f.get("kind") in FX.KINDS]
                                                    + [{"kind": "undone"}] * undone(effort_path, r["volume"], base))
    return reads, vols


def _unanswered(finds):
    return None if finds is None else (sum(1 for f in finds if not f.get("answer")), len(finds))


def undone(effort_path, volume, draft):
    """4.315.0 (BD-E): choices made on purpose that this draft undid and nobody answered yet (on_purpose.json)."""
    import json
    import onpurpose as ONP
    try:
        with open(ONP.shared_path(effort_path), encoding="utf-8") as f:
            e = (json.load(f).get("volumes") or {}).get(volume or "") or {}
        return int(e.get("undone") or 0) if e.get("draft") == draft else 0
    except (OSError, ValueError, TypeError, AttributeError):
        return 0


def draft_acronyms(ws, effort_path, M, drafts):
    """What each draft's acronyms hold (4.302.0, BD-C), for the board: {volume: {"scanned", "decided", "firstuse": (left,
    total) or None when not known, "was": the earlier draft scanned, when this one is not or was not the first, "last" (4.329.0):
    the same three for that earlier draft while this one is not scanned, else None}}."""
    import acrchecks as AK
    import draftvols as DV
    out = {}
    try:
        lib = _lib(ws)
        labels = {v["id"]: v.get("label") or v.get("file") or "" for d in lib.all for v in d.get("versions") or []}
        reads, vols = _readings(ws, effort_path, drafts, {d["id"]: d["versions"][-1] for d in lib.all if d.get("versions")})
        e = ((__import__("workrecord").Record(ws).job("acronyms", DL.EFFORT) or {}).get("lines") or {}).get("decided") or {}
        by, first = e.get("docs") or {}, _first_use_files(effort_path)
        for r in drafts:
            ok, fresh = reads[r["volume"]]
            h = AK.history(ws, r["volume"])
            was = h[-1] if h and not ok else h[-2] if len(h) > 1 else None
            n = by.get(f"{DV.FROM}: {r['volume']}") or by.get(os.path.basename(r["file"])) or (by.get(was.get("file")) if was and not ok else None)
            decided = tuple(n) if n else (0, 0) if by or e.get("left") == 0 else None
            fs = vols[r["volume"]] if fresh else None
            old = [f for f in vols[r["volume"]] or [] if f.get("kind") != "undone"] if was and not ok and first.get(r["volume"]) == was.get("file") else None   # an undone choice is the new draft's
            out[r["volume"]] = {"scanned": (0 if ok else 1, 1), "was": (labels.get(was.get("version")) or was.get("file") or "an earlier draft") if was else "",
                                "decided": decided if ok else None, "firstuse": _unanswered(fs),
                                "last": {"scanned": (0, 1), "decided": decided, "firstuse": _unanswered(old)} if was and not ok else None}
    except Exception:  # noqa: BLE001  not known is not done
        import diag
        diag.swallowed()
    return out


def _acronyms(ws, effort_path, M, L=None):
    import acrreview as AR
    import draftvols as DV
    lib = _lib(ws)
    newest = {d["id"]: d["versions"][-1] for d in lib.all if d.get("versions")}
    every = DV.drafts(ws, M)
    drafts = [r for r in every if r.get("file")]
    out, rec = {}, __import__("workrecord").Record(ws)
    if drafts:
        reads, vols = _readings(ws, effort_path, drafts, newest)
        left = sum(1 for r in drafts if not reads[r["volume"]][0])
        label = (newest.get(drafts[0].get("doc")) or {}).get("label", "") if len(drafts) == 1 else ""
        out["label"] = label
        out["scanned"] = {"left": left, "total": len(drafts), "detail": f"{_n(left, 'draft')} to scan" if left else label or f"{len(drafts)} of {len(drafts)}"}
        if any(v is not None for v in vols.values()):
            got = [vols[r["volume"]] for r in drafts if reads[r["volume"]][1]]
            finds = [f for fs in got for f in fs]
            old, still = len(drafts) - len(got), sum(1 for f in finds if not f.get("answer"))
            out["firstuse"] = {"left": still + old, "total": len(finds) + old,
                               "detail": f"{_n(old, 'draft')} to check" if old else f"{still} left" if still else f"{len(finds)} of {len(finds)}"}
    elif any(r.get("deck") for r in every) and all(r.get("deck") for r in every):     # 4.371.0: every draft is a deck
        out["scanned"] = out["firstuse"] = {"none": "The drafts are PowerPoint decks"}
    else:
        out["scanned"] = {"left": 1, "detail": "No draft yet"}
    was = ((rec.job("acronyms", DL.EFFORT) or {}).get("lines") or {}).get("exported") or {}
    rows = _list_rows(effort_path, L)
    if rows:
        marked = set(AR.marked(ws))
        none = [r for r in rows if not str(r.get("Definition") or "").strip()]
        mine = sum(1 for r in none if r.get("Term") not in marked)
        wait = sum(1 for r in rows if r.get("Term") in marked)
        out["meaning"] = {"left": mine, "total": len(rows), "wait": wait}
        if wait:
            out["meaning"]["detail"] = (f"{mine} left, " if mine else "") + f"{wait} with their authors"
        ok = was.get("sig") == _list_sig(rows)
        out["exported"] = {"left": 0 if ok else 1, "detail": (DL.day(was.get("at")) or "Done") if ok else "Changed since" if was.get("sig") else "Not yet"}
    return out


def exported(rec, ws, effort_path, who=None, L=None):
    """The acronym list was exported as it is now."""
    return rec.note("acronyms", DL.EFFORT, {"exported": {"left": 0, "sig": _list_sig(_list_rows(effort_path, L))}}, who=who)


def decided(rec, left, total, who=None, by=None):
    """Decide's count, kept so it is known before the page is opened again. Written only when it changed. by (4.302.0):
    {a document's name on Decide: [left, total]}, for the board's row of each draft."""
    e = ((rec.job("acronyms", DL.EFFORT) or {}).get("lines") or {}).get("decided") or {}
    if (e.get("left"), e.get("total")) == (left, total) and (by is None or e.get("docs") == by):
        return False
    by = e.get("docs") if by is None else by
    return rec.note("acronyms", DL.EFFORT, {"decided": {"left": left, "total": total, **({"docs": by} if by else {})}}, who=who)


# ------------------------------------------------------------------ graphics, redlines, submission
def _graphics(ws, effort_path, M):
    import grjoin as J
    import grmodel as G
    import grstore as GS
    folder = ws.p("graphics_review")
    if not os.path.isdir(folder):                        # looking makes no review
        return {}
    st = GS.Store(folder)
    if not st.efforts():
        return {}
    pics = [p for p in G.live_pictures(st.load(st.current())) if G.newest(p)]
    if not pics:
        return {}
    n = sum(J.open_in(p) for p in pics)
    ok = sum(1 for p in pics if G.strictest(G.newest(p)) in (G.APPROVED_AS_IS, G.WITH_CHANGES))
    return {"threads": {"left": n, "detail": f"{n} open" if n else "None open"}, "approved": {"left": len(pics) - ok, "total": len(pics)}}


def _redline(ws, effort_path, M):
    import effortfolders as EF
    import redlinecopy as RC
    import redlineprep as RP
    import toollists as TL
    rows = RP.rows_of(_lib(ws), TL.on(ws, "redline"))
    if not rows:
        return {k: {"none": "Nothing to redline"} for k in ("prepared", "agreed")}
    folder, copies, bad = EF.folder(effort_path, "redlines", make=False) if effort_path else "", [], 0
    for _id, _name, p, kind in rows:
        c = RP.state(folder, p)["copy"] if p and kind != "file" and os.path.isdir(folder) else ""
        side = (RC.sidecar(c) or {}) if c else {}
        ok = bool(c) and (kind == "excel" or side.get("layout") == "word" or (side.get("checked") or {}).get("left") == 0)   # a Word file's working copy holds every word; an Excel file is redlined from itself (4.354.0)
        bad += not ok
        copies.append(os.path.basename(c))
    return {"prepared": {"left": bad, "total": len(rows)}, "basis": {"agreed": _sig(sorted(copies))}}


def _mtimes(paths):
    return {os.path.basename(p): int(os.path.getmtime(p)) if os.path.isfile(p) else 0 for p in paths if p}


def _submit(ws, effort_path, M):
    import deliverables as DEL
    import effortrec as R
    import finalcheck as FC
    out, last, items = {}, ws.get("final_last") or None, DEL.items(R.Record(ws.root))
    pdfs = (ws.get("final_pdfs", {}) or {}).values()
    if last:
        fails, moved = sum((r.get("counts") or {}).get(FC.FAIL, 0) for r in last.get("reports") or []), len(FC.changed(last))
        out["check"] = {"left": fails + moved, "detail": _n(fails, "fail") if fails else "A file changed since" if moved else "No fails"}
    else:
        out["check"] = {"left": 1, "detail": "Not run yet"}
    if items:
        out["deliverables"] = {"left": sum(1 for d in items if d.get("status") not in ("Final", "Submitted")), "total": len(items)}
    out["basis"] = {"looked": _sig(_mtimes(pdfs))}
    return out


def by_draft(job, ws, rec, place, path, rows):
    """What Formatting's lines need besides the record: the page limit, and whether the customer has format rules (and
    the same ones as when Audit checked)."""
    if job != "formatting":
        return {}
    import formatlines as FL
    out, want = {"pages": FL.pages(ws, path, rows)}, FL.rules_of(rows)
    was = ((rec.job(job, place) or {}).get("lines") or {}).get("customer")
    if not want:
        out["customer"] = {"none": "No customer rule"}
    elif was and was.get("rules") != _sig(sorted(map(repr, want.items()))):
        out["customer"] = {"left": 1, "detail": "The customer's rules changed, audit again"}
    old = None if rec.job(job, place) else rec.earlier(job, place)
    if old:                                              # 4.329.0: where the last draft stood, by its own record and count
        out["last"] = last = {} if old.get("complete") else {"pages": FL.pages(ws, _version_path(ws, place["doc"], old), rows)}
        if old.get("complete"):                          # it was all done: a rule or limit that came later takes nothing back
            last.update({k: {"none": "Not asked for then"} for k in ("pages", "customer") if k not in (old.get("lines") or {})})
        elif not want:
            last["customer"] = {"none": "No customer rule"}
    return out


def _version_path(ws, doc, entry):
    """The file of an earlier draft in the record; its name when it is no longer on Documents."""
    import draftvols as DV
    lib = DV._library(ws)
    v = next((v for d in (lib.all if lib is not None else ()) if d["id"] == doc for v in d["versions"] if v["id"] == entry["draft"]), None)
    return (lib.path_of(v) if v else "") or entry.get("file") or ""


def audited(rec, place, chk, broken, rows, who=None):
    """An Audit of one draft, on Formatting's lines. broken: formatlines.customer's list, None when no rule applies or it
    could not be checked. Copy Review's cross-references keep their own answers."""
    import formatlines as FL
    lines = FL.lines(chk)
    if "accepted" in (((rec.job("formatting", place) or {}).get("lines") or {}).get("xrefs") or {}):
        lines.pop("xrefs", None)
    if broken is not None:
        lines["customer"] = {"left": len(broken), "says": [b["says"] for b in broken], "rules": _sig(sorted(map(repr, FL.rules_of(rows).items())))}
    return rec.note("formatting", place, lines, who=who) if lines else False


_JOBS = {"documents": _documents, "shred": _shred, "matrix": _matrix, "setup": _setup, "acronyms": _acronyms,
         "graphics": _graphics, "redline": _redline, "submit": _submit}
