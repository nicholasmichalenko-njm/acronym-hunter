"""Cross-reference and numbering check (3.4.0) for a Word draft: figure, table and exhibit numbers in order with no
gaps or repeats; every "Figure 7" or "Table 3" the text mentions has a caption; every caption is mentioned somewhere;
pictures and tables with no caption next to them; and Word's own broken references ("Error! Reference source not
found." and "Error! Bookmark not defined.") left in the text. Numbers like 3-2 or 3.2 (chapter, then number) restart
by chapter. Reads the .docx; changes nothing. Rules only."""
import re, zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
KINDS = ("Figure", "Table", "Exhibit")
_CAP = re.compile(r"^\s*(Figure|Table|Exhibit)\s+([A-Z]?\d+(?:[.\-‐-–]\d+)?)\b", re.I)
_DASH = "\\-\u2010-\u2013"
_NUM = rf"[A-Z]?\d+(?:[.{_DASH}]\d+)?"
_THRU = rf"(?:through|to|[{_DASH}])"
# a mention: one number, or a list and ranges of them ("Tables 2-1, 2-2, and 2-4 to 2-6"; "Table 2-1 to Table 2-6")
_REF = re.compile(rf"\b(Figure|Table|Exhibit)(s?)\s+({_NUM}(?:\s*(?:,\s*and\b|,|and\b)\s*{_NUM}|\s*{_THRU}\s*(?:\1s?\s+)?{_NUM})*)", re.I)
_MORE = re.compile(rf"\s*(?:({_THRU})\s*(?:(?:Figure|Table|Exhibit)s?\s+)?|,\s*and\b\s*|,\s*|and\b\s*)({_NUM})", re.I)
_BROKEN = re.compile(r"Error!\s+(Reference source not found|Bookmark not defined|No text of specified style in document|"
                     r"Not a valid bookmark self-reference)\.?", re.I)


def _norm(n):
    return re.sub(r"[‐-–]", "-", n.upper())


def _kind(word):
    w = word.lower().rstrip("s")
    return {"figure": "Figure", "table": "Table", "exhibit": "Exhibit"}.get(w, "")


_LIST_STYLE = re.compile(r"(?:toc\d|tableoffigures)", re.I)


def _in_a_list(p, fields):
    """True when a paragraph's words stand in a contents field: a List of Tables or Figures, or the Table of Contents. fields
    is kept from paragraph to paragraph, since one field holds every line of the list."""
    inside = False
    for x in p.iter(f"{W}fldChar", f"{W}instrText", f"{W}t", f"{W}fldSimple"):
        if x.tag == f"{W}fldChar":
            kind = x.get(f"{W}fldCharType")
            if kind == "begin":
                fields.append("")
            elif kind == "end" and fields:
                fields.pop()
        elif x.tag == f"{W}instrText":
            if fields:
                fields[-1] += x.text or ""
        elif x.tag == f"{W}fldSimple":
            inside = inside or (x.get(f"{W}instr") or "").strip().upper().startswith("TOC")
        elif (x.text or "").strip():
            inside = inside or any(f.strip().upper().startswith("TOC") for f in fields)
    return inside


def blocks(path):
    """The document body in order: [{"type": "p"|"table", "text", "style", "heading", "picture"}]."""
    from lxml import etree
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"), parser=parser)
    body = root.find(f"{W}body")
    out, fields = [], []                                     # fields: the instructions of the fields open at this point
    for el in body if body is not None else []:
        if el.tag == f"{W}p":
            st = el.find(f"{W}pPr/{W}pStyle")
            style = st.get(f"{W}val") if st is not None else ""
            text = "".join("-" if t.tag == f"{W}noBreakHyphen" else t.text or "" for t in el.iter(f"{W}t", f"{W}noBreakHyphen"))
            listed = _in_a_list(el, fields) or bool(_LIST_STYLE.match(style.replace(" ", "")))
            ol = el.find(f"{W}pPr/{W}outlineLvl")
            pic = el.find(f".//{W}drawing") is not None or el.find(f".//{W}pict") is not None
            out.append({"type": "p", "text": " ".join(text.split()), "style": style,
                        "heading": ol is not None or style.lower().startswith("heading"), "picture": pic, "list": listed})
        elif el.tag == f"{W}tbl":
            out.append({"type": "table", "text": " ".join("".join(t.text or "" for t in el.iter(f"{W}t")).split())[:120],
                        "style": "", "heading": False, "picture": False})
    return out


_CAP_PUNCT = re.compile(r"^\s*(Figure|Table|Exhibit)\s+[A-Z]?\d+(?:[.\-\u2010-\u2013]\d+)?\s*(?:[.:\u2013\u2014-]\s|[.:]?$)", re.I)


def _is_caption(b):
    """A caption: the Caption style, or "Figure 3. Title" / "Table 2: Title" (punctuation after the number; "Figure 3
    shows..." is a sentence that mentions it)."""
    if b["type"] != "p" or b.get("list") or not _CAP.match(b["text"]):      # 4.378.0 (D44): a List of Tables is not captions
        return False
    return b["style"].lower().startswith("caption") or bool(_CAP_PUNCT.match(b["text"]))


def _between(a, b, have):
    """Every number from a to b: "2-1", "2-4" -> 2-1, 2-2, 2-3, 2-4. Over two chapters, the ends and the captions between
    them (only the draft knows where a chapter's numbers stop). Backwards or unlike ends: the two as written."""
    x, y = _split(a), _split(b)
    if not x or not y or x[0] != y[0] or (x[2] is None) != (y[2] is None) or y[1:] <= x[1:]:
        return [a, b]
    if x[2] is None and y[1] - x[1] < 50:
        return [f"{x[0]}{k}" for k in range(x[1], y[1] + 1)]
    if x[2] is not None and x[1] == y[1] and y[2] - x[2] < 50:
        stem, last = re.match(r"(.*[.-])(\d+)$", a).groups()
        return [f"{stem}{k:0{len(last)}d}" for k in range(x[2], y[2] + 1)]      # 2-01 to 2-03 keeps its zeros
    mid = [n for n in have if (s := _split(n)) and s[0] == x[0] and (s[2] is None) == (x[2] is None) and x[1:] < s[1:] < y[1:]]
    return [a, *mid, b]


def _one(num, plural, have):
    """A number written "2-7": one chapter-style number, or Tables 2 to 7? The draft's own captions say."""
    m = re.match(r"^(\d+)-(\d+)$", num)
    if not m or num in have or int(m.group(2)) <= int(m.group(1)):
        return [num]
    ends = m.group(1) in have and m.group(2) in have
    chapters = any((s := _split(n)) and s[2] is not None for n in have)
    if (ends and (plural or not chapters)) or (plural and have and not chapters):
        return _between(m.group(1), m.group(2), have)
    return [num]


def _expand(spec, plural=False, have=()):
    """The numbers a mention names: "3, 4 and 6" -> 3, 4, 6; "3 through 5" -> 3, 4, 5; "2-1 to 2-3" -> 2-1, 2-2, 2-3;
    "2-7" -> 2-7 where the captions (have) are numbered by chapter."""
    first = re.match(_NUM, spec, re.I)
    items = [[_norm(first.group())]]
    for m in _MORE.finditer(spec, first.end()):
        num, thru = _norm(m.group(2)), m.group(1)
        if not thru:
            items.append([num])
            continue
        if num.isdigit() and num not in have:
            stem = re.match(r"(.*[.-])(\d+)$", items[-1][-1])
            whole = stem.group(1) + num if stem and int(num) > int(stem.group(2)) else num      # "Tables 2-1 to 6": 6 is 2-6
            if not plural and thru[0] not in "tT" and whole not in have:
                continue                             # "See Table 2-1 - 40 hours": a dash in the sentence
            num = whole
        items[-1].append(num)
    out = []
    for it in items:
        out += _one(it[0], plural, have) if len(it) == 1 else [n for a, b in zip(it, it[1:]) for n in _between(a, b, have)]
    return list(dict.fromkeys(out))


def check(path):
    """{"captions": {kind: [numbers in order]}, "problems": [{"kind", "where", "text"}]} for one draft."""
    bl = blocks(path)
    caps = {k: [] for k in KINDS}
    cap_at = set()
    heading = ""
    problems = []
    for i, b in enumerate(bl):
        if b["heading"] and b["text"]:
            heading = b["text"]
        if _is_caption(b):
            m = _CAP.match(b["text"])
            caps[m.group(1).capitalize()].append((_norm(m.group(2)), heading, b["text"][:90]))
            cap_at.add(i)
        for m in _BROKEN.finditer(b["text"]):
            problems.append({"kind": "Broken reference", "where": heading, "text": f"“{m.group(0)}”: a cross-reference whose "
                             "target was deleted or renamed. Fix it, then update fields (Ctrl+A, F9)."})
    # numbering in order
    for kind, lst in caps.items():
        seen = {}
        prev = None
        for num, where, text in lst:
            if num in seen:
                problems.append({"kind": f"{kind} number repeated", "where": where, "text": f"{kind} {num} appears twice: {text}"})
            seen[num] = True
            if prev is not None:
                a, b_ = _split(prev), _split(num)
                if a and b_ and not _follows(a, b_):
                    problems.append({"kind": f"{kind} out of order", "where": where, "text": f"{kind} {num} follows {kind} {prev}"})
            prev = num
    # mentions point at captions, and captions are mentioned
    have = {k: {n for n, _w, _t in v} for k, v in caps.items()}
    mentioned = {k: set() for k in KINDS}
    heading = ""
    for i, b in enumerate(bl):
        if b["heading"] and b["text"]:
            heading = b["text"]
        if i in cap_at or b["type"] != "p" or b.get("list"):
            continue
        for m in _REF.finditer(b["text"]):
            kind = _kind(m.group(1))
            for n in _expand(m.group(3), bool(m.group(2)), have[kind]):
                mentioned[kind].add(n)
                if n not in have[kind]:
                    problems.append({"kind": f"{kind} not found", "where": heading,
                                     "text": f"the text mentions {kind} {n}, but no caption has that number: “{b['text'][:120]}”"})
    for kind, lst in caps.items():
        for num, where, text in lst:
            if num not in mentioned[kind]:
                problems.append({"kind": f"{kind} never mentioned", "where": where, "text": f"{kind} {num} is not referred to in the text: {text}"})
    # pictures and tables with no caption next to them (each caption belongs to one: below it first, then above)
    heading = ""
    used = set()
    for i, b in enumerate(bl):
        if b["heading"] and b["text"]:
            heading = b["text"]
        if b["picture"] or b["type"] == "table":
            if b["type"] == "p" and i in cap_at:
                used.add(i)
                continue
            fits = ("table", "exhibit") if b["type"] == "table" else ("figure", "exhibit")
            mine = next((k for k in (i + 1, i - 1, i + 2, i - 2) if k in cap_at and k not in used
                         and _CAP.match(bl[k]["text"]).group(1).lower() in fits
                         and not any(bl[j]["heading"] for j in range(min(i, k) + 1, max(i, k)))), None)
            if mine is not None:
                used.add(mine)
            else:
                what = "picture" if b["picture"] else "table"
                problems.append({"kind": f"{what.capitalize()} with no caption", "where": heading,
                                 "text": f"a {what} with no Figure or Table caption beside it" + (f": “{b['text'][:80]}”" if b["text"] else "")})
    return {"captions": {k: [n for n, _w, _t in v] for k, v in caps.items()}, "problems": problems}


def _split(num):
    m = re.match(r"^([A-Z]?)(\d+)(?:[.\-](\d+))?$", num)
    if not m:
        return None
    return (m.group(1), int(m.group(2)), int(m.group(3)) if m.group(3) else None)


def _follows(a, b):
    """True when b is the next number after a: 4 after 3; 3-2 after 3-1; 4-1 after 3-x (a new chapter)."""
    if a[0] != b[0]:
        return True                              # an appendix letter: a new series
    if a[2] is None and b[2] is None:
        return b[1] == a[1] + 1
    if a[2] is not None and b[2] is not None:
        return (b[1] == a[1] and b[2] == a[2] + 1) or (b[1] > a[1] and b[2] == 1)
    return True


def export(path, results, effort=""):
    """results: [(draft name, check result)]."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Cross-references"
    ws.append(["Draft", "Problem", "Section", "Detail"])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1E3A8A")
    for name, r in results:
        for p in r["problems"]:
            ws.append([name, p["kind"], p["where"], p["text"]])
    for i, w in enumerate([30, 26, 30, 90], 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    if effort:
        wb.properties.title = f"{effort} cross-reference check"
    wb.save(path)
    return path
