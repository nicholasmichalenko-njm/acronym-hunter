"""A document moved to another effort on this PC (4.181.0, step DC5 of the Acronyms drafts design; Nicholas 2026-12-11
11:17 MT, card P6: "On Documents, finds follow the file"; the acronyms direction page, "Drafts on the Acronyms page, now
that Documents holds them"). The document, its versions with their kept text, its finds with their places, what was
decided about those terms, a draft's readings and which draft was read go with it. The terms it alone put on the list
go when asked. The acronym scan is not run again.

holds(...) only reads. move(...) changes the effort moved to, which must not be open anywhere; the effort moved from is
not changed here: the caller takes the document out of it through its Trash (skqt/movedoc.py), so nothing is
lost. 4.338.0 (step AD-2 of claude/stationkeeper-documents-hub-direction.md; Nicholas 2026-12-23: "I can't seem to change a
uploaded doc to either another effort or program after it's been uploaded"): a program is a place too, both ways. The
file goes to the folder picked, or to a program's Program Documents; there the finds, decisions and terms go into the
document's own list (programdocs). Between an effort and a program the document takes the type picked, since their
lists differ. The finds are laid in by the Acronym Finder's carry (acrcarry.lay_session): what the effort moved to has already
decided stays. Rules only (No AI); nothing leaves the PC. No Qt."""
import copy, os, shutil

import acrdocpart as P
from counted import s as _pl

VERSION_OWN = ("id", "path", "rel", "erel")                           # what a version has of its own effort
DOC_OWN = ("id", "versions", "folder", "initial", "under")       # under: the document it sits under, by this effort's id


def _homes(registry, current, program):
    import programs as PG
    out = []
    for n in registry.names():
        info = registry.get(n) or {}
        if n == current or not info.get("path") or not __import__("effort").present(info["path"]):
            continue
        try:
            is_one = PG.is_program(registry, n)
        except Exception:  # noqa: BLE001
            is_one = False
        if is_one == program:
            out.append(n)
    return out


def targets(registry, current=""):
    """The efforts on this PC a document can move to: every effort but the one it is in, and no program."""
    return _homes(registry, current, False)


def programs(registry, current=""):
    """The programs on this PC it can move to (4.338.0)."""
    return _homes(registry, current, True)


def kept_type(lib, d, side):
    """The document's type as the other side ("effort" or "program") names it, when it has one of the same name; else ""."""
    import owntypes as OT
    import typemarks as T
    there = {n.casefold(): k for k, n in (list(T.TYPES) if side == "effort" else []) + [(T.own(n), n) for n in OT.names(side)]}
    return next((there[n.casefold()] for n in T.names(lib, d) if n.casefold() in there), "")


def _own_session(s, d):
    """A program's document has a session of its own (programdocs); s is it, not another document's."""
    doc = getattr(s, "doc", None)
    return doc is not None and d["id"] in doc["ids"]


def part_of(s, ws, lib, d):
    import programdocs as PD
    if not PD.holds(ws):
        return P.part(s, ws, P.names(lib, d), P.volume(ws, d), d["id"], None, True)
    mine = s if _own_session(s, d) else None               # in a program its finds and readings go by the document's name
    return P.part(mine, mine.ws if mine is not None else ws, P.names(lib, d), d.get("name") or "", d["id"], None, True)


def listed_of(s, ws, p, d):
    """The terms that can go onto the other list: the ones only this document put on the effort's; in a program, its own list."""
    import effort as E
    import programdocs as PD
    if not PD.holds(ws):
        return P.listed_alone(p)
    if not _own_session(s, d) or s.effort is None:
        return []
    return sorted(t for t, r in s.effort.rows.items() if r.get("Status") != E.NOT)


def holds(s, ws, lib, d):
    """{"name", "versions", "finds", "decide", "decided", "readings", "listed"}: what goes with the document."""
    p = part_of(s, ws, lib, d)
    return dict(P.counts(p), name=d.get("name", ""), versions=len(d.get("versions") or []),
                listed=listed_of(s, ws, p, d))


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


def terms_text(listed, program=False):
    """The words beside the tick: the terms only this document put on the list (program: the ones on its own list)."""
    n = len(listed)
    shown = ", ".join(listed[:3]) + (f" and {n - 3} more" if n > 3 else "")
    return f"Also move the {_n(n, 'term')} " + ("on its list" if program else "only this document put on the list") + f": {shown}"


def _free(tlib, name):
    """In a program two documents of one name read as one, so the one that comes in takes a name of its own."""
    have = {str(x.get("name") or "").casefold() for x in tlib.all}
    out, i = name, 2
    while out.casefold() in have:
        out = f"{name} ({i})"; i += 1
    return out


def _fit(tlib, td, kind, program, place):
    """A new document that came from the other side takes the type picked there and the marks that type keeps (as Add
    Documents gives them); nothing of the type it had stays."""
    import docfolders as F
    import docversions as DV
    import typemarks as T
    for k in ("draft", "volume", "returns", "package", "made_from", *T.WERE):
        td.pop(k, None)
    td.pop("own_type", None)
    td["category"] = "ours"
    td["role_by"] = dict(td.get("role_by") or {}, suggested=False)
    if program:
        T.set_own(tlib, td["id"], T.name(kind), save=False)
        return
    td["role"] = {"customer": "matrix", "": "not_needed"}.get(kind, "reference")
    if kind == "customer":
        td["category"] = "customer"
        td["type"] = DV.guess_type(((td.get("versions") or [{}])[-1]).get("file") or td.get("name", ""))
        td["initial"] = tlib.suggest_initial(td["type"])
    elif kind == "draft":
        td["draft"] = True
        __import__("versionlabel").draft_labels(td)
    elif any(place == c or place.startswith(c + "/") for c in F.role_places(tlib, ("customer",))):
        td["category"] = "bidders"
    if kind in T.RETURNS:
        td["returns"] = [kind]
    elif T.is_own(kind):
        td["own_type"] = T.name(kind)


def _retie(p, new, file):
    """The part's finds and readings go by the draft's name where it goes (new); no draft there: by its file."""
    import draftrename as DRN
    import draftvols as DVL
    old = p.get("volume") or ""
    if not old or old == new:
        return
    if new:
        DRN.finds(p["results"], p["manual_items"], old, new)
    else:
        start = f"{DVL.FROM}: {old}"
        for x in list(p["results"].values()) + list(p["manual_items"].values()):
            if not isinstance(x, dict):
                continue
            if isinstance(x.get("locations"), list):
                x["locations"] = list(dict.fromkeys(
                    file + (f" ({loc[len(start + DVL.SEP):]})" if loc.startswith(start + DVL.SEP) else "")
                    if DVL._this_volume(loc, old) else loc for loc in map(str, x["locations"])))
            for k in ("from_drafts", "from_figures", "draft_uses"):
                x.pop(k, None)
    p["volume"] = new


def _documents(lib, tlib, d, dst, place=None, kind=None, program=False):
    """The versions into the effort moved to. Returns (its document, {our version: its version}, {our file: its file},
    {its file: its path}, how many it already had, how many files were not on this PC). place: the folder its files go to
    (a program has one, Program Documents); kind: its type there, when it comes from the other side."""
    import docfolders as F
    import docintake as DI
    import effortfolders as EF
    cat = "ours" if program else d.get("category") or "customer"
    if program:                                            # its own folders only: Program Documents, or one in it
        import programs as PG
        place = place if place and place.startswith(PG.DOCS + "/") and place in F.places(tlib) else PG.DOCS
    into = (F.path(tlib, place) if place != PG.DOCS else dst.get("customer_dir")) if program else F.path(tlib, place) if place is not None else ""
    name = _free(tlib, d.get("name", "")) if program else d.get("name", "")
    tdoc, ids, files, where, same, missing, made = None, {}, {}, {}, 0, 0, False
    for v in d.get("versions") or []:
        sha = v.get("sha256") or ""
        hit = tlib.find_sha(sha) if sha else None
        mine = bool(d.get("made_from"))                    # 4.377.0: the customer's file and our copy of it stay two documents
        if hit is not None and bool(hit[0].get("made_from")) != mine:
            hit = next(((x, y) for x in tlib.all if bool(x.get("made_from")) == mine for y in x["versions"] if y.get("sha256") == sha), None)
        if hit is not None:
            td, tv = hit
            same += 1
        else:
            src = lib.path_of(v) or ""
            dest = src or v.get("file", "")
            if src and os.path.isfile(src):
                cd = into or (dst.get("customer_dir") or EF.folder(dst["path"], "customer") if cat == "customer" else DI.library_dir(tlib, cat, ""))
                os.makedirs(cd, exist_ok=True)
                dest = os.path.join(cd, os.path.basename(src))
                if mine and os.path.exists(dest):
                    dest = __import__("ourcopy")._free(cd, os.path.basename(src), cd)
                elif os.path.exists(dest) and _sha(dest) != sha:
                    dest = DI.free_name(dest, sha)
                if not os.path.exists(dest):
                    shutil.copy2(src, dest)
            else:
                missing += 1
                if not sha:
                    continue
            td, tv = tlib.add(dest, lib.text(v), doc_id=tdoc["id"] if tdoc else None, doc_name=name, label=v.get("label", ""),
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
                td["name"], td["category"] = name, cat
        ids[v["id"]] = tv["id"]
        if v.get("file") and tv.get("file"):
            files[v["file"]] = tv["file"]
            where[tv["file"]] = tlib.path_of(tv) or ""
    if made and kind is not None:
        _fit(tlib, tdoc, kind, program, place or "")
    tlib.save()
    return tdoc, ids, files, where, same, missing


def _has_type(tlib, td, kind):
    import typemarks as T
    return kind in T.of(tlib, td) or T.name(kind).casefold() in {n.casefold() for n in T.names(tlib, td)}


def _sha(path):
    import docversions as DV
    return DV.sha256(path)


def _finds(p, ddata, files, where, pics_to=None, tw=None):
    """The part's finds and decisions laid into the effort's kept work, by the Finder's carry (tw, pics_to: a program
    document's own workspace, whose folder ddata is, and where the program keeps its pictures' readings)."""
    import acrcarry as AC
    import workspace as W
    tmp = W.temp_folder(ddata, "moving-in-")      # inside the effort's own data: nothing is left elsewhere
    try:
        sess = {"results": p["results"], "last_scan": {"paths": []}}
        for k in P.TERM_KEYS + P.PLACE_KEYS:
            sess[k] = p.get(k) or {}
        W.write_json(os.path.join(tmp, "session.json"), sess)
        W.write_json(os.path.join(tmp, "settings.json"), p.get("settings") or {})
        n = AC.lay_session(tmp, ddata, files, where, pics_to=pics_to)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    drafts = {t: d for t, d in p["results"].items() if d.get("from_drafts")}
    if drafts:                                             # a term the effort already had is marked from this draft too
        tw = tw or W.Workspace(ddata)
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


def move(registry, target, ws, lib, s, d, source, who=None, terms=True, place=None, kind=None):
    """The document d of the open effort (ws, lib, its acronym session s; known as source) laid into the effort named
    target. Returns {"ok": False, "why"} or {"ok": True, "holds", "listed" (the terms that went onto its list),
    "same", "missing", "review", "finds"}. Nothing of the open effort changes here. place: the folder of an effort's it goes
    to (None: as its category always did); kind: its type there, when one of the two is a program (None: the type it has, when
    the other side has it too)."""
    import programdocs as PD
    import docversions as DV
    import effort as E
    import effortmerge as EM
    import effortrec as R
    import workspace as W
    name = d.get("name", "")
    dst = dict(registry.get(target) or {})
    if target == source or not dst.get("path") or not __import__("effort").present(dst["path"]):
        return {"ok": False, "why": f"{target} is not on this PC, so nothing moved."}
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
        h = dict(P.counts(p), name=name, versions=len(d.get("versions") or []), listed=listed_of(s, ws, p, d))
        program = PD.holds(tws)
        if program == PD.holds(ws):
            kind = None
        elif kind is None:
            kind = kept_type(lib, d, "program" if program else "effort")
        tlib = DV.Library(os.path.join(ddata, "documents")).load()
        try:
            import effortlib as EL
            EL.attach(tlib, dst["path"])
        except Exception:  # noqa: BLE001
            pass
        before = {x["id"] for x in tlib.all}
        tdoc, ids, files, where, same, missing = _documents(lib, tlib, d, dst, place, kind, program)
        if tdoc is None:
            return {"ok": False, "why": f"{name}'s files are not on this PC, so nothing moved."}
        out = {"ok": True, "doc": (tdoc["id"], ids), "holds": h, "same": same, "missing": missing, "review": [], "listed": [],
               "type_kept": bool(kind) and tdoc["id"] in before and not _has_type(tlib, tdoc, kind)}
        own, lst, lname = None, dst["path"], target
        if program or kind is not None:
            _retie(p, tdoc.get("name", "") if program else P.volume(tws, tdoc), (P.names(tlib, tdoc) or [""])[-1])
        if program:                                        # the document's own finds and list, made when it had none
            own = PD.open_session(tws, (dst["path"], target), registry, {}, tdoc["id"])
            own.save(); own.flush()
            lst, lname = own.effort.path, tdoc.get("name", "")
        out["finds"] = _finds(p, own.ws.doc_root, files, where, tws.root, own.ws) if own is not None else _finds(p, ddata, files, where)
        _readings(p, tws, tdoc, ids)
        rows = [dict(s.effort.rows[t], Term=t) for t in h["listed"] if s is not None and s.effort is not None and t in s.effort.rows] if terms else []
        if rows:
            T = E.EffortList(lst, lname).load()
            n = EM.merge_rows(T, rows, source)
            out["review"] = n.pop("review")
            if n["added"] or n["filled"] or out["review"]:
                T.pending = True
                T.save()
            out["listed"] = [r["Term"] for r in rows]
        if program:
            PD.set_pick(tws, tdoc["id"])                   # its Acronyms pages open on it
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
    if out.get("type_kept"):                               # 4.378.0 (D42 ab)
        more += "It keeps the type it has there. "
    if out.get("review"):
        n = len(out["review"])
        more += f"{_n(n, 'term')} had another meaning in {target}: its own kept, {n} to review. "
    if out.get("missing"):
        more += f"{_n(out['missing'], 'file')} could not be found on this PC, so only the record moved. "
    return f"Moved {name} to {target}: {holds_text(out['holds'])}. It is in the Trash here until emptied.", more.strip()
