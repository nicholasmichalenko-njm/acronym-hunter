"""Make a Word file with these styles (4.131.0; step FS5 of claude/stationkeeper-formatting-styles-first-direction.md;
Nicholas 2026-11-30 18:04 MT: "having them pulled from a document in the app or placed into a new document created
from the app").

A new .docx is written where the person says, with one sample line for each style, and each style built from its row
on the Styles tab (U4: from the row, so the Stationkeeper Macros' Build gives the same; the builder's Export keeps
making templates from Word's own definitions until the round trip of decision 143 is run):
- for a style set: the Approved row of that set (its own row, else the name's row when its Set is blank or that set;
  a name only another set holds is not this set's), as the macros read it since 1.32.0 (SKW_StyleRowFor);
- with no set: every Approved name row.
Styles are built base before follower (word_ops.op_styles). Nothing else of a template goes in (no numbering, pages,
headers or Quick Parts). A row that holds anything in Other Word settings is said plainly: those settings are not put
in. A font the PC does not have is named, never swapped. Rules only (No AI); the file is written only where the person
picked, never over another, and nothing leaves the PC."""
import datetime, io, os, zipfile
from xml.sax.saxutils import escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DOCUMENT_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
SAMPLE = "The quick brown fox jumps over the lazy dog. 0123456789"


def _meta(company):
    return ((company.get("book_meta") or {}).get("Styles") or {})


def rows_for(company, set_name=""):
    """[(name, values, other)] the Approved rows a file of this set is built from, by name. other: the row's Other
    Word settings cell, or ""."""
    import standardsbook as SB
    import stylerows as SR
    meta = _meta(company)
    sn = str(set_name or "").strip().casefold()
    out = {}
    for name, values in (company.get("style_defs") or {}).items():
        m = meta.get(name) if isinstance(meta.get(name), dict) else {}
        if str(m.get("status") or "Approved") != "Approved":
            continue
        rs = str(m.get("set") or "").strip().casefold()
        if sn and rs and rs != sn:
            continue                                         # a name only another set holds is not this set's
        if not sn and rs:
            pass                                             # every Approved style: the name's row, whatever its Set
        out[name.casefold()] = (name, dict(values or {}), str(m.get("other") or ""))
    if sn:
        for x in SR.set_rows_of(company):
            if str(x.get("set") or "").strip().casefold() == sn and x.get("status", "Approved") == "Approved":
                out[str(x["name"]).casefold()] = (x["name"], SB._unflat(x.get("props") or {}),
                                                  str((x.get("meta") or {}).get("other") or ""))
    return sorted(out.values(), key=lambda r: r[0].casefold())


def spec_of(rows):
    """The engine's style spec from the rows alone (no format variables: the row is the record)."""
    import prodrules as PRL
    return PRL.style_spec({"style_defs": {n: v for n, v, _o in rows}, "styles": {"apply_variables": False}})


def _order(spec):
    """Names base before follower, then by name."""
    def depth(n, seen=()):
        b = (spec.get(n) or {}).get("based_on")
        if not b or b in seen or b not in spec:
            return 0
        return 1 + depth(b, seen + (n,))
    return sorted(spec, key=lambda n: (depth(n), n.casefold()))


def _base():
    """A small, valid Word document (.docx) with Word's own starting styles: prodtemplate's base, as a document."""
    import prodtemplate as PT
    data = PT.base_package({"name": "Styles"}, document=_doc("<w:p/>"))
    zin = zipfile.ZipFile(io.BytesIO(data))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for it in zin.infolist():
            raw = zin.read(it.filename)
            if it.filename == "[Content_Types].xml":
                raw = raw.decode("utf-8").replace(PT.TEMPLATE_CT, DOCUMENT_CT).encode("utf-8")
            z.writestr(it, raw)
    return buf.getvalue()


def _doc(body):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document xmlns:w="{W_NS}"><w:body>{body}'
            '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
            'w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>')


def _p(text, sid=None, runs=None):
    ppr = f'<w:pPr><w:pStyle w:val="{escape(sid)}"/></w:pPr>' if sid else ""
    return f"<w:p>{ppr}{runs if runs is not None else _r(text)}</w:p>"


def _r(text, rsid=None, bold=False):
    rpr = ""
    if rsid or bold:
        rpr = "<w:rPr>" + (f'<w:rStyle w:val="{escape(rsid)}"/>' if rsid else "") + ("<w:b/>" if bold else "") + "</w:rPr>"
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _table(sid, name):
    cell = lambda t: (f'<w:tc><w:tcPr><w:tcW w:w="4680" w:type="dxa"/></w:tcPr>{_p(t)}</w:tc>')
    return (f'<w:tbl><w:tblPr><w:tblStyle w:val="{escape(sid)}"/><w:tblW w:w="0" w:type="auto"/></w:tblPr>'
            '<w:tblGrid><w:gridCol w:w="4680"/><w:gridCol w:w="4680"/></w:tblGrid>'
            f'<w:tr>{cell(name)}{cell("Heading cell")}</w:tr><w:tr>{cell("Body cell")}{cell("Body cell")}</w:tr></w:tbl>')


def _ids(pkg):
    """{style name, lower case: (styleId, type)} of the file's styles."""
    from prodengine.engine.ops import word_ops as WO
    root = WO.styles_root(pkg)
    out = {}
    for s in root.findall(f"{{{W_NS}}}style"):
        n = s.find(f"{{{W_NS}}}name")
        if n is not None:
            out[str(n.get(f"{{{W_NS}}}val")).casefold()] = (s.get(f"{{{W_NS}}}styleId"), s.get(f"{{{W_NS}}}type") or "paragraph")
    return out


def build(rows, title="", when=None):
    """The .docx's bytes and a report {"styles": [names], "other": [names], "not_shown": [names], "fonts": [fonts]}."""
    from prodengine.engine.pkg import Package
    from prodengine.engine.ops import word_ops as WO
    from prodengine.engine.pkg import parse_xml
    spec = spec_of(rows)
    pkg = Package.from_bytes(_base(), "Styles")
    WO.op_styles(pkg, spec)
    ids = _ids(pkg)
    when = when or datetime.datetime.now()
    body = [_p("", runs=_r(title or "Styles from the Styles tab", bold=True)),
            _p(f"Made by Stationkeeper on {when.strftime('%Y-%m-%d %H:%M')} from the rows of the Styles tab. One line for each style, in "
               "the style. Open the Styles pane in Word to see every value.")]
    shown, not_shown = [], []
    for name in _order(spec):
        sid, typ = ids.get(name.casefold(), (None, (spec[name] or {}).get("type", "paragraph")))
        if sid is None:
            not_shown.append(name)
            continue
        if typ == "paragraph":
            body.append(_p(f"{name}. {SAMPLE}", sid))
        elif typ == "character":
            body.append(_p("", runs=_r(f"{name}: ") + _r(SAMPLE, rsid=sid)))
        elif typ == "table":
            body.append(_table(sid, name)); body.append("<w:p/>")
        else:
            not_shown.append(name)
            continue
        shown.append(name)
    doc = _doc("".join(body))
    pkg.trees["word/document.xml"] = parse_xml(doc.encode("utf-8"), "word/document.xml")
    pkg.dirty.add("word/document.xml")
    fonts = sorted({str(v.get("font")) for v in spec.values() if v.get("font")}, key=str.casefold)
    rep = {"styles": shown, "not_shown": not_shown, "other": [n for n, _v, o in rows if o.strip()], "fonts": fonts}
    return pkg.to_bytes(), rep


def missing_fonts(fonts, installed):
    """The fonts the rows name that the PC does not have (named, never swapped). installed None: not known."""
    if installed is None:
        return []
    have = {str(f).casefold() for f in installed}
    return [f for f in fonts if f.casefold() not in have]


def make(path, company, set_name="", installed_fonts=None, when=None):
    """Write the file at path (never over another: a free name beside it). Returns (path written, report)."""
    rows = rows_for(company, set_name)
    title = f"Styles of {set_name}" if set_name else "Every Approved style"
    data, rep = build(rows, title + " (from the Styles tab)", when)
    rep["missing_fonts"] = missing_fonts(rep["fonts"], installed_fonts)
    rep["rows"] = len(rows)
    stem, ext = os.path.splitext(path)
    ext = ext or ".docx"
    target, n = stem + ext, 2
    os.makedirs(os.path.dirname(os.path.abspath(target)) or ".", exist_ok=True)
    while True:
        try:
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0))
            break
        except FileExistsError:
            target = f"{stem} ({n}){ext}"; n += 1
    with os.fdopen(fd, "wb") as out:
        out.write(data)
    return target, rep


def words(rep):
    """What the file holds, in plain words, for the message after it is made."""
    out = [f"{len(rep['styles'])} styles, each with a sample line in the style."]
    if not rep["styles"]:
        out = ["No Approved style was found for this set on the Styles tab, so the file holds no styles of ours."]
    if rep.get("not_shown"):
        out.append("Not shown (a kind of style the file cannot show in a line): " + ", ".join(rep["not_shown"][:8]) + ".")
    if rep.get("other"):
        out.append("These rows hold Other Word settings, which this file does not put in: " + ", ".join(rep["other"][:8])
                   + (f" and {len(rep['other']) - 8} more" if len(rep["other"]) > 8 else "") + ".")
    if rep.get("missing_fonts"):
        out.append("Not on this PC (Word shows another font in their place until they are installed): "
                   + ", ".join(rep["missing_fonts"]) + ".")
    return "\n".join(out)
