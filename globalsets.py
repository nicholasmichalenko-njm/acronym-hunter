"""The Global template sets (4.332.0, TS-1; claude/stationkeeper-template-sets-direction.md, his cards of 2026-12-20 and
2026-12-22): several, each for a kind of effort. An effort's own set starts from one of them and is independent after.

The first set, Efforts, is the config folder itself, so an app from before this release reads it as it always did.
Another is <config>\\template_sets\\<id>\\, holding its own formatting, styles, Quick Parts, page layouts and section
designs (effortset.SET). The rules, the field recipes and every list are kept once and shared.

<config>\\template_sets.json: {"format", "sets": [{"id", "name", "for", "base"}]}. "base" is the set it was made from.
"from" (4.334.0, setvalues) says where each of its values came from.

The first time (ensure): Efforts as it was; Page-Limited Efforts, with what the page-limited effort type and the
page-limited values of Rules gave written into it; Programs, from the Program deliverables type; and one for any other
effort type somebody gave values of its own. The same files come out on every PC that holds the same standards, so two
PCs that both make them agree.

    sets(config_dir)                     every set, the first one first
    ensure(config_dir)                   makes them when this PC has none yet
    new(config_dir, name, for_, src)     a set with the values of another
    rename / remove / used_by            by its id
    from_effort(config_dir, ws, name, ..) a Global set from an effort's own
    adopt(config_dir, ws, effort_path)   names the set an effort from before this release starts from

Standard library only. Rules only (No AI); nothing leaves the PC."""
import json, os, re, shutil

import effortset as ES
import prodrules as PRL

FILE = "template_sets.json"
FORMAT = 1                                      # formats.py "template sets"
FIRST, LIMITED, PROGRAMS = ES.FIRST, "limited", "programs"
FOR = (("efforts", "Efforts"), ("programs", "Programs"))
STARTERS = {FIRST: "Efforts", LIMITED: "Page-Limited Efforts", PROGRAMS: "Programs"}
FROM_TYPE = {"rfp_limited": LIMITED, "program": PROGRAMS}
NAME_MOST = 60
_BAD = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)$", re.I)


# ------------------------------------------------------------------ the list
UNREAD = "The list of Global sets cannot be read now, so nothing was changed. Close any program that has it open and try again."


def _path(config_dir):
    return os.path.join(config_dir, FILE)


def _first():
    return {"id": FIRST, "name": STARTERS[FIRST], "for": "efforts", "base": ""}


def _load(config_dir):
    try:
        with open(_path(config_dir), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    got = [dict(s, name=str(s["name"]), base=str(s.get("base") or ""), **{"for": s.get("for") if s.get("for") in dict(FOR) else "efforts"})
           for s in (d.get("sets") if isinstance(d, dict) else None) or [] if isinstance(s, dict) and s.get("id") and s.get("name")]
    if not any(s["id"] == FIRST for s in got):
        got.insert(0, _first())
    return sorted(got, key=lambda s: s["id"] != FIRST)


def _there(config_dir):
    """The list is on this PC. When it cannot be read (another program holds it, or it is damaged) it is never written over."""
    return os.path.lexists(_path(config_dir))


def _rows(config_dir):
    """The list to change and save: the first set alone when none was ever saved, None when it is there and cannot be read."""
    got = _load(config_dir)
    return got if got is not None else None if _there(config_dir) else [_first()]


def _add(config_dir, s):
    """A set just made, onto the list as it is now. One that cannot be listed leaves no folder behind."""
    rows = _rows(config_dir)
    if rows is None:
        shutil.rmtree(ES.dir_of(config_dir, s["id"]), ignore_errors=True)
        raise ValueError(UNREAD)
    _save(config_dir, rows + [s])
    _dirty(config_dir, s["id"])


def _save(config_dir, sets_):
    os.makedirs(config_dir, exist_ok=True)
    p = _path(config_dir)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "sets": sets_}, f, indent=1, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def sets(config_dir):
    """Every set, the first one first. One whose folder is not there (half copied) is left out."""
    return [s for s in _load(config_dir) or [_first()] if s["id"] == FIRST or os.path.isdir(ES.dir_of(config_dir, s["id"]))]


def get(config_dir, sid):
    sid = sid or FIRST
    return next((s for s in sets(config_dir) if s["id"] == sid), None)


def name_of(config_dir, sid):
    return (get(config_dir, sid) or {}).get("name", "")


def keep_from(config_dir, sid, recs):
    """Where a set's values came from (setvalues), in its entry."""
    all_ = _load(config_dir)
    s = next((x for x in all_ or [_first()] if x["id"] == (sid or FIRST)), None)
    if s is not None and all_ is not None:
        s["from"] = recs
        _save(config_dir, all_)


def _copied(config_dir, src, here=None):
    """Where the values of a set just made come from ({} when that cannot be read: a value equal to its start's still
    says so)."""
    try:
        return __import__("setvalues").copied(config_dir, src, here)
    except Exception:  # noqa: BLE001  the set itself is made
        __import__("diag").swallowed()
        return {}


def by_name(config_dir, name):
    n = " ".join(str(name or "").split()).casefold()
    return next((s for s in sets(config_dir) if s["name"].casefold() == n), None)


def name_problem(config_dir, name, sid=""):
    """"" when a set can have this name, else why not in one sentence. A set's name is part of its workbook's."""
    n = " ".join(str(name or "").split())
    if not n:
        return "Give the set a name."
    if len(n) > NAME_MOST:
        return f"That name is too long. Use {NAME_MOST} characters or fewer."
    if _BAD.search(n) or n.endswith(".") or _RESERVED.match(n):
        return "Windows cannot use that name for the set's workbook. Leave out \\ / : * ? \" < > | and a period at the end."
    had = by_name(config_dir, n)
    if had is not None and had["id"] != (sid or None):
        return f"There is already a set named {had['name']}. Pick another name."
    if n.casefold() == "Global Standards".casefold() or (n.casefold() == "efforts" and sid != FIRST):      # 4.335.0: on an effort's workbook
        return f"The macros in Word know the first set as {n}. Pick another name."
    return ""


# ------------------------------------------------------------------ making one
def _copy_set(config_dir, src, dst_dir):
    """A set's own files into a new folder, under the same names."""
    for m, p in ES._members(ES.dir_of(config_dir, src)).items():
        if ES.in_set(m):
            ES._copy(p, os.path.join(dst_dir, m.replace("/", os.sep)))


def _place(config_dir, sid, fill):
    """Builds a set's folder beside its place and moves it there whole. fill(folder) writes it."""
    dst = ES.dir_of(config_dir, sid)
    tmp = os.path.join(os.path.dirname(dst), "_" + sid + ".new")          # a leading _ is never part of the standards
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    try:
        fill(tmp)
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        os.replace(tmp, dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _id_for(config_dir, name):
    taken = {s["id"] for s in _load(config_dir) or []} | {FIRST, LIMITED, PROGRAMS}
    try:
        taken |= set(os.listdir(os.path.join(config_dir, ES.SETS)))
    except OSError:
        pass
    return PRL.slug(name, taken)


def new(config_dir, name, for_="efforts", src=FIRST):
    """A new set with the values another holds now. Returns it. ValueError with a sentence for a name it cannot have."""
    ensure(config_dir)
    if _load(config_dir) is None:
        raise ValueError(UNREAD if _there(config_dir) else "The Global Standards folder cannot be reached now. Try again when it is there.")
    why = name_problem(config_dir, name)
    if why:
        raise ValueError(why)
    if get(config_dir, src) is None:
        raise ValueError("The set to start from is not there any more.")
    n = " ".join(str(name).split())
    s = {"id": _id_for(config_dir, n), "name": n, "for": for_ if for_ in dict(FOR) else "efforts", "base": src or FIRST}
    _place(config_dir, s["id"], lambda d: _copy_set(config_dir, src, d))
    s["from"] = _copied(config_dir, s["base"])
    _add(config_dir, s)
    return s


def from_effort(config_dir, ws, name, for_="efforts", drop=()):
    """A Global set with what an effort's own set holds, its own changes written in, for every volume and for one. drop:
    {(setting, volume or ""): value} left out while the effort still holds that value (custreq.asked: what only this
    customer required): the set the effort started from gives it instead.
    Returns the set. ValueError with a sentence for a name it cannot have."""
    import effortformat as EFM
    import ruleset as RS
    import setvalues as SV
    ensure(config_dir)
    if _load(config_dir) is None:
        raise ValueError(UNREAD if _there(config_dir) else "The Global Standards folder cannot be reached now. Try again when it is there.")
    why = name_problem(config_dir, name)
    if why:
        raise ValueError(why)
    n = " ".join(str(name).split())
    base = ES.starts(config_dir, ws.root) or FIRST
    start_ = SV.held(config_dir, base, SV.FMT)
    with ES.as_effort(ws.root):
        data, eid, default, _v = EFM.ids(config_dir, ws)
        over, vols = EFM.layer(ws), {t: EFM.layer(ws, t) for t in EFM.eff_of(ws).get("over_vol") or {}}
        out = set()
        for (f, tid), v in dict(drop).items():
            if not tid and str(EFM._dig(over, EFM.FIELD[f][3])) == str(v):
                out.add(f)
            for t in [t for t in vols if tid in (t, "*")]:
                if str(EFM._dig(vols[t], EFM.FIELD[f][3])) == str(v):
                    EFM._pop(vols[t], EFM.FIELD[f][3])
        extra = PRL.merge(RS.preset_layer(config_dir, ws) or {}, over)
        flat = dict(_flat(data, eid, extra, vols), default=default)
    for f in out:
        SV._put_company(flat["company"], f, start_[f"{SV.FMT}:{f}"]["at"])
    s = {"id": _id_for(config_dir, n), "name": n, "for": for_ if for_ in dict(FOR) else "efforts", "base": base}

    def fill(d):
        for m, p in ES._members(ES.set_dir(ws.root)).items():
            if ES.in_set(m):
                ES._copy(p, os.path.join(d, m.replace("/", os.sep)))
        PRL.save(d, flat)
    _place(config_dir, s["id"], fill)
    s["from"] = _copied(config_dir, base, SV.of_set(config_dir, s["id"]))
    _add(config_dir, s)
    return s


def rename(config_dir, sid, name):
    """A new name for a set. Returns "" when done, else why not."""
    why = name_problem(config_dir, name, sid or FIRST)
    if why:
        return why
    all_ = _rows(config_dir)
    if all_ is None:
        return UNREAD
    s = next((x for x in all_ if x["id"] == (sid or FIRST)), None)
    if s is None:
        return "That set is not there any more."
    s["name"] = " ".join(str(name).split())
    _save(config_dir, all_)
    _dirty(config_dir, s["id"])
    return ""


def remove(config_dir, sid):
    """Takes a set out (never the first). The efforts that started from it keep every value of theirs."""
    all_ = _load(config_dir) or []
    if sid in ("", FIRST) or not any(s["id"] == sid for s in all_):
        return False
    _save(config_dir, [dict(s, base=FIRST) if s.get("base") == sid else s for s in all_ if s["id"] != sid])
    shutil.rmtree(ES.dir_of(config_dir, sid), ignore_errors=True)
    return True


def used_by(config_dir, registry):
    """{set id: [names of the efforts and programs that start from it]}. No folder is made; a set of its own with no
    set named counts for the first."""
    import workspace as W
    out = {s["id"]: [] for s in sets(config_dir)}
    for n in registry.names():
        info = registry.get(n) or {}
        if info.get("unfiled") or info.get("quick") or not info.get("path"):
            continue
        d = ES.info(W.data_dir_for(info["path"]))
        if d:
            sid = (d.get("starts") or {}).get("id") or FIRST
            out[sid if sid in out else FIRST].append(n)
    return {k: sorted(v, key=str.casefold) for k, v in out.items()}


def _dirty(config_dir, sid):
    try:                                                       # its workbook is written on the next tick
        import teamlib
        with ES.as_set(sid):
            teamlib.mark_dirty(config_dir)
    except Exception:  # noqa: BLE001  the workbook is a copy
        pass


# ------------------------------------------------------------------ the first time
def _flat(data, eid, extra=None, vols=None):
    """The standards with one effort type's values written into them: what that type's efforts got is now the set's own.
    Every volume gives the same result as before. vols: {volume id: values for that volume only}."""
    e = PRL.effort_type_of(data, eid) or {}
    company = PRL.merge(PRL.merge(data["company"], PRL.effort_layer_of(e)), extra or {})
    types = []
    for t in data["types"]:
        was = PRL.merge(PRL.resolved_type(data, t["id"], eid if e else None), extra or {})
        was = PRL.merge(was, (vols or {}).get(t["id"]) or {})
        was.pop("name", None)
        types.append(dict({k: t[k] for k in PRL.PROFILE_KEYS if k in t}, **PRL.diff(was, company)))
    keep = [dict({k: v for k, v in x.items() if k in PRL.EFFORT_TYPE_KEYS}, profile_over={}) for x in data["effort_types"]]
    return dict(data, company=company, types=types, effort_types=keep, default=e.get("default_profile") or data["default"])


def _own_values(e):
    return bool(PRL.effort_layer_of(e)) or any((e.get("profile_over") or {}).values())


def ensure(config_dir):
    """Makes the starting sets when this PC has no list of sets yet. Returns the ids made. A PC connected to a shared
    folder takes the folder's sets when it has them, and waits (nothing is made) while the folder cannot be reached. A list that is there
    and cannot be read waits too: the sets are not made again over the ones it names."""
    if _load(config_dir) is not None or _there(config_dir):
        return []
    import globalfolder as GF
    folder = GF.folder()
    if folder and (not os.path.isdir(folder) or GF.bring_sets(config_dir, folder)):
        return []
    import rulelimits as RL
    with ES.as_global():
        data = PRL.load(config_dir)
        plain = {k: v for k, v in RL.preset(config_dir).items() if RL.plain(k)}
        made = [dict(id=LIMITED, eid="rfp_limited", extra={"variables": plain}), dict(id=PROGRAMS, eid="program")]
        taken = {FIRST, LIMITED, PROGRAMS}
        for e in data["effort_types"]:
            if e["id"] not in FROM_TYPE and _own_values(e):
                sid = PRL.slug(e["id"], taken); taken.add(sid)
                made.append(dict(id=sid, eid=e["id"], name=_BAD.sub(" ", e["name"]).strip(" .")[:NAME_MOST] or sid))
        for m in made:
            def fill(d, m=m):
                _copy_set(config_dir, FIRST, d)
                PRL.save(d, _flat(data, m["eid"], m.get("extra")))
                try:                                           # its workbook is marked by _dirty, not from in here
                    os.remove(os.path.join(d, "team_library_state.json"))
                except OSError:
                    pass
            _place(config_dir, m["id"], fill)
    rows, names = [_first()], {STARTERS[FIRST].casefold(), "Global Standards".casefold()}
    for m in made:
        n = m.get("name") or STARTERS[m["id"]]
        while n.casefold() in names or _RESERVED.match(n):
            n += " 2"
        names.add(n.casefold())
        rows.append({"id": m["id"], "name": n, "for": "programs" if m["id"] == PROGRAMS else "efforts", "base": FIRST,
                     "from": _copied(config_dir, FIRST, __import__("setvalues").of_set(config_dir, m["id"]))})
    _save(config_dir, rows)
    for m in made:
        _dirty(config_dir, m["id"])
    return [m["id"] for m in made]


# ------------------------------------------------------------------ efforts from before this release
def guess(config_dir, ws, effort_path=""):
    """The set an effort under way is closest to: by what it is, its page-limited mark, its effort type."""
    import bookreadme as BR
    import teamnames as TN
    have = {s["id"] for s in sets(config_dir)}
    std = ws.get("prod_std") or {}
    eid = std.get("effort_type") if isinstance(std, dict) else ""
    if TN.effort_kind(effort_path) == BR.PROGRAM:
        got = PROGRAMS
    elif ((ws.get("rules_effort") or {}).get("page_limited")) or eid == "rfp_limited":
        got = LIMITED
    else:
        got = FROM_TYPE.get(eid) or (eid if eid in have else FIRST)
    return got if got in have else FIRST


def adopt(config_dir, ws, effort_path=""):
    """Names the set an effort from before this release starts from. Nothing in the effort changes: its values stay,
    the page-limited values of Rules go on applying ("kept"), and what already differs from the set is not offered as
    news. Returns the entry, or None when the effort has one or has no set."""
    d = ES.info(ws.root)
    if not d or d.get("starts"):
        return None
    if _load(config_dir) is None:                              # not made yet, or the shared folder is away: the next time
        return None
    sid = guess(config_dir, ws, effort_path)
    d["starts"] = {"id": sid, "name": name_of(config_dir, sid), "kept": True}
    if sid != FIRST:
        seen = dict(ES._seen(d))
        now = {m: ES.GS._sha_file(p) for m, p in ES._set_members(config_dir, sid).items() if ES.in_set(m)}
        d["seen"] = dict({m: s for m, s in seen.items() if not ES.in_set(m)}, **now)
    d["format"] = ES.FORMAT
    d["values"] = _copied(config_dir, sid, __import__("setvalues").of_effort(config_dir, ws))
    ES._save_info(ws.root, d)
    return d["starts"]


def start(config_dir, effort_path, sid):
    """A new effort's or program's own set, from the Global set picked for it. Made before the effort first opens; with
    no list of sets yet it is left to that opening."""
    import workspace as W
    s = get(config_dir, sid)
    if s is None or _load(config_dir) is None:
        return {}
    root = W.data_dir_for(effort_path)
    had = ES.has(root)
    d = ES.start(config_dir, root, sid=s["id"], name=s["name"])
    if d and not had:
        d["values"] = _copied(config_dir, s["id"])
        ES._save_info(root, d)
    return d


def starting(config_dir, root):
    """The set an effort starts from, as it is now ({} when the effort has none, or that set is gone)."""
    d = ES.info(root)
    return (get(config_dir, (d.get("starts") or {}).get("id") or FIRST) or {}) if d else {}
