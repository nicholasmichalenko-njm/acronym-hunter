"""4.380.0 (open item D70): an effort's own set in its workbook, <effort>_Effort_Standards.xlsx, where Word's macros read it.
4.354.1 (error E21) took the set's styles there; its fonts, settings, captions, table looks and types, page setups, numbering,
a style set's own rows and a Global row it deleted stayed behind, so the macros went on using the Global ones.

The workbook says what differs from the Global set the effort starts from, row by row:
- a row the effort changed holds the values that differ (a blank cell means the Global value); a row only the effort has
  holds all of them; a shading or a line it took off is said as none, a switch it turned off as FALSE;
- a Global row the effort does not have is a row with the Status Retired: the macros and the app leave it out;
- on Fonts allowed a row is one font for one use, so a font the effort took off is its own Retired row;
- a page-limited effort's values (rulelimits.preset_layer) are said as the app uses them, over the set's (4.383.0, D119);
- Effort Formatting's changes lie on top, on the same rows.
Read back, a cell goes where it came from: a formatting change's own to the formatting changes, a page-limited value there
too (it is not the set's), the rest into the effort's set. A cell made blank, or a row taken out, is the Global value again. The Global set is never written.

    rows(config_dir, ws)              what the set says, in the standard's own shape (with book_meta for the rest of a row)
    moved(config_dir, ws, kept)       True when the workbook last written (kept: ws "effort_book") says something else
    under(part, layer)                the set's part with the formatting changes on top: what the workbook holds
    read(config_dir, ws, tid, part, book)   one volume's reading into the formatting changes and the set; standardsbook.apply's answer

Not said, because a blank means the Global value: a number, a word or a font size the effort left empty where the Global set
has one. Standard library only. Rules only (No AI); nothing leaves the PC."""
import copy
import json
import uuid

import effortset as ES

CELLS = ("id", "category", "changed", "set", "menu_group", "show_in_menu", "notes", "tags", "owner")
LISTS = ("Heading numbering", "List numbering", "Captions")     # held as lists: a formatting change holds the whole list
NAMES = {"Heading numbering": ("style",), "List numbering": ("list", "level"), "Captions": ("label", "part"),
         "Table types": ("name",), "Page setups": ("name",)}     # what tells a row apart is on it, changed or not
NOT_SAID = ("added", "source", "file")
FONTS = "Fonts allowed"
SIZES = ("min_size", "max_size", "rfp_ref")


# ------------------------------------------------------------------ the two sets, as rows
def _company(config_dir, ws):
    import prodrules as PRL
    with ES.as_effort(ws.root):
        return PRL.load(config_dir)


def _global(config_dir, ws):
    import prodrules as PRL
    with ES.as_set(ES.starts(config_dir, ws.root)):
        return PRL.load(config_dir)["company"]


def _limited(config_dir, ws):
    """What being page-limited sets for this effort: over its own set, under its formatting changes, as in for_effort."""
    import ruleset as RS
    return RS.preset_layer(config_dir, ws).get("variables") or {}


def _paths():
    import standardsbook as SB
    return {s: p for s, p, _shape, _k in SB.SHEETS}


def _deep(d, prefix=""):
    """{"edges.top": value}: every value of a row by its path."""
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict) and v:
            out.update(_deep(v, f"{prefix}{k}."))
        else:
            out[prefix + str(k)] = v
    return out


def _un(flat):
    out = {}
    for k, v in flat.items():
        *up, last = k.split(".")
        d = out
        for p in up:
            if not isinstance(d.get(p), dict):
                d[p] = {}
            d = d[p]
        d[last] = v
    return out


def _meta(c, sheet):
    return (c.get("book_meta") or {}).get(sheet) or {}


def _state(c, sheet, rows=None):
    """{name, lower case: (name, Status, {path: value}, kept aside)}. rows: a reading's own, where it has them."""
    import bookshape as BS
    import standardsbook as SB
    meta, out = _meta(c, sheet), {}
    for n, p in SB.rows_of(c, sheet) if rows is None else rows:
        out.setdefault(n.casefold(), (n, "Approved", _deep(p), False))
    for n, p in (meta.get("_held") or {}).items():
        st = str((meta.get(n) or {}).get("status") or "Draft")
        if st == "Approved" and n.casefold() not in BS.MACRO_LOOKS:     # a look a table type names: its row comes from the type
            continue
        out.setdefault(n.casefold(), (n, st, _deep(p), True))
    return out


def _n(key, v):
    """A value as compared."""
    import stylestock as SK
    k = key.rsplit(".", 1)[-1]
    if isinstance(v, str) and v.strip().casefold() == "none":
        return "none"
    if isinstance(v, (list, tuple)):
        if k == "roles":
            return json.dumps(sorted(map(str, v)))
        if k != "tabs":
            return json.dumps([float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else x for x in v], default=str)
    return SK._norm(k, v)


def _like(key, a, b):
    return _n(key, a) == _n(key, b)


def _lineless(key):
    """A line or a shading: one that is taken away is said as none."""
    k = key.rsplit(".", 1)[-1]
    return ".edges." in "." + key or k in ("fill", "shading", "char_shading") or k.startswith("border_")


def _differs(mine, glob):
    out = {}
    for k in list(mine) + [k for k in glob if k not in mine]:
        v, g = mine.get(k), glob.get(k)
        if k in NOT_SAID or _like(k, v, g):
            continue
        if v in (None, "", [], {}):
            v = "none" if _lineless(k) else False if g is True else None
        if v is not None:
            out[k] = v
    return out


# ------------------------------------------------------------------ what the set says
def rows(config_dir, ws):
    if ws is None or not ES.has(getattr(ws, "root", "")):
        return {}
    import effortformat as EFM
    import prodrules as PRL
    import standardsbook as SB
    c, g = _company(config_dir, ws)["company"], _global(config_dir, ws)
    lay, paths = EFM.layer(ws), _paths()
    for sheet in LISTS:                                  # a list among the formatting changes stands in place of the set's
        if SB._dig(lay, paths[sheet]) is not None:
            SB._put(c, paths[sheet], copy.deepcopy(SB._dig(lay, paths[sheet])))
    if lay.get("fonts"):
        c["fonts"] = PRL.merge(c.get("fonts") or {}, lay["fonts"])
    part, metas = {}, {}
    for sheet, path in paths.items():
        if sheet == FONTS:
            _say_fonts(part, metas, c, g)
        else:
            _say_rows(part, metas, sheet, path, c, g)
    _say_sets(part, metas, c, g)
    var, base = dict(c.get("variables") or {}, **_limited(config_dir, ws)), g.get("variables") or {}
    said = {k: v for k, v in var.items() if v not in (None, "") and not _like("", v, base.get(k))}
    if said:
        part["variables"] = said
    for key, _lab in SB.SETTING_ROWS:
        p = key.split(".")
        if SB._dig(c, p) is not None and bool(SB._dig(c, p)) != bool(SB._dig(g, p)):
            SB._put(part, p, bool(SB._dig(c, p)))
    if not part and not metas:
        return {}
    part["book_meta"] = metas
    return json.loads(json.dumps(part))


def _say_rows(part, metas, sheet, path, c, g):
    import standardsbook as SB
    mine, glob = _state(c, sheet), _state(g, sheet)
    said, held, cells, meta = {}, {}, {}, _meta(c, sheet)
    for k in list(mine) + [k for k in glob if k not in mine]:
        m, o = mine.get(k), glob.get(k)
        if m is None:
            if o[1] == "Approved":
                held[o[0]], cells[o[0]] = {}, {"status": "Retired"}
            continue
        name, status, vals, aside = m
        d = {x: v for x, v in vals.items() if x != "added"} if o is None else _differs(vals, o[2])
        if sheet == "Table types" and o is not None:
            _say_looks(d, vals, o[2], c)
        if not d and (o is None or o[1] == status):
            continue
        for x in NAMES.get(sheet, ()):
            if vals.get(x) not in (None, ""):
                d[x] = vals[x]
        own = meta.get(name) if isinstance(meta.get(name), dict) else {}
        cells[name] = {x: own[x] for x in CELLS if own.get(x)}
        if vals.get("added"):                                # captured in Word: the row says where from
            note = cells[name].get("notes", "")
            cells[name]["notes"] = note if vals["added"] in note else "; ".join(x for x in (note, vals["added"]) if x)
        if aside:
            cells[name]["status"], held[name] = status, d
        else:
            said[name] = d
    if sheet == "Table types":
        _say_kinds(said, mine, glob, part.get("row_types") or {})
        _say_shared(said, mine, glob, c)
    if said:
        SB._put(part, path, _shape(sheet, said, c))
    if held:
        cells["_held"] = held
    if cells:
        metas[sheet] = cells


def _shape(sheet, said, c):
    """The rows said, as the standard holds that part."""
    import standardsbook as SB
    if sheet == "List numbering":                          # a level is told by its place: the ones before it are there, blank
        out = []
        for lst in SB._dig(c, ("list_numbering", "lists")) or []:
            nm = lst.get("name", "List")
            got = [said.get(f"{nm} {i}") for i in range(1, len(lst.get("levels") or []) + 1)]
            while got and got[-1] is None:
                got.pop()
            if got:
                out.append({"name": lst.get("name", ""), "levels": [_un({k: v for k, v in (x or {}).items() if k not in ("list", "level")}) for x in got]})
        return out
    if sheet in LISTS:
        return [_un(d) for d in said.values()]
    return {name: _un(d) for name, d in said.items()}


def _say_looks(d, mine, glob, c):
    """A value a Global table type changes for a kind of row and the effort's does not: the kind's own look is said. One only
    the effort's changes is always said, off and no line too: the Global type uses the kind's own there."""
    for k, v in mine.items():
        if k.startswith("override.") and k not in glob:
            d[k] = "none" if v is None and _lineless(k) else v
    for k in glob:
        if k.startswith("override.") and k not in mine:
            _o, role, key = k.split(".", 2)
            base = _deep((c.get("row_types") or {}).get(role)).get(key)
            d.pop(k, None)
            if base is not None or _lineless(key):
                d[k] = "none" if base is None else base


def _say_kinds(said, mine, glob, looks):
    """A look a Global table type names holds the whole look, the kind's own values with it: a value the effort changes on
    the kind's own look is said on the type's too, or the Global one would stay there."""
    for role, v in looks.items():
        for k, (name, _st, vals, _aside) in mine.items():
            own = f"override.{role}."
            if k in glob and any(x.startswith(own) for x in list(vals) + list(glob[k][2])):
                more = {own + x: vals.get(own + x, y) for x, y in _deep(v).items()}
                more = {x: "none" if y is None and _lineless(x) else y for x, y in more.items()}
                if more:
                    said.setdefault(name, {"name": vals["name"]} if vals.get("name") else {}).update(more)


def _say_shared(said, mine, glob, c):
    """Two Global types with the same change of a kind of row share one look in the workbook: where the effort changes it
    for one, the other's is said too, or the macros would change both."""
    of = lambda vals, role: {k: v for k, v in vals.items() if k.startswith(f"override.{role}.")}      # noqa: E731
    for name in list(said):
        o = glob.get(name.casefold())
        for role in {k.split(".")[1] for k in said[name] if k.startswith("override.")} if o else ():
            was, base = of(o[2], role), _deep((c.get("row_types") or {}).get(role))
            for k, other in glob.items():
                if was and k != name.casefold() and k in mine and of(other[2], role) == was:
                    have, own = of(said.get(mine[k][0], {}), role), of(mine[k][2], role)     # what it says already stays as said
                    vals = {x: own.get(x, base.get(x.split(".", 2)[2])) for x in of(said[name], role)}
                    vals = vals if have else dict(vals, **own)
                    vals = {x: "none" if v is None and _lineless(x) else v for x, v in vals.items() if x not in have}
                    if not vals:
                        continue
                    if mine[k][2].get("name"):
                        vals["name"] = mine[k][2]["name"]
                    said.setdefault(mine[k][0], {}).update(vals)


def _say_sets(part, metas, c, g):
    """A style set's own rows (Name and Set)."""
    mine, glob = _sets(c), _sets(g)
    out = []
    for k in list(mine) + [k for k in glob if k not in mine]:
        m, o = mine.get(k), glob.get(k)
        if m is None:
            if (o.get("status") or "Approved") == "Approved":
                out.append({"name": o["name"], "set": o.get("set", ""), "status": "Retired", "props": {}, "meta": {"id": (o.get("meta") or {}).get("id", "")}})
            continue
        vals = _deep(m.get("props"))
        d = vals if o is None else _differs(vals, _deep(o.get("props")))
        if o is None or d or (m.get("status") or "Approved") != (o.get("status") or "Approved"):
            out.append(dict(copy.deepcopy(m), props=d))
    if not out:
        return
    st = metas.setdefault("Styles", {})
    st["_sets"] = out
    defs = part.setdefault("style_defs", {})
    for x in out:                                          # the name's row for every set stands beside it, or the set's
        n = _pick(c.get("style_defs") or {}, x["name"]) or x["name"]     # row would be read as that one
        if _pick(defs, n) is None and _pick(st.get("_held") or {}, n) is None:
            defs[n] = {}
            at = _meta(c, "Styles").get(n) or {}
            st[n] = {k: at[k] for k in ("id", "set") if at.get(k)}


def _sets(c):
    import stylerows as SR
    return {(x.get("name", "").casefold(), str(x.get("set") or "").casefold()): x for x in SR.set_rows_of(c)}


# ------------------------------------------------------------------ Fonts allowed: one row per font and use
def _uses(row):
    import bookshape as BS
    u = " ".join(str(row.get("Used for") or "any").split()).casefold()
    return tuple(x for x in (BS.ALL_USES if u in ("any", "") else (BS.USES.get(u),)) if x)


def _names(v):
    v = (v or {}).get("fonts") or []
    return [v] if isinstance(v, str) else [str(x) for x in v]


def _has(names, font):
    return font.casefold() in {x.casefold() for x in names}


def _say_fonts(part, metas, c, g):
    import bookwrite as BW
    mine, glob = c.get("fonts") or {}, g.get("fonts") or {}
    typed = [r for r in _meta(g, FONTS).get("_plain_rows") or [] if str(r.get("Status") or "Approved").strip().casefold() in ("approved", "")]
    said, off = set(), {}
    for use in list(mine) + [u for u in glob if u not in mine]:
        m, o = mine.get(use) or {}, glob.get(use) or {}
        if sorted(x.casefold() for x in _names(m)) != sorted(x.casefold() for x in _names(o)) or any(not _like(k, m.get(k), o.get(k)) for k in SIZES):
            said.add(use)
        for f in _names(o):
            if _has(_names(m), f):
                continue
            word = BW.USE_WORDS.get(use, use)
            r = next((r for r in typed if str(r.get("Name") or "").strip().casefold() == f.casefold() and use in _uses(r)), None)
            if r is not None and len(_uses(r)) > 1:          # one Global row for any use: it goes, and the uses that keep the
                word = r.get("Used for") or ""               # font say so
                said |= {u for u in _uses(r) if _has(_names(mine.get(u)), f)}
            off[(f, word)] = {"ID": uuid.uuid5(uuid.NAMESPACE_OID, f"{FONTS}|{f}|{word}").hex[:10], "Name": f, "Volume": "",
                              "Status": "Retired", "Used for": word}
    fonts = {u: {k: v for k, v in mine[u].items() if v not in (None, "", [])} for u in mine if u in said and _names(mine[u])}
    if fonts:
        part["fonts"] = fonts
    if off:
        metas[FONTS] = {"_plain_rows": list(off.values())}


def _font_rows(rows):
    """{use: ([Approved fonts], {the Retired ones, lower case})} of the tab's rows."""
    out = {}
    for r in rows or ():
        f, st = str(r.get("Name") or "").strip(), str(r.get("Status") or "Approved").strip().casefold()
        for u in _uses(r) if f else ():
            on, off = out.setdefault(u, ([], set()))
            if st == "retired":
                off.add(f.casefold())
            elif st in ("approved", "") and not _has(on, f):
                on.append(f)
    return out


def _take_fonts(part, held, layer, got, company, glob):
    """The fonts a person changed: the Approved ones here, and the Global ones that are not Retired here, as the macros
    lay the two workbooks over each other."""
    was, now = _font_rows(_meta(held, FONTS).get("_plain_rows")), _font_rows(_meta(got, FONTS).get("_plain_rows"))
    lay, out, changed = layer.get("fonts") or {}, {}, False
    for use in dict.fromkeys(list(held.get("fonts") or {}) + list(was) + list(now) + list(lay)):
        h, n = (held.get("fonts") or {}).get(use) or {}, (got.get("fonts") or {}).get(use) or {}
        on, off = now.get(use, ([], set()))
        same = sorted(x.casefold() for x in on) == sorted(x.casefold() for x in _names(h)) and off == was.get(use, ([], set()))[1]
        if same and all(_like(k, h.get(k), n.get(k)) for k in SIZES):
            if use in lay:
                out[use] = lay[use]
            continue
        o = (glob.get("fonts") or {}).get(use) or {}
        if not on and not off:
            new = copy.deepcopy(o)
            if use in lay:
                continue                                       # the formatting change goes with its rows
        else:
            new = dict(copy.deepcopy(lay.get(use) or (company.get("fonts") or {}).get(use) or {}))
            new["fonts"] = (on + [f for f in _names(o) if f.casefold() not in off and not _has(on, f)]) or None
            for k in SIZES:
                if not _like(k, h.get(k), n.get(k)):
                    new[k] = n.get(k) if n.get(k) not in (None, "") else o.get(k)
        if use in lay:
            out[use] = new
        else:
            company.setdefault("fonts", {})[use] = new
            changed = True
    got.pop("fonts", None)
    if out:
        got["fonts"] = out
    return changed


# ------------------------------------------------------------------ written, and read back
def moved(config_dir, ws, kept):
    return (kept.get("values") or kept.get("styles") or {}) != rows(config_dir, ws)     # "styles": written by 4.354.1 to 4.379.0


def under(part, layer):
    import prodrules as PRL
    return PRL.merge(copy.deepcopy(part), layer) if part else layer


def _pick(d, name):
    return next((n for n in d if n.casefold() == name.casefold()), None)


def read(config_dir, ws, tid, part, book):
    """book: one volume's reading (standardsbook.split_volumes). part: what rows() said when the workbook was written."""
    import effortformat as EFM
    import prodrules as PRL
    import standardsbook as SB
    layer, own = EFM.layer(ws, tid), not tid and ES.has(getattr(ws, "root", ""))
    part = part or {} if own else {}
    held = under(part, layer)
    if own:
        _beside(part, book)
    res = SB.apply(held, None, book, removed_answer="drop")
    got = res["company"]
    if own and not res["problems"]:
        data, glob = _company(config_dir, ws), _global(config_dir, ws)
        company, changed = data["company"], False
        for sheet, path in _paths().items():
            if sheet in res["rows"]:
                changed |= _take_fonts(part, held, layer, got, company, glob) if sheet == FONTS else \
                    _take_rows(sheet, path, part, held, layer, got, company, glob, res["rows"][sheet], book)
        if "Styles" in res["rows"]:
            changed |= _take_sets(part, got, company, glob)
        changed |= _take_settings(part, layer, got, company, glob, book, _limited(config_dir, ws))
        if changed:
            with ES.as_effort(ws.root):
                PRL.save(config_dir, data)
    got.pop("book_meta", None)
    EFM.set_layer(ws, got, tid)
    return res


def _beside(part, book):
    """A style set's row whose name has lost its row for every set is still that set's own."""
    rows_ = book["sheets"].get("Styles")
    metas = _meta(part, "Styles")
    for x in metas.get("_sets") or []:
        same = [r for r in rows_ or () if str(r.get("Name") or "").strip().casefold() == x["name"].casefold()]
        if same and all(any(str(r.get("Set") or "").strip().casefold() == str(y["set"]).casefold() for y in metas["_sets"]
                            if y["name"].casefold() == x["name"].casefold()) for r in same):
            n = _pick(part.get("style_defs") or {}, x["name"]) or x["name"]
            rows_.insert(0, {"Name": n, "Status": "Approved", "Set": (metas.get(n) or {}).get("set", "")})


def _take_rows(sheet, path, part, held, layer, got, company, glob, read_, book):
    import standardsbook as SB
    was, now, ours = _state(held, sheet), _state(got, sheet, read_), _state(part, sheet)
    if sheet == "Table looks":
        for name, key in book.get("lines_off") or ():
            if name.casefold() in now:
                now[name.casefold()][2][key] = "none"
    if sheet == "Table types":
        _same_looks(was, now, held, got, company)
    whole = sheet in LISTS and SB._dig(layer, path) is not None     # the formatting changes hold the list: it goes back there
    lay, g, changed = _state(layer, sheet), _state(glob, sheet), False
    keep = {} if sheet not in LISTS else None                        # the rows of a map that stay formatting changes
    for k in dict.fromkeys(list(was) + list(now)):
        w, n = was.get(k), now.get(k)
        if whole:
            continue
        if keep is not None and k not in ours and not (n and n[3]):
            if n:                                                    # a formatting change's row, or one typed in
                keep[n[0]] = n[2]
            continue
        mine = lay[k][2] if k in lay else {}
        here, change = dict(mine), {}
        for x in dict.fromkeys(list(w[2] if w else ()) + list(n[2] if n else ())):
            a, b = w[2].get(x) if w else None, n[2].get(x) if n else None
            if _like(x, a, b) or (x == "name" and a in (None, "") and b == n[0]):
                continue
            if x in mine:
                here.pop(x)
                if b is not None:
                    here[x] = b
            else:
                change[x] = b
        if n and here and not n[3]:
            keep[n[0]] = here
        if change or not n or not w or (w[1], w[3]) != (n[1], n[3]):
            _into_set(company, sheet, path, k, w, n, change, g)
            changed = True
    if whole:
        kept = []
        for n in now.values():                                       # a Global row brought back joins it with its values
            if not n[3]:
                kept.append((n[0], n[2] if n[0].casefold() in lay or n[0].casefold() not in g else dict(g[n[0].casefold()][2], **n[2])))
        SB._put(got, path, SB._dig(SB.put_rows({}, sheet, kept), path))
    elif keep is None:
        _drop(got, path)
    else:
        SB._put(got, path, {n: _un(v) for n, v in keep.items()})
    return changed


def _drop(d, path):
    for p in path[:-1]:
        d = d.get(p) or {}
    d.pop(path[-1], None)


def _same_looks(was, now, held, got, company):
    """A kind of row a table type changes, as read back: a value the kind's own look says too is not on the type's look
    (bookshape), and a line that look has off is on it. Neither is a change."""
    looks = {role: _deep(v) for role, v in (company.get("row_types") or {}).items()}
    over = {(t, role): _deep(v) for t, ty in (company.get("table_types") or {}).items() for role, v in (ty.get("override") or {}).items()}
    read_ = {role: _deep(v) for role, v in (got.get("row_types") or {}).items()}
    for k, n in now.items():
        w = was[k][2] if k in was else {}
        for x in [x for x in list(w) + list(n[2]) if x.startswith("override.") and x.count(".") > 1]:
            _o, role, key = x.split(".", 2)
            mine = (_pick(company.get("table_types") or {}, k) or "", role)
            if x not in n[2] and (_like(key, w[x], read_.get(role, {}).get(key)) or key not in over.get(mine, ())):
                n[2][x] = w[x]
            elif x not in n[2]:
                continue
            elif n[2][x] is None:
                if x not in w and looks.get(role, {}).get(key) is None:
                    n[2].pop(x)
                else:
                    n[2][x] = "none"
            elif x not in w and _like(key, n[2][x], looks.get(role, {}).get(key)):
                n[2].pop(x)


def _into_set(company, sheet, path, k, w, n, change, g):
    """One row of the set as the workbook now has it."""
    import standardsbook as SB
    meta = company.setdefault("book_meta", {}).setdefault(sheet, {})
    waits = meta.setdefault("_held", {})
    mine = _state(company, sheet).get(k)
    base = g.get(k)
    held_as = _pick(waits, k)
    name = mine[0] if mine else base[0] if base else n[0] if n else w[0]
    if n is None:                                                     # the row was taken out: as the Global set has it
        vals, aside, status = (base[2], base[3], base[1]) if base else (None, False, "")
    else:
        status, aside = n[1], n[3]
        if mine and (not w or w[3] == n[3] or n[3]):
            vals = dict(mine[2])
            for x, v in change.items():
                v = (base[2].get(x) if base else None) if v is None else v
                v = None if v == "none" and "edges." in x else v
                if v is None and "edges." not in x:
                    vals.pop(x, None)
                else:
                    vals[x] = v
        else:                                                         # brought in, or back: the Global values and its own
            vals = dict(base[2] if base else {}, **{x: v for x, v in n[2].items() if v is not None})
    if held_as is not None:
        waits.pop(held_as)
    if vals is not None and aside:
        waits[name] = vals if sheet != "Styles" else SB._flat(_un(vals))
        meta.setdefault(name, {})["status"] = status
    elif isinstance(meta.get(name), dict) and meta[name].get("status"):
        meta[name]["status"] = "Approved"
    if not waits:
        meta.pop("_held")
    gone = vals is None or aside
    if sheet not in LISTS:
        d = SB._dig(company, path)
        if not isinstance(d, dict):
            SB._put(company, path, {})
            d = SB._dig(company, path)
        key = _pick(d, name)
        if not gone:
            d[key or name] = _un(vals)
        elif key is not None:
            d.pop(key)
        return
    out, order = [(r, p) for r, p in SB.rows_of(company, sheet)], list(g)
    at = next((i for i, (r, _p) in enumerate(out) if r.casefold() == k), None)
    if at is not None:
        out.pop(at)
    elif k in order:
        at = next((i for i, (r, _p) in enumerate(out) if r.casefold() in order and order.index(r.casefold()) > order.index(k)), len(out))
    else:
        at = max([i + 1 for i, (_r, p) in enumerate(out) if vals and p.get("list") == vals.get("list")] or [len(out)])
    if not gone:
        out.insert(at, (name, _un(vals)))
    SB._put(company, path, SB._dig(SB.put_rows(company, sheet, out), path))


def _take_sets(part, got, company, glob):
    import stylerows as SR
    was, now, g = {(k, s): x for (k, s), x in _sets(part).items()}, _sets(got), _sets(glob)
    out, changed = [x for x in SR.set_rows_of(company)], False
    for k in dict.fromkeys(list(was) + list(now)):
        w, n = was.get(k), now.get(k)
        a, b = _deep((w or {}).get("props")), _deep((n or {}).get("props"))
        diff = {x: b.get(x) for x in dict.fromkeys(list(a) + list(b)) if not _like(x, a.get(x), b.get(x))}
        if w and n and not diff and w.get("status") == n.get("status"):
            continue
        at = next((i for i, x in enumerate(out) if (x["name"].casefold(), str(x.get("set") or "").casefold()) == k), None)
        base = _deep((g.get(k) or {}).get("props"))
        if n is None:
            new = copy.deepcopy(g.get(k))
        elif at is None:
            new = dict(copy.deepcopy(n), props=_un(dict(base, **{x: v for x, v in b.items() if v is not None})))
        else:
            vals = _deep(out[at].get("props"))
            for x, v in diff.items():
                v = base.get(x) if v is None else v
                vals.pop(x, None) if v is None else vals.update({x: v})
            new = dict(copy.deepcopy(out[at]), status=n.get("status") or "Approved", props=_un(vals))
        out[len(out) if at is None else at:len(out) if at is None else at + 1] = [new] if new else []
        changed = True
    if changed:
        company.setdefault("book_meta", {}).setdefault("Styles", {})["_sets"] = out
    return changed


def _take_settings(part, layer, got, company, glob, book, limited=()):
    import standardsbook as SB
    if SB.SETTINGS not in book["sheets"]:
        return False
    cells = {str(r.get("Name") or "").strip(): SB.from_cell(r.get("Value")) for r in book["sheets"][SB.SETTINGS]}
    var, lay, changed = got.setdefault("variables", {}), layer.get("variables") or {}, False
    for n, v in (part.get("variables") or {}).items():
        new = cells.get(n)
        if n in lay:
            continue
        var.pop(n, None)
        if new in (None, ""):
            new = (glob.get("variables") or {}).get(n)
        if _like("", new, v):
            continue
        if n in limited:                                              # over the set's value, so only a formatting change wins
            if new not in (None, ""):
                var[n] = new
            continue
        company.setdefault("variables", {})[n] = new
        changed = True
    for n in lay:
        if n not in cells:                                            # its row was taken out
            var.pop(n, None)
    for key, lab in SB.SETTING_ROWS:
        p = key.split(".")
        v = SB._dig(part, p)
        if v is None or SB._dig(layer, p) is not None:
            continue
        new = bool(SB._dig(glob, p)) if cells.get(lab) is None else bool(cells[lab])
        _drop(got, p)
        if new != v:
            SB._put(company, p, new)
            changed = True
    return changed
