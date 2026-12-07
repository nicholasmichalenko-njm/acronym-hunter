"""Styles, taking stock (4.97.0; claude/stationkeeper-formatting-styles-first-direction.md, step FS1; Nicholas
2026-11-30 18:04: "first and foremost, taking stock of styles and being able to see them in the application").

A style has two homes that do not meet yet: the Styles page's library (templatelib) and the Styles tab of the Global
Standards workbook (the standard's style_defs, with its Draft and Retired rows kept aside in book_meta). This module
only reads both and says, for each style, where it is kept: on the Styles tab and in the app with the same values, in
both with other values, in the app only, or on the Styles tab only. It also counts the names that two sets each hold
with other values (the number open point U2 of the direction page waits for), and renames a style in the library.

Nothing is merged or moved, and nothing is written to the workbook: joining the two homes is step FS4. A style is
matched to its row by name alone (not by Set). A style renamed here remembers the name its row still has on the tab
("tab_name", an optional key on the library item), so it stays matched until the row is renamed there.
Standard library and lxml only. Rules only (No AI); nothing leaves the PC."""
import json, re

import libstyle as LS
import stylelib as SL

SHEET = "Styles"
BOTH, DIFFER, APP, TAB = "both", "differ", "app", "tab"
WHERE = (("", "Kept anywhere"), (TAB, "On the Styles tab"), (APP, "In the app only"), (DIFFER, "In both and different"))
WORDS = {BOTH: "Styles tab and app", DIFFER: "Both, and they differ", APP: "App only", TAB: "Styles tab only"}
STATUSES = ("Approved", "Draft", "Retired")
WORDS_OWN = re.compile(r"^(normal|heading [1-9]|title|subtitle|caption|toc [1-9]|toc heading|header|footer|list paragraph|"
                       r"default paragraph font|table normal|no list)$", re.I)     # Word's own names, for a style kept with no definition


def _unflat(props):
    """A row kept aside holds its values as the workbook's columns name them ("edges.top"): as the standard nests them."""
    import standardsbook as SB
    return SB._unflat(props or {})


def tab(config_dir=None, company=None):
    """The Styles tab as the app last read it: {name, lower case: {"name", "status", "values", "set"}}. Approved rows
    are the standard's styles; Draft and Retired rows are the ones kept aside. Only read."""
    if company is None:
        import prodrules as PRL
        company = PRL.load(config_dir)["company"]
    meta = (company.get("book_meta") or {}).get(SHEET) or {}
    out = {}

    def row(name, values, status):
        m = meta.get(name) if isinstance(meta.get(name), dict) else {}
        st = str(m.get("status") or status)
        out[str(name).casefold()] = {"name": str(name), "status": st if st in STATUSES else status,
                                     "values": values if isinstance(values, dict) else {}, "set": str(m.get("set") or "")}
    for name, values in (company.get("style_defs") or {}).items():
        row(name, values, "Approved")
    for name, props in (meta.get("_held") or {}).items():
        if str(name).casefold() not in out:
            row(name, _unflat(props), "Draft")
    out = Tab(out)
    for x in meta.get("_sets") or []:                        # 4.130.0 (B25): a set's own rows, by Name and Set
        if isinstance(x, dict) and x.get("name") and x.get("set"):
            st = str(x.get("status") or "Approved")
            out.sets[(str(x["name"]).casefold(), str(x["set"]).casefold())] = {
                "name": str(x["name"]), "status": st if st in STATUSES else "Approved",
                "values": _unflat(x.get("props") or {}), "set": str(x["set"])}
    return out


class Tab(dict):
    """The tab's rows by name (the standard's row of each name), with .sets: {(name, set), lower case: row} for the
    rows a style set has of its own (4.130.0, open item B25). Iterating gives the names' rows only, as before."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.sets = {}


# ------------------------------------------------------------------ comparing a style with its row
def _norm(key, v):
    """A value as compared: not set, off and empty are the same; a color with or without #; numbers to two places."""
    if v is None or v is False or v == "" or v == [] or v == {}:
        return "paragraph" if key == "type" else None
    if key == "based_on" and str(v).strip().casefold() in ("normal", "default paragraph font"):
        return None                                          # Word's own starting style: the same as naming none
    if key == "color" or key == "shading":
        t = str(v).lstrip("#").upper()
        return None if t in ("AUTO", "NONE") else t
    if key == "jc":
        return {"start": "left", "end": "right", "justify": "both"}.get(str(v).lower(), str(v).lower())
    if key == "tabs" and not isinstance(v, str):
        try:
            return SL.tabs_text(v)
        except (TypeError, ValueError, IndexError):
            return json.dumps(v, sort_keys=True, default=str)
    if isinstance(v, bool):
        return True
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    if isinstance(v, (list, dict)):
        return json.dumps(v, sort_keys=True, default=str)
    t = " ".join(str(v).split())
    try:
        return round(float(t), 2)
    except ValueError:
        return t.casefold()


def _say(v):
    if v is None or v == "":
        return "not set"
    if v is True:
        return "on"
    if v is False:
        return "off"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v) if not isinstance(v, (list, dict)) else json.dumps(v, default=str)


def differs(app_values, tab_values):
    """[(what, the row says, the app has)] for each of the style values (libstyle.PROPS) the two do not agree on."""
    out = []
    a, t = app_values or {}, tab_values or {}
    for key, label, _kind in LS.PROPS:
        if key in LS.SHOWN and _norm(key, t.get(key)) is None:
            continue                                         # 4.109.0: the 18 are compared where the row holds one
        if _norm(key, a.get(key)) != _norm(key, t.get(key)):
            out.append((label, _say(t.get(key)), _say(a.get(key))))
    return out


def row_of(lib, it, rows):
    """The tab's row for a library style: by its name, else by the name it had on the tab before it was renamed here."""
    own = getattr(rows, "sets", None)
    if own:                                                  # 4.130.0: a line a set holds alone has its set's own row
        for k in SL.sets_of(lib, it["id"]):
            r = own.get((lib.base_of(it).casefold(), k["name"].casefold()))
            if r is not None:
                return r
    r = rows.get(lib.base_of(it).casefold())
    if r is None and it.get("tab_name"):
        r = rows.get(str(it["tab_name"]).casefold())
    return r


def where_of(lib, it, rows, values=None):
    """{"where": both / differ / app, "status", "row": the tab's row or None, "diff": [(what, row, app)]}."""
    r = row_of(lib, it, rows)
    if r is None:
        return {"where": APP, "status": "", "row": None, "diff": []}
    d = differs(values if values is not None else (lib.values(it) or {}), r["values"])
    return {"where": DIFFER if d else BOTH, "status": r["status"], "row": r, "diff": d}


def tab_only(lib, rows):
    """The tab's rows no library style matches, by name."""
    have = set()
    for i in lib.items:
        if i["kind"] == "style":
            have.add(lib.base_of(i).casefold())
            if i.get("tab_name"):
                have.add(str(i["tab_name"]).casefold())
    return sorted((r for k, r in rows.items() if k not in have), key=lambda r: r["name"].casefold())


def in_two_sets(lib):
    """The names that two sets each hold with other values (a set owns its styles, 4.30.2): what U2 waits for."""
    by = {}
    for k in SL.sets(lib):
        for iid in k.get("items", []):
            it = lib.get(iid)
            if it is not None and it["kind"] == "style":
                by.setdefault(lib.base_of(it).casefold(), {}).setdefault(iid, [lib.base_of(it), set()])[1].add(k["id"])
    out = []
    for ids in by.values():
        sets = set().union(*(s for _n, s in ids.values()))
        if len(ids) > 1 and len(sets) > 1:
            out.append(next(iter(ids.values()))[0])
    return sorted(out, key=str.casefold)


def counts(lib, rows, shown):
    """What the count line says. shown: [(item, values)] the styles the list shows (one per style in use)."""
    c = {"tab": len(rows), "Approved": 0, "Draft": 0, "Retired": 0, APP: 0, DIFFER: 0, BOTH: 0,
         "tab_only": len(tab_only(lib, rows)), "two_sets": in_two_sets(lib)}
    for r in rows.values():
        c[r["status"]] += 1
    for it, v in shown:
        c[where_of(lib, it, rows, v)["where"]] += 1
    return c


def line(c):
    """The count line: how many styles are on the Styles tab, only in the app, and different."""
    st = ", ".join(f"{c[s]} {s}" for s in STATUSES if c[s])
    bits = [f"On the Styles tab: {c['tab']}" + (f" ({st})" if st else ""), f"In the app only: {c[APP]}",
            f"In both and different: {c[DIFFER]}"]
    if c["tab_only"]:
        bits.append(f"On the Styles tab only: {c['tab_only']}")
    bits.append(f"In two sets with other values: {len(c['two_sets'])}")
    return " · ".join(bits)


def keep(where, want):
    """Whether a row kept in `where` shows under the filter `want`."""
    return not want or where == want or (want == TAB and where in (BOTH, DIFFER))


# ------------------------------------------------------------------ rename
def words_own(lib, it, values=None):
    """True for one of Word's own styles (Normal, Heading 1): Word does not rename those."""
    v = values if values is not None else (lib.values(it) or {})
    xml = v.get("_xml")
    if xml and v.get("_made") != "app":
        try:
            from lxml import etree
            s = etree.fromstring(xml.encode("utf-8") if isinstance(xml, str) else xml)
            return s.get(SL._w("customStyle")) not in ("1", "true")
        except (ValueError, etree.XMLSyntaxError):
            pass
    return bool(WORDS_OWN.match(lib.base_of(it)))


def _xml_named(xml, name, ids):
    """Word's definition with the style's own name and id set, and the ids of other renamed styles followed."""
    from lxml import etree
    try:
        s = etree.fromstring(xml.encode("utf-8") if isinstance(xml, str) else xml)
    except (ValueError, AttributeError, etree.XMLSyntaxError):
        return xml
    if name is not None:
        old = s.get(SL._w("styleId"))
        new = SL.style_id(name)
        if old:
            ids[old] = new
        s.set(SL._w("styleId"), new)
        n = s.find(SL._w("name"))
        if n is None:
            n = etree.Element(SL._w("name")); s.insert(0, n)
        n.set(SL._w("val"), name)
    else:
        for tag in ("basedOn", "next", "link"):
            e = s.find(SL._w(tag))
            if e is not None and e.get(SL._w("val")) in ids:
                e.set(SL._w("val"), ids[e.get(SL._w("val"))])
    return etree.tostring(s, encoding="unicode")


def rename(lib, iid, name, rows=None):
    """A style renamed in the library: every version of it, Word's own definition of each, and every style that is
    based on it or names it as its next style. Its sets, versions and values stay. Returns (item, state): "renamed",
    "same", "no name", "taken" (the library has a style of that name) or "words own" (one of Word's own styles).
    rows: the Styles tab's rows, so a style that has a row there remembers the row's name. The workbook is not written."""
    import templatelib as TL
    it = lib.get(iid)
    name = " ".join(str(name or "").split())[:80]
    if it is None or it["kind"] != "style" or not name:
        return None, "no name"
    old = lib.base_of(it)
    if name == old:
        return it, "same"
    if words_own(lib, it):
        return None, "words own"
    fam = [i for i in lib.items if i["kind"] == "style" and lib.base_of(i).casefold() == old.casefold()]
    mine = {i["id"] for i in fam}
    if name.casefold() != old.casefold() and any(i["kind"] == "style" and lib.base_of(i).casefold() == name.casefold() for i in lib.items):
        return None, "taken"
    on_tab = (rows or {}).get(old.casefold())
    with lib.transaction():
        ids = {}
        for i in fam:
            v = lib.values(i) or {}
            if v.get("_xml"):
                v["_xml"] = _xml_named(v["_xml"], name, ids)
                lib._write_values(i["id"], v)
            ver = int(i.get("version") or 1)
            shown = name if ver == 1 else f"{name} v{ver}"
            while any(x["id"] not in mine and x["kind"] == "style" and x["name"].casefold() == shown.casefold() for x in lib.items):
                shown += "+"
            i["name"], i["base_name"] = shown, name
            if (rows or {}).get(name.casefold()) is not None:
                i.pop("tab_name", None)                     # it has the name of a row again
            elif on_tab is not None and not i.get("tab_name"):
                i["tab_name"] = on_tab["name"]
        for i in lib.items:                                  # the styles that follow it name it as before
            if i["kind"] != "style" or i["id"] in mine:
                continue
            v = lib.values(i)
            if not isinstance(v, dict):
                continue
            hit = False
            for k in ("based_on", "next"):
                if str(v.get(k) or "").casefold() == old.casefold():
                    v[k] = name; hit = True
            if v.get("_xml") and ids:
                new_xml = _xml_named(v["_xml"], None, ids)
                hit = hit or new_xml != v["_xml"]
                v["_xml"] = new_xml
            if hit:
                lib._write_values(i["id"], v)
                i["hash"] = TL._hash(v)
    return lib.get(iid), "renamed"
