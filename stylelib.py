"""The Styles library (3.94.0; claude/stationkeeper-libraries-and-sets.md): every style the team keeps, each version
whole, in one place; style sets that group them by use (RFP volume, Page-limited RFP, RFI, Setup); bringing styles in
from a Word file (only styles: New, Already have it, Different from yours); a simple style made here.

A style version keeps Word's own definition of it ("_xml", exactly as the file had it) beside the readable values the
rows, previews and comparisons use; a version made here gets a definition written from its values. Nothing is
overwritten: different values are a new version under the same name. A set names the exact version it uses, one per
style; a newer version asks before a set moves to it. Kept in the template library (templatelib) on this PC, carried by
the Our data file. Rules only (No AI); nothing leaves the PC."""
import os
import re

from lxml import etree

import templatelib as TL
from counted import s as _pl

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
SET_COLORS = ("#3B82F6", "#F59E0B", "#14B8A6", "#EC4899", "#8B5CF6", "#22C55E", "#EF4444", "#64748B")
STATES = {"new": "New", "same": "Already have it", "variant": "Different from yours"}
# 4.30.1 (Nicholas 2026-11-13 14:30): what bringing each one in does, said on its row
DOES = {"new": "New: added to your library", "variant": "Same name, other values: your style is updated, as its new latest version",
        "same": "Identical to yours: not added twice; it joins the set"}
LOOK = ("font", "size", "color", "bold", "italic", "underline", "hidden")


def _w(t):
    return f"{{{W}}}{t}"


# ------------------------------------------------------------------ reading a file's styles
def read_styles(path):
    """Every paragraph and character style in a Word file, only read: [{name, type, values, xml}] by name."""
    import prodlearn as PL
    from prodengine.engine.ops import word_ops as WO
    from prodengine.engine.pkg import Package
    raw = open(path, "rb").read()
    pkg = Package.from_bytes(raw, os.path.basename(path))
    defs = PL.learn_styles(pkg)
    xml, more = {}, {}
    root = WO.styles_root(pkg)
    import stylecells as SC
    for s in root.findall("w:style", NS):
        n = s.find("w:name", NS)
        if n is not None:
            nm = PL.shown_style_name(n.get(_w("val")))
            xml.setdefault(nm, etree.tostring(s, encoding="unicode"))
            if nm in defs and nm not in more:                # 4.109.0 (FS3): a version keeps all 18, its theme font too
                ex = SC.extras(s, lambda sid: WO._name_of(root, sid))
                more[nm] = {k: v for k, v in ex.items() if k in SC.LIBRARY_ONLY}
    return [{"name": k, "type": v.get("type", "paragraph"), "values": dict(v, **more.get(k, {})), "xml": xml.get(k, "")}
            for k, v in sorted(defs.items())]


def against(lib, styles):
    """Each style read from a file against the library: state (new, same, variant), the version it matches or differs
    from, and whether it starts ticked. 4.30.1: every one does. A style identical to one you have is never added twice;
    ticked, it joins the set the import is for, so a set made from a document holds every style of that document."""
    out = []
    for s in styles:
        st, hit = lib.match("style", s["name"], s["values"])
        out.append(dict(s, state=st, words=DOES[st], mine=hit, keep=True))    # 4.30.1: one you have is ticked too, so it joins the set
    return out


def bring_in(lib, picks, path, set_of=None, tags=None, who=None, mode="merge"):
    """Keeps the ticked styles: a new style comes in; one you have with other values becomes that style's new Latest
    (4.35.1, ST17 and ST25: mode "merge" takes only what differs, "replace" everything the document has), for every
    set that uses it; each into its set (set_of: {name: set id}). All or nothing. Returns {"new", "same", "variant"}."""
    counts = {"new": 0, "same": 0, "variant": 0}
    with lib.transaction():
        for p in picks:
            pull = bool(p.get("pull") and p.get("differs"))                    # 4.98.0 (FS2, decision 90): any style that differs is answered
            if pull and p.get("choice") not in ("both", "replace"):           # Keep mine: nothing of yours changes
                counts["mine"] = counts.get("mine", 0) + (0 if p.get("follows") else 1)
                continue
            if not p.get("keep"):
                continue
            sid = (set_of or {}).get(p["name"])
            choice = p.get("choice") if ((sid and p.get("clash")) or pull) else ""      # 4.30.2: asked only where the set has the name
            if sid and p.get("clash") and choice not in ("both", "replace"):   # 4.30.5: Skip, or not answered: left out
                counts["skipped"] = counts.get("skipped", 0) + 1
                continue
            name = p["name"]
            if p.get("state") == "variant" and p.get("mine") and choice != "both":   # one style, one history
                import stylehistory as SH
                new = SH.bring(lib, p, mode, path, who)
                item = new or lib.latest(p["mine"]["id"])
                counts["variant" if new else "same"] += 1
                if sid and item["id"] not in (lib.kit(sid) or {}).get("items", []):
                    add_to_set(lib, sid, [item["id"]])
                continue
            if choice == "both":                                              # beside the set's own, under a numbered name
                import styleown as SO
                name = SO.free_name(lib, sid, p["name"])
                counts["both"] = counts.get("both", 0) + 1
            values = dict(p["values"], _xml=p.get("xml", ""), _from=os.path.basename(path))
            if name != p["name"]:
                values["_xml"] = patch_xml(values["_xml"], name, values) if values["_xml"] else style_xml(name, values)
                values["_copy_of"] = p["name"]
            item, st = lib.add("style", name, values, tags=tags, source=path, summary=TL._summary_style(p["values"]), who=who)
            counts[st] += 1
            if sid:
                add_to_set(lib, sid, [item["id"]])                            # a set holds one style of a name
    return counts


# ------------------------------------------------------------------ a style made here
def style_id(name):
    return re.sub(r"[^A-Za-z0-9]", "", name) or "Style"


def style_xml(name, v):
    """Word's definition of a style written from its values (for a style made here)."""
    typ = v.get("type", "paragraph")
    s = etree.Element(_w("style"), nsmap={"w": W})
    s.set(_w("type"), typ)
    s.set(_w("customStyle"), "1")
    s.set(_w("styleId"), style_id(name))
    etree.SubElement(s, _w("name")).set(_w("val"), name)
    if v.get("based_on"):
        etree.SubElement(s, _w("basedOn")).set(_w("val"), style_id(v["based_on"]))
    if typ == "paragraph" and v.get("next"):
        etree.SubElement(s, _w("next")).set(_w("val"), style_id(v["next"]))
    etree.SubElement(s, _w("qFormat"))
    if typ == "paragraph" and any(k in v for k in ("before", "after", "jc", "keep_next")):
        ppr = etree.SubElement(s, _w("pPr"))
        if v.get("keep_next"):
            etree.SubElement(ppr, _w("keepNext"))
        if "before" in v or "after" in v:
            sp = etree.SubElement(ppr, _w("spacing"))
            for k, a in (("before", "before"), ("after", "after")):
                if v.get(k) is not None:
                    sp.set(_w(a), str(int(round(float(v[k]) * 20))))
        if v.get("jc"):
            etree.SubElement(ppr, _w("jc")).set(_w("val"), v["jc"])
    rpr = etree.SubElement(s, _w("rPr"))
    if v.get("font"):
        rf = etree.SubElement(rpr, _w("rFonts"))
        for a in ("ascii", "hAnsi", "cs"):
            rf.set(_w(a), v["font"])
    for k, t in (("bold", "b"), ("italic", "i"), ("caps", "caps")):
        if v.get(k):
            etree.SubElement(rpr, _w(t))
    if v.get("underline"):
        etree.SubElement(rpr, _w("u")).set(_w("val"), "single")
    if v.get("hidden"):
        etree.SubElement(rpr, _w("vanish"))
    col = str(v.get("color") or "").lstrip("#").upper()
    if col and col != "AUTO":
        etree.SubElement(rpr, _w("color")).set(_w("val"), col)
    if v.get("size"):
        etree.SubElement(rpr, _w("sz")).set(_w("val"), str(int(round(float(v["size"]) * 2))))
    return etree.tostring(s, encoding="unicode")


def look_values(typ, look, marks=""):
    """A style's values from the simple look made here: font, size, color, bold, italic, underline, hidden."""
    v = {"type": "character" if typ == "character" else "paragraph"}
    for k in LOOK:
        x = look.get(k)
        if k in ("bold", "italic", "underline", "hidden"):
            v[k] = bool(x)
        elif x not in (None, ""):
            v[k] = float(x) if k == "size" else (str(x).lstrip("#").upper() if k == "color" else str(x))
    if v["type"] == "paragraph":
        v.setdefault("based_on", "Normal")
        for k in ("before", "after"):
            if look.get(k) not in (None, ""):
                v[k] = float(look[k])
    v["_made"] = "app"
    if marks:
        v["_marks"] = " ".join(str(marks).split())[:60]
    return v


def new_style(lib, name, typ, look, marks="", who=None):
    """A style made here (or, for a name the library has with other values, a new version of it). Returns (item, state)."""
    name = " ".join(str(name or "").split())[:80]
    if not name:
        return None, "no name"
    v = look_values(typ, look, marks)
    v["_xml"] = style_xml(name, v)
    return lib.add("style", name, v, source="", summary=TL._summary_style(v), who=who)


def change_style(lib, iid, look, marks=None, who=None):
    """A changed look saved as a new version (the version it came from stays). Returns (item, state)."""
    it = lib.get(iid)
    if it is None:
        return None, "missing"
    old = lib.values(it) or {}
    v = dict(old)
    v.update({k: x for k, x in look_values(old.get("type", "paragraph"), look, old.get("_marks", "") if marks is None else marks).items()
              if k in LOOK or k in ("_made", "_marks", "before", "after")})
    v["_xml"] = style_xml(lib.base_of(it), v)
    return lib.save_version(iid, v, who=who)


# ------------------------------------------------------------------ sets
def sets(lib, kind="style"):
    return [k for k in lib.kits if k.get("kind") == kind]


def new_set(lib, name, kind="style", color=None):
    """A new, empty set of this kind; its name must be free among them. Returns the set or None."""
    import uuid
    name = " ".join(str(name or "").split())[:60]
    if not name or any(k["name"].casefold() == name.casefold() for k in sets(lib, kind)):
        return None
    used = {k.get("color") for k in sets(lib, kind)}
    color = color or next((c for c in SET_COLORS if c not in used), SET_COLORS[len(used) % len(SET_COLORS)])
    k = {"id": uuid.uuid4().hex[:12], "name": name, "items": [], "tags": {}, "categories": {}, "at": TL._now(),
         "kind": kind, "color": color}
    lib.kits.append(k)
    lib.save()
    return k


def get_set(lib, sid):
    return lib.kit(sid)


def rename_set(lib, sid, name=None, color=None):
    k = lib.kit(sid)
    if k is None:
        return False
    if name:
        name = " ".join(str(name).split())[:60]
        if any(x is not k and x["name"].casefold() == name.casefold() for x in sets(lib, k.get("kind", "style"))):
            return False
        k["name"] = name
    if color:
        k["color"] = color
    lib.save()
    return True


def add_to_set(lib, sid, ids, both=False):
    """The versions go into the set; a set holds one version of a style, so another version of the same style comes out
    (both=True, 4.30.2: it stays; the person chose to keep both). Returns the ids it replaced."""
    k = lib.kit(sid)
    if k is None:
        return []
    gone = []
    for iid in ids:
        it = lib.get(iid)
        if it is None:
            continue
        for other in list(k["items"]):
            o = lib.get(other)
            if not both and o is not None and other != iid and o.get("family") == it.get("family"):
                k["items"].remove(other); gone.append(other)
        if iid not in k["items"]:
            k["items"].append(iid)
    lib.save()
    return gone


def take_out(lib, sid, ids):
    k = lib.kit(sid)
    if k is None:
        return 0
    n = len(k["items"])
    k["items"] = [x for x in k["items"] if x not in set(ids)]
    lib.save()
    return n - len(k["items"])


def sets_of(lib, iid, kind="style"):
    """The sets that use this exact version."""
    return [k for k in sets(lib, kind) if iid in k["items"]]


def newer(lib, sid):
    """[(the version the set uses, the newest version)] for every style in the set with a newer version."""
    k = lib.kit(sid)
    out = []
    for iid in (k or {}).get("items", []):
        it = lib.get(iid)
        top = lib.latest(iid) if it else None
        if it is not None and top is not None and int(top.get("version") or 0) > int(it.get("version") or 0):
            out.append((it, top))
    return out


def move(lib, sid, old, new):
    """The set moves from one version to another of the same style."""
    k = lib.kit(sid)
    if k is None or old not in k["items"] or lib.get(new) is None:
        return False
    k["items"][k["items"].index(old)] = new
    lib.save()
    return True


def remove_set(lib, sid):
    return lib.remove_kit(sid)


# ------------------------------------------------------------------ the rows
def _n(x):
    try:
        return f"{float(x):g}"
    except (TypeError, ValueError):
        return str(x)


def color_word(col):
    import outlinexl as OX
    return OX.color_word(col)


def describe(v):
    """The row's words for a style: {font, paragraph, characters, other}."""
    font = " ".join(x for x in (str(v.get("font") or ""), f"{_n(v['size'])}" if v.get("size") else "") if x) or "As its base"
    if v.get("type") == "character":
        para = "Character style"
    else:
        bits = []
        if v.get("before") is not None or v.get("after") is not None:
            bits.append(f"{_n(v.get('before') or 0)} pt before, {_n(v.get('after') or 0)} after")
        if v.get("line"):
            bits.append(f"line {_n(v['line'])}" + (" pt" + (" exactly" if v.get("line_rule") == "exact" else " at least")
                                                   if v.get("line_rule") in ("exact", "atLeast") else ""))
        ind = [f"{w} {float(v[k]) / 72:g} in" for k, w in (("left", "left"), ("right", "right"), ("first", "first line"), ("hanging", "hanging")) if v.get(k)]
        if ind:
            bits.append("indent " + ", ".join(ind))
        if v.get("tabs"):
            bits.append(f"{len(v['tabs'])} tab{_pl(len(v['tabs']))}")
        if v.get("keep_next"):
            bits.append("keep with next")
        if v.get("jc") and v["jc"] not in ("left", "start", "both"):
            bits.append({"center": "centered", "right": "right", "end": "right"}.get(v["jc"], v["jc"]))
        para = " · ".join(bits) or "As its base"
    ch = [w for k, w in (("bold", "Bold"), ("italic", "Italic"), ("underline", "Underline"), ("caps", "All caps")) if v.get(k)]
    col = str(v.get("color") or "AUTO").upper()
    ch.append("black" if col in ("AUTO", "") else color_word(col))
    if v.get("hidden"):
        ch.append("hidden")
    other = []
    if v.get("based_on"):
        other.append(f"Based on {v['based_on']}")
    if v.get("next") and v.get("next") != v.get("based_on"):
        other.append(f"Next: {v['next']}")
    if v.get("_marks"):
        other.insert(0, f"Marks {v['_marks']}")
    return {"font": font, "paragraph": para, "characters": " · ".join(ch), "other": " · ".join(other)}


def version_words(lib, it, v=None):
    v = v if v is not None else (lib.values(it) or {})
    ver = f"v{int(it.get('version') or 1)}" + (f" · {it['label']}" if it.get("label") else "")
    if v.get("_made") == "app":
        return ver + " · made in the app"
    src = v.get("_from") or it.get("source") or ""
    return ver + (f" · from {src}" if src else "")


def styles(lib, sid=None, words=""):
    """The rows: every style version (or a set's), by name, newest version first."""
    lib.fresh()
    keep = set((lib.kit(sid) or {}).get("items", [])) if sid else None
    q = (words or "").strip().casefold()
    out = [i for i in lib.items if i["kind"] == "style" and (keep is None or i["id"] in keep)
           and (not q or q in i["name"].casefold() or q in (i.get("summary") or "").casefold())]
    return sorted(out, key=lambda i: (lib.base_of(i).casefold(), -int(i.get("version") or 0)))


def rows(lib, sid=None, words="", shown=None):
    """One row per style (3.94.0, 19:16: the versions are tabs on the row): [{"family", "versions" (oldest first),
    "shown" (the version the row shows: the one picked, else the set's, else the newest)}]."""
    shown = shown or {}
    out, seen = [], set()
    for it in styles(lib, sid, words):
        fam = it.get("family") or it["id"]
        if fam in seen:
            continue
        seen.add(fam)
        vers = sorted((x for x in lib.items if x.get("family") == fam and x["kind"] == "style"), key=lambda x: int(x.get("version") or 0))
        pick = shown.get(fam)
        if pick not in [x["id"] for x in vers]:
            pick = it["id"]                 # styles() gives the set's version, or the newest, first
        out.append({"family": fam, "versions": vers, "shown": pick})
    return out


# ------------------------------------------------------------------ 4.30.1: review, change and duplicate a style on Styles
EDIT = LOOK + ("caps", "before", "after", "jc", "keep_next")      # what the style's own form on Styles sets
# 4.30.6 (Nicholas 2026-11-13 18:52): line spacing, indents and tabs, for every paragraph style. In points, as Word keeps
# them; line is a multiple (1.15) unless line_rule is exact or atLeast, then points. tabs: [[position, kind, leader]].
MORE = ("line", "line_rule", "left", "right", "first", "hanging", "tabs")
LINE_RULES = (("auto", "Multiple of a line"), ("exact", "Exactly"), ("atLeast", "At least"))
TAB_KINDS = ("left", "center", "right", "decimal")
TAB_LEADERS = {"dots": "dot", "dashes": "hyphen", "line": "underscore"}


def tabs_text(tabs):
    """[[468, 'right', 'dot']] -> '6.5 right dots' (inches), tabs separated by '; '."""
    if isinstance(tabs, str):                           # 4.109.0: a Tab stops cell not understood is kept as written
        return tabs
    back = {v: k for k, v in TAB_LEADERS.items()}
    out = []
    for pos, kind, leader in sorted(tabs or [], key=lambda t: float(t[0])):
        out.append(" ".join(x for x in (f"{float(pos) / 72:g}", kind or "left", back.get(leader, "")) if x))
    return "; ".join(out)


def parse_tabs(text):
    """'6.5 right dots; 0.5' -> [[36.0, 'left', 'none'], [468.0, 'right', 'dot']]. Returns (tabs, the parts not understood)."""
    tabs, bad = [], []
    for part in str(text or "").replace(",", ";").split(";"):
        words = part.replace("in.", "").replace('"', "").split()
        words = [w for w in words if w.lower() not in ("in", "inch", "inches")]
        if not words:
            continue
        try:
            pos = float(words[0])
        except ValueError:
            bad.append(part.strip()); continue
        kind, leader, ok = "left", "none", 0 < pos <= 22
        for w in words[1:]:
            w = w.lower()
            if w in TAB_KINDS:
                kind = w
            elif w in TAB_LEADERS:
                leader = TAB_LEADERS[w]
            else:
                ok = False
        if ok:
            tabs.append([round(pos * 72, 2), kind, leader])
        else:
            bad.append(part.strip())
    return sorted(tabs, key=lambda t: t[0]), bad


def numbering_of(v):
    """(numbered, level 1 to 9) for a style whose Word definition ties it to a list; (False, 0) otherwise."""
    xml = (v or {}).get("_xml") or ""
    m = re.search(r"<w:numPr\b.*?</w:numPr>", xml, re.S)
    if not m or re.search(r'<w:numId\s+w:val="0"', m.group(0)):
        return False, 0
    lv = re.search(r'<w:ilvl\s+w:val="(\d+)"', m.group(0))
    return True, (int(lv.group(1)) + 1 if lv else 1)
JC = (("", "As its base"), ("left", "Left"), ("center", "Centered"), ("right", "Right"), ("both", "Justified"))


def kind_of(v):
    return "character" if (v or {}).get("type") == "character" else "paragraph"


def _set_flag(parent, tag, on, val=None):
    for e in parent.findall(_w(tag)):
        parent.remove(e)
    if on:
        e = etree.SubElement(parent, _w(tag))
        if val is not None:
            e.set(_w("val"), val)


def patch_xml(xml, name, v, more=()):
    """Word's own definition of a style with only the values the form sets written into it; everything else it carries
    (numbering, borders, its base) stays as Word wrote it. name renames it (a duplicate). more: which of MORE (line
    spacing, indents, tabs) were changed on the form; only those are written, so a value the style takes from its base
    stays taken from its base. Returns the xml."""
    try:
        s = etree.fromstring(xml.encode("utf-8") if isinstance(xml, str) else xml)
    except (etree.XMLSyntaxError, AttributeError, ValueError):
        return style_xml(name, v)
    s.set(_w("styleId"), style_id(name))
    n = s.find(_w("name"))
    if n is None:
        n = etree.SubElement(s, _w("name")); s.insert(0, n)
    n.set(_w("val"), name)
    rpr = s.find(_w("rPr"))
    if rpr is None:
        rpr = etree.SubElement(s, _w("rPr"))
    for e in rpr.findall(_w("rFonts")):
        rpr.remove(e)
    if v.get("font"):
        rf = etree.SubElement(rpr, _w("rFonts"))
        for a in ("ascii", "hAnsi", "cs"):
            rf.set(_w(a), str(v["font"]))
    for k, t in (("bold", "b"), ("italic", "i"), ("caps", "caps"), ("hidden", "vanish")):
        _set_flag(rpr, t, bool(v.get(k)))
    _set_flag(rpr, "bCs", bool(v.get("bold"))); _set_flag(rpr, "iCs", bool(v.get("italic")))
    _set_flag(rpr, "u", bool(v.get("underline")), "single")
    col = str(v.get("color") or "").lstrip("#").upper()
    _set_flag(rpr, "color", bool(col and col != "AUTO"), col)
    sz = str(int(round(float(v["size"]) * 2))) if v.get("size") else None
    _set_flag(rpr, "sz", bool(sz), sz); _set_flag(rpr, "szCs", bool(sz), sz)
    if kind_of(v) == "paragraph":
        ppr = s.find(_w("pPr"))
        if ppr is None:
            ppr = etree.Element(_w("pPr")); rpr.addprevious(ppr)
        _set_flag(ppr, "keepNext", bool(v.get("keep_next")))
        sp = ppr.find(_w("spacing"))
        if v.get("before") is not None or v.get("after") is not None:
            if sp is None:
                sp = etree.SubElement(ppr, _w("spacing"))
            for k in ("before", "after"):
                if v.get(k) is not None:
                    sp.set(_w(k), str(int(round(float(v[k]) * 20))))
        _set_flag(ppr, "jc", bool(v.get("jc")), v.get("jc") or None)
        if more:
            _write_more(s, v, set(more))
    return etree.tostring(s, encoding="unicode")


def _write_more(s, v, more):
    """Line spacing, indents and tabs into the style's paragraph settings, in Word's own order of elements."""
    from prodengine.engine.ops import word_ops as WO
    from prodengine.engine.ordered import ensure
    ppr = ensure(s, "pPr")
    if more & {"line", "line_rule"}:
        rule = v.get("line_rule") or "auto"
        if rule == "auto":
            WO.set_para_props(ppr, line=float(v.get("line") or 1.0))
        else:
            WO.set_more_props(None, s, {"line_rule": rule, "line": float(v.get("line") or 12.0)})
    ind = {k: float(v.get(k) or 0) for k in ("left", "right") if k in more}
    if more & {"first", "hanging"}:
        if v.get("hanging"):
            ind["hanging"] = float(v["hanging"])
        else:
            ind["first"] = float(v.get("first") or 0)
    if ind:
        WO.set_more_props(None, s, ind)
    if "tabs" in more:
        WO.set_more_props(None, s, {"tabs": [list(t) for t in (v.get("tabs") or [])]})


def _edited(old, values):
    v = dict(old)
    for k in EDIT:
        if k not in values:
            continue
        x = values[k]
        if k in ("bold", "italic", "underline", "hidden", "caps", "keep_next"):
            v[k] = bool(x)
        elif x in (None, ""):
            v.pop(k, None)
        elif k in ("size", "before", "after"):
            v[k] = float(x)
        else:
            v[k] = str(x).lstrip("#").upper() if k == "color" else str(x)
    for k in MORE:
        if k not in values:
            continue
        x = values[k]
        if k == "tabs":
            v[k] = [[round(float(a), 2), str(b or "left"), str(c or "none")] for a, b, c in (x or [])]
            if not v[k]:
                v.pop(k)
        elif k == "line_rule":
            if x in ("exact", "atLeast"):
                v[k] = x
            else:
                v.pop(k, None)                          # a multiple of a line is the style's plain state
        elif x in (None, ""):
            v.pop(k, None)
        else:
            v[k] = round(float(x), 2)
    if v.get("hanging") and "hanging" in values:
        v.pop("first", None)                            # a paragraph hangs or its first line is indented, never both
    elif v.get("first") and "first" in values:
        v.pop("hanging", None)
    if kind_of(v) == "character":
        for k in ("before", "after", "jc", "keep_next") + MORE:
            v.pop(k, None)
    return v


def changed_more(old, v):
    """Which of MORE differ between two sets of values."""
    return tuple(k for k in MORE if (old or {}).get(k) != (v or {}).get(k))


def _xml_for(name, old, v):
    if old.get("_xml") and old.get("_made") != "app":
        return patch_xml(old["_xml"], name, v, changed_more(old, v))
    return patch_xml(style_xml(name, v), name, v, tuple(k for k in MORE if v.get(k) not in (None, "", [])))


def save_edit(lib, iid, values, who=None):
    """The style's form saved: a new version with the values it sets (font, size, color, bold, italic, underline, all
    caps, hidden; for a paragraph style its alignment, space before and after, keep with next). The version it came from
    stays. A style brought in from Word keeps everything else Word wrote. Returns (item, state)."""
    it = lib.get(iid)
    if it is None:
        return None, "missing"
    old = lib.values(it) or {}
    v = _edited(old, values)
    v["_xml"] = _xml_for(lib.base_of(it), old, v)
    return lib.save_version(iid, v, who=who)


def duplicate(lib, iid, name, values=None, who=None):
    """A new style under its own name with every value of this one (4.30.1). values: changes to make on the way.
    Returns (item, state): state "taken" when the library has a style of that name."""
    it = lib.get(iid)
    name = " ".join(str(name or "").split())[:80]
    if it is None or not name:
        return None, "no name"
    if any(i["kind"] == "style" and lib.base_of(i).casefold() == name.casefold() for i in lib.items):
        return None, "taken"
    old = lib.values(it) or {}
    v = _edited(old, values or {})
    v["_xml"] = _xml_for(name, old, v)
    v["_copy_of"] = lib.base_of(it)
    return lib.add("style", name, v, source="", summary=TL._summary_style(v), who=who)
