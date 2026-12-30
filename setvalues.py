"""Where each value of a template set comes from (4.334.0, TS-3; claude/stationkeeper-template-sets-direction.md, his
cards of 2026-12-22). A value of a set, or of an effort's own set, came from a Global set, or was set there. Each can be
taken from another Global set, or typed. A change in the set it came from never changes it: the row says what that set
holds now and offers it.

A value is a formatting setting (effortformat.FIELDS), a style or a Quick Part (page parts too), by name:
    "fmt:<field>"   "style:<name>"   "part:q:<name>"   "part:d:<shelf>:<name>"

Kept beside the values, never among them: {key: {"set": the id it came from, "at": what it was then}}, in a Global set's
entry of template_sets.json ("from") or in the effort's set.json ("values"). {"set": ""} is a value somebody set here. A
formatting setting's "at" is the value; a style's or a Quick Part's is its content's fingerprint.

    of_set(config_dir, sid) / of_effort(config_dir, ws, name)     a Place: whose values
    rows(place, kind, ...)        one row a value: what it is, where it comes from, what the others hold
    choose(place, key, sid)       the value another Global set holds (taking the newer one is the same act)
    put(place, field, value)      a formatting value typed here
    back(place, field)            an effort's own value taken off
    give(place, field, sid)       an effort's value into a Global set
    missing(place, kind)          styles or Quick Parts other Global sets have and this one does not
    copied(config_dir, src, ...)  the record for a set just made from another

Standard library only. Rules only (No AI); nothing leaves the PC."""
import contextlib, copy

import effortformat as EFM
import effortset as ES
import prodrules as PRL

FMT, STYLE, PART = "fmt", "style", "part"
KINDS = (FMT, STYLE, PART)
TEXT, TABLES, LAYOUT = "Text", "Tables and Captions", "Page Layout"
GROUP_OF = {"Body text": TEXT, "Headings": TEXT, "Tables": TABLES, "Captions": TABLES, "Paper and margins": LAYOUT, "Header and footer": LAYOUT}
FROM, MOVED, OWN, CUSTOMER = "from", "moved", "own", "customer"
_NONE = object()


# ------------------------------------------------------------------ whose values
class Place:
    """A Global set (sid), or an effort's own set (ws and its name)."""

    def __init__(self, config_dir, sid="", ws=None, name=""):
        self.config_dir, self.sid, self.ws, self.name = config_dir, sid or ES.FIRST, ws, name

    def here(self):
        """Inside it, on this thread, every module reads and writes this set."""
        return ES.as_effort(self.ws.root) if self.ws is not None else ES.as_set(self.sid)

    def entry(self):
        import globalsets as GSS
        return GSS.get(self.config_dir, self.sid) or {}

    def records(self):
        d = ES.info(self.ws.root).get("values") if self.ws is not None else self.entry().get("from")
        return dict(d) if isinstance(d, dict) else {}

    def base(self):
        """The Global set its values started from ("" for the first set, which started from nothing)."""
        if self.ws is not None:
            return ES.starts(self.config_dir, self.ws.root) or ES.FIRST
        return self.entry().get("base") or ""

    def record(self, key, rec):
        import globalsets as GSS
        if self.ws is None:
            GSS.keep_from(self.config_dir, self.sid, dict(self.records(), **{key: rec}))
            return
        d = ES.info(self.ws.root)
        if d:
            d["values"] = dict(self.records(), **{key: rec})
            ES._save_info(self.ws.root, d)


def of_set(config_dir, sid=""):
    return Place(config_dir, sid)


def of_effort(config_dir, ws, name=""):
    return Place(config_dir, ws=ws, name=name)


# ------------------------------------------------------------------ what a set holds
def _name_key(name):
    return " ".join(str(name or "").split()).casefold()


def _tops(lib, kind):
    """{name: the Latest of its first line} for the library's styles or Quick Parts."""
    out = {}
    for it in lib.items:
        if it.get("kind") != kind:
            continue
        n = _name_key(lib.base_of(it))
        was = out.get(n)
        order = lambda x: (not x.get("line"), int(x.get("version") or 1))
        if was is None or order(it) > order(was):
            out[n] = it
    return out


def _held(config_dir, kind, lib=None):
    """{key: {"at", "name", "words", ...}} of the set in use here. lib: its library, when the caller has it open."""
    out = {}
    if kind == FMT:
        std = PRL.load(config_dir)["company"]
        for f in EFM.FIELDS:
            v = EFM.value(std, f[0])
            out[f"{FMT}:{f[0]}"] = {"at": v, "name": name_of(f[0]), "words": say(f[0], v)}
        return out
    import templatelib as TL
    lib = lib or TL.Library(config_dir)
    for n, it in _tops(lib, "style" if kind == STYLE else "quickpart").items():
        key = f"{STYLE}:{n}" if kind == STYLE else f"{PART}:q:{n}"
        out[key] = {"at": it.get("hash") or "", "name": lib.base_of(it), "words": it.get("summary") or "", "id": it["id"], "item": it}
    if kind == PART:
        import partlib as PT
        import sectiondesigns as SDZ
        for x in SDZ.designs(config_dir):
            key = f"{PART}:d:{x['shelf']}:{_name_key(x['name'])}"
            if key in out and PT.version(out[key]["item"]) > PT.version(x):
                continue
            out[key] = {"at": "", "name": x["name"], "words": PT.PAGE_WORDS.get(x["shelf"], ""), "id": x["id"], "item": x}
        for k, h in out.items():
            if k.startswith(f"{PART}:d:"):
                try:
                    h["at"] = SDZ._sha(SDZ.path_of(config_dir, h["item"]))
                except OSError:
                    h["at"] = "missing"
    return out


def held(config_dir, sid, kind):
    """The same for a Global set, whatever is in use here."""
    with ES.as_set(sid):
        return _held(config_dir, kind)


def _others(place, kind):
    """[(the set, what it holds)] for every Global set the place can take a value from."""
    import globalsets as GSS
    return [(s, held(place.config_dir, s["id"], kind)) for s in GSS.sets(place.config_dir) if place.ws is not None or s["id"] != place.sid]


# ------------------------------------------------------------------ words
def name_of(field):
    _k, group, label, _p, _kind = EFM.FIELD[field]
    if group in ("Headings", "Captions") and label.split(" ")[0] in ("Heading", "Table", "Figure"):
        return label.replace(" (pt)", "").replace(" (in)", "")
    label = label.split(" (")[0]
    if group == "Paper and margins":
        return label if label == "Paper" else f"{label} margin"
    if group == "Header and footer":
        return label
    return f"{group}: {label[:1].lower()}{label[1:]}"


def say(field, v):
    """A setting's value as a person reads it."""
    kind = EFM.FIELD[field][4]
    if kind == "onoff":
        return "On" if v else "Off"
    if v in (None, ""):
        return "Not set"
    if kind in ("size", "inches"):
        try:
            return f"{float(v):g} {'pt' if kind == 'size' else 'in'}"
        except (TypeError, ValueError):
            return str(v)
    return dict({"spacing": EFM.SPACING, "position": EFM.POSITION}.get(kind, ())).get(v, str(v))


# ------------------------------------------------------------------ the rows
def _same(a, b):
    return a == b or (a in (None, "") and b in (None, ""))


def _judge(cur, rec, base, others):
    """(state, the set it came from): from it, from it and that set changed since, or its own."""
    if rec is None:                                            # nothing was written down: only a value equal to its start
        h = others.get(base)
        return (FROM, base) if h is not None and _same(h["at"], cur) else (OWN, "")
    h = others.get(rec.get("set") or "")
    if h is None:
        return OWN, ""
    if _same(h["at"], cur):
        return FROM, rec["set"]
    return (MOVED, rec["set"]) if _same(rec.get("at"), cur) else (OWN, "")


def _record_key(key, tid=None):
    return f"{key}@{tid}" if tid else key


def rows(place, kind, tid=None, wants=None, others=None, lib=None):
    """[{"key", "field", "group", "name", "words", "value", "own" (the effort sets it itself), "state", "set",
    "set_name", "now" (what that set holds since, in words), "from" (the words for Comes From), "choices": [{"sid",
    "name", "words", "here" (it is the value in use)}]}]. tid: one volume of the effort. wants: {field: value} the
    customer asks for (custreq), so a value set for that reason says so. others: _others() read once for several efforts."""
    others = _others(place, kind) if others is None else others
    recs, base = place.records(), place.base()
    with place.here():
        mine = _held(place.config_dir, kind, lib)
        std = EFM.effort_std(place.config_dir, place.ws, tid) if place.ws is not None and kind == FMT else None
    out = []
    order = [f"{FMT}:{f[0]}" for f in EFM.FIELDS] if kind == FMT else sorted(mine, key=lambda k: mine[k]["name"].casefold())
    for key in order:
        h = mine[key]
        field = key[4:] if kind == FMT else ""
        cur, value, own = h["at"], h["at"], False
        if std is not None:
            value, lay = EFM.value(std, field), EFM._layer_value(place.ws, field, tid)
            own = lay is not None
            if tid and not own:
                cur = EFM._layer_value(place.ws, field) if EFM._layer_value(place.ws, field) is not None else cur
            cur = lay if own else cur
        have = {s["id"]: (s, x[key]) for s, x in others if key in x}
        rec = recs.get(_record_key(key, tid)) or (recs.get(key) if tid and not own else None)
        state, sid = _judge(cur, rec, base, {i: x for i, (_s, x) in have.items()})
        if state == OWN and own and wants and field in wants and str(wants[field]) == str(value):
            state = CUSTOMER
        r = {"key": key, "field": field, "name": h["name"], "value": value, "own": own, "state": state, "set": sid,
             "group": GROUP_OF[EFM.FIELD[field][1]] if field else "", "words": say(field, value) if field else h["words"],
             "id": h.get("id", ""), "set_name": have[sid][0]["name"] if sid else "",
             "now": have[sid][1]["words"] if state == MOVED else "",
             "choices": [{"sid": i, "name": s["name"], "words": x["words"], "here": _same(x["at"], cur)} for i, (s, x) in have.items()]}
        r["from"] = _from_words(place, r)
        out.append(r)
    return out


def _from_words(place, r):
    if r["state"] == CUSTOMER:
        return "The customer requires it"
    if r["state"] == OWN:
        return f"Set for {place.name or 'this effort'}" if place.ws is not None else "Its own value"
    return r["set_name"]


def missing(place, kind):
    """[{"key", "name", "choices"}]: what other Global sets have by a name this one does not hold."""
    with place.here():
        mine = _held(place.config_dir, kind)
    out = {}
    for s, x in _others(place, kind):
        for key, h in x.items():
            if key not in mine:
                out.setdefault(key, {"key": key, "name": h["name"], "choices": []})["choices"].append(
                    {"sid": s["id"], "name": s["name"], "words": h["words"], "here": False})
    return sorted(out.values(), key=lambda r: r["name"].casefold())


# ------------------------------------------------------------------ taking and typing
def _put_company(company, field, v):
    """A setting into a Global set's own values."""
    f = EFM.FIELD[field]
    if f[4] == "position":
        for c in company.get("captions") or []:
            if c.get("label") == f[3][1] and c.get("part", "body") == "body":
                c["position"] = v
    elif field == "heading_font":
        for h in EFM.HEADINGS:
            EFM._put(company, ("style_defs", h, "font"), v)
    else:
        EFM._put(company, f[3], v)


def _write_fmt(place, field, v, tid=None):
    cfg = place.config_dir
    with place.here():
        if place.ws is None:
            data = PRL.load(cfg)
            _put_company(data["company"], field, copy.deepcopy(v))
            PRL.save(cfg, data)
        else:                                                  # equal to what the effort's set gives: nothing of its own to keep
            team = EFM.value(EFM.team_std(cfg, place.ws, tid), field)
            EFM.set_value(cfg, place.ws, field, None if _same(team, v) else v, tid)
    if place.ws is None:
        _said(place)


def _said(place):
    import globalsets as GSS
    if place.ws is None:
        GSS._dirty(place.config_dir, place.sid)


def _files_of(lib, values):
    """The kept files a library item needs: {name kept: its bytes}."""
    out = {}
    for k in ("source", "file"):
        fn = values.get(k) if isinstance(values, dict) else ""
        if fn:
            try:
                with open(lib.source_path(fn), "rb") as f:
                    out[k] = (fn, f.read())
            except OSError:
                pass
    return out


def _take_item(place, sid, key, kind):
    """A style or a Quick Part of another set as this one's Latest (or new here). Returns its id."""
    import stylehistory as SH
    import templatelib as TL
    cfg = place.config_dir
    with ES.as_set(sid):
        lib = TL.Library(cfg)
        it = held(cfg, sid, STYLE if kind == "style" else PART)[key]["item"]
        name, values, files = lib.base_of(it), copy.deepcopy(lib.values(it) or {}), _files_of(lib, lib.values(it) or {})
    note = f"Taken from {_set_name(cfg, sid)}"
    with place.here():
        lib = TL.Library(cfg)
        for k, (fn, b) in files.items():
            values[k] = lib.keep_file(b, fn)
        had = _tops(lib, kind).get(_name_key(name))
        if had is None:
            new, _s = lib._new(kind, name, values, it.get("tags"), it.get("source", ""), it.get("summary", ""), note=note)
        else:
            new = SH._on_top(lib, had, values, note=note)
            new["summary"] = it.get("summary", "")
            if kind == "style":
                SH._move(lib, new["family"], new["id"])
            else:
                __import__("parthistory")._move(lib, new["family"], new["id"])
        new["hash"] = it.get("hash", new.get("hash"))          # the same content: it says so (as effortdiff's does)
        if it.get("shape"):
            new["shape"] = it["shape"]
        lib.save()
    return new["id"]


def _take_design(place, sid, key):
    """A page part of another set as this one's newest version (or new here), with what fills it. Returns its id."""
    import partlib as PT
    import sectiondesigns as SDZ
    cfg = place.config_dir
    x = held(cfg, sid, PART)[key]["item"]
    with ES.as_set(sid):
        path = SDZ.path_of(cfg, x)
    with place.here():
        had = _held(cfg, PART).get(key)
        new = PT.new_version(cfg, had["id"], path) if had else SDZ.add(cfg, x["shelf"], path, name=x["name"])
        d = SDZ._index(cfg)
        for z in d["designs"]:
            if z["id"] == new["id"]:
                z["map"], z["from"] = dict(x.get("map") or {}), x.get("from", "")
        SDZ._save(cfg, d)
    return new["id"]


def _set_name(config_dir, sid):
    import globalsets as GSS
    return GSS.name_of(config_dir, sid)


def choose(place, key, sid, tid=None):
    """The value a Global set holds now. Returns True when it is in use here (False: that set does not have it)."""
    kind = key.split(":", 1)[0]
    src = held(place.config_dir, sid, kind).get(key)
    if src is None or (place.ws is None and sid == place.sid):
        return False
    if kind == FMT:
        _write_fmt(place, key[4:], src["at"], tid)
    else:
        with place.here():
            now = _held(place.config_dir, kind).get(key)
        if now is None or now["at"] != src["at"]:
            if key.startswith(f"{PART}:d:"):
                _take_design(place, sid, key)
            else:
                _take_item(place, sid, key, "style" if kind == STYLE else "quickpart")
            _said(place)
    place.record(_record_key(key, tid), {"set": sid, "at": src["at"]})
    return True


def put(place, field, value, tid=None):
    """A formatting value typed here: its own from now on."""
    key = f"{FMT}:{field}"
    _write_fmt(place, field, value, tid)
    place.record(_record_key(key, tid), {"set": ""})


def back(place, field, tid=None):
    """An effort's value goes back to what its own set gives."""
    key, cfg = f"{FMT}:{field}", place.config_dir
    with place.here():
        EFM.set_value(cfg, place.ws, field, None, tid)
        at = EFM.value(PRL.load(cfg)["company"], field)
    recs = {k: r for k, r in place.records().items() if k != _record_key(key, tid)}
    if not tid:
        recs[key] = {"set": place.base(), "at": at}
    d = ES.info(place.ws.root)
    if d:
        d["values"] = recs
        ES._save_info(place.ws.root, d)


def give(place, field, sid, tid=None):
    """An effort's value into a Global set. The effort keeps it, now as that set's. Kept in the change history, so it
    can be put back (effortformat.undo_last). Returns the entry; None when the effort sets nothing there itself."""
    v = EFM._layer_value(place.ws, field, tid)
    to = of_set(place.config_dir, sid)
    if v is None or not to.entry():
        return None
    sid, key = to.sid, f"{FMT}:{field}"                     # to.sid: never "", which a record reads as "set here"
    was, rec = held(place.config_dir, sid, FMT)[key]["at"], to.records().get(key)
    mine = place.records().get(_record_key(key, tid))
    put(to, field, v)
    place.record(_record_key(key, tid), {"set": sid, "at": v})
    f = EFM.FIELD[field]
    return EFM.remember(place.config_dir, {"target": "set:" + sid, "set_name": _set_name(place.config_dir, sid), "field": field,
                                           "what": name_of(field), "was": was, "now": v, "undo": {"record": rec, "effort": place.name, "key": _record_key(key, tid), "mine": mine}, "label": f"{f[1]}: {f[2]}"})


def ungive(config_dir, entry, place=None):
    """The Global set as it was before give(). place: the effort in view; when the value came from it and it has not
    changed since, it is the effort's own again."""
    to, key = of_set(config_dir, entry["target"][4:]), f"{FMT}:{entry['field']}"
    if not to.entry():
        return False
    _write_fmt(to, entry["field"], entry.get("was"))
    u = entry.get("undo") or {}
    to.record(key, u.get("record") or {"set": ""})
    if place is not None and u.get("key") and u.get("effort") == place.name:
        if place.records().get(u["key"]) == {"set": to.sid, "at": entry.get("now")}:
            place.record(u["key"], u.get("mine") or {"set": ""})
    return True


# ------------------------------------------------------------------ a set just made
def copied(config_dir, src, here=None):
    """The record for a set that starts from another: every value it holds the same comes from there. here: the place
    (None: a plain copy, everything)."""
    out = {}
    for kind in KINDS:
        was = held(config_dir, src, kind)
        with here.here() if here is not None else contextlib.nullcontext():
            now = _held(config_dir, kind) if here is not None else was
        if here is not None and here.ws is not None and kind == FMT:
            for f in EFM.FIELDS:                               # what the effort sets itself is over what its set holds
                v = EFM._layer_value(here.ws, f[0])
                if v is not None:
                    now[f"{FMT}:{f[0]}"] = {"at": v}
        for k, h in now.items():
            if k in was:
                out[k] = {"set": src, "at": h["at"]} if _same(h["at"], was[k]["at"]) else {"set": ""}
    return out


def counts(place, wants=None, others=None):
    """(values of its own, values the customer required) among the formatting settings, for the set's card."""
    rs = rows(place, FMT, wants=wants, others=others)
    return sum(1 for r in rs if r["state"] == OWN), sum(1 for r in rs if r["state"] == CUSTOMER)
