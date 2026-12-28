"""A document's part of an effort's acronym work (4.181.0, step DC5 of the Acronyms drafts design; Nicholas 2026-12-11
11:17 MT, card P6: "On Documents, finds follow the file"). The finds with the places this document gives them, what
was decided about those terms, the readings of a draft and which of its versions was read.

part(...) only reads: a copy of the document's part. take(...) removes it from the effort that is open (the Trash keeps
the copy with the document; a move lays it into another effort). put(...) lays a part back: what the effort has since
decided always stays. listed_alone(...) names the terms on the effort's list that only this document was found to use.
Rules only (No AI); nothing leaves the PC. No Qt."""
import copy, os

TERM_KEYS = ("manual_items", "session_decisions", "plurals", "forms", "omitted", "parts")     # kept by term
PLACE_KEYS = ("pictures", "first_use_set")                                                    # kept by file or by term
SETTINGS = ("acronym_later", "picked_definitions", "seen_terms", "acr_held_places", "acr_ordinary_kept")   # acrdoubt.KEY, acrordinary.KEY
READS, ACTS = "draft_reads", "acr_list_keeps"     # 4.230.0 (DL1): Keep on Lists (was acr_change_acts, Changes)


def names(lib, d, vs=None):
    """The file names of the document's versions (vs: only those)."""
    return list(dict.fromkeys(v.get("file", "") for v in (vs if vs is not None else d.get("versions") or []) if v.get("file")))


def volume(ws, d):
    """The volume a draft is read as (draftvols names it), or ''."""
    if not (d or {}).get("draft"):
        return ""
    try:
        import draftvols as DVL
        got = next((r["volume"] for r in DVL.drafts(ws, None) if r.get("doc") == d["id"]), "")
    except Exception:  # noqa: BLE001
        got = ""
    return got or d.get("volume") or ""


def _mine(files, vol):
    import draftvols as DVL
    return lambda loc: bool(vol) and DVL._this_volume(str(loc), vol) or any(str(loc).startswith(n) for n in files)   # 4.187.7: its places too


def _settings(ws, key):
    got = ws.get(key, {}) if ws is not None and hasattr(ws, "get") else {}
    return dict(got) if isinstance(got, dict) else {}


def part(s, ws, files, vol="", doc="", versions=None, whole=True):
    """A copy of the part: {"names", "volume", "doc", "whole", "results", the kept decisions, "settings", "readings",
    "read", "acts", "paths", "scanned", "all" (how many places each term has in the whole effort)}. One version of a document (whole False) takes its file's places and its own
    reading; a draft's finds stay while another version of it does."""
    import acrchecks as AK
    files = [n for n in files if n]
    dv = vol if whole else ""
    mine = _mine(files, dv)
    res = {}
    for t, d in (s.results if s is not None else {}).items():
        if not isinstance(d, dict):
            continue
        locs = [x for x in d.get("locations") or [] if mine(x)]
        drafts = bool(dv) and dv in (d.get("from_drafts") or [])
        if not locs and not drafts:
            continue
        c = copy.deepcopy(d)
        c["locations"] = locs
        if c.get("spelled"):                                    # 4.348.0 (HP-A)
            c["spelled"] = [x for x in c["spelled"] if mine(x.get("where"))]
        if c.get("phrases"):                                    # 4.348.0 (HP-C)
            c["phrases"] = [x for x in c["phrases"] if mine(x.get("where"))]
        if c.get("read_conf"):                                  # 4.348.0 (HP-B)
            c["read_conf"] = {k: v for k, v in c["read_conf"].items() if mine(k)}
        if not d.get("manual") and len(locs) < len(d.get("locations") or []):   # 4.222.0: all its places, all its uses
            c["count"] = len(locs)
        if "from_drafts" in c:
            c["from_drafts"] = [dv] if drafts else []
            c["from_figures"] = {k: v for k, v in (c.get("from_figures") or {}).items() if k == dv}
        res[t] = c
    out = {"names": files, "volume": vol, "doc": doc, "whole": bool(whole), "results": res,
           "all": {t: len(s.results[t].get("locations") or []) for t in res}}
    for k in TERM_KEYS:
        out[k] = {t: copy.deepcopy(v) for t, v in (getattr(s, k, None) or {}).items() if t in res}
    for x in out["manual_items"].values():
        if isinstance(x, dict) and "from_drafts" in x:
            x["from_drafts"] = [v for v in x["from_drafts"] if v == dv]
            x["from_figures"] = {k: v for k, v in (x.get("from_figures") or {}).items() if k == dv}
    for k in PLACE_KEYS:
        out[k] = {a: copy.deepcopy(v) for a, v in (getattr(s, k, None) or {}).items()
                  if a in res or any(str(a).startswith(n) for n in files)}
    out["settings"] = {k: {t: copy.deepcopy(v) for t, v in _settings(ws, k).items() if t in res} for k in SETTINGS}
    vids = set(versions or [])
    out["readings"] = [(i, copy.deepcopy(c)) for i, c in enumerate(AK.history(ws, vol) if vol and ws is not None else [])
                       if (c.get("version") in vids if not whole else c.get("doc") in ("", None, doc))]
    read = _settings(ws, READS).get(doc) if doc else None
    out["read"] = dict(read) if isinstance(read, dict) and (whole or read.get("version") in vids) else None
    acts = _settings(ws, ACTS).get(vol) if dv else None
    out["acts"] = copy.deepcopy(acts) if isinstance(acts, dict) else None
    ls = (getattr(s, "last_scan", None) or {}).get("paths") or []
    out["paths"] = [p for p in ls if os.path.basename(p) in files]
    out["scanned"] = {n: copy.deepcopy(v) for n, v in (getattr(s, "scanned_paths", None) or {}).items() if n in files}
    return out


def counts(p):
    """{"finds", "decide", "decided", "readings"} of a part, for the words said before it goes."""
    import acrpages as AG
    real = [d for t, d in p["results"].items() if not str(t).startswith("[")]
    decide = sum(1 for d in real if AG.state_of(d) == "decide")
    return {"finds": len(real), "decide": decide, "decided": len(real) - decide, "readings": len(p.get("readings") or [])}


def listed_alone(p):
    """The terms on the effort's list that only this document was found to use: every place they have is its own."""
    return sorted(t for t, d in p["results"].items() if d.get("effort") == "In the list" and d.get("locations")
                  and len(d["locations"]) == (p.get("all") or {}).get(t))


def take(s, ws, p):
    """The part leaves the open effort: places off each term; a term found nowhere else, not on the list and not added
    by hand, goes; a draft's readings and which version was read go. Returns how many terms went. drop_list(...) then takes
    the terms on the list that only this part gave (a delete; a move asks which go)."""
    import acrchecks as AK
    files, vol, doc = p["names"], p["volume"], p["doc"]
    dv = vol if p["whole"] else ""
    mine = _mine(files, dv)
    gone = 0
    for t in p["results"]:
        d = s.results.get(t)
        if d is None:
            continue
        was_draft = bool(dv) and dv in (d.get("from_drafts") or [])
        had = list(d.get("locations") or [])
        d["locations"] = [x for x in had if not mine(x)]
        if not d.get("manual") and len(d["locations"]) < len(had):      # 4.222.0: its count drops with the places (Put back adds them)
            d["count"] = max(len(d["locations"]), int(d.get("count") or 0) - (len(had) - len(d["locations"])))
        for x in (d, s.manual_items.get(t)):
            if x is not None and was_draft:
                x["from_drafts"] = [v for v in x.get("from_drafts") or [] if v != dv]
                (x.get("from_figures") or {}).pop(dv, None)
        by_hand = d.get("manual") and not (was_draft and not d.get("from_drafts"))
        if not d["locations"] and not d.get("effort") and not by_hand:
            del s.results[t]
            if was_draft:
                s.manual_items.pop(t, None)
            gone += 1
    if getattr(s, "last_scan", None):
        s.last_scan["paths"] = [x for x in s.last_scan.get("paths", []) if os.path.basename(x) not in files]
    for n in files:
        getattr(s, "scanned_paths", {}).pop(n, None)
    if p["readings"] and vol:
        out = {i for i, _c in p["readings"]}
        AK.set_history(ws, vol, [c for i, c in enumerate(AK.history(ws, vol)) if i not in out])
    if p["read"] is not None:
        got = _settings(ws, READS); got.pop(doc, None); ws.set(READS, got)
    if p["acts"] is not None:
        got = _settings(ws, ACTS); got.pop(vol, None); ws.set(ACTS, got)
    s.save()
    return gone


def left_on_list(s, p):
    """4.222.0 (Nicholas 2026-12-17: "I also ran acros on multiple docs and deleted some from the effort but the acronym
    results remained. I need to have those removed upon deletion"): after take(), the terms of the part that are on the
    effort's list, whatever was decided, with no place and no draft left in the effort. A term added by hand stays."""
    L = getattr(s, "effort", None)
    if L is None:
        return []
    return sorted(t for t in p.get("results") or {} if t in L.rows and t in s.results
                  and not s.results[t].get("locations") and not s.results[t].get("from_drafts")
                  and (p["results"][t].get("locations") or p["results"][t].get("from_drafts")))


def drop_list(s, p):
    """The terms only this part gave leave the effort's list and Decide; their rows are kept in the part (the Trash), so
    Put back lays them on the list again. Returns the terms."""
    gone = left_on_list(s, p)
    if not gone:
        return []
    plain = (str, int, float, bool, type(None))
    p["list_rows"] = {t: {k: (v if isinstance(v, plain) else str(v)) for k, v in s.effort.rows[t].items()} for t in gone}
    s.list_remove(gone)
    for t in gone:
        s.results.pop(t, None)
        s.manual_items.pop(t, None)
    s.save()
    return gone


def put_list(s, p):
    """The list rows a delete took (drop_list) back on the effort's list, unless the term is on it again. Returns the terms."""
    rows, L = p.get("list_rows") or {}, getattr(s, "effort", None)
    back = [t for t in rows if L is not None and t not in L.rows]
    if not back:
        return []
    import effort as E
    for t in back:
        L.add_or_update(t, change_note="put back from the Trash with its document",
                        **{k: v for k, v in rows[t].items() if k in E.COLUMNS and k != "Term"})
    nots = [t for t in back if rows[t].get("Status") == "Not a term"]
    if nots:
        s._note_not(nots, True)
    s._save_effort_list()
    s.apply_effort()
    s.save()
    return back


def put(s, ws, p):
    """A part laid back into the open effort: finds and places it lacks, decisions it has not made since, the readings
    where they were. Returns {"added", "joined"}."""
    import acrcarry as AC
    import acrchecks as AK
    vol, doc = p.get("volume") or "", p.get("doc") or ""
    n = AC.lay_finds(s.results, p.get("results") or {}, {})
    for t, d in (p.get("results") or {}).items():
        for v in d.get("from_drafts") or []:
            o = s.results[t]
            if v not in (o.get("from_drafts") or []):
                o["from_drafts"] = list(o.get("from_drafts") or []) + [v]
            if (d.get("from_figures") or {}).get(v) and not (o.get("from_figures") or {}).get(v):
                o["from_figures"] = dict(o.get("from_figures") or {}, **{v: d["from_figures"][v]})
    for k in TERM_KEYS + PLACE_KEYS:
        got = getattr(s, k, None)
        if not isinstance(got, dict):
            got = {}; setattr(s, k, got)
        AC.lay(got, p.get(k) or {})
    if p.get("paths") and getattr(s, "last_scan", None) is not None:
        have = s.last_scan.setdefault("paths", [])
        have += [x for x in p["paths"] if x not in have]
    for a, v in (p.get("scanned") or {}).items():
        getattr(s, "scanned_paths", {}).setdefault(a, v)
    if p.get("readings") and vol:
        h = AK.history(ws, vol)
        for i, c in sorted(p["readings"], key=lambda x: x[0]):
            if not any((x.get("version") and x.get("version") == c.get("version")) or x.get("at") == c.get("at") for x in h):
                h.insert(min(i, len(h)), c)
        AK.set_history(ws, vol, h)
    if p.get("read") and doc:
        got = _settings(ws, READS)
        if doc not in got:
            got[doc] = p["read"]; ws.set(READS, got)
    if p.get("acts") and vol:
        got = _settings(ws, ACTS)
        if vol not in got:
            got[vol] = p["acts"]; ws.set(ACTS, got)
    for k, rows in (p.get("settings") or {}).items():
        if rows:
            got = _settings(ws, k)
            if AC.lay(got, rows):
                ws.set(k, got)
    __import__("acrdoubt").drop_cache(s)
    s.save()
    return n
