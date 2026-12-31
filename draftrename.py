"""A draft's work follows its new name (4.193.0, step DV2.3; Nicholas's card answer V2 of 2026-12-14 22:51 MT: "a
draft's right-click gets Draft of... to change it, and its kept checks carry to the new name"). A draft's checks, its
flags, what was kept on Changes, and the terms it sent back to decide (their places, uses and figures) are kept by the
name the draft goes by (draftvols.drafts). When Draft of... changes that name, rename() moves each of them to the new
name, the way a move between efforts re-ties a draft's readings (docmove._readings). merge() makes one draft a new
version of another (Draft of... onto a volume that already has a draft): its versions join that draft's, oldest
first, and its work joins that draft's name.

s is the open acronym session (its results and manual_items), or None: then the effort's saved session is changed.
Rules only (No AI); nothing leaves the PC. No Qt."""
import re

import draftvols as DVL

FROM = DVL.FROM
LIST = "draft_names_list"                    # the effort's setting: {old: new} the acronym list has not taken yet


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
    for x in (d.get("spelled") or []) + (d.get("phrases") or []) + (d.get("text_defs") or []):      # 4.348.0 (HP-A, HP-C); 4.375.0
        if x.get("where"):
            x["where"] = _place(x["where"], old, new)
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
        was = str(f.get("place") or "")
        now = _place(was, old, new)
        if now != was:                                    # 4.375.0: the flag's place, and the document it is on
            if f.get("file") == re.split(r"\s+\(", was, maxsplit=1)[0]:
                f["file"] = re.split(r"\s+\(", now, maxsplit=1)[0]
            f["place"] = now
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


def uses(ws, old, new):
    """4.375.0: Found in (acrfound): the terms the draft uses, in its text and in its figures. A use the new name has stays."""
    import acrfound as AF
    n = 0
    for key in (AF.TEXT_KEY, AF.FIG_KEY):
        got, hit = {t: dict(v) for t, v in (ws.get(key, {}) or {}).items()}, 0
        for v in got.values():
            if old in v:
                v.setdefault(new, v.pop(old))
                hit += 1
        if hit:
            ws.set(key, got)
        n += hit
    return n


def _join(a, b):
    """What the new name has (a), with what only the old name has (b)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return dict(b, **{k: _join(v, b[k]) if k in b else v for k, v in a.items()})
    if isinstance(a, list) and isinstance(b, list):
        return a + [x for x in b if x not in a]
    return a


def _walk(x, old, new):
    """x with every place of the draft ("From our drafts: <name>", a key or a value, at any depth) under its new name."""
    if isinstance(x, str):
        return _place(x, old, new)
    if isinstance(x, list):
        return [_walk(v, old, new) for v in x]
    if isinstance(x, dict):
        out = {k: _walk(v, old, new) for k, v in x.items() if _place(k, old, new) == k}
        for k, v in x.items():
            n = _place(k, old, new)
            if n != k:
                v = _walk(v, old, new)
                out[n] = _join(out[n], v) if n in out else v
        return out
    return x


def kept(ws, old, new):
    """4.375.0: every other setting that goes by a draft: what First use and Made on purpose keep by its name, its last
    reading, the pictures that could not be read, and each place on its pages (skipped here, boxes, left out here)."""
    import draftread as DRD
    import firstusefix as FX
    import firstusestart as FS
    import onpurpose as OP
    import poorpics as PP
    every = dict(ws.settings())                           # read once and each changed one written once: they can be large
    own = getattr(ws, "_mine", None)                      # a program's document has some of its own
    if own is not None:
        mine, theirs = own(), __import__("programdocs").KEYS
        every = {**{k: v for k, v in every.items() if k not in theirs}, **{k: v for k, v in mine.items() if k in theirs}}
    n = 0
    for key, was in every.items():
        now = _walk(was, old, new) if isinstance(was, (dict, list, str)) else was
        if key in (FX.KEY, FX.WHEN, FX.CHANGED, FS.KEY, FS.NEED_KEY, OP.KEY) and isinstance(now, dict) and old in now:
            now = dict(now)
            had = now.pop(old)
            now[new] = _join(now[new], had) if new in now else had
        elif key == DRD.KEY and isinstance(now, dict):
            now = {k: dict(m, volume=new) if isinstance(m, dict) and m.get("volume") == old else m for k, m in now.items()}
        elif key == PP.KEY and isinstance(now, list):
            now = [dict(r, volume=new, name=re.sub("^" + re.escape(old + ", "), lambda _m: new + ", ", str(r.get("name") or "")))
                   if isinstance(r, dict) and r.get("volume") == old else r for r in now]
        if now != was:
            ws.set(key, now)
            n += 1
    out = ws.instance_excludes()
    now = {t: list(dict.fromkeys(_walk(v, old, new))) for t, v in out.items()}
    if now != out:
        ws.save_instance_excludes(now)
        n += 1
    return n


def shared(ws, effort_path, old, new):
    """4.375.0: the files Stationkeeper Macros reads and writes for First use and Made on purpose, by the new name; the
    answers given in Word are taken in first. A file a newer version wrote is left as it is."""
    import json
    import os
    import effortdata as ED
    import firstusefix as FX
    import onpurpose as OP
    if not effort_path:
        return 0
    n = 0
    FX.merge_word(ws, effort_path, old)
    for p, most, join in ((FX.path(effort_path), FX.FORMAT, False), (FX.word_path(effort_path), 1, True), (OP.shared_path(effort_path), OP.FORMAT, False)):
        try:
            with open(p, encoding="utf-8-sig") as f:
                data = json.load(f)
            vols = data["volumes"]
            if old not in vols or int(data.get("format") or 1) > most:
                continue
            was = vols.pop(old)
            vols[new] = (_join(vols[new], was) if join else vols[new]) if new in vols else was
            ED._write(p, json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8"))
            n += 1
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, TypeError, AttributeError):       # held or damaged: written at the next reading
            __import__("diag").swallowed()
    return n


SESSION = ("first_use_set", "pictures", "session_decisions")


def listed(L, names):
    """4.375.0: the acronym list's Used in volumes and Found in, by the drafts' new names ({old: new}, all at once). Returns the rows changed."""
    from writtenout import PREFIX
    n = 0
    for row in (getattr(L, "rows", None) or {}).values():
        old = [v.strip() for v in str(row.get("Used in volumes") or "").split(";") if v.strip()]
        now = [PREFIX + names.get(v[len(PREFIX):], v[len(PREFIX):]) if v.startswith(PREFIX) else names.get(v, v) for v in old]
        hit = now != old
        if hit:
            row["Used in volumes"] = "; ".join(dict.fromkeys(now))
        old = [v.strip() for v in str(row.get("Found in") or "").split(";") if v.strip()]
        now = [next((p for a, b in names.items() for p in [_place(v, a, b)] if p != v), v) for v in old]
        if now != old:
            row["Found in"] = "; ".join(dict.fromkeys(now))
            hit = True
        n += hit
    return n


def _list(ws, s, old, new):
    L = getattr(s, "effort", None)
    if L is not None:
        if listed(L, {old: new}):
            s._save_effort_list()
        return
    wait = {a: new if b == old else b for a, b in (ws.get(LIST, {}) or {}).items()}
    ws.set(LIST, dict({old: new}, **wait) if old not in wait else wait)


def take_list(s):
    """The names changed while the acronym list was not open, taken by it as it opens, once (acrsession)."""
    get = getattr(getattr(s, "ws", None), "get", None)
    names = (get(LIST, {}) or {}) if get is not None and s.effort is not None else {}
    if not names:
        return 0
    n = listed(s.effort, names)
    if n:
        s.effort.pending = True
        s._save_list_now(s.effort)               # held by Excel: kept in the list's recovery copy, as every other change is
    s.ws.set(LIST, {})
    return n


def rename(ws, s, old, new, effort_path=""):
    """Everything kept by the draft's old name, kept by its new name; effort_path: the effort's list, for the files beside
    it that Word reads. Returns {"checks", "finds", "flags", "acts"}."""
    out = {"checks": 0, "finds": 0, "flags": 0, "acts": 0}
    if ws is None or not old or not new or old == new:
        return out
    out["checks"] = checks(ws, old, new)
    out["flags"] = flags(ws, old, new)
    out["acts"] = acts(ws, old, new)
    held(ws, s, old, new)
    uses(ws, old, new)
    shared(ws, effort_path, old, new)                     # before kept(): it takes in Word's answers by the old name
    kept(ws, old, new)
    _list(ws, s, old, new)
    if s is not None:
        out["finds"] = finds(s.results, getattr(s, "manual_items", None), old, new)
        hit = out["finds"]
        for k in SESSION:
            was = getattr(s, k, None)
            now = _walk(was, old, new)
            if now != was:
                setattr(s, k, now); hit = True
        if hit:
            s.save()
    else:
        import workspace as W
        w = W.Workspace(ws.root)
        sess = w.load_session() or {}
        out["finds"] = finds(sess.get("results"), sess.get("manual_items"), old, new)
        now = {k: _walk(sess[k], old, new) for k in SESSION if k in sess}
        if out["finds"] or any(now[k] != sess[k] for k in now):
            w.save_session(dict(sess, **now))
    return out


def merge(lib, ws, s, src, dst, effort_path=""):
    """src becomes newer versions of the draft dst: its versions join dst's (oldest first), its work joins dst's name,
    and src leaves Documents (its files are dst's now). Returns the rename's counts."""
    import draftof as DO
    old, new = DO.name_of(lib, src), DO.name_of(lib, dst)
    kept = (ws.get(__import__("draftnames").KEPT, {}) or {}) if ws is not None else {}
    if kept.get(dst.get("id")):                           # D109: the names their work is kept by; src just marked Draft has none
        old, new = kept.get(src.get("id")) or "", kept[dst["id"]]
    vs = list(dst.get("versions") or []) + [v for v in src.get("versions") or [] if v not in (dst.get("versions") or [])]
    vs.sort(key=lambda v: str(v.get("added") or ""))
    was = dst.get("versions"), lib.all
    dst["versions"] = vs
    lib.all = [d for d in lib.all if d.get("id") != src.get("id")]
    try:
        lib.save()
    except OSError:                                        # 4.378.0 (D108): a full disk: both drafts are as they were
        dst["versions"], lib.all = was
        raise
    if ws is not None:
        import acrdocpart as P
        reads = dict(ws.get(P.READS, {}) or {})
        if src.get("id") in reads:
            reads.setdefault(dst["id"], reads.pop(src["id"]))
            ws.set(P.READS, reads)
    out = rename(ws, s, old, new, effort_path)
    if ws is not None:                                    # the readings name their document: dst's from now on
        import draftnames as DN
        ws.set(DN.KEPT, {i: n for i, n in (ws.get(DN.KEPT, {}) or {}).items() if i != src.get("id")})    # D109: its work is dst's
        import acrchecks as AK
        h = AK.history(ws, new)
        if any(c.get("doc") == src.get("id") for c in h):
            AK.set_history(ws, new, [dict(c, doc=dst["id"]) if c.get("doc") == src.get("id") else c for c in h])
        DN.follow(ws, s, lib, effort_path)                # D109: src may have had the volume's own name
    return out
