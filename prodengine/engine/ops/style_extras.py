"""4.109.0 (FS3 of the Formatting direction): the 18 values of a style the app did not hold, read from and written to a
style's own definition in styles.xml: Theme font, Strikethrough, Double strikethrough, Superscript or subscript,
Character spacing, Kerning from, Character shading, Do not check spelling, Outline level, No hyphenation, No space
between paragraphs of the same style, Automatically update, Linked style, Locked, Show in the Styles gallery,
Semi-hidden, Unhide when used, Order in the gallery.

What the style itself sets only, never through the style it is based on, so a definition kept alone gives the same values
as the file it came from. Linked style is read and never written (setting it from Word crashed Word on the build PC);
the "<name> Char" pair Word keeps for a style by itself is not recorded, as learning leaves those character styles out.
Values are held as the agreed words of the Styles tab (Body, Headings; Superscript; Level 1 to Level 9, Body Text) and
numbers in points."""
import re

from ..ordered import ensure, q

KEYS = ("theme_font", "strike", "dstrike", "vert_align", "char_spacing", "kern", "char_shading", "no_proof",
        "outline_level", "no_hyphen", "contextual", "auto_update", "link", "locked", "qformat", "semi_hidden", "unhide",
        "priority")
PARA_ONLY = ("outline_level", "no_hyphen", "contextual")
RUN_ON = (("strike", "strike"), ("dstrike", "dstrike"), ("no_proof", "noProof"))
PARA_ON = (("no_hyphen", "suppressAutoHyphens"), ("contextual", "contextualSpacing"))
STYLE_ON = (("auto_update", "autoRedefine"), ("locked", "locked"), ("qformat", "qFormat"), ("semi_hidden", "semiHidden"),
            ("unhide", "unhideWhenUsed"))


def _on(el):
    return (el.get(q("val")) or "true").lower() not in ("0", "false", "off")


def _num(t, div):
    try:
        f = float(t) / div
    except (TypeError, ValueError):
        return None
    return int(f) if f.is_integer() else round(f, 2)


def _sid(name):
    return re.sub(r"[^A-Za-z0-9]", "", name or "")


def read(s, name_of=None, typ=None):
    """{key: value} for the values a style element sets itself. name_of(style id): a linked style's name."""
    out = {}
    typ = typ or s.get(q("type")) or "paragraph"
    rpr, ppr = s.find(q("rPr")), s.find(q("pPr"))
    if rpr is not None:
        rf = rpr.find(q("rFonts"))
        th = (rf.get(q("asciiTheme")) or "") if rf is not None else ""
        if th:
            out["theme_font"] = "Headings" if th.startswith("major") else "Body"
        for key, tag in RUN_ON:
            el = rpr.find(q(tag))
            if el is not None:
                out[key] = _on(el)
        el = rpr.find(q("vertAlign"))
        if el is not None and el.get(q("val")) in ("superscript", "subscript"):
            out["vert_align"] = el.get(q("val")).capitalize()
        for key, tag, div in (("char_spacing", "spacing", 20), ("kern", "kern", 2)):
            el = rpr.find(q(tag))
            if el is not None and _num(el.get(q("val")), div) is not None:
                out[key] = _num(el.get(q("val")), div)
        el = rpr.find(q("shd"))
        if el is not None:
            f = (el.get(q("fill")) or "auto").upper()
            out["char_shading"] = "none" if f == "AUTO" else f
    if ppr is not None and typ != "character":
        el = ppr.find(q("outlineLvl"))
        if el is not None and (el.get(q("val")) or "").isdigit():
            n = int(el.get(q("val")))
            out["outline_level"] = "Body Text" if n >= 9 else f"Level {n + 1}"
        for key, tag in PARA_ON:
            el = ppr.find(q(tag))
            if el is not None:
                out[key] = _on(el)
    for key, tag in STYLE_ON:
        el = s.find(q(tag))
        if el is not None:
            out[key] = _on(el)
    el = s.find(q("uiPriority"))
    if el is not None and _num(el.get(q("val")), 1) is not None:
        out["priority"] = _num(el.get(q("val")), 1)
    el = s.find(q("link"))
    own = s.find(q("name"))
    own = own.get(q("val")) if own is not None else ""
    pair = {(_sid(own) + "Char").casefold(), ((s.get(q("styleId")) or "") + "Char").casefold()}
    if el is not None and el.get(q("val")) and el.get(q("val")).casefold() not in pair:   # Word's own pair: not recorded
        sid = el.get(q("val"))
        out["link"] = (name_of(sid) if name_of else None) or sid
    return out


def _put_on(parent, tag, v):
    el = ensure(parent, tag)
    el.attrib.clear()
    if not v:
        el.set(q("val"), "0")


def write(s, props, theme=None):
    """Sets the values props gives (all but Linked style). A value not understood (a cell kept as it was written) is
    left out; a value not given is not touched. Theme font is set only where the file's theme names that font (theme:
    {"major", "minor"}), so a file with no theme keeps the font by its name."""
    typ = s.get(q("type")) or "paragraph"
    if props.get("theme_font") and not _theme_ok(props, theme):
        props = {k: v for k, v in props.items() if k != "theme_font"}
    if any(k in props for k in ("theme_font", "vert_align", "char_spacing", "kern", "char_shading") + tuple(k for k, _t in RUN_ON)):
        rpr = ensure(s, "rPr")
        th = {"body": "minorHAnsi", "headings": "majorHAnsi"}.get(str(props.get("theme_font") or "").casefold())
        if th:
            rf = ensure(rpr, "rFonts")
            for a in ("asciiTheme", "hAnsiTheme"):
                rf.set(q(a), th)
        for key, tag in RUN_ON:
            if isinstance(props.get(key), bool):
                _put_on(rpr, tag, props[key])
        va = str(props.get("vert_align") or "").casefold()
        if va in ("superscript", "subscript"):
            ensure(rpr, "vertAlign", {"val": va})
        for key, tag, mul in (("char_spacing", "spacing", 20), ("kern", "kern", 2)):
            try:
                v = float(props[key]) if props.get(key) is not None else None
            except (TypeError, ValueError):
                v = None
            if v is not None:
                ensure(rpr, tag, {"val": str(int(round(v * mul)))})
        sh = str(props.get("char_shading") or "").lstrip("#").upper()
        if sh == "NONE":
            el = rpr.find(q("shd"))
            if el is not None:
                rpr.remove(el)
        elif re.fullmatch(r"[0-9A-F]{6}", sh):
            ensure(rpr, "shd", {"val": "clear", "color": "auto", "fill": sh})
    if typ == "paragraph" and any(k in props for k in PARA_ONLY):
        ppr = ensure(s, "pPr")
        ol = str(props.get("outline_level") or "").casefold()
        m = re.fullmatch(r"level ([1-9])", ol)
        if m or ol == "body text":
            ensure(ppr, "outlineLvl", {"val": str(int(m.group(1)) - 1) if m else "9"})
        for key, tag in PARA_ON:
            if isinstance(props.get(key), bool):
                _put_on(ppr, tag, props[key])
    for key, tag in STYLE_ON:
        if isinstance(props.get(key), bool):
            el = s.find(q(tag))
            if props[key] and el is None:
                ensure(s, tag)
            elif not props[key] and el is not None:
                s.remove(el)
    try:
        pr = int(float(props["priority"])) if props.get("priority") is not None else None
    except (TypeError, ValueError):
        pr = None
    if pr is not None:
        ensure(s, "uiPriority", {"val": str(pr)})


def _norm(k, v):
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return str(v).casefold()


def _writable(k, v):
    t = str(v).casefold()
    if k == "theme_font":
        return t in ("body", "headings")
    if k == "vert_align":
        return t in ("superscript", "subscript")
    if k == "outline_level":
        return t == "body text" or re.fullmatch(r"level [1-9]", t) is not None
    if k == "char_shading":
        return t == "none" or re.fullmatch(r"[0-9a-f]{6}", t.lstrip("#")) is not None
    if k in ("char_spacing", "kern", "priority"):
        return _norm(k, v) is not None and not isinstance(_norm(k, v), str)
    return isinstance(v, bool)


def _theme_ok(props, theme):
    slot = {"body": "minor", "headings": "major"}.get(str(props.get("theme_font") or "").casefold())
    f = (theme or {}).get(slot) if slot else None
    return bool(f) and (not props.get("font") or str(props["font"]).casefold() == str(f).casefold())


def needs(s, props, theme=None):
    """The values props gives that the style does not set itself the same way (Linked style never)."""
    have = read(s)
    if props.get("theme_font") and not _theme_ok(props, theme):
        props = {k: v for k, v in props.items() if k != "theme_font"}
    out = {}
    for k in KEYS:
        if k == "link" or k not in props or props[k] in (None, "") or not _writable(k, props[k]):
            continue
        if _norm(k, have.get(k)) != _norm(k, props[k]):
            if props[k] is False and k in dict(STYLE_ON) and have.get(k) is None:
                continue                                    # a flag off and not there: the same
            out[k] = props[k]
    return out
