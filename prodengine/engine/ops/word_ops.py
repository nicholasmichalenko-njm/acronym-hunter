"""Word operations for the feasibility lab. Each op edits a Package in memory and returns a report with
'checks': read-back expressions that hidden Word evaluates on the saved file to prove the settings are real.

Every op declares ALLOWED: the fingerprint facets it may change. safewrite.apply refuses anything else.
"""
import random
import re
from copy import deepcopy

from lxml import etree
from ..pkg import W, NS
from ..ordered import ensure, insert_ordered, remove, q, local
from ..fingerprint import visible_text
from . import style_extras as SE

WP = q("p"); WR = q("r"); WT = q("t")


def bgr(hexrgb):
    """Word COM colors are BGR integers."""
    r, g, b = int(hexrgb[0:2], 16), int(hexrgb[2:4], 16), int(hexrgb[4:6], 16)
    return b * 65536 + g * 256 + r


def norm(name):
    return " ".join(name.lower().replace(" - ", " ").split())


# ------------------------------------------------------------------ styles
def styles_root(pkg):
    part = pkg.word_part("/styles")
    pkg.touch(part)
    return pkg.tree(part)


def find_style(root, name):
    for s in root.findall("w:style", NS):
        n = s.find("w:name", NS)
        if n is not None and norm(n.get(q("val"))) == norm(name):
            return s
    return None


# 3.7.0: Word's built-in style names as Word stores them. A built-in style written as a custom style is dropped by
# Word when it saves (it keeps its own built-in instead), so a built-in name is written the way Word writes it.
BUILTIN_NAMES = (["Normal", "Title", "Subtitle", "Body Text", "Body Text 2", "Body Text 3", "Body Text Indent", "Body Text Indent 2",
                  "Body Text Indent 3", "Body Text First Indent", "Body Text First Indent 2", "List Paragraph", "List", "List 2",
                  "List 3", "Quote", "Intense Quote", "macro", "caption", "TOC Heading", "table of figures", "header", "footer",
                  "footnote text", "endnote text", "footnote reference", "endnote reference", "annotation text", "No Spacing",
                  "Strong", "Emphasis", "Hyperlink", "FollowedHyperlink", "Block Text", "Plain Text", "Normal (Web)",
                  "Balloon Text", "Default Paragraph Font", "Table Grid", "Normal Table", "page number", "line number",
                  "Signature", "Salutation", "Date", "Closing", "Note Heading", "Subtle Emphasis", "Intense Emphasis",
                  "Subtle Reference", "Intense Reference", "Book Title", "Bibliography", "Placeholder Text", "toa heading",
                  "table of authorities", "Message Header", "E-mail Signature", "List Continue", "Revision"]
                 + [f"heading {k}" for k in range(1, 10)] + [f"toc {k}" for k in range(1, 10)]
                 + [f"List Bullet{'' if k == 1 else ' ' + str(k)}" for k in range(1, 6)]
                 + [f"List Number{'' if k == 1 else ' ' + str(k)}" for k in range(1, 6)]
                 + [f"List Continue {k}" for k in range(2, 6)] + ["List 4", "List 5"] + [f"index {k}" for k in range(1, 10)]
                 + ["index heading", "annotation reference", "annotation subject", "envelope address", "envelope return",
                    "Normal Indent", "Document Map", "HTML Preformatted", "HTML Address", "HTML Cite", "HTML Code", "HTML Acronym",
                    "HTML Definition", "HTML Keyboard", "HTML Sample", "HTML Typewriter", "HTML Variable", "Hashtag", "Mention",
                    "Smart Hyperlink", "Unresolved Mention", "Smart Link", "Light Shading", "Light List", "Light Grid"])
_BUILTIN = {norm(n): n for n in BUILTIN_NAMES}


def builtin_name(root, name):
    """The name Word stores for a built-in style ("heading 1", "caption"), or None for a custom style."""
    for ex in root.findall("w:latentStyles/w:lsdException", NS):
        n = ex.get(q("name")) or ""
        if norm(n) == norm(name):
            return n
    return _BUILTIN.get(norm(name))


def new_style(root, name, stype="paragraph", based_on="Normal", next_style=None):
    builtin = builtin_name(root, name)
    if builtin:
        name = builtin
    sid = re.sub(r"[^A-Za-z0-9]", "", name.title() if builtin and name.islower() else name) or "S"
    existing = {s.get(q("styleId")) for s in root.findall("w:style", NS)}
    base, i = sid, 1
    while sid in existing:
        i += 1
        sid = f"{base}{i}"
    s = etree.SubElement(root, q("style"))
    s.set(q("type"), stype)
    if not builtin:
        s.set(q("customStyle"), "1")
    s.set(q("styleId"), sid)
    ensure(s, "name", {"val": name})
    if based_on:
        b = find_style(root, based_on)
        ensure(s, "basedOn", {"val": b.get(q("styleId")) if b is not None else based_on})
    if next_style:
        ensure(s, "next", {"val": next_style})
    ensure(s, "qFormat")
    return s


def set_run_props(rpr, font=None, size=None, bold=None, italic=None, color=None):
    if font is not None:
        rf = ensure(rpr, "rFonts")
        for a in list(rf.attrib):
            if "Theme" in a or local_attr(a) in ("hint",):
                del rf.attrib[a]
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(q(a), font)
    if size is not None:
        ensure(rpr, "sz", {"val": int(round(size * 2))})
        ensure(rpr, "szCs", {"val": int(round(size * 2))})
    if bold is not None:
        for t in ("b", "bCs"):
            el = ensure(rpr, t)
            el.attrib.clear()
            if not bold:
                el.set(q("val"), "0")
    if italic is not None:
        for t in ("i", "iCs"):
            el = ensure(rpr, t)
            el.attrib.clear()
            if not italic:
                el.set(q("val"), "0")
    if color is not None:
        c = ensure(rpr, "color")
        c.attrib.clear()
        c.set(q("val"), "auto" if str(color).lower() == "auto" else color)


def local_attr(a):
    return a.split("}")[-1]


def set_para_props(ppr, before=None, after=None, keep_next=None, line=None, jc=None):
    if before is not None or after is not None or line is not None:
        sp = ensure(ppr, "spacing")
        for a in ("beforeAutospacing", "afterAutospacing", "beforeLines", "afterLines"):
            sp.attrib.pop(q(a), None)
        if before is not None:
            sp.set(q("before"), str(int(round(before * 20))))
        if after is not None:
            sp.set(q("after"), str(int(round(after * 20))))
        if line is not None:
            sp.set(q("line"), str(int(round(line * 240))))
            sp.set(q("lineRule"), "auto")
    if keep_next is not None:
        el = ensure(ppr, "keepNext")
        el.attrib.clear()
        if not keep_next:
            el.set(q("val"), "0")
    if jc is not None:
        ensure(ppr, "jc", {"val": jc})


def sync_linked(pkg, root, para_style):
    """Word keeps a linked character style ("Heading 1 Char") in step with its paragraph style's run
    properties. Do the same, so Word and the file agree."""
    lk = para_style.find("w:link", NS)
    if para_style.get(q("type")) != "paragraph" or lk is None:
        return None
    ch = next((x for x in root.findall("w:style", NS) if x.get(q("styleId")) == lk.get(q("val"))
               and x.get(q("type")) == "character"), None)
    if ch is None:
        return None
    src = para_style.find("w:rPr", NS)
    old = ch.find("w:rPr", NS)
    if src is None:
        return None
    new = deepcopy(src)
    remove(new, "rStyle")
    if old is not None and _sig(old) == _sig(new):
        return None
    pkg.mark(ch)
    if old is not None:
        ch.remove(old)
    insert_ordered(ch, new)
    return ch.find("w:name", NS).get(q("val"))


def _chain(root, s):
    by_id = {x.get(q("styleId")): x for x in root.findall("w:style", NS)}
    seen = set()
    while s is not None and id(s) not in seen:
        seen.add(id(s))
        yield s
        b = s.find("w:basedOn", NS)
        s = by_id.get(b.get(q("val"))) if b is not None else None


def theme_fonts(pkg):
    """3.7.0: {"major": font, "minor": font} from the theme, so a style set to +Body or +Headings compares as the
    font it shows."""
    out = {}
    for name in sorted(pkg.raw):
        if re.match(r"word/theme/theme\d*\.xml$", name):
            a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
            root = pkg.tree(name)
            for kind in ("major", "minor"):
                el = root.find(f".//{a}{kind}Font/{a}latin")
                if el is not None and el.get("typeface"):
                    out[kind] = el.get("typeface")
            cols = {}                                # 3.10.0: the theme's colors, for theme-linked colors
            scheme = root.find(f".//{a}clrScheme")
            for c in (scheme if scheme is not None else []):
                if not isinstance(c.tag, str):
                    continue
                v = c.find(f"{a}srgbClr")
                v = v.get("val") if v is not None else (c.find(f"{a}sysClr").get("lastClr") if c.find(f"{a}sysClr") is not None else None)
                if v:
                    cols[c.tag.split("}")[-1]] = v.upper()
            out["_colors"] = cols
            break
    return out


THEME_SLOTS = {"text1": "dk1", "dark1": "dk1", "background1": "lt1", "light1": "lt1", "text2": "dk2", "dark2": "dk2",
               "background2": "lt2", "light2": "lt2", "hyperlink": "hlink", "followedHyperlink": "folHlink"}


def theme_hex(el, theme):
    """3.10.0: the color a theme-linked color shows (Word recomputes w:val from the file's theme when it saves).
    None: not theme-linked, tinted, or no theme map given (the stored value stands). "THEME": linked, but the file has no
    theme to resolve it against, so Word would use its own; never equal to a color the profile wants."""
    tc = el.get(q("themeColor")) if el is not None else None
    if not tc or theme is None:
        return None
    cols = theme.get("_colors") or {}
    base = cols.get(THEME_SLOTS.get(tc, tc))
    if not base:
        return "THEME"
    rgb = [int(base[i:i + 2], 16) for i in (0, 2, 4)]
    shade, tint = el.get(q("themeShade")), el.get(q("themeTint"))
    if shade:
        f = int(shade, 16)
        rgb = [c * f // 255 for c in rgb]
    if tint:                                 # Word tints in its own color space: its stored value stands
        return None
    return "".join(f"{c:02X}" for c in rgb)


def effective(root, s, what, theme=None, no_defaults=False):
    """3.6.0: the value a style shows for one property, through its basedOn chain and the document defaults, as
    Word resolves it. None when it comes from a theme font (not compared; the fix then writes it)."""
    def on(el):
        return el is not None and el.get(q("val")) not in ("0", "false", "off")
    defaults = root.find("w:docDefaults", NS)
    rdef = defaults.find("w:rPrDefault/w:rPr", NS) if defaults is not None else None
    pdef = defaults.find("w:pPrDefault/w:pPr", NS) if defaults is not None else None
    for st in list(_chain(root, s)) + ([] if no_defaults else [None]):
        rpr = st.find("w:rPr", NS) if st is not None else rdef
        ppr = st.find("w:pPr", NS) if st is not None else pdef
        if what == "font" and rpr is not None and rpr.find("w:rFonts", NS) is not None:
            rf = rpr.find("w:rFonts", NS)
            if rf.get(q("asciiTheme")):
                th = rf.get(q("asciiTheme"))
                return (theme or {}).get("major" if th.startswith("major") else "minor")
            if rf.get(q("ascii")):
                return rf.get(q("ascii"))
        if what == "size" and rpr is not None and rpr.find("w:sz", NS) is not None:
            return int(rpr.find("w:sz", NS).get(q("val"))) / 2
        if what in ("bold", "italic") and rpr is not None and rpr.find("w:" + what[0], NS) is not None:
            return on(rpr.find("w:" + what[0], NS))
        if what == "color" and rpr is not None and rpr.find("w:color", NS) is not None:
            c = rpr.find("w:color", NS)
            return theme_hex(c, theme) or (c.get(q("val")) or "").upper()
        if what in ("before", "after", "line") and ppr is not None and ppr.find("w:spacing", NS) is not None \
                and ppr.find("w:spacing", NS).get(q(what)) is not None:
            v = int(ppr.find("w:spacing", NS).get(q(what)))
            exact = ppr.find("w:spacing", NS).get(q("lineRule")) in ("exact", "atLeast")
            return v / 240 if (what == "line" and not exact) else v / 20
        if what == "jc" and ppr is not None and ppr.find("w:jc", NS) is not None:
            return ppr.find("w:jc", NS).get(q("val"))
        if what == "keep_next" and ppr is not None and ppr.find("w:keepNext", NS) is not None:
            return on(ppr.find("w:keepNext", NS))
        # 3.7.0: the rest of a style's definition
        for key, tag in (("keep_lines", "keepLines"), ("page_break_before", "pageBreakBefore"), ("widow", "widowControl")):
            if what == key and ppr is not None and ppr.find("w:" + tag, NS) is not None:
                return on(ppr.find("w:" + tag, NS))
        for key, tag in (("caps", "caps"), ("small_caps", "smallCaps"), ("hidden", "vanish")):     # 3.22.0: hidden text
            if what == key and rpr is not None and rpr.find("w:" + tag, NS) is not None:
                return on(rpr.find("w:" + tag, NS))
        if what == "underline" and rpr is not None and rpr.find("w:u", NS) is not None:
            return (rpr.find("w:u", NS).get(q("val")) or "single") not in ("none", "0", "false")
        if what in ("left", "right", "first", "hanging") and ppr is not None and ppr.find("w:ind", NS) is not None:
            ind = ppr.find("w:ind", NS)
            names = {"left": ("left", "start"), "right": ("right", "end"), "first": ("firstLine",), "hanging": ("hanging",)}[what]
            for a in names:
                if ind.get(q(a)) is not None:
                    return int(ind.get(q(a))) / 20
            if what in ("first", "hanging") and (ind.get(q("firstLine")) is not None or ind.get(q("hanging")) is not None):
                return 0.0                   # one of the pair is set: the other is zero
        if what == "line_rule" and ppr is not None and ppr.find("w:spacing", NS) is not None \
                and ppr.find("w:spacing", NS).get(q("line")) is not None:
            return ppr.find("w:spacing", NS).get(q("lineRule")) or "auto"
        # 3.8.0: tab stops, paragraph borders and shading
        if what == "tabs" and ppr is not None and ppr.find("w:tabs", NS) is not None:
            return [[round(int(t.get(q("pos"), "0")) / 20, 2), t.get(q("val")) or "left", t.get(q("leader")) or "none"]
                    for t in ppr.find("w:tabs", NS).findall("w:tab", NS) if t.get(q("val")) != "clear"]
        if what.startswith("border_") and ppr is not None and ppr.find("w:pBdr/w:" + what[7:], NS) is not None:
            b = ppr.find("w:pBdr/w:" + what[7:], NS)
            if b.get(q("val")) in ("nil", "none"):
                return "none"
            out = f"{int(b.get(q('sz'), '4')) / 8:g} {theme_hex(b, theme) or (b.get(q('color')) or 'auto').upper()}"
            if b.get(q("val")) in BORDER_KINDS:              # 4.109.0 (FS3): a line that is not single, with its distance
                out += f" {b.get(q('val'))}" + (f" {int(b.get(q('space')))}" if (b.get(q("space")) or "").isdigit() else "")
            return out
        if what == "shading" and ppr is not None and ppr.find("w:shd", NS) is not None:
            f = (ppr.find("w:shd", NS).get(q("fill")) or "auto").upper()
            return "none" if f == "AUTO" else f
    if what in ("next", "based_on"):
        el = s.find("w:" + ("next" if what == "next" else "basedOn"), NS)
        if el is None:
            return None if what == "based_on" else _name_of(root, s.get(q("styleId")))
        return _name_of(root, el.get(q("val")))
    if no_defaults:
        return None
    return {"size": 10.0, "bold": False, "italic": False, "color": "AUTO", "before": 0.0, "after": 0.0, "line": 1.0,
            "jc": "left", "keep_next": False, "keep_lines": False, "page_break_before": False, "widow": True, "caps": False,
            "small_caps": False, "hidden": False, "underline": False, "left": 0.0, "right": 0.0, "first": 0.0, "hanging": 0.0,
            "line_rule": "auto", "tabs": [], "border_top": "none", "border_bottom": "none", "border_left": "none",
            "border_right": "none", "shading": "none"}.get(what)


def _name_of(root, sid):
    for x in root.findall("w:style", NS):
        if x.get(q("styleId")) == sid:
            n = x.find("w:name", NS)
            return n.get(q("val")) if n is not None else sid
    return sid


# 3.7.0: every property a style definition can carry (the standard's style library), in one place
STYLE_PROPS = ("font", "size", "bold", "italic", "underline", "caps", "small_caps", "color", "jc", "before", "after", "line",
               "line_rule", "left", "right", "first", "hanging", "keep_next", "keep_lines", "page_break_before", "widow",
               "based_on", "next", "tabs", "border_top", "border_bottom", "border_left", "border_right", "shading", "hidden")
RUN_PROPS = ("font", "size", "bold", "italic", "underline", "caps", "small_caps", "color")
BORDER_KINDS = ("double", "dotted", "dashed", "dotDash", "dotDotDash", "triple", "thick")   # 4.109.0: the agreed words' lines


def _border(v):
    """4.109.0 (FS3): a held border ("0.5 1F3864", "0.5 1F3864 double 4", "none") as (width, color, line, distance), or
    None when it is not understood (a cell kept as it was written is never applied)."""
    t = str(v or "none").split()
    if not t or t[0].lower() in ("none", "nil"):
        return ("none",)
    try:
        w = float(t[0])
    except ValueError:
        return None
    kind = t[2] if len(t) > 2 else "single"
    kind = {"dashdot": "dotDash", "dashdotdot": "dotDotDash", "dotdash": "dotDash", "dotdotdash": "dotDotDash"}.get(kind.lower(), kind)
    return (w, (t[1] if len(t) > 1 else "auto").upper(), kind if kind in BORDER_KINDS else "single",
            t[3] if len(t) > 3 and kind in BORDER_KINDS + ("single",) else "")


def _same_value(what, have, want):
    if what == "tabs":
        if isinstance(want, str):                           # 4.109.0: a cell not understood is not applied
            return True
        norm_t = lambda ts: sorted([round(float(a), 1), b or "left", c or "none"] for a, b, c in (ts or []) if b != "clear")  # noqa: E731
        return norm_t(have) == norm_t(want)
    if what.startswith("border_"):
        bk = lambda b: b[:3] if len(b) > 3 and b[2] == "single" else b  # noqa: E731  (Word reads a single line's distance as its own)
        return _border(want) is None or (_border(have) is not None and bk(_border(have)) == bk(_border(want)))
    if what == "shading":
        return str(have or "none").upper() == str(want or "none").upper()
    if what == "based_on" and have is None:
        return want in (None, "")
    if have is None:
        return False
    if what in ("font", "based_on", "next"):
        return norm(str(have)) == norm(str(want))
    if what in ("size", "before", "after", "line", "left", "right", "first", "hanging"):
        return abs(float(have) - float(want)) < 0.01
    if what == "color":
        return str(have).upper() == str(want).upper()
    return have == want


def style_needs(root, s, props, theme=None):
    """3.6.0: the part of props a style does not already show, resolved through its base styles and the document
    defaults (3.7.0: every property of STYLE_PROPS, theme fonts resolved)."""
    return {k: v for k, v in props.items() if v is not None and (k not in STYLE_PROPS or not _same_value(k, effective(root, s, k, theme), v))}


def set_more_props(root, s, props):
    """3.7.0: the properties set_run_props and set_para_props do not cover."""
    rpr = ensure(s, "rPr")
    for key, tag in (("caps", "caps"), ("small_caps", "smallCaps"), ("hidden", "vanish")):
        if props.get(key) is not None:
            el = ensure(rpr, tag); el.attrib.clear()
            if not props[key]:
                el.set(q("val"), "0")
    if props.get("underline") is not None:
        ensure(rpr, "u").attrib.clear()
        rpr.find("w:u", NS).set(q("val"), "single" if props["underline"] else "none")
    if s.get(q("type")) == "paragraph":
        ppr = ensure(s, "pPr")
        for key, tag in (("keep_lines", "keepLines"), ("page_break_before", "pageBreakBefore"), ("widow", "widowControl")):
            if props.get(key) is not None:
                el = ensure(ppr, tag); el.attrib.clear()
                if not props[key]:
                    el.set(q("val"), "0")
        if any(props.get(k) is not None for k in ("left", "right", "first", "hanging")):
            ind = ensure(ppr, "ind")
            for k, a in (("left", "left"), ("right", "right")):
                if props.get(k) is not None:
                    ind.attrib.pop(q("start" if a == "left" else "end"), None)
                    ind.set(q(a), str(int(round(float(props[k]) * 20))))
            if props.get("hanging"):
                ind.attrib.pop(q("firstLine"), None); ind.set(q("hanging"), str(int(round(float(props["hanging"]) * 20))))
            elif props.get("first") is not None:
                ind.attrib.pop(q("hanging"), None); ind.set(q("firstLine"), str(int(round(float(props["first"]) * 20))))
            elif props.get("hanging") is not None:
                ind.attrib.pop(q("hanging"), None)
        if props.get("line_rule") in ("auto", "exact", "atLeast") and (ppr.find("w:spacing", NS) is not None or props.get("line") is not None):
            sp = ensure(ppr, "spacing")
            sp.set(q("lineRule"), props["line_rule"])
            if props["line_rule"] != "auto" and props.get("line") is not None:      # exact/at least: line is points
                sp.set(q("line"), str(int(round(float(props["line"]) * 20))))
        if props.get("tabs") is not None and not isinstance(props["tabs"], str):
            remove(ppr, "tabs")
            if props["tabs"]:
                tabs = ensure(ppr, "tabs")
                for pos, val, leader in sorted(props["tabs"], key=lambda t: float(t[0])):
                    t = etree.SubElement(tabs, q("tab")); t.set(q("val"), val or "left")
                    if leader and leader != "none":
                        t.set(q("leader"), leader)
                    t.set(q("pos"), str(int(round(float(pos) * 20))))
        sides = [k[7:] for k in ("border_top", "border_bottom", "border_left", "border_right")
                 if props.get(k) is not None and _border(props[k]) is not None]
        if sides:
            bdr = ensure(ppr, "pBdr")
            for side in sides:
                remove(bdr, side)
                v = _border(props["border_" + side])
                el = ensure(bdr, side)
                if v[0] == "none":
                    el.set(q("val"), "nil")
                else:                                      # 4.109.0: the line and the distance when the cell gives them
                    el.set(q("val"), v[2]); el.set(q("sz"), str(int(round(v[0] * 8))))
                    el.set(q("space"), str(int(float(v[3]))) if v[3] else "1"); el.set(q("color"), v[1] if v[1] != "AUTO" else "auto")
            order = ["top", "left", "bottom", "right", "between", "bar"]    # the schema's order
            kids = sorted(list(bdr), key=lambda c: order.index(local(c)) if local(c) in order else 99)
            for c in kids:
                bdr.remove(c)
            for c in kids:
                bdr.append(c)
        if props.get("shading") is not None:
            remove(ppr, "shd")
            if str(props["shading"]).lower() not in ("none", ""):
                ensure(ppr, "shd", {"val": "clear", "color": "auto", "fill": str(props["shading"]).upper()})
    if props.get("next"):
        n = find_style(root, props["next"])
        ensure(s, "next", {"val": n.get(q("styleId")) if n is not None else props["next"]})
    if props.get("based_on"):
        b = find_style(root, props["based_on"])
        if b is not None and b.get(q("styleId")) != s.get(q("styleId")):
            ensure(s, "basedOn", {"val": b.get(q("styleId"))})


def op_styles(pkg, spec):
    """spec: {style name: {font,size,bold,italic,color,before,after,keep_next,line,jc,type,based_on}}
    3.6.0: a style is changed only where the value it shows (through its base styles and the document defaults)
    differs from the spec, so a style Word has already simplified is not written again."""
    root = styles_root(pkg)
    theme = theme_fonts(pkg)
    checks, created = [], []

    def depth(n, seen=()):                  # 3.7.0: base styles first, so a style based on another compares after it
        b = (spec.get(n) or {}).get("based_on")
        if not b or b in seen or b not in spec:
            return 0 if not b else 1
        return 1 + depth(b, seen + (n,))
    for name, props in sorted(spec.items(), key=lambda kv: depth(kv[0])):
        props = {k: v for k, v in props.items() if v is not None and v != ""}
        s = find_style(root, name)
        if s is None:
            typ = props.get("type", "paragraph")       # 4.131.0: a character or table style is never based on Normal
            s = new_style(root, name, typ, props.get("based_on", "Normal" if typ == "paragraph" else None))
            created.append(name)
        else:
            need = {k: v for k, v in props.items() if k in STYLE_PROPS and not _same_value(k, effective(root, s, k, theme), v)}
            need.update(SE.needs(s, props, theme))              # 4.109.0 (FS3): the style's own 18 values
            if not need:
                continue
            props = dict(need, **{k: v for k, v in props.items() if k not in STYLE_PROPS})
        pkg.mark(s)
        rpr = ensure(s, "rPr")
        set_run_props(rpr, props.get("font"), props.get("size"), props.get("bold"), props.get("italic"), props.get("color"))
        if s.get(q("type")) == "paragraph":
            ppr = ensure(s, "pPr")
            line = props.get("line") if props.get("line_rule", "auto") == "auto" else None
            set_para_props(ppr, props.get("before"), props.get("after"), props.get("keep_next"), line, props.get("jc"))
        set_more_props(root, s, props)
        SE.write(s, props, theme)
        if rpr is not None and len(rpr) == 0:
            s.remove(rpr)
        linked = sync_linked(pkg, root, s)
        e = f"doc.Styles({name!r})"
        if linked and "font" in props:
            checks.append({"expr": f"doc.Styles({linked!r}).Font.Name", "expect": props["font"]})
        if "font" in props: checks.append({"expr": e + ".Font.Name", "expect": props["font"]})
        if "size" in props: checks.append({"expr": e + ".Font.Size", "expect": float(props["size"])})
        if "bold" in props: checks.append({"expr": e + ".Font.Bold", "expect": -1 if props["bold"] else 0})
        if "italic" in props: checks.append({"expr": e + ".Font.Italic", "expect": -1 if props["italic"] else 0})
        if "color" in props and str(props["color"]).lower() != "auto": checks.append({"expr": e + ".Font.Color", "expect": bgr(props["color"])})
        if "before" in props: checks.append({"expr": e + ".ParagraphFormat.SpaceBefore", "expect": float(props["before"])})
        if "after" in props: checks.append({"expr": e + ".ParagraphFormat.SpaceAfter", "expect": float(props["after"])})
        if "keep_next" in props: checks.append({"expr": e + ".ParagraphFormat.KeepWithNext", "expect": -1 if props["keep_next"] else 0})
        if "based_on" in props: checks.append({"expr": e + ".BaseStyle.NameLocal", "expect": props["based_on"]})
        if "left" in props: checks.append({"expr": e + ".ParagraphFormat.LeftIndent", "expect": float(props["left"])})
        if "keep_lines" in props: checks.append({"expr": e + ".ParagraphFormat.KeepTogether", "expect": -1 if props["keep_lines"] else 0})
        if "page_break_before" in props: checks.append({"expr": e + ".ParagraphFormat.PageBreakBefore", "expect": -1 if props["page_break_before"] else 0})
    return {"created": created, "checks": checks}


OP_STYLES_ALLOWED = ()  # styles.xml is not a story part; no story facet may change


def styles_in_use(pkg):
    used = set()
    for story in pkg.stories():
        r = pkg.tree(story)
        for tag in ("pStyle", "rStyle", "tblStyle"):
            for el in r.iter(q(tag)):
                used.add(el.get(q("val")))
    root = pkg.tree(pkg.word_part("/styles"))
    for s in root.findall("w:style", NS):
        for tag in ("basedOn", "next", "link"):
            el = s.find(f"w:{tag}", NS)
            if el is not None:
                used.add(el.get(q("val")))
    nb = pkg.word_part("/numbering")
    if nb:
        for el in pkg.tree(nb).iter(q("pStyle"), q("rStyle"), q("styleLink"), q("numStyleLink")):
            used.add(el.get(q("val")))
    st = pkg.word_part("/settings")
    if st:
        for el in pkg.tree(st).iter(q("defaultTableStyle"), q("attachedSchema")):
            used.add(el.get(q("val")))
    # styles named inside fields: STYLEREF "Name" and TOC \t "Name,1,Name2,2"
    names_in_fields = set()
    from ..fingerprint import fields as _fields
    for story in pkg.stories():
        for ins in _fields(pkg.tree(story)):
            for m in re.finditer(r'STYLEREF\s+"([^"]+)"', ins, re.I):
                names_in_fields.add(norm(m.group(1)))
            for m in re.finditer(r'\\t\s+"([^"]+)"', ins):
                for piece in m.group(1).split(","):
                    if not piece.strip().isdigit():
                        names_in_fields.add(norm(piece))
    for s_ in root.findall("w:style", NS):
        nm = s_.find("w:name", NS)
        if nm is not None and norm(nm.get(q("val"))) in names_in_fields:
            used.add(s_.get(q("styleId")))
    return used


def op_remove_unused_styles(pkg, names):
    root = styles_root(pkg)
    used = styles_in_use(pkg)
    removed, kept, checks = [], [], []
    for name in names:
        s = find_style(root, name)
        if s is None:
            continue
        if s.get(q("styleId")) in used or s.get(q("default")) in ("1", "true"):
            kept.append(name)
            continue
        pkg.mark(s)
        root.remove(s)
        removed.append(name)
    for name in removed:
        checks.append({"expr": f"style_in_use(doc, {name!r})", "expect": False})
    return {"removed": removed, "kept_in_use": kept, "checks": checks}


def op_hide_styles(pkg, names):
    root = styles_root(pkg)
    checks = []
    for name in names:
        s = find_style(root, name)
        if s is None:
            continue
        pkg.mark(s)
        remove(s, "qFormat")
        ensure(s, "semiHidden")
        ensure(s, "unhideWhenUsed")
        checks.append({"expr": f"doc.Styles({name!r}).QuickStyle", "expect": False})
    return {"hidden": names, "checks": checks}


# ------------------------------------------------------------------ heading numbering
HEADING_LEVELS = [  # (style, numFmt, lvlText, number at in, text at in, restart)
    ("Heading 1", "decimal", "%1", 0, 0.5, None),
    ("Heading 2", "decimal", "%1.%2", 0, 0.6, None),
    ("Heading 3", "decimal", "%1.%2.%3", 0, 0.75, None),
    ("Heading 4", "decimal", "%1.%2.%3.%4", 0, 0.9, None),
    ("Heading 5", "decimal", "%1.%2.%3.%4.%5", 0, 1.0, None),
    ("Heading 6", "decimal", "%1.%2.%3.%4.%5.%6", 0, 1.1, None),
    ("Heading 7", "upperLetter", "Appendix %7", 0, 1.25, 0),
    ("Heading 8", "decimal", "%7.%8", 0, 0.6, None),
    ("Heading 9", "decimal", "%7.%8.%9", 0, 0.75, None),
]


def _build_heading_abstract(sroot, levels, nsid, aid):
    a = etree.Element(q("abstractNum"))
    a.set(q("abstractNumId"), str(aid))
    ensure(a, "nsid", {"val": nsid})
    ensure(a, "multiLevelType", {"val": "multilevel"})
    for ilvl, lv in enumerate(levels):
        sname, fmt, text, num_at, text_at, restart = lv[:6]
        start = int(lv[6]) if len(lv) > 6 and lv[6] else 1     # 3.27.0: a volume's chapters can start after the last volume's
        st = find_style(sroot, sname)
        if st is None:
            raise ValueError(f"style {sname} missing")
        lvl = etree.SubElement(a, q("lvl"))
        lvl.set(q("ilvl"), str(ilvl))
        ensure(lvl, "start", {"val": start})
        ensure(lvl, "numFmt", {"val": fmt})
        if restart is not None:
            ensure(lvl, "lvlRestart", {"val": restart})
        ensure(lvl, "pStyle", {"val": st.get(q("styleId"))})
        ensure(lvl, "suff", {"val": "tab"})
        ensure(lvl, "lvlText", {"val": text})
        ensure(lvl, "lvlJc", {"val": "left"})
        ppr = ensure(lvl, "pPr")
        tabs = ensure(ppr, "tabs")
        t = etree.SubElement(tabs, q("tab")); t.set(q("val"), "num"); t.set(q("pos"), str(int(text_at * 1440)))
        ensure(ppr, "ind", {"left": int(text_at * 1440), "hanging": int((text_at - num_at) * 1440)})
    return a


def _sig(el):
    """Prefix-independent signature of an element tree (namespace URI + local names, attributes, text)."""
    return (el.tag, tuple(sorted(el.attrib.items())), (el.text or "").strip(),
            tuple(_sig(c) for c in el if isinstance(c.tag, str)))


def _lvl_signature(abstract):
    """Levels of an abstractNum without its identity (nsid, tmpl), for comparing designs. 3.7.0: a tab after the
    number is Word's default and Word drops it when it saves, so it is not part of the design."""
    out = []
    for l in abstract.findall("w:lvl", NS):
        l2 = deepcopy(l)
        for el in l2.findall("w:suff", NS):
            if el.get(q("val")) == "tab":
                l2.remove(el)
        out.append(_sig(l2))
    return tuple(out)


def inheriting_heading_styles(sroot, heading_names=tuple(l[0] for l in HEADING_LEVELS)):
    """3.6.0: paragraph styles that are not headings but are based on one and have no numbering of their own, so they
    take the heading's number (TOC Heading based on Heading 1 shows as a numbered chapter). [(style, name)]"""
    heading_ids = {find_style(sroot, h).get(q("styleId")) for h in heading_names if find_style(sroot, h) is not None}
    by_id = {s.get(q("styleId")): s for s in sroot.findall("w:style", NS)}
    out = []
    for s in sroot.findall("w:style", NS):
        if s.get(q("styleId")) in heading_ids or s.get(q("type")) != "paragraph" or s.find("w:pPr/w:numPr", NS) is not None:
            continue
        cur, seen = s, set()
        while cur is not None:
            b = cur.find("w:basedOn", NS)
            if b is None or b.get(q("val")) in seen:
                break
            seen.add(b.get(q("val")))
            if b.get(q("val")) in heading_ids:
                nm = s.find("w:name", NS)
                out.append((s, nm.get(q("val")) if nm is not None else s.get(q("styleId"))))
                break
            nxt = by_id.get(b.get(q("val")))
            if nxt is not None and nxt.find("w:pPr/w:numPr", NS) is not None:
                break                                   # an ancestor has numbering of its own: not the heading's
            cur = nxt
    return out


def op_unnumber_inheriting(pkg, names=None):
    """3.6.0: those styles stop taking heading numbers (numbering switched off in the style itself)."""
    root = styles_root(pkg)
    done = []
    for s, name in inheriting_heading_styles(root):
        if names is not None and name not in names:
            continue
        pkg.mark(s)
        npr = ensure(ensure(s, "pPr"), "numPr")
        ni = etree.SubElement(npr, q("numId")); ni.set(q("val"), "0")
        done.append(name)
    return {"changed": done, "checks": [{"expr": f"doc.Styles({n!r}).ListTemplate is None", "expect": True} for n in done]}


def op_heading_positions(pkg, text_at=0.5, style="Heading 1"):
    """3.38.0 Rule 6: every level of the list Heading 1 uses puts its number at 0 and its text at one position, with a tab
    after the number. Only positions change: number formats, number text and restarts stay as the document has them."""
    nb_part = pkg.word_part("/numbering")
    if not nb_part:
        return {"unchanged": "no numbering in this document"}
    sroot = styles_root(pkg)
    h1 = find_style(sroot, style)
    cur = h1.find("w:pPr/w:numPr/w:numId", NS) if h1 is not None else None
    if cur is None:
        return {"unchanged": "Heading 1 takes no number"}
    nb = pkg.tree(nb_part)
    num = next((n for n in nb.findall("w:num", NS) if n.get(q("numId")) == cur.get(q("val"))), None)
    if num is None:
        return {"unchanged": "Heading 1's list is not in the numbering part"}
    aidv = num.find("w:abstractNumId", NS).get(q("val"))
    absn = next((a for a in nb.findall("w:abstractNum", NS) if a.get(q("abstractNumId")) == aidv), None)
    if absn is None:
        return {"unchanged": "Heading 1's list is not in the numbering part"}
    tw = int(round(float(text_at) * 1440))
    changed = 0
    for lvl in absn.findall("w:lvl", NS)[:9]:
        ppr = lvl.find("w:pPr", NS)
        if ppr is None:
            pkg.mark(absn)
            ppr = ensure(lvl, "pPr")
        ind = ppr.find("w:ind", NS)
        tabs = ppr.find("w:tabs", NS)
        tab = tabs.find("w:tab", NS) if tabs is not None else None
        ok = (ind is not None and int(ind.get(q("left")) or ind.get(q("start")) or 0) == tw and int(ind.get(q("hanging")) or 0) == tw
              and ind.get(q("firstLine")) is None and tab is not None and int(tab.get(q("pos")) or 0) == tw and len(tabs) == 1)
        if ok:
            continue
        pkg.mark(absn)                                  # the guard: Heading 1's list (its levels) may change
        if tabs is not None:
            ppr.remove(tabs)
        tabs = ensure(ppr, "tabs")
        t = etree.SubElement(tabs, q("tab")); t.set(q("val"), "num"); t.set(q("pos"), str(tw))
        if ind is not None:
            ppr.remove(ind)
        ensure(ppr, "ind", {"left": tw, "hanging": tw})
        ensure(lvl, "suff", {"val": "tab"})
        changed += 1
    if not changed:
        return {"unchanged": "every heading level already has its number at 0 and its text at one position"}
    pkg.touch(nb_part)
    return {"changed": changed, "checks": [{"expr": "heading_list_strings(doc)", "expect": "computed"}]}


def op_heading_numbering(pkg, levels=HEADING_LEVELS):
    nb_part = pkg.word_part("/numbering")
    pkg.touch(nb_part)
    nb = pkg.tree(nb_part)
    sroot = styles_root(pkg)
    built = _build_heading_abstract(sroot, levels, "00000000", "0")
    # already in place? then do nothing (idempotent)
    h1 = find_style(sroot, levels[0][0])
    cur = h1.find("w:pPr/w:numPr/w:numId", NS) if h1 is not None else None
    if cur is not None:
        num = next((n for n in nb.findall("w:num", NS) if n.get(q("numId")) == cur.get(q("val"))), None)
        absn = None
        if num is not None and num.find("w:lvlOverride", NS) is None:
            aidv = num.find("w:abstractNumId", NS).get(q("val"))
            absn = next((a for a in nb.findall("w:abstractNum", NS) if a.get(q("abstractNumId")) == aidv), None)
        linked = all((find_style(sroot, sn) is not None and
                      (find_style(sroot, sn).find("w:pPr/w:numPr/w:numId", NS) is not None) and
                      find_style(sroot, sn).find("w:pPr/w:numPr/w:numId", NS).get(q("val")) == cur.get(q("val")))
                     for sn, *_ in levels)
        if absn is not None and linked and _lvl_signature(absn) == _lvl_signature(built):
            return {"unchanged": "heading numbering already matches", "checks": [{"expr": "heading_list_strings(doc)", "expect": "computed"}]}
    abs_ids = [int(a.get(q("abstractNumId"))) for a in nb.findall("w:abstractNum", NS)]
    num_ids = [int(n.get(q("numId"))) for n in nb.findall("w:num", NS)]
    nsids = {a.find("w:nsid", NS).get(q("val")) for a in nb.findall("w:abstractNum", NS) if a.find("w:nsid", NS) is not None}
    aid, nid = max(abs_ids + [-1]) + 1, max(num_ids + [0]) + 1
    rnd = random.Random()
    nsid = "%08X" % rnd.getrandbits(32)
    while nsid in nsids:
        nsid = "%08X" % rnd.getrandbits(32)
    a = _build_heading_abstract(sroot, levels, nsid, aid)
    checks = []
    for ilvl, lv in enumerate(levels):
        sname, fmt, text, num_at, text_at, restart = lv[:6]
        st = find_style(sroot, sname)
        pkg.mark(st)
        sppr = ensure(st, "pPr")
        numpr = ensure(sppr, "numPr")
        for ch in list(numpr):
            numpr.remove(ch)
        il = etree.SubElement(numpr, q("ilvl")); il.set(q("val"), str(ilvl))
        ni = etree.SubElement(numpr, q("numId")); ni.set(q("val"), str(nid))
        # a style's own indents would override the list level; remove them so the list rules
        remove(sppr, "ind")
        lv = ilvl + 1
        checks.append({"expr": f"doc.Styles({sname!r}).ListTemplate.ListLevels({lv}).NumberFormat", "expect": text})
        checks.append({"expr": f"doc.Styles({sname!r}).ListTemplate.ListLevels({lv}).TextPosition", "expect": float(text_at * 72)})
        checks.append({"expr": f"doc.Styles({sname!r}).ListTemplate.ListLevels({lv}).TrailingCharacter", "expect": 0})
    # styles based on a heading (for example TOC Heading) inherit its numbering: switch it off unless set
    heading_ids = {find_style(sroot, lv[0]).get(q("styleId")) for lv in levels}
    by_id = {s.get(q("styleId")): s for s in sroot.findall("w:style", NS)}
    unnumbered = []
    for s in sroot.findall("w:style", NS):
        if s.get(q("styleId")) in heading_ids or s.get(q("type")) != "paragraph":
            continue
        cur, seen = s, set()
        while cur is not None:
            b = cur.find("w:basedOn", NS)
            if b is None or b.get(q("val")) in seen:
                break
            seen.add(b.get(q("val")))
            if b.get(q("val")) in heading_ids:
                pkg.mark(s)
                sp = ensure(s, "pPr")
                if sp.find("w:numPr", NS) is None:
                    npr = ensure(sp, "numPr")
                    ni0 = etree.SubElement(npr, q("numId")); ni0.set(q("val"), "0")
                    unnumbered.append(s.find("w:name", NS).get(q("val")))
                break
            cur = by_id.get(b.get(q("val")))
    for name in unnumbered:
        checks.append({"expr": f"doc.Styles({name!r}).ListTemplate is None", "expect": True})
    # abstractNum elements must come before num elements
    first_num = nb.find("w:num", NS)
    if first_num is not None:
        first_num.addprevious(a)
    else:
        nb.append(a)
    n = etree.SubElement(nb, q("num"))
    n.set(q("numId"), str(nid))
    an = etree.SubElement(n, q("abstractNumId")); an.set(q("val"), str(aid))
    pkg.mark(a); pkg.mark(n)
    checks.append({"expr": "heading_list_strings(doc)", "expect": "computed"})
    return {"abstractNumId": aid, "numId": nid, "nsid": nsid, "numbering_switched_off": unnumbered, "checks": checks}


# ------------------------------------------------------------------ fields
def field_groups(container):
    """Top-level complex fields directly inside a paragraph: list of dicts with the runs of each part."""
    out, cur, depth = [], None, 0
    for r in container.iter(WR):
        if r.getparent() is not None and local(r.getparent()) not in ("p", "hyperlink", "smartTag", "ins", "fldSimple"):
            pass
        fc = r.find("w:fldChar", NS)
        if fc is not None:
            t = fc.get(q("fldCharType"))
            if t == "begin":
                depth += 1
                if depth == 1:
                    cur = {"begin": r, "instr": [], "result": [], "sep": None, "end": None}
                continue
            if t == "separate" and depth == 1:
                cur["sep"] = r
                continue
            if t == "end":
                depth -= 1
                if depth == 0 and cur is not None:
                    cur["end"] = r
                    out.append(cur)
                    cur = None
                continue
        if cur is not None and depth == 1:
            if r.find("w:instrText", NS) is not None and cur["sep"] is None:
                cur["instr"].append(r)
            elif cur["sep"] is not None:
                cur["result"].append(r)
    return out


def instr_of(g):
    return " ".join("".join(r.find("w:instrText", NS).text or "" for r in g["instr"]).split())


def set_instr(g, new):
    first = g["instr"][0]
    first.find("w:instrText", NS).text = f" {new} "
    first.find("w:instrText", NS).set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for r in g["instr"][1:]:
        r.getparent().remove(r)
    g["instr"] = [first]


def op_hf_clean(pkg):
    """Headers and footers: STYLEREF loses \\* MERGEFORMAT; PAGE loses every \\* format switch."""
    changed = []
    for part in pkg.stories():
        root = pkg.tree(part)
        if local(root) not in ("hdr", "ftr"):
            continue
        touched = False
        for g in field_groups(root):
            ins = instr_of(g)
            word = ins.split(" ")[0].upper() if ins else ""
            new = ins
            if word == "STYLEREF":
                new = re.sub(r"\s*\\\*\s*MERGEFORMAT", "", ins, flags=re.I)
            elif word == "PAGE":
                new = "PAGE"
            if new != ins:
                pkg.mark(next(g["begin"].iterancestors(WP)))
                set_instr(g, new)
                changed.append((part, ins, new))
                touched = True
        for fs in root.iter(q("fldSimple")):
            ins = " ".join(fs.get(q("instr"), "").split())
            if ins.split(" ")[0].upper() == "PAGE" and ins.upper() != "PAGE":
                pkg.mark(next(fs.iterancestors(WP)))
                fs.set(q("instr"), " PAGE ")
                changed.append((part, ins, "PAGE"))
                touched = True
        if touched:
            pkg.touch(part)
    checks = [{"expr": "hf_field_codes(doc)", "expect": "no MERGEFORMAT on STYLEREF and no switch on PAGE"}]
    return {"rewritten": changed, "field_changes": changed, "checks": checks}


# ------------------------------------------------------------------ sections and page numbers
def body_sections(pkg):
    """[(sectPr element, [paragraphs of that section in order])]"""
    root = pkg.tree(pkg.main)
    body = root.find("w:body", NS)
    out, cur = [], []
    for el in body:
        if local(el) == "p":
            cur.append(el)
            sp = el.find("w:pPr/w:sectPr", NS)
            if sp is not None:
                out.append((sp, cur)); cur = []
        elif local(el) == "tbl":
            cur.append(el)
        elif local(el) == "sectPr":
            out.append((el, cur)); cur = []
    return out


def para_style(p):
    ps = p.find("w:pPr/w:pStyle", NS)
    return ps.get(q("val")) if ps is not None else None


def first_style(paras):
    for el in paras:
        if local(el) == "p" and (visible_text(el).strip("¶").strip() or para_style(el)):
            return para_style(el)
        if local(el) == "tbl":
            return "table"
    return None


def classify_sections(pkg):
    kinds = []
    seen_body = False
    in_appendix = False
    for i, (sp, paras) in enumerate(body_sections(pkg)):
        fs = first_style(paras)
        if i == 0:
            kinds.append("cover")
        elif fs == "TOCHeading":
            kinds.append("front")
        elif fs == "Heading1":
            kinds.append("chapter_start"); seen_body = True
        elif fs == "Heading7":
            kinds.append("appendix_start"); in_appendix = True
        else:
            kinds.append("appendix_cont" if in_appendix else ("chapter_cont" if seen_body else "front"))
    return kinds


PN = {  # kind -> pgNumType attributes ; chapStyle is the heading level
    "cover": None,
    "front": {"fmt": "lowerRoman", "start": "1"},
    "chapter_start": {"fmt": "decimal", "start": "1", "chapStyle": "1", "chapSep": "hyphen"},
    "chapter_cont": {"fmt": "decimal", "chapStyle": "1", "chapSep": "hyphen"},
    "appendix_start": {"fmt": "decimal", "start": "1", "chapStyle": "7", "chapSep": "hyphen"},
    "appendix_cont": {"fmt": "decimal", "chapStyle": "7", "chapSep": "hyphen"},
}


def op_page_numbers(pkg):
    pkg.touch(pkg.main)
    kinds = classify_sections(pkg)
    checks = []
    for i, ((sp, _), kind) in enumerate(zip(body_sections(pkg), kinds)):
        owner = sp.getparent().getparent() if local(sp.getparent()) == "pPr" else sp
        pkg.mark(owner)  # the paragraph that carries this section break (or the final sectPr)
        remove(sp, "pgNumType")
        spec = PN[kind]
        if spec:
            el = etree.Element(q("pgNumType"))
            for k, v in spec.items():
                el.set(q(k), v)
            insert_ordered(sp, el)
        n = i + 1
        e = f"doc.Sections({n}).Footers(1).PageNumbers"
        if spec:
            checks.append({"expr": e + ".NumberStyle", "expect": 2 if spec["fmt"] == "lowerRoman" else 0})
            checks.append({"expr": e + ".RestartNumberingAtSection", "expect": "start" in spec})
            if "start" in spec:
                checks.append({"expr": e + ".StartingNumber", "expect": 1})
            checks.append({"expr": e + ".IncludeChapterNumber", "expect": "chapStyle" in spec})
            if "chapStyle" in spec:
                checks.append({"expr": e + ".HeadingLevelForChapter", "expect": int(spec["chapStyle"]) - 1})
                checks.append({"expr": e + ".ChapterPageSeparator", "expect": 0})
    return {"kinds": kinds, "checks": checks}


# ------------------------------------------------------------------ tables
ROWTYPES = {  # role -> (tag style, fill or None, vAlign, repeat header)
    "caption": ("Caption", None, "center", True),
    "header": ("PE Tbl Header", "D9E2F3", "center", True),
    "subhead": ("PE Tbl Subhead", "D9D9D9", "center", False),
    "total": ("PE Tbl Total", None, "top", False),
    "note": ("PE Tbl Note", None, "top", False),
    "body": ("PE Tbl Body", None, "top", False),
}
TAG_STYLES = {
    "PE Tbl Header": {"font": "Arial", "size": 10, "bold": True, "before": 2, "after": 2, "keep_next": True},
    "PE Tbl Subhead": {"font": "Arial", "size": 10, "bold": True, "before": 1, "after": 1, "keep_next": True},
    "PE Tbl Total": {"font": "Arial", "size": 10, "bold": True, "before": 1, "after": 1},
    "PE Tbl Note": {"font": "Arial", "size": 9, "italic": True, "before": 1, "after": 1},
    "PE Tbl Body": {"font": "Arial", "size": 10, "before": 1, "after": 1},
}
DIRECT_RUN = ("rFonts", "sz", "szCs", "b", "bCs", "i", "iCs", "color")


def cell_text(tc):
    return visible_text(tc).replace("¶", " ").strip()


def is_figure_table(tbl):
    grid = tbl.findall("w:tblGrid/w:gridCol", NS)
    return len(grid) == 1 and tbl.find(".//w:drawing", NS) is not None


def has_seq(el):
    return any("SEQ" in (t.text or "") for t in el.iter(q("instrText"))) or any("SEQ" in f.get(q("instr"), "") for f in el.iter(q("fldSimple")))


def row_role(tr, r, ncols):
    tcs = tr.findall("w:tc", NS)
    if r == 0 and (tr.find(".//w:pStyle[@w:val='Caption']", NS) is not None or has_seq(tr)):
        return "caption"
    if r == 1:
        return "header"
    fills = {(s.get(q("fill")) or "").upper() for s in tr.iter(q("shd"))}
    if fills & {"D9D9D9", "BFBFBF"}:
        return "subhead"
    first = cell_text(tcs[0]) if tcs else ""
    if re.match(r"^(Total|Subtotal)\b", first):
        return "total"
    if re.match(r"^(Note|Notes|Source)\b", first):
        return "note"
    if len(tcs) == 1 and ncols > 1:
        return "subhead"
    runs = [x for x in tr.iter(WR) if x.find("w:t", NS) is not None]
    if runs and all(x.find("w:rPr/w:b", NS) is not None and x.find("w:rPr/w:b", NS).get(q("val")) not in ("0", "false") for x in runs):
        return "subhead"
    return "body"


def fix_one_table(tbl, sid, grid_color="808080", grid_sz=4):
    """Apply row types to one w:tbl element in place. Returns the roles. Used by file mode and live mode."""
    ncols = len(tbl.findall("w:tblGrid/w:gridCol", NS))
    trs = tbl.findall("w:tr", NS)
    roles = [row_role(tr, r, ncols) for r, tr in enumerate(trs)]
    for tr, role in zip(trs, roles):
        tag, fill, valign, repeat = ROWTYPES[role]
        trpr = tr.find("w:trPr", NS)
        if repeat:
            if trpr is None:
                trpr = etree.Element(q("trPr")); tr.insert(0 if tr.find("w:tblPrEx", NS) is None else 1, trpr)
            if trpr.find("w:tblHeader", NS) is None:
                etree.SubElement(trpr, q("tblHeader"))
        elif trpr is not None:
            remove(trpr, "tblHeader")
        for tc in tr.findall("w:tc", NS):
            tcpr = tc.find("w:tcPr", NS)
            if tcpr is None:
                tcpr = etree.Element(q("tcPr")); tc.insert(0, tcpr)
            remove(tcpr, "shd")
            if fill:
                ensure(tcpr, "shd", {"val": "clear", "color": "auto", "fill": fill})
            ensure(tcpr, "vAlign", {"val": valign})
            for p in tc.findall("w:p", NS):
                ppr = p.find("w:pPr", NS)
                if ppr is None:
                    ppr = etree.Element(q("pPr")); p.insert(0, ppr)
                ensure(ppr, "pStyle", {"val": sid[tag]})
                remove(ppr, "spacing", "ind", "jc")
                mark = ppr.find("w:rPr", NS)
                if mark is not None:
                    remove(mark, *DIRECT_RUN)
                for r in p.iter(WR):
                    rpr = r.find("w:rPr", NS)
                    if rpr is not None:
                        remove(rpr, *DIRECT_RUN)
                        if len(rpr) == 0:
                            r.remove(rpr)
    tblpr = tbl.find("w:tblPr", NS)
    ensure(tblpr, "tblW", {"w": 5000, "type": "pct"})
    b = ensure(tblpr, "tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        ensure(b, side, {"val": "single", "sz": grid_sz, "space": 0, "color": grid_color})
    return roles


def tag_style_ids(styles_tree):
    return {name: find_style(styles_tree, name).get(q("styleId")) for name in list(TAG_STYLES) + ["Caption"]}


def op_fix_tables(pkg, grid_color="808080", grid_sz=4):
    op_styles(pkg, TAG_STYLES)
    sid = tag_style_ids(pkg.tree(pkg.word_part("/styles")))
    pkg.touch(pkg.main)
    root = pkg.tree(pkg.main)
    report = {"tables": 0, "figures_skipped": 0, "roles": {}, "checks": []}
    tindex = 0
    for tbl in root.iter(q("tbl")):
        if any(True for _ in tbl.iterancestors(q("tbl"))):
            continue
        tindex += 1
        cap = tbl.find("w:tblPr/w:tblCaption", NS)
        if cap is not None and cap.get(q("val")) == "SK Text block":     # 3.34.0: a cover's text block is page layout
            continue
        if is_figure_table(tbl):
            report["figures_skipped"] += 1
            continue
        pkg.mark(tbl)
        roles = fix_one_table(tbl, sid, grid_color, grid_sz)
        for role in roles:
            report["roles"][role] = report["roles"].get(role, 0) + 1
        report["tables"] += 1
        report["checks"].append({"expr": f"table_check(doc, {tindex}, {roles!r})", "expect": "ok"})
    return report


def para_texts(root):
    return [(p, visible_text(p)) for p in root.iter(WP)]


def op_remove_empty_notes(pkg):
    pkg.touch(pkg.main)
    root = pkg.tree(pkg.main)
    before = para_texts(root)
    removed_paras, rows = set(), []
    for tbl in root.iter(q("tbl")):
        for tr in tbl.findall("w:tr", NS):
            tcs = tr.findall("w:tc", NS)
            if len(tcs) == 1 and re.fullmatch(r"\s*(Note|Notes|Source)\s*:?\s*", cell_text(tcs[0]) or ""):
                if tr.find(".//w:ins", NS) is not None or tr.find(".//w:del", NS) is not None:
                    continue
                rows.append(tr)
    for tr in rows:
        removed_paras.update(id(p) for p in tr.iter(WP))
        pkg.mark(tr)
        tr.getparent().remove(tr)
    expected = [t for (p, t) in before if id(p) not in removed_paras]
    after = [t for (p, t) in para_texts(root)]
    if after != expected:
        raise RuntimeError("remove_empty_notes: paragraph sequence check failed")
    return {"rows_removed": len(rows), "checks": [{"expr": "empty_note_rows(doc)", "expect": 0}]}


OP_TABLES_ALLOWED = ("pstyles", "para_format", "table_format", "direct_run_format")
OP_NOTES_ALLOWED = ("text", "text_len", "paragraphs", "tables", "pstyles", "para_format", "table_format", "direct_run_format")


# ------------------------------------------------------------------ captions
def make_field_runs(instr, result, rpr):
    def r_(child):
        r = etree.Element(WR)
        if rpr is not None:
            r.append(deepcopy(rpr))
        r.append(child)
        return r
    def fc(t):
        e = etree.Element(q("fldChar")); e.set(q("fldCharType"), t); return e
    it = etree.Element(q("instrText")); it.text = f" {instr} "; it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t = etree.Element(WT); t.text = result
    if result != result.strip():
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return [r_(fc("begin")), r_(it), r_(fc("separate")), r_(t), r_(fc("end"))]


def text_run(text, rpr):
    r = etree.Element(WR)
    if rpr is not None:
        r.append(deepcopy(rpr))
    t = etree.SubElement(r, WT); t.text = text
    if text != text.strip():
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return r


def caption_paragraphs(root):
    out = []
    in_app = False
    body = root.find("w:body", NS)
    for p in body.iter(WP):
        st = para_style(p)
        if st == "Heading7":
            in_app = True
        if st == "Caption":
            txt = visible_text(p).lstrip("\u00b6")
            m = re.match(r"^(Table|Figure) ", txt)
            if m:
                out.append((p, m.group(1), in_app))
    return out


def op_captions(pkg):
    pkg.touch(pkg.main)
    root = pkg.tree(pkg.main)
    fixed, skipped = 0, []
    field_changes = []
    from ..fingerprint import fields as _fields
    for p, label, appendix in caption_paragraphs(root):
        if p.find(".//w:ins", NS) is not None or p.find(".//w:del", NS) is not None:
            skipped.append("tracked change in caption"); continue
        runs = [r for r in p if local(r) == "r"]
        # label run: first run whose text starts with the label
        lab = None
        for r in runs:
            t = r.find("w:t", NS)
            if t is not None and (t.text or "").startswith(label):
                lab = r; break
        if lab is None:
            skipped.append("label not in one run"); continue
        lt = lab.find("w:t", NS)
        rest = lt.text[len(label):]
        rpr = lab.find("w:rPr", NS)
        children = list(p)
        i = children.index(lab)
        zone = []
        if rest.strip():  # typed number in the label run: "Table 4-9"
            lt.text = label + " "
            lt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            number_text = rest.strip()
            tail = ""
            m = re.match(r"^([0-9A-Z]+(?:[-.][0-9]+)?)(.*)$", number_text)
            if not m:
                skipped.append("typed number not recognized"); lt.text = label + rest; continue
            number_text, tail = m.group(1), m.group(2)
            insert_at = i + 1
            if tail:
                p.insert(insert_at, text_run(tail, rpr))
        else:
            depth, j = 0, i + 1
            while j < len(children):
                c = children[j]
                if local(c) == "r":
                    fc = c.find("w:fldChar", NS)
                    t = c.find("w:t", NS)
                    if fc is not None:
                        depth += {"begin": 1, "end": -1}.get(fc.get(q("fldCharType")), 0)
                    elif depth == 0 and (c.find("w:tab", NS) is not None or (t is not None and (t.text or "").startswith((".", ":", " ")))):
                        break
                    zone.append(c)
                j += 1
            number_text = "".join(visible_text(z) for z in zone)
            holder = etree.Element(WP)
            for z in zone:
                holder.append(deepcopy(z))
            old_fields = _fields(holder)
            insert_at = children.index(zone[0]) if zone else i + 1
            for z in zone:
                p.remove(z)
        if "-" in number_text:
            chap, seqv = number_text.split("-", 1)
        else:
            skipped.append(f"number without chapter part: {number_text!r}")
            for k, z in enumerate(zone):
                p.insert(insert_at + k, z)
            continue
        if appendix:
            sref, seq = "STYLEREF 7 \\n \\t", f"SEQ {label}App \\* ARABIC \\s 7"
        else:
            sref, seq = "STYLEREF 1 \\s", f"SEQ {label} \\* ARABIC \\s 1"
        if rest.strip():
            old_fields = []
        new = make_field_runs(sref, chap, rpr) + [text_run("-", rpr)] + make_field_runs(seq, seqv, rpr)
        pkg.mark(p)
        olds, news = list(old_fields), [" ".join(sref.split()), " ".join(seq.split())]
        for o in olds:
            field_changes.append((pkg.main, o, None))
        for n_ in news:
            field_changes.append((pkg.main, None, n_))
        for k, el in enumerate(new):
            p.insert(insert_at + k, el)
        fixed += 1
    fc = [(st, o, n) for st, o, n in field_changes]
    return {"fixed": fixed, "skipped": skipped, "field_changes": _pair(fc),
            "checks": [{"expr": "caption_numbers(doc)", "expect": "computed"}]}


def _pair(changes):
    """Turn (story, old, None) and (story, None, new) items into the (story, old, new) form the guard reads;
    None stands for no field on that side."""
    out = []
    for st, o, n in changes:
        out.append((st, o if o is not None else "\0none", n if n is not None else "\0none"))
    return out


OP_CAPTIONS_ALLOWED = ("fields", "direct_run_format")


# ------------------------------------------------------------------ cross-reference audit (read-only)
def op_xref_audit(pkg):
    marks = set()
    for story in pkg.stories():
        for b in pkg.tree(story).iter(q("bookmarkStart")):
            marks.add(b.get(q("name")))
    rows = []
    for story in pkg.stories():
        root = pkg.tree(story)
        for g in field_groups(root):
            ins = instr_of(g)
            parts = ins.split()
            if not parts:
                continue
            kind = parts[0].upper()
            tgt = None
            if kind in ("REF", "PAGEREF", "NOTEREF") and len(parts) > 1:
                tgt = parts[1]
            elif kind == "HYPERLINK" and "\\l" in parts:
                tgt = parts[parts.index("\\l") + 1].strip('"')
            elif kind not in ("SEQ", "STYLEREF", "PAGE", "TOC", "NUMPAGES", "SECTIONPAGES") and len(parts) == 1 and parts[0] in marks:
                kind, tgt = "REF(short)", parts[0]
            if tgt:
                rows.append({"story": story, "kind": kind, "target": tgt, "status": "OK" if tgt in marks else "No target"})
    missing = sorted({r["target"] for r in rows if r["status"] != "OK"})
    return {"refs": len(rows), "missing": missing, "checks": [{"expr": "error_ref_targets(doc)", "expect": missing}]}
