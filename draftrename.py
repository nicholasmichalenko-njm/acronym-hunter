"""A draft's work follows its new name (4.193.0, step DV2.3; Nicholas's card answer V2 of 2026-12-14 22:51 MT: "a
draft's right-click gets Draft of... to change it, and its kept checks carry to the new name"). A draft's checks, its
flags, what was kept on Changes, and the terms it sent back to decide (their places, uses and figures) are kept by the
name the draft goes by (draftvols.drafts). When Draft of... changes that name, rename() moves each of them to the new
name, the way a move between efforts re-ties a draft's readings (docmove._readings). merge() makes one draft a new
version of another (Draft of... onto a volume that already has a draft): its versions join that draft's, oldest
first, and its work joins that draft's name.

s is the open acronym session (its results and manual_items), or None: then the effort's saved session is changed.
Rules only (No AI); nothing leaves the PC. No Qt."""
import draftvols as DVL

FROM = DVL.FROM


def _place(loc, old, new):
    loc = str(loc)
    if DVL._this_volume(loc, old):
        return f"{FROM}: {new}" + loc[len(f"{FROM}: {old}"):]
    return loc


def _find(d, old, new):
    """One find (or a term added by hand): its volumes, uses, figures and places under the new name. Returns changed."""
    if not isinstance(d, dict):
        return False
    hit = False
    vols = list(d.get("from_drafts") or [])
    if old in vols:
        vols = [v for v in vols if v != old]
        if new not in vols:
            vols.append(new)
        d["from_drafts"] = vols
        hit = True
    for key in ("draft_uses", "from_figures"):
        got = d.get(key)
        if isinstance(got, dict) and old in got:
            got = dict(got)
            val = got.pop(old)
            if key == "draft_uses" and isinstance(got.get(new), int):
                got[new] = got[new] + int(val or 0)
            else:
                got.setdefault(new, val)
            d[key] = got
            hit = True
    locs = d.get("locations")
    if isinstance(locs, list):
        moved = [_place(x, old, new) for x in locs]
        if moved != locs:
            d["locations"] = list(dict.fromkeys(moved))
            hit = True
    for x in (d.get("spelled") or []) + (d.get("phrases") or []):      # 4.348.0 (HP-A, HP-C)
        x["where"] = _place(x.get("where"), old, new)
    if d.get("read_conf"):                                # 4.348.0 (HP-B)
        d["read_conf"] = {_place(k, old, new): v for k, v in d["read_conf"].items()}
    return hit


def finds(results, manual, old, new):
    n = 0
    for t, d in list((results or {}).items()):
        n += _find(d, old, new)
    for t, d in list((manual or {}).items()):
        _find(d, old, new)
    return n


def checks(ws, old, new):
    """The draft's checks (acrchecks) under the new name, after any the new name already has, by when they were made."""
    import acrchecks as AK
    mine = AK.history(ws, old)
    if not mine:
        return 0
    have = AK.history(ws, new)
    got = have + [c for c in mine if c not in have]
    got.sort(key=lambda c: str(c.get("at") or ""))
    AK.set_history(ws, new, got)
    AK.set_history(ws, old, [])
    return len(mine)


def flags(ws, old, new):
    import acrflags as FL
    d = FL._load(ws)
    n = 0
    for f in d["flags"]:
        if f.get("volume") == old:
            f["volume"] = new
            n += 1
    if n:
        FL._save(ws, d)
    return n


def acts(ws, old, new):
    import acrdocpart as P
    got = dict(ws.get(P.ACTS, {}) or {})
    if old not in got:
        return 0
    val = got.pop(old)
    got.setdefault(new, val)
    ws.set(P.ACTS, got)
    return 1


def held(ws, s, old, new):
    """4.348.0 (HP-A): the answers at the draft's held places (acrdoubt) under the new name."""
    import acrdoubt as DB
    got, a, b = ws.get(DB.KEY, {}) or {}, f"{FROM}: {old}", f"{FROM}: {new}"
    n = 0
    for docs in got.values():
        if a in docs:
            docs.setdefault(b, docs.pop(a))
            n += 1
    if n:
        ws.set(DB.KEY, got)
    if s is not None:
        DB.drop_cache(s)
    return n


def rename(ws, s, old, new):
    """Everything kept by the draft's old name, kept by its new name. Returns {"checks", "finds", "flags", "acts"}."""
    out = {"checks": 0, "finds": 0, "flags": 0, "acts": 0}
    if ws is None or not old or not new or old == new:
        return out
    out["checks"] = checks(ws, old, new)
    out["flags"] = flags(ws, old, new)
    out["acts"] = acts(ws, old, new)
    held(ws, s, old, new)
    if s is not None:
        out["finds"] = finds(s.results, getattr(s, "manual_items", None), old, new)
        if out["finds"]:
            s.save()
    else:
        import workspace as W
        w = W.Workspace(ws.root)
        sess = w.load_session() or {}
        out["finds"] = finds(sess.get("results"), sess.get("manual_items"), old, new)
        if out["finds"]:
            w.save_session(sess)
    return out


def merge(lib, ws, s, src, dst):
    """src becomes newer versions of the draft dst: its versions join dst's (oldest first), its work joins dst's name,
    and src leaves Documents (its files are dst's now). Returns the rename's counts."""
    import draftof as DO
    old, new = DO.name_of(lib, src), DO.name_of(lib, dst)
    vs = list(dst.get("versions") or []) + [v for v in src.get("versions") or [] if v not in (dst.get("versions") or [])]
    vs.sort(key=lambda v: str(v.get("added") or ""))
    dst["versions"] = vs
    lib.all = [d for d in lib.all if d.get("id") != src.get("id")]
    lib.save()
    if ws is not None:
        import acrdocpart as P
        reads = dict(ws.get(P.READS, {}) or {})
        if src.get("id") in reads:
            reads.setdefault(dst["id"], reads.pop(src["id"]))
            ws.set(P.READS, reads)
    out = rename(ws, s, old, new)
    if ws is not None:                                    # the readings name their document: dst's from now on
        import acrchecks as AK
        h = AK.history(ws, new)
        if any(c.get("doc") == src.get("id") for c in h):
            AK.set_history(ws, new, [dict(c, doc=dst["id"]) if c.get("doc") == src.get("id") else c for c in h])
    return out
