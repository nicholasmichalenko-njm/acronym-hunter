"""One record for a style: the Styles page works on the Styles tab (4.110.0; step FS4 of
claude/stationkeeper-formatting-styles-first-direction.md; Nicholas 2026-11-30 18:04 MT: "taking stock of styles and
being able to see them in the application ... having the macro engine work in coordination with it as well").

Before 4.110.0 a style had two homes that did not meet: the Styles page's library (templatelib) and the Styles tab of
the Global Standards workbook (the standard's style_defs). From this release the row on the tab is the record:
- A style saved, renamed, brought in, restored or removed on the Styles page is written as its row (the standard's
  style_defs, which teamlib writes to the workbook on its next tick, merging row by row, 4.56.2).
- A row changed in Excel or by a macro comes back to the page as a new version of the style, labelled "changed in the
  workbook". A row the library does not have comes in as a style ("from the Styles tab").
- The first time (and whenever both sides changed one style), nothing is written over (U1): the tab's row stands and
  the app's style is offered beside it, with three answers (decisions 90, 103): keep mine (the row takes the app's
  values), take the row's as a new version, keep both (the app's under a new name, a row of its own).
- A Draft row (the Stationkeeper Macros' Capture Styles) shows as Draft with Approve; only Approved rows are used (124).

The tab's key is Name and Set together (U2; Nicholas 2026-12-03 22:20 MT, "Name and Set (Recommended)"). The app reads
it since 4.110.0: a set's own row (a second row of a name, with its Set) is kept apart (set_rows). Since 4.130.0 (open
item B25's second half; the Stationkeeper Macros read Name and Set since 1.32.0) the app writes a set's own rows too
(targets): a style one set holds alone, while the library has more than one style set, is written with that Set; a
name the library holds in two lines (4.35.1, another version for some sets) is written as a row per line, the line a
single set holds with its Set, the other with a blank Set (every set). A name with two lines that each sit in several
sets cannot be told apart by one Set cell, and still waits, kept in the app only. A Set a person typed on the tab is
left as it is.

While an effort is open its own library is joined to its own set the same way, never to the Global Standards (4.354.1,
error E21); effortstyles takes the set's styles on to the effort's workbook. Who made a change is the Windows user name, as the macros stamp it (B16).
Rules only (No AI); nothing leaves the PC."""
import getpass, hashlib, json, os

import libstyle as LS
import stylestock as SK

FILE = "styles_tab.json"                     # in the library's folder: what each style and its row were when last joined
KEYS = tuple(k for k, _l, _t in LS.PROPS)
FROM_TAB = "the Styles tab"
WORKBOOK = "changed in the workbook"
CHOICES = (("mine", "Keep mine: the row takes the app's values"), ("theirs", "Take the row's, as a new version"),
           ("both", "Keep both: the app's under a new name"))


# ------------------------------------------------------------------ the tab's key: Name and Set (U2)
def set_rows(rows):
    """The indexes of a Styles tab's set rows. A name's row with a blank Set (in every style set) is the style the
    standard uses, as before; else its first row. Every other row of that name is a set's own row."""
    by = {}
    for k, r in enumerate(rows or []):
        n = str(r.get("Name") or "").strip().casefold()
        if n:
            by.setdefault(n, []).append(k)
    out = set()
    for ks in by.values():
        if len(ks) > 1:
            common = next((k for k in ks if not str(rows[k].get("Set") or "").strip()), ks[0])
            out |= {k for k in ks if k != common}
    return out


def set_row(r, kmap, prop_cols, own):
    """A set's own Styles row, as kept apart: its name, set, status, values and the rest of its cells."""
    import uuid
    import standardsbook as SB
    props = SB._clean({kmap[h]: SB.from_cell(r.get(h)) for h in prop_cols})
    st = str(r.get("Status") or "Approved").strip().capitalize()
    m = {"id": str(r.get("ID") or "").strip() or uuid.uuid4().hex[:10], "other": r.get(SB.OTHER) or "",
         "own": {h: r.get(h) for h in own if r.get(h) is not None}}
    for h, k in (("Category", "category"), ("Changed", "changed"), ("Used on", "used_on"), ("Menu group", "menu_group"),
                 ("Show in menu", "show_in_menu"), ("Notes", "notes"), ("Tags", "tags"), ("Owner", "owner")):
        m[k] = r.get(h) or ""
    return {"name": str(r.get("Name") or "").strip(), "set": str(r.get("Set") or "").strip(),
            "status": st if st in SB.STATUSES else "Approved", "props": props, "meta": m}


def book_rows(extra, keys):
    """The set rows as the workbook's rows, by column (standardsbook.book_rows)."""
    import uuid
    import standardsbook as SB
    out = []
    for x in extra:
        m, props = x.get("meta") or {}, x.get("props") or {}
        r = {"ID": m.get("id") or uuid.uuid4().hex[:10], "Name": x["name"], "Status": x.get("status") or "Approved",
             "Set": x.get("set", "")}
        for h, k in (("Category", "category"), ("Changed", "changed"), ("Used on", "used_on"), ("Menu group", "menu_group"),
                     ("Show in menu", "show_in_menu"), ("Notes", "notes"), ("Tags", "tags"), ("Owner", "owner")):
            r[h] = m.get(k, "")
        for k in keys:
            r[k] = props.get(k)
        r[SB.OTHER] = m.get("other", "")
        r.update(m.get("own") or {})
        out.append(r)
    return out


def set_rows_of(company):
    """The Styles tab's set rows as the app last read them: [{"name", "set", "status", "props", "meta"}]."""
    return [x for x in (((company.get("book_meta") or {}).get("Styles") or {}).get("_sets") or []) if isinstance(x, dict)]


def holders(lib):
    """{style id: [the names of the style sets that hold that version]} and how many style sets the library has."""
    import stylelib as SL
    out, ks = {}, SL.sets(lib)
    for k in ks:
        for iid in k.get("items") or []:
            out.setdefault(iid, []).append(k["name"])
    return out, len(ks)


def targets(lib, its, hold=None, nsets=None):
    """Where each line of one name goes on the tab (4.130.0, B25): [(item, Set, own)] with own True for a set's own
    row and False for the name's standard row (its Set blank, or the one set that holds it alone); None when the
    lines cannot be told apart by one Set cell (two or more lines each in no set or in several): the name waits."""
    if hold is None:
        hold, nsets = holders(lib)
    import stylehistory as SH
    its = sorted(its, key=lambda x: (SH.line_of(x) != "", SH.line_of(x)))
    one = {x["id"]: (hold.get(x["id"]) or [])[0] for x in its if len(hold.get(x["id"]) or []) == 1}
    if len(its) == 1:
        it = its[0]
        return [(it, one.get(it["id"], "") if (nsets or 0) > 1 else "", False)]
    rest = [x for x in its if x["id"] not in one]
    if len(rest) > 1 or len({v.casefold() for v in one.values()}) < len(one):
        return None
    common = rest[0] if rest else its[0]
    return [(x, one.get(x["id"], ""), x is not common) for x in its]


def _key(name, set_name):
    """The join's record of a set's own row: its name and set, lower case."""
    return f"{str(name).casefold()} | {str(set_name).casefold()}"


# ------------------------------------------------------------------ the two homes
def global_now():
    """True while no effort's own set is in use: only then is the library the Global one."""
    try:
        return __import__("effortset").in_global()
    except Exception:  # noqa: BLE001
        return True


def sig(values):
    """A row's or a style's values as compared (stylestock's rules), as a short fingerprint."""
    v = values or {}
    s = json.dumps([[k, SK._norm(k, v.get(k))] for k in KEYS], default=str)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def same(app_values, row_values):
    return not SK.differs(app_values, row_values)


def families(lib):
    """{name, lower case: [the Latest of each line of that name]}: the library's styles by name. A name can have more
    than one line (4.35.1, Create another version: a set's own), each with its own Latest."""
    import stylehistory as SH
    lines = {}
    for i in lib.items:
        if i["kind"] == "style":
            lines.setdefault((i.get("family") or i["id"], SH.line_of(i)), []).append(i)
    out = {}
    for its in lines.values():
        it = max(its, key=lambda x: int(x.get("version") or 0))
        out.setdefault(lib.base_of(it).casefold(), []).append(it)
    return out


def _new_version(lib, it, values, who=None):
    """A new Latest of the style's line with these values, labelled as changed in the workbook; its sets move to it."""
    import stylehistory as SH
    new = SH._on_top(lib, it, values, _who(who), note="Changed on the Styles tab")
    new["label"] = WORKBOOK
    SH._move(lib, it["family"], new["id"])
    lib.save()
    return new


def _path(lib):
    return os.path.join(lib.root, FILE)


def load(lib):
    try:
        with open(_path(lib), encoding="utf-8") as f:
            d = json.load(f) or {}
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(lib, st):
    os.makedirs(lib.root, exist_ok=True)
    p = _path(lib)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1, ensure_ascii=False, sort_keys=True)
    os.replace(p + ".tmp", p)


def row_values(values, old=None):
    """A library style's values as its row holds them: Word's definition and where it was kept left out, and Theme font
    and Linked style left to the library (4.109.0: a learned standard does not hold them). What only the row holds
    (Used on, a value of its own) stays."""
    import stylecells as SC
    v = {k: x for k, x in (values or {}).items()
         if not str(k).startswith("_") and k not in ("source", "file") and k not in SC.LIBRARY_ONLY}
    for k, x in (old or {}).items():
        if k not in KEYS and k not in v:
            v[k] = x
    return v


def from_row(old, row, name):
    """A library style's values with its row's values in place (a row's blank means not set; of the 18 values a style
    sets itself, a blank keeps the library's, as stylestock compares them). Word's definition follows the values."""
    import stylelib as SL
    v = dict(old or {})
    for k in KEYS:
        if k in (row or {}) and row[k] not in (None, ""):
            v[k] = row[k]
        elif k not in LS.SHOWN:
            v.pop(k, None)
    v["_xml"] = SL._xml_for(name, old or {}, v)
    return v


# ------------------------------------------------------------------ what joining would do
def plan(lib, company, st=None):
    """{"write": [(item, row or None)], "read": [(item, row)], "add": [row], "remove": [name], "clash": [(item, row)],
    "waits": [name], "same": [(item, row)]} for the Styles tab as the app last read it (company)."""
    st = load(lib) if st is None else st
    rows = SK.tab(company=company)
    st = {k: v for k, v in st.items() if not k.startswith("_")}
    fams = families(lib)
    out = {k: [] for k in ("write", "read", "add", "remove", "clash", "waits", "same")}
    out["set"], out["own"] = {}, {}                          # 4.130.0: {style id: the Set it is written with}; own rows
    matched = set()
    hold, nsets = holders(lib)
    kept = set()
    for cf, its in fams.items():
        tg = targets(lib, its, hold, nsets)
        if tg is None:
            out["waits"].append(lib.base_of(its[0]))
            matched.add(cf)
            continue
        for it, want, own in tg:
            if own:
                kept.add(_key(cf, want))
                _plan_own(lib, it, want, rows, st, out)
                continue
            out["set"][it["id"]] = want
            _plan_one(lib, it, cf, want, rows, st, out, matched)
    for k, rec in st.items():                                # a set's own row the library no longer has
        if " | " in k and k not in kept and rec.get("lib"):
            r = rows.sets.get(tuple(k.split(" | ", 1))) if hasattr(rows, "sets") else None
            if r is not None and rec.get("row") == sig(r["values"]):
                out["remove"].append((r["name"], r["set"]))
    for cf, row in rows.items():
        if cf in matched:
            continue
        rec = st.get(cf) or {}
        if row["status"] != "Approved":
            continue                                         # a Draft or Retired row: listed greyed, with Approve
        if rec.get("lib") and rec.get("row") == sig(row["values"]):
            out["remove"].append(row["name"])                # taken out of the library, unchanged on the tab
        else:
            out["add"].append(row)
    return out


def _plan_own(lib, it, want, rows, st, out):
    """A line one set holds alone, as that set's own row (4.130.0): the same answers as a name's row."""
    out["own"][it["id"]] = want
    cf = lib.base_of(it).casefold()
    row = (getattr(rows, "sets", {}) or {}).get((cf, want.casefold()))
    rec = st.get(_key(cf, want)) or {}
    v = lib.values(it) or {}
    if row is None:
        if not (rec.get("row") and rec.get("lib") == it["id"]):
            out["write"].append((it, None))                  # else: taken out of the workbook, it stays out
    elif row["status"] == "Retired":
        return
    elif same(v, row["values"]):
        out["same"].append((it, row))
    elif row["status"] == "Draft" and rec.get("row") == sig(row["values"]):
        out["write"].append((it, row))
    elif rec.get("lib") == it["id"] and rec.get("row") != sig(row["values"]):
        out["read"].append((it, row))
    elif rec.get("row") == sig(row["values"]) and rec.get("lib") != it["id"]:
        out["write"].append((it, row))
    else:
        out["clash"].append((it, row))


def _plan_one(lib, it, cf, want, rows, st, out, matched):
    """A name's standard row (as 4.110.0), with the Set it is written with (4.130.0): a row whose Set is blank or the
    one the app last wrote takes the new one; a Set a person typed stays."""
    row = SK.row_of(lib, it, rows)
    if row is not None and row.get("set") and (row["name"].casefold(), row["set"].casefold()) in getattr(rows, "sets", {}):
        row = rows.get(row["name"].casefold())           # the name's row, not a set's own
    rec = st.get(cf) or (st.get(str(it.get("tab_name")).casefold()) if it.get("tab_name") else None) or {}
    matched.add(cf)
    if row is not None:
        matched.add(row["name"].casefold())
    v = lib.values(it) or {}
    rset = str((row or {}).get("set") or "")
    reset = row is not None and rset.casefold() != want.casefold() and (
        not rset or rset.casefold() == str(rec.get("set") or "").casefold())
    if row is None:
        if rec.get("row") and rec.get("lib") == it["id"]:
            return                                       # the row was taken out of the workbook: it stays out (rule 7)
        out["write"].append((it, None))
    elif row["status"] == "Retired":
        return
    elif row["status"] == "Draft" and rec.get("row") == sig(row["values"]):
        if rec.get("lib") == it["id"]:
            out["same"].append((it, row))                # the app's own Draft, waiting for Approve
        else:
            out["write"].append((it, row))               # still a Draft: the app changed it since
    elif row["status"] == "Draft":
        out["clash"].append((it, row))                   # a Draft row of a name the app has: decision 103
    elif same(v, row["values"]):
        renamed = row["name"].casefold() != cf
        out["write" if renamed or reset else "same"].append((it, row))
    elif rec.get("lib") == it["id"] and rec.get("row") != sig(row["values"]):
        out["read"].append((it, row))                    # only the workbook changed it
    elif rec.get("row") == sig(row["values"]) and rec.get("lib") != it["id"]:
        out["write"].append((it, row))                   # only the app changed it
    else:
        out["clash"].append((it, row))                   # both, or never joined: the row stands (U1)


# ------------------------------------------------------------------ doing it
def _now():
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _who(who=None):
    return who or os.environ.get("USERNAME") or getpass.getuser()


def _write_own(company, name, set_name, values, draft=False, approve=False):
    """A set's own row (4.130.0, B25): the row of name and set_name in the tab's kept-apart rows takes these values;
    one is added when there is none (a Draft on the first join, as a name's row is). Returns the values written."""
    import standardsbook as SB
    meta = company.setdefault("book_meta", {}).setdefault("Styles", {})
    own = meta.setdefault("_sets", [])
    key = (str(name).casefold(), str(set_name).casefold())
    x = next((r for r in own if isinstance(r, dict) and (str(r.get("name")).casefold(), str(r.get("set")).casefold()) == key), None)
    before = SB._unflat((x or {}).get("props") or {})
    new = row_values(values, before)
    if x is None:
        import uuid
        x = {"name": name, "set": set_name, "status": "Draft" if draft else "Approved", "props": {},
             "meta": {"id": uuid.uuid4().hex[:10]}}
        own.append(x)
    elif approve:
        x["status"] = "Approved"
    x["props"] = SB._clean(SB._flat({k: v for k, v in new.items() if k in KEYS}))
    x.setdefault("meta", {})["changed"] = f"{_who()} {SB._now()} (app)"
    return new


def _drop_own(company, name, set_name):
    meta = company.setdefault("book_meta", {}).setdefault("Styles", {})
    key = (str(name).casefold(), str(set_name).casefold())
    meta["_sets"] = [r for r in meta.get("_sets") or [] if not (isinstance(r, dict) and
                     (str(r.get("name")).casefold(), str(r.get("set")).casefold()) == key)]


def _write_row(company, name, values, row=None, approve=False, draft=False, set_name=None):
    """The standard's style_defs: the row of name takes these values. A row renamed keeps its ID and cells. draft: the
    row is written as a Draft (kept aside, not used until Approved); approve: a Draft row becomes Approved."""
    defs = company.setdefault("style_defs", {})
    meta = company.setdefault("book_meta", {}).setdefault("Styles", {})
    held = meta.setdefault("_held", {})
    old = row["name"] if row is not None else name
    before = defs.get(old) if old in defs else held.get(old)
    new = row_values(values, before)
    was_draft = old in held and old not in defs
    defs.pop(old, None)
    held.pop(old, None)
    if old != name and isinstance(meta.get(old), dict):
        meta[name] = meta.pop(old)
    if not isinstance(meta.get(name), dict):
        meta[name] = {}
    m = meta[name]
    if set_name is not None:                                 # 4.130.0: the Set the name's row is written with
        m["set"] = set_name
    if draft or (was_draft and not approve):
        held[name] = new
        m["status"] = "Draft"
    else:
        defs[name] = new
        m["status"] = "Approved"
    return new


def _global_ids(config_dir):
    """With an effort's own set open: the ids of the styles in the Global set it starts from. None on a Global set."""
    if global_now():
        return None
    import effortset as ES
    import templatelib as TL
    with ES.as_set(ES.starts(config_dir, os.path.dirname(ES.active()))):
        return {i["id"] for i in TL.Library(config_dir).items if i["kind"] == "style"}


def apply(config_dir, lib, who=None, data=None):
    """Join the library and the Styles tab as plan says (the clashes and the waiting names are left for the person).
    Saves the standard when it changed (the workbook is written on the next tick). Returns the plan with counts."""
    import prodrules as PRL
    import stylelib as SL
    import templatelib as TL
    data = data or PRL.load(config_dir)
    c = data["company"]
    st = load(lib)
    p = plan(lib, c, st)
    changed = False
    first = not st.get("_joined")                           # the first join: a style only the app had is offered as a Draft
    copied = _global_ids(config_dir) if first else None      # 4.354.1: in an effort, only one that came with its Global set
    with lib.transaction():
        for it, row in p["write"]:
            v = lib.values(it) or {}
            name = lib.base_of(it)
            if it["id"] in p["own"]:                         # 4.130.0: a set's own row
                sn = p["own"][it["id"]]
                new = _write_own(c, name, sn, v, draft=first and row is None and (copied is None or it["id"] in copied))
                st[_key(name, sn)] = {"lib": it["id"], "row": sig(new)}
                changed = True
                continue
            want = p["set"].get(it["id"])
            new = _write_row(c, name, v, row, draft=first and row is None and (copied is None or it["id"] in copied), set_name=want)
            for x in lib.items:                              # the row now has the style's name: no version needs another
                if x.get("family") == it.get("family"):
                    x.pop("tab_name", None)
            st[name.casefold()] = {"lib": it["id"], "row": sig(new), "set": want or ""}
            changed = True
        for it, row in p["read"]:
            name = lib.base_of(it)
            nv = _new_version(lib, it, from_row(lib.values(it) or {}, row["values"], name), who)
            if it["id"] in p["own"]:
                st[_key(name, p["own"][it["id"]])] = {"lib": nv["id"], "row": sig(row["values"])}
                continue
            st[name.casefold()] = {"lib": nv["id"], "row": sig(row["values"]), "set": (st.get(name.casefold()) or {}).get("set", "")}
        for row in p["add"]:
            v = dict(row["values"])
            v["_xml"] = SL._xml_for(row["name"], {}, v)
            v["_made"] = "tab"
            it, _s = lib.add("style", row["name"], v, source=v.get("added") or FROM_TAB, summary=TL._summary_style(v), who=_who(who))
            st[row["name"].casefold()] = {"lib": it["id"], "row": sig(row["values"])}
        for name in p["remove"]:
            if isinstance(name, tuple):                      # a set's own row (4.130.0)
                _drop_own(c, *name)
                st.pop(_key(*name), None)
            else:
                c.get("style_defs", {}).pop(name, None)
                st.pop(name.casefold(), None)
            changed = True
        for it, row in p["same"]:
            if it["id"] in p["own"]:
                st[_key(lib.base_of(it), p["own"][it["id"]])] = {"lib": it["id"], "row": sig(row["values"])}
            else:
                st[lib.base_of(it).casefold()] = {"lib": it["id"], "row": sig(row["values"]),
                                                  "set": p["set"].get(it["id"], row.get("set") or "")}
    st["_joined"] = st.get("_joined") or _now()
    save(lib, st)
    if changed:
        PRL.save(config_dir, data)
    p["counts"] = {k: len(p[k]) for k in ("write", "read", "add", "remove", "clash", "waits")}
    return p


def answer(config_dir, lib, iid, choice, new_name=None, who=None):
    """A clash answered (decisions 90, 103): "mine" (the row takes the app's values, Approved), "theirs" (the app
    takes the row's values as a new version; a Draft row is Approved), "both" (the app's style under new_name, a row
    of its own; the row's values a new version of the name). Returns (the style now, state)."""
    import prodrules as PRL
    data = PRL.load(config_dir)
    c = data["company"]
    it = lib.get(iid)
    if it is None:
        return None, "missing"
    name = lib.base_of(it)
    tab = SK.tab(company=c)
    tg = next(((sn, own) for x, sn, own in targets(lib, families(lib).get(name.casefold()) or [it]) or [] if x["id"] == it["id"]),
              None)
    if tg is not None and tg[1]:                             # 4.130.0: the clash is with the set's own row
        return _answer_own(config_dir, data, lib, it, tg[0], tab, choice, new_name, who)
    row = SK.row_of(lib, it, tab)
    if row is not None and row.get("set") and (name.casefold(), row["set"].casefold()) in tab.sets:
        row = tab.get(name.casefold())
    if row is None:
        return it, "no row"
    st = load(lib)
    keep_set = (st.get(name.casefold()) or {}).get("set", row.get("set") or "")
    with lib.transaction():
        if choice == "mine":
            new = _write_row(c, name, lib.values(it) or {}, row, approve=True)
            st[name.casefold()] = {"lib": it["id"], "row": sig(new), "set": keep_set}
            out = it
        elif choice in ("theirs", "both"):
            if choice == "both":
                import stylelib as SL
                nn = " ".join(str(new_name or "").split()) or f"{name} 2"
                if any(i["kind"] == "style" and lib.base_of(i).casefold() == nn.casefold() for i in lib.items):
                    return None, "taken"
                mine, _s = SL.duplicate(lib, it["id"], nn, who=_who(who))
                new = _write_row(c, nn, lib.values(mine) or {})
                st[nn.casefold()] = {"lib": mine["id"], "row": sig(new)}
            out = _new_version(lib, it, from_row(lib.values(it) or {}, row["values"], name), who)
            _write_row(c, name, row["values"], row, approve=True)
            st[name.casefold()] = {"lib": out["id"], "row": sig(row["values"]), "set": keep_set}
        else:
            return it, "no answer"
    save(lib, st)
    PRL.save(config_dir, data)
    return out, choice


def _answer_own(config_dir, data, lib, it, sn, tab, choice, new_name=None, who=None):
    """The three answers for a set's own row (4.130.0): as for a name's row; keep both makes the app's copy a row of
    its own with the same Set."""
    import prodrules as PRL
    c = data["company"]
    name = lib.base_of(it)
    row = tab.sets.get((name.casefold(), sn.casefold()))
    if row is None:
        return it, "no row"
    st = load(lib)
    with lib.transaction():
        if choice == "mine":
            new = _write_own(c, name, sn, lib.values(it) or {}, approve=True)
            st[_key(name, sn)] = {"lib": it["id"], "row": sig(new)}
            out = it
        elif choice in ("theirs", "both"):
            if choice == "both":
                import stylelib as SL
                nn = " ".join(str(new_name or "").split()) or f"{name} 2"
                if any(i["kind"] == "style" and lib.base_of(i).casefold() == nn.casefold() for i in lib.items):
                    return None, "taken"
                mine, _s = SL.duplicate(lib, it["id"], nn, who=_who(who))
                k = next((k for k in SL.sets(lib) if str(k.get("name")).casefold() == sn.casefold()), None)
                if k is not None:                            # the copy is a member of the set its row names
                    SL.add_to_set(lib, k["id"], [mine["id"]])
                new = _write_row(c, nn, lib.values(mine) or {}, set_name=sn)
                st[nn.casefold()] = {"lib": mine["id"], "row": sig(new), "set": sn}
            out = _new_version(lib, it, from_row(lib.values(it) or {}, row["values"], name), who)
            _write_own(c, name, sn, row["values"], approve=True)
            st[_key(name, sn)] = {"lib": out["id"], "row": sig(row["values"])}
        else:
            return it, "no answer"
    save(lib, st)
    PRL.save(config_dir, data)
    return out, choice


def approve(config_dir, name, who=None):
    """A Draft row Approved (decision 103; U6: everyone may, while no Stationkeeper Admins list exists). The library
    takes it in at the next join. Returns True when a Draft row of that name was there."""
    import prodrules as PRL
    data = PRL.load(config_dir)
    c = data["company"]
    meta = c.setdefault("book_meta", {}).setdefault("Styles", {})
    held = meta.get("_held") or {}
    key = next((n for n in held if n.casefold() == str(name).casefold()), None)
    if key is None:
        return False
    import standardsbook as SB
    c.setdefault("style_defs", {})[key] = SB._unflat(held.pop(key))
    if isinstance(meta.get(key), dict):
        meta[key]["status"] = "Approved"
        meta[key]["changed"] = f"{_who(who)} {SB._now()} (app)"
    PRL.save(config_dir, data)
    return True


def waiting_words(names):
    """The line for the names two styles in the library hold."""
    if not names:
        return ""
    return (f"Kept in the app only, waiting: {', '.join(names[:6])}" + (f" and {len(names) - 6} more" if len(names) > 6 else "")
            + ". Two styles of the library share each name, and each sits in no style set or in several, so one Set cell "
              "on the Styles tab cannot tell them apart. Put each in the sets it is for (one of them in a single set) and "
              "it is written as that set's own row.")
