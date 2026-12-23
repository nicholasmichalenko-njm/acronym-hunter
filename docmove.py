"""A document moved to another effort on this PC (4.181.0, step DC5 of the Acronyms drafts design; Nicholas 2026-12-11
11:17 MT, card P6: "On Documents, finds follow the file"; the acronyms direction page, "Drafts on the Acronyms page, now
that Documents holds them"). The document, its versions with their kept text, its finds with their places, what was
decided about those terms, a draft's readings and which draft was read go with it. The terms it alone put on the list
go when asked. The acronym scan is not run again.

holds(...) only reads. move(...) changes the effort moved to, which must not be open anywhere; the effort moved from is
not changed here: the caller takes the document out of it through its Trash (skqt/docmoveeffort.py), so nothing is
lost. The finds are laid in by the Acronym Finder's carry (acrcarry.lay_session): what the effort moved to has already
decided stays. Rules only (No AI); nothing leaves the PC. No Qt."""
import copy, os, shutil, tempfile

import acrdocpart as P
from counted import s as _pl

VERSION_OWN = ("id", "path", "rel", "erel")                           # what a version has of its own effort
DOC_OWN = ("id", "versions", "folder", "initial", "under")       # under: the document it sits under, by this effort's id


def targets(registry, current=""):
    """The efforts on this PC a document can move to: every effort but the one it is in, and no program."""
    import programs as PG
    out = []
    for n in registry.names():
        info = registry.get(n) or {}
        if n == current or not info.get("path") or not __import__("effort").present(info["path"]):
            continue
        try:
            if PG.is_program(registry, n):
                continue
        except Exception:  # noqa: BLE001
            pass
        out.append(n)
    return out


def part_of(s, ws, lib, d):
    return P.part(s, ws, P.names(lib, d), P.volume(ws, d), d["id"], None, True)


def holds(s, ws, lib, d):
    """{"name", "versions", "finds", "decide", "decided", "readings", "listed"}: what goes with the document."""
    p = part_of(s, ws, lib, d)
    return dict(P.counts(p), name=d.get("name", ""), versions=len(d.get("versions") or []), listed=P.listed_alone(p))


def _n(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def holds_text(h):
    """'2 versions, 14 finds (9 decided), 2 readings of the draft'."""
    bits = [_n(h["versions"], "version")]
    if h["finds"]:
        bits.append(_n(h["finds"], "find") + (f" ({h['decided']} decided)" if h["decided"] else ""))
    if h["readings"]:
        bits.append(_n(h["readings"], "reading") + " of the draft")
    return ", ".join(bits)


def pieces_text(n, source, target):
    """What is said when the document has pieces in the shred: they do not move."""
    if not n:
        return ""
    return (f" Its {_n(n, 'piece')} of the shred {'does' if n == 1 else 'do'} not move: {'it goes' if n == 1 else 'they go'} to "
            f"{source}'s Trash, and {target} shreds the document itself.")


def terms_text(listed):
    """The words beside the tick: the terms only this document put on the list."""
    n = len(listed)
    shown = ", ".join(listed[:3]) + (f" and {n - 3} more" if n > 3 else "")
    return f"Also move the {_n(n, 'term')} only this document put on the list: {shown}"


def _documents(lib, tlib, d, dst):
    """The versions into the effort moved to. Returns (its document, {our version: its version}, {our file: its file},
    {its file: its path}, how many it already had, how many files were not on this PC)."""
    import docintake as DI
    import effortfolders as EF
    cat = d.get("category") or "customer"
    tdoc, ids, files, where, same, missing, made = None, {}, {}, {}, 0, 0, False
    for v in d.get("versions") or []:
        sha = v.get("sha256") or ""
        hit = tlib.find_sha(sha) if sha else None
        if hit is not None:
            td, tv = hit
            same += 1
        else:
            src = lib.path_of(v) or ""
            dest = src or v.get("file", "")
            if src and os.path.isfile(src):
                cd = (dst.get("customer_dir") or EF.folder(dst["path"], "customer")) if cat == "customer" else DI.library_dir(tlib, cat, "")
                os.makedirs(cd, exist_ok=True)
                dest = os.path.join(cd, os.path.basename(src))
                if os.path.exists(dest) and _sha(dest) != sha:
                    dest = DI.free_name(dest, sha)
                if not os.path.exists(dest):
                    shutil.copy2(src, dest)
            else:
                missing += 1
                if not sha:
                    continue
            td, tv = tlib.add(dest, lib.text(v), doc_id=tdoc["id"] if tdoc else None, doc_name=d.get("name", ""), label=v.get("label", ""),
                              sha=sha, when=v.get("added"), who=v.get("who"), dtype=d.get("type", ""), category=cat,
                              tags=list(d.get("tags") or []), role=d.get("role"), save=False)
            for k, val in v.items():
                if k not in VERSION_OWN:               # its label, who added it and when, what it arrived as
                    tv.setdefault(k, copy.deepcopy(val))
            if tdoc is None:
                made = True
        if tdoc is None:
            tdoc = td
            if made:                                       # a new document there: what the person set on it goes too
                for k, val in d.items():
                    if k not in DOC_OWN:
                        td[k] = copy.deepcopy(val)
        ids[v["id"]] = tv["id"]
        if v.get("file") and tv.get("file"):
            files[v["file"]] = tv["file"]
            where[tv["file"]] = tlib.path_of(tv) or ""
    tlib.save()
    return tdoc, ids, files, where, same, missing


def _sha(path):
    import docversions as DV
    return DV.sha256(path)


def _finds(p, ddata, files, where):
    """The part's finds and decisions laid into the effort's kept work, by the Finder's carry."""
    import acrcarry as AC
    import workspace as W
    tmp = tempfile.mkdtemp(prefix="moving-in-", dir=ddata)      # inside the effort's own data: nothing is left elsewhere
    try:
        sess = {"results": p["results"], "last_scan": {"paths": []}}
        for k in P.TERM_KEYS + P.PLACE_KEYS:
            sess[k] = p.get(k) or {}
        W.write_json(os.path.join(tmp, "session.json"), sess)
        W.write_json(os.path.join(tmp, "settings.json"), p.get("settings") or {})
        n = AC.lay_session(tmp, ddata, files, where)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    drafts = {t: d for t, d in p["results"].items() if d.get("from_drafts")}
    if drafts:                                             # a term the effort already had is marked from this draft too
        tw = W.Workspace(ddata)
        sess = tw.load_session() or {}
        for t, d in drafts.items():
            for o in ((sess.get("results") or {}).get(t), (sess.get("manual_items") or {}).get(t)):
                if o is None:
                    continue
                for v in d["from_drafts"]:
                    if v not in (o.get("from_drafts") or []):
                        o["from_drafts"] = list(o.get("from_drafts") or []) + [v]
                    fig = (d.get("from_figures") or {}).get(v)
                    if fig and not (o.get("from_figures") or {}).get(v):
                        o["from_figures"] = dict(o.get("from_figures") or {}, **{v: fig})
        tw.save_session(sess)
    return n


def _readings(p, tws, tdoc, ids):
    """A draft's readings, which draft was read and what was kept on Lists, under the effort's own ids."""
    import acrchecks as AK
    vol = p.get("volume") or ""
    if not vol or tdoc is None:
        return 0
    n = 0
    if p.get("readings"):
        h = AK.history(tws, vol)
        for _i, c in p["readings"]:
            c = dict(c)
            if c.get("version"):
                c["doc"], c["version"] = tdoc["id"], ids.get(c["version"], c["version"])
            if not any((x.get("version") and x.get("version") == c.get("version")) or x.get("at") == c.get("at") for x in h):
                h.append(c); n += 1
        h.sort(key=lambda c: str(c.get("at") or ""))
        AK.set_history(tws, vol, h)
    if p.get("read"):
        got = dict(tws.get(P.READS, {}) or {})
        if tdoc["id"] not in got:
            got[tdoc["id"]] = dict(p["read"], version=ids.get(p["read"].get("version"), p["read"].get("version", "")))
            tws.set(P.READS, got)
    if p.get("acts"):
        got = dict(tws.get(P.ACTS, {}) or {})
        if vol not in got:
            got[vol] = dict(p["acts"], of=ids.get(p["acts"].get("of"), p["acts"].get("of")))
            tws.set(P.ACTS, got)
    return n


def move(registry, target, ws, lib, s, d, source, who=None, terms=True):
    """The document d of the open effort (ws, lib, its acronym session s; known as source) laid into the effort named
    target. Returns {"ok": False, "why"} or {"ok": True, "holds", "listed" (the terms that went onto its list),
    "same", "missing", "review", "finds"}. Nothing of the open effort changes here."""
    import docversions as DV
    import effort as E
    import effortmerge as EM
    import effortrec as R
    import workspace as W
    name = d.get("name", "")
    dst = dict(registry.get(target) or {})
    if target == source or not dst.get("path") or not __import__("effort").present(dst["path"]):
        return {"ok": False, "why": f"{target} is not an effort on this PC, so nothing moved."}
    try:                                                   # held open in Excel: stop before anything changes
        open(__import__("effort").store(dst["path"]), "r+b").close()
    except OSError:
        return {"ok": False, "why": f"{target}'s acronym list is open in Excel. Close it and move again: nothing moved."}
    ddata = W.data_dir_for(dst["path"])
    tws = W.Workspace(ddata, target)
    if not tws.acquire_lock():
        return {"ok": False, "why": f"{target} is open in another window, so nothing moved: {name} is still in {source}."}
    try:
        p = part_of(s, ws, lib, d)
        h = dict(P.counts(p), name=name, versions=len(d.get("versions") or []), listed=P.listed_alone(p))
        tlib = DV.Library(os.path.join(ddata, "documents")).load()
        try:
            import effortlib as EL
            EL.attach(tlib, dst["path"])
        except Exception:  # noqa: BLE001
            pass
        tdoc, ids, files, where, same, missing = _documents(lib, tlib, d, dst)
        if tdoc is None:
            return {"ok": False, "why": f"{name}'s files are not on this PC, so nothing moved."}
        out = {"ok": True, "holds": h, "same": same, "missing": missing, "review": [], "listed": []}
        out["finds"] = _finds(p, ddata, files, where)
        _readings(p, tws, tdoc, ids)
        rows = [dict(s.effort.rows[t], Term=t) for t in h["listed"] if s is not None and s.effort is not None and t in s.effort.rows] if terms else []
        if rows:
            T = E.EffortList(dst["path"], target).load()
            n = EM.merge_rows(T, rows, source)
            out["review"] = n.pop("review")
            if n["added"] or n["filled"] or out["review"]:
                T.pending = True
                T.save()
            out["listed"] = [r["Term"] for r in rows]
        rec = R.Record(ddata)
        if out["review"]:
            import datetime
            when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            rec.data.setdefault("merge_review", []).extend(dict(r, source=source, when=when) for r in out["review"])
        rec.log("effort", f"{name} moved in from {source}: {holds_text(h)}; {out['finds']['added']} find{_pl(out['finds']['added'])} added, "
                f"{len(out['listed'])} term{_pl(len(out['listed']))} onto the list", who=who)
        rec.save()
        return out
    except E.ListLocked:
        return {"ok": False, "why": f"{target}'s acronym list is open in Excel. Close it and move again."}
    finally:
        tws.release_lock()


def drop_listed(s, listed):
    """The terms that went with the document leave the open effort's list, and its finds when no place is left."""
    if getattr(s, "doc", None) is not None:              # 4.295.0: a program document's list stays with it, for Put back
        return 0
    listed = [t for t in listed if s is not None and s.effort is not None and t in s.effort.rows]
    if not listed:
        return 0
    s.list_remove(listed)
    for t in listed:
        d = s.results.get(t)
        if d is not None and not d.get("locations"):
            del s.results[t]
            s.manual_items.pop(t, None)
    s.save()
    return len(listed)


def moved_text(name, target, out):
    """The notice after a move, one short line; and the rest for the status line."""
    more = ""
    if out.get("same"):
        more += f"{target} already had {'that file' if out['same'] == 1 else str(out['same']) + ' of its files'}: no second copy. "
    if out.get("review"):
        n = len(out["review"])
        more += f"{_n(n, 'term')} had another meaning in {target}: its own kept, {n} to review. "
    if out.get("missing"):
        more += f"{_n(out['missing'], 'file')} could not be found on this PC, so only the record moved. "
    return f"Moved {name} to {target}: {holds_text(out['holds'])}. It is in this effort's Trash until emptied.", more.strip()
