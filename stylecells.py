"""4.109.0 (FS3 of claude/stationkeeper-formatting-styles-first-direction.md): all 49 values of a style, and the written
forms of a Tab stops cell, a border cell and the choice columns agreed with the Stationkeeper Macros on 2026-12-03
(claude/stationkeeper-column-lists-for-both-tools.md, "Agreed 2026-12-03"; shared shapes point 4, S29).

- The 18 values the app did not hold (decision 142) are read from a style's own definition in Word: Theme font,
  Strikethrough, Double strikethrough, Superscript or subscript, Character spacing, Kerning from, Character shading,
  Do not check spelling, Outline level, No hyphenation, No space between paragraphs of the same style, Automatically
  update, Linked style, Locked, Show in the Styles gallery, Semi-hidden, Unhide when used, Order in the gallery. What the
  style itself sets only, never from the style it is based on, so a version kept with its Word definition gives the same
  values read again from that definition.
- A Tab stops cell: inches, the kind, the leader, in Word's words, stops separated by semicolons
  ("0.5; 3.25 Center; 6.5 Right Dots"; "Clear 0.5" for a stop cleared from the base). The app's older bracket form in
  points and its lower-case words are still read.
- A border cell: width in pt, color, then the line and the distance from text, the last two optional
  ("0.5, 1F3864, Double, 4"); None for a line taken away. The app's older "1 1F3864" and the bracket form are still read.
- The choice columns in Word's words: Type, Outline level, Superscript or subscript, Theme font (Styles), Caption
  position (Table types), Separator (Captions).
A cell that is not understood is kept as it was written and is not applied; nothing is guessed (specification rule 7).
Rules only (No AI); nothing leaves the PC; no Qt."""
import json, re

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

# (key, label, kind), in the order of the Styles tab's columns. kind: bool, num, text, stylename, or a choice list name.
EXTRA = (("theme_font", "Theme font", "theme"), ("strike", "Strikethrough", "bool"),
         ("dstrike", "Double strikethrough", "bool"), ("vert_align", "Superscript or subscript", "vert"),
         ("char_spacing", "Character spacing (pt)", "num"), ("kern", "Kerning from (pt)", "num"),
         ("char_shading", "Character shading (hex, or none)", "text"), ("no_proof", "Do not check spelling", "bool"),
         ("outline_level", "Outline level", "outline"), ("no_hyphen", "No hyphenation", "bool"),
         ("contextual", "No space between paragraphs of the same style", "bool"),
         ("auto_update", "Automatically update", "bool"), ("link", "Linked style", "stylename"),
         ("locked", "Locked", "bool"), ("qformat", "Show in the Styles gallery", "bool"),
         ("semi_hidden", "Semi-hidden", "bool"), ("unhide", "Unhide when used", "bool"),
         ("priority", "Order in the gallery", "num"))
KEYS = tuple(k for k, _l, _t in EXTRA)
PARA_ONLY = ("outline_level", "no_hyphen", "contextual")      # a character style has no paragraph values
CHOICES = {"theme": [("", "Not set"), ("Body", "Body"), ("Headings", "Headings")],
           "vert": [("", "Not set"), ("Superscript", "Superscript"), ("Subscript", "Subscript")],
           "outline": [("", "Not set"), ("Body Text", "Body Text")] + [(f"Level {n}", f"Level {n}") for n in range(1, 10)]}
GROUP = {k: g for g, ks in (("Font", KEYS[:8]), ("Paragraph", PARA_ONLY), ("Other", KEYS[11:])) for k in ks}


# ------------------------------------------------------------------ reading a style's own definition
LIBRARY_ONLY = ("theme_font", "link")      # kept with a library version; a learned standard holds the font by its name


def extras(s, name_of=None, typ=None, learned=False):
    """{key: value} for the 18 values a style element sets itself (the Word engine reads them). name_of(style id) gives a
    linked style's name; Word's own "<name> Char" pair is not recorded. learned: for a standard learned from a file,
    whose styles a template is made from: Theme font and Linked style are left out there (the template keeps the font
    by its name, and a linked style is never set), and kept with a library version (read_styles)."""
    from prodengine.engine.ops import style_extras as SE
    out = SE.read(s, name_of, typ)
    return {k: v for k, v in out.items() if k not in LIBRARY_ONLY} if learned else out


def extras_of_xml(xml, name_of=None):
    """The 18 values from a style's Word definition kept as text (a library version's _xml)."""
    if not xml or not str(xml).strip().startswith("<"):
        return {}
    from lxml import etree
    try:
        s = etree.fromstring(str(xml).encode("utf-8"))
    except etree.XMLSyntaxError:
        return {}
    return extras(s, name_of)


def fill_library(lib):
    """Each style version kept before 4.109.0 gets the 18 values from the Word definition it keeps, once (the item is
    marked x49). Its fingerprint is worked out again, so the same style read again from its file is still the same one.
    Returns how many versions gained a value."""
    import templatelib as TL
    n, changed = 0, False
    ids = {}
    for i in lib.items:                                  # a linked style's id is its name without spaces and marks
        if i.get("kind") == "style":
            ids.setdefault(re.sub(r"[^A-Za-z0-9]", "", lib.base_of(i)), lib.base_of(i))
    for i in lib.items:
        if i.get("kind") != "style" or i.get("x49"):
            continue
        i["x49"] = 1
        changed = True
        v = lib.values(i)
        if not isinstance(v, dict):
            continue
        add = {k: x for k, x in extras_of_xml(v.get("_xml"), ids.get).items() if k not in v and (k not in PARA_ONLY or v.get("type") != "character")}
        if not add:
            continue
        v.update(add)
        lib._write_values(i["id"], v)
        i["hash"] = TL._hash(v)
        n += 1
    if changed:
        try:
            lib.save()
        except OSError:
            pass
    return n


# ------------------------------------------------------------------ a Tab stops cell
KIND_OUT = {"left": "", "start": "", "center": "Center", "right": "Right", "end": "Right", "decimal": "Decimal", "bar": "Bar"}
LEAD_OUT = {"none": "", "": "", "dot": "Dots", "hyphen": "Dashes", "underscore": "Line"}
KIND_IN = {"left": "left", "center": "center", "right": "right", "decimal": "decimal", "bar": "bar"}
LEAD_IN = {"dots": "dot", "dashes": "hyphen", "line": "underscore", "none": "none"}


def _inch(pt):
    return f"{round(float(pt) / 72, 4):g}"


def tabs_cell(tabs):
    """[[points, kind, leader]] as the agreed cell. A leader the agreed words do not name (heavy, middle dot) keeps the
    whole cell in the older bracket form, which both tools read, so nothing is lost. A string is left as it is."""
    if isinstance(tabs, str) or tabs is None:
        return tabs
    try:
        stops = sorted(([float(t[0]), str(t[1] if len(t) > 1 else "left") or "left", str(t[2] if len(t) > 2 else "none") or "none"]
                        for t in tabs), key=lambda t: t[0])
    except (TypeError, ValueError, IndexError):
        return json.dumps(tabs, default=str)
    if not stops:
        return None
    if any(lead not in LEAD_OUT for _p, kind, lead in stops if kind != "clear"):
        return json.dumps([[p, k, ld] for p, k, ld in stops])
    out = []
    for pos, kind, lead in stops:
        if kind == "clear":
            out.append(f"Clear {_inch(pos)}")
        else:
            out.append(" ".join(x for x in (_inch(pos), KIND_OUT.get(kind, kind.capitalize()), LEAD_OUT[lead]) if x))
    return "; ".join(out)


def tabs_read(text):
    """(stops in points, the parts not understood) from a cell in the agreed form, the older lower-case words or the
    bracket form. A comma separates stops too, as the app has always read it."""
    t = str(text or "").strip()
    if not t:
        return [], []
    if t[:1] == "[":
        try:
            got = json.loads(t)
            return [[float(s[0]), str(s[1]) if len(s) > 1 else "left", str(s[2]) if len(s) > 2 else "none"] for s in got], []
        except (ValueError, TypeError, IndexError, KeyError):
            return [], [t]
    stops, bad = [], []
    for part in t.replace(",", ";").split(";"):
        words = [w for w in part.replace('"', " ").replace("in.", " ").split() if w.lower() not in ("in", "inch", "inches")]
        if not words:
            continue
        clear = words[0].lower() == "clear"
        if clear:
            words = words[1:]
        try:
            pos = float(words[0])
        except (ValueError, IndexError):
            bad.append(part.strip())
            continue
        kind, lead, ok = "clear" if clear else "left", "none", 0 < pos <= 22 and not (clear and len(words) > 1)
        for w in words[1:]:
            w = w.lower()
            if w in KIND_IN:
                kind = KIND_IN[w]
            elif w in LEAD_IN:
                lead = LEAD_IN[w]
            else:
                ok = False
        if ok:
            stops.append([round(pos * 72, 2), kind, lead])
        else:
            bad.append(part.strip())
    return sorted(stops, key=lambda s: s[0]), bad


# ------------------------------------------------------------------ a border cell
LINE_OUT = {"single": "Single", "double": "Double", "dotted": "Dotted", "dashed": "Dashed", "dotDash": "Dash dot",
            "dotDotDash": "Dash dot dot", "triple": "Triple", "thick": "Thick"}
LINE_IN = {v.casefold(): k for k, v in LINE_OUT.items()} | {"solid": "single", "dot": "dotted", "dash": "dashed"}
WIDTHS = (0.25, 0.5, 0.75, 1, 1.5, 2.25, 3, 4.5, 6)


def border_cell(v):
    """The app's held border ("1 1F3864", "0.5 1F3864 double 4", "none") as the agreed cell ("1, 1F3864";
    "0.5, 1F3864, Double, 4"; "None"). Anything else is left as it is."""
    if not isinstance(v, str):
        return v
    t = v.split()
    if not t:
        return None
    if len(t) == 1 and t[0].casefold() in ("none", "nil"):
        return "None"
    try:
        w = f"{float(t[0]):g}"
    except ValueError:
        return v
    if len(t) < 2 or len(t) > 4:
        return v
    col = "Automatic" if t[1].casefold() in ("auto", "automatic") else t[1].lstrip("#").upper()
    parts = [w, col]
    if len(t) > 2:
        parts.append(LINE_OUT.get(t[2], LINE_OUT.get(LINE_IN.get(t[2].casefold(), ""), t[2])))
    if len(t) > 3:
        parts.append(t[3])
    return ", ".join(parts)


def border_read(v):
    """A border cell as the app holds it ("0.5 1F3864", "0.5 1F3864 double 4", "none"), or None when it is not
    understood (the cell is then kept as it was written)."""
    if not isinstance(v, str):
        return None
    t = v.strip()
    if t.casefold() in ("none", "nil"):
        return "none"
    if t[:1] == "[":
        try:
            a = [str(x).strip() for x in json.loads(t)]
        except (ValueError, TypeError):
            return None
    elif "," in t:
        a = [x.strip() for x in t.split(",")]
    else:
        a = t.split()
    if len(a) < 2 or len(a) > 4:
        return None
    try:
        w = float(a[0].lower().replace("pt", ""))
    except ValueError:
        return None
    if not 0 < w <= 12:                     # Word's own widths are WIDTHS; a file can hold any eighth of a point to 12
        return None
    col = a[1].lstrip("#").upper()
    if col in ("AUTOMATIC", "AUTO"):
        col = "AUTO"
    elif not re.fullmatch(r"[0-9A-F]{6}", col):
        return None
    out = [f"{w:g}", col]
    if len(a) > 2:
        kind = LINE_IN.get(" ".join(a[2].split()).casefold())
        if kind is None:
            return None
        out.append(kind)
    if len(a) > 3:
        try:
            d = float(a[3].lower().replace("pt", ""))
        except ValueError:
            return None
        if d < 0 or d > 31:
            return None
        out.append(f"{d:g}")
    return " ".join(out)


# ------------------------------------------------------------------ the choice columns
TYPE_OUT = {"paragraph": "Paragraph", "character": "Character", "table": "Table", "numbering": "List"}
TYPE_IN = {"paragraph": "paragraph", "character": "character", "table": "table", "list": "numbering", "numbering": "numbering"}
SEP_OUT = {"-": "Hyphen", ".": "Period", ":": "Colon", "—": "Em dash", "–": "En dash"}
SEP_IN = {"hyphen": "-", "period": ".", "colon": ":", "em dash": "—", "emdash": "—", "en dash": "–",
          "endash": "–"}


def word_out(sheet, column, v):
    """A value the app holds, as the agreed word for its column; anything else as it is."""
    if not isinstance(v, str):
        return v
    if (sheet, column) == ("Styles", "Type"):
        return TYPE_OUT.get(v.casefold(), v)
    if (sheet, column) == ("Table types", "Caption position"):
        return {"above": "Above", "below": "Below"}.get(v.casefold(), v)
    if (sheet, column) == ("Captions", "Separator"):
        return SEP_OUT.get(v, v)
    return v


def word_in(sheet, column, v):
    """A cell's word as the app holds the value; a word not known is left as written."""
    if not isinstance(v, str) or not v.strip():
        return v
    k = " ".join(v.split()).casefold()
    if (sheet, column) == ("Styles", "Type"):
        return TYPE_IN.get(k, v)
    if (sheet, column) == ("Styles", "Outline level"):
        if k in ("body text", "bodytext"):
            return "Body Text"
        m = re.fullmatch(r"level ?([1-9])", k)
        return f"Level {m.group(1)}" if m else v                    # a bare number is not guessed at
    if (sheet, column) == ("Styles", "Superscript or subscript"):
        return {"superscript": "Superscript", "subscript": "Subscript"}.get(k, v)
    if (sheet, column) == ("Styles", "Theme font"):
        return {"body": "Body", "+body": "Body", "headings": "Headings", "+headings": "Headings"}.get(k, v)
    if (sheet, column) == ("Table types", "Caption position"):
        return {"above": "above", "below": "below"}.get(k, v)
    if (sheet, column) == ("Captions", "Separator"):
        return SEP_IN.get(k, v)
    return v


def choices(sheet, column):
    """The drop-down of a choice column agreed 2026-12-03 (the Stationkeeper Macros' New Workbook gains the same)."""
    return {("Styles", "Type"): ("Paragraph", "Character", "Table", "List"),
            ("Styles", "Outline level"): ("Body Text",) + tuple(f"Level {n}" for n in range(1, 10)),
            ("Styles", "Superscript or subscript"): ("Superscript", "Subscript"),
            ("Styles", "Theme font"): ("Body", "Headings"),
            ("Table looks", "Vertical alignment"): ("Top", "Center", "Bottom"),
            ("Table types", "Caption position"): ("Above", "Below"),
            ("Captions", "Separator"): ("Hyphen", "Period", "Colon", "Em dash", "En dash")}.get((sheet, column), ())


# ------------------------------------------------------------------ the Styles tab: written and read
BORDERS = ("Border above", "Border below", "Border left", "Border right")


def cell_out(sheet, column, v):
    """One value of a row as the workbook writes it."""
    if sheet == "Styles" and column == "Tab stops":
        return tabs_cell(v)
    if sheet == "Styles" and column in BORDERS:
        return border_cell(v)
    return word_out(sheet, column, v)


def cell_in(sheet, column, v):
    """One cell as the app takes it: Tab stops as the bracket text the app reads into a list; a border as the app holds
    it; a choice word as the app's. A cell not understood is left as it was written."""
    if sheet == "Styles" and column == "Tab stops":
        if isinstance(v, str) and v.strip() and v.strip()[:1] != "[":
            stops, bad = tabs_read(v)
            return v if bad else json.dumps(stops)
        return v
    if sheet == "Styles" and column in BORDERS:
        b = border_read(v) if isinstance(v, str) and v.strip() else None
        return b if b is not None else v
    return word_in(sheet, column, v)
