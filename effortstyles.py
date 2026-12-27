"""4.354.1 (error E21): the effort's own styles in its workbook. A change on the Styles page, or a style captured in Word,
goes into the effort's own set (effortset); <effort>_Effort_Standards.xlsx held only Effort Formatting's changes, so
Word's macros, which read the workbook, saw none of them.

The workbook says what differs from the Global set the effort starts from, as it does for formatting: a style the effort
changed is a row with the values that differ (a blank means the Global value), a style only the effort has is a row with
all of them. Effort Formatting's changes of the same style lie on top, on the same row.

    rows(config_dir, ws)              the set's part: {"style_defs": {name: values}, "book_meta": {"Styles": {name: cells}}}
    moved(config_dir, ws, kept)       True when the workbook last written (kept: ws "effort_book") says something else
    under(part, layer)                the set's part with the formatting changes on top: what the workbook holds
    take(config_dir, ws, part, layer, got)   got, read back from the workbook, split again: what is new in the set's part
                                      goes into the set, the rest is returned as the formatting changes

Approved styles only, by name; a set's own row (Name and Set) and a style the effort took out are not said here.
Standard library only. Rules only (No AI); nothing leaves the PC."""
import copy
import json

import effortset as ES

CELLS = ("id", "category", "changed", "set", "menu_group", "show_in_menu", "notes", "tags", "owner")


def _flat(v):
    import standardsbook as SB
    return SB._flat(v if isinstance(v, dict) else {})


def _set_company(config_dir, ws):
    import prodrules as PRL
    with ES.as_effort(ws.root):
        return PRL.load(config_dir)


def _global_company(config_dir, ws):
    import prodrules as PRL
    with ES.as_set(ES.starts(config_dir, ws.root)):
        return PRL.load(config_dir)["company"]


def _differs(mine, glob):
    """The values of a style that are not the Global ones. One the effort turned off is said as off."""
    import stylestock as SK
    a, g = _flat(mine), _flat(glob)
    out = {k: v for k, v in a.items() if SK._norm(k, v) != SK._norm(k, g.get(k)) and k not in ("added", "source", "file")}
    out.update({k: False for k, v in g.items() if v is True and a.get(k) in (None, "")})
    return out


def rows(config_dir, ws):
    if ws is None or not ES.has(getattr(ws, "root", "")):
        return {}
    import standardsbook as SB
    c, g = _set_company(config_dir, ws)["company"], _global_company(config_dir, ws)
    glob = {n.casefold(): v for n, v in (g.get("style_defs") or {}).items()}
    meta = (c.get("book_meta") or {}).get("Styles") or {}
    defs, cells = {}, {}
    for name, v in (c.get("style_defs") or {}).items():
        old = glob.get(name.casefold())
        d = {k: x for k, x in _flat(v).items() if k != "added"} if old is None else _differs(v, old)
        if not d:
            continue
        defs[name] = SB._unflat(d)
        m = meta.get(name) if isinstance(meta.get(name), dict) else {}
        cells[name] = {k: m[k] for k in CELLS if m.get(k)}
        if (v or {}).get("added"):                       # captured in Word: the row says where from
            note = cells[name].get("notes", "")
            cells[name]["notes"] = note if v["added"] in note else "; ".join(x for x in (note, v["added"]) if x)
    return json.loads(json.dumps({"style_defs": defs, "book_meta": {"Styles": cells}})) if defs else {}


def moved(config_dir, ws, kept):
    return (kept.get("styles") or {}) != rows(config_dir, ws)


def under(part, layer):
    import prodrules as PRL
    return PRL.merge(copy.deepcopy(part), layer) if part else layer


def _pick(d, name):
    return next((n for n in d if n.casefold() == name.casefold()), None)


def take(config_dir, ws, part, layer, got):
    """got: the workbook's reading applied onto under(part, layer)."""
    if not part:
        return got
    import prodrules as PRL
    import standardsbook as SB
    ours, before, now = part["style_defs"], layer.get("style_defs") or {}, dict(got.get("style_defs") or {})
    meta = (got.get("book_meta") or {}).get("Styles") or {}
    held = {n: str((meta.get(n) or {}).get("status") or "Draft") for n in meta.get("_held") or {}}
    data = None
    for name, vals in ours.items():
        own, lay = _flat(vals), _flat(before.get(_pick(before, name) or name))
        key = _pick(now, name)
        new = SB._clean(_flat(now[key])) if key else {}
        was = SB._clean(dict(own, **lay))
        here, change = dict(lay), {}
        for k in set(was) | set(new):
            if key and _like(k, was.get(k), new.get(k)):
                continue
            if k in lay:                                 # a formatting change's own cell
                here.pop(k)
                if new.get(k) is not None:
                    here[k] = new[k]
            else:
                change[k] = new.get(k)
        if key:
            now.pop(key)
        elif lay:
            here = {}                                    # the row was taken out: the formatting change goes with it
        if here:
            now[name] = SB._unflat(here)
        if change or not key:
            data = data or _set_company(config_dir, ws)
            _into_set(data["company"], _global_company(config_dir, ws), name, change, bool(key), held.get(name, ""))
    if data is not None:
        with ES.as_effort(ws.root):
            PRL.save(config_dir, data)
    out = dict(got)
    out["style_defs"] = now
    return out


def _like(k, a, b):
    import stylestock as SK
    return SK._norm(k, a) == SK._norm(k, b)


def _into_set(company, glob, name, change, there, waits):
    """One style of the set as the workbook now has it. A cell made blank, or a row taken out, is the Global value again;
    a style only the effort had goes with its row, or waits as a Draft or Retired row when that is what its Status says."""
    import standardsbook as SB
    defs = company.setdefault("style_defs", {})
    key = _pick(defs, name)
    base = glob.get("style_defs") or {}
    old = base.get(_pick(base, name))
    if key is None:
        return
    if not there:
        kept = defs.pop(key)
        if waits:
            meta = company.setdefault("book_meta", {}).setdefault("Styles", {})
            meta.setdefault("_held", {})[key] = _flat(kept)
            meta.setdefault(key, {})["status"] = waits
        elif old is not None:
            defs[key] = copy.deepcopy(old)
        return
    v = _flat(defs[key])
    for k, x in change.items():
        if x is None:
            x = _flat(old).get(k)
        if x is None:
            v.pop(k, None)
        else:
            v[k] = x
    defs[key] = SB._unflat(v)
