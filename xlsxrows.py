"""Rows put into a sheet of a workbook, in a copy, with everything else as it was (4.370.0, open item 302, MO-2). The
workbook is not read and written again, which would lose what the reader does not know (text boxes, charts' looks, words
in two colors in a cell): only the row numbers in it are moved on, in the cells, formulas, merged cells, filters,
tables, rules, lists, notes, links, pictures and names. Standard library, lxml and openpyxl's formula reader."""
import bisect
import os
import posixpath
import re
import zipfile

from lxml import etree

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
XM = "http://schemas.microsoft.com/office/excel/2006/main"
XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
_CELL = re.compile(r"^(\$?[A-Z]{1,3})(\$?)(\d+)$", re.I)
_ROWS = re.compile(r"^(\$?)(\d+)$")
Q = lambda t: f"{{{NS}}}{t}"
_XML = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True)
_BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")      # letters a file of this kind cannot hold


def _parse(b):
    return etree.fromstring(b, _XML)


def clean(text):
    return _BAD.sub("", text)


class Shift:
    """after: the rows (as numbered now) that something goes under, one entry for each new row."""

    def __init__(self, after):
        self.after = sorted(after)

    def row(self, r):
        return r + bisect.bisect_left(self.after, r)

    def end(self, r, start):
        """The last row of a range: rows put right under it belong to it."""
        return self.row(r) + (sum(1 for a in self.after if a == r) if start < r else 0)

    def ref(self, s, grow=True):
        """A1, $A$1:B5, 2:4, A:C; anything else as it is. grow: rows put right under a range belong to it."""
        parts = s.split(":")
        if len(parts) > 2:
            return s
        got = [_CELL.match(p) or _ROWS.match(p) for p in parts]
        if not all(got):
            return s
        n = [int(m.group(m.lastindex)) for m in got]
        new = [self.row(n[0])] + ([self.end(n[1], n[0]) if grow else self.row(n[1])] if len(n) == 2 else [])
        return ":".join(p[:len(p) - len(m.group(m.lastindex))] + str(k) for p, m, k in zip(parts, got, new))

    def refs(self, s):
        return " ".join(self.ref(x) for x in (s or "").split())

    def formula(self, f, sheet, here):
        """A formula on the sheet called here, for rows put into sheet."""
        from openpyxl.formula import Tokenizer
        if not f or not self.after:
            return f
        try:
            toks = Tokenizer("=" + f).items
        except Exception:  # noqa: BLE001  one it cannot read is left as it is
            return f
        out = []
        for t in toks:
            v = t.value
            if t.type == "OPERAND" and t.subtype == "RANGE" and "[" not in v:
                name, bang, ref = v.rpartition("!")
                on = name.strip("'").replace("''", "'") if bang else here
                if on.casefold() == sheet.casefold():
                    v = name + bang + self.ref(ref)
            out.append(v)
        return "".join(out)


def _rels(z, part):
    """[(type's last word, the part it points at)] of a part."""
    p = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if p not in z.namelist():
        return []
    out = []
    for r in _parse(z.read(p)):
        if r.get("TargetMode") != "External":
            t = r.get("Target")
            out.append((r.get("Type").rsplit("/", 1)[-1], t.lstrip("/") if t.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname(part), t)), r.get("Id")))
    return out


def _sheets(z):
    """{sheet's name: its part}."""
    book = _parse(z.read("xl/workbook.xml"))
    at = {i: p for _t, p, i in _rels(z, "xl/workbook.xml")}
    return {s.get("name"): at.get(s.get(f"{{{R}}}id")) for s in book.iter(Q("sheet"))}


def _col(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _text(c, text):
    for x in list(c):
        c.remove(x)
    c.set("t", "inlineStr")
    t = etree.SubElement(etree.SubElement(c, Q("is")), Q("t"))
    t.text = clean(text)
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def _put(row, col, text, style=None):
    """A cell of this row, made in its place when there is none."""
    from openpyxl.utils import get_column_letter
    at = len(row)
    for i, c in enumerate(row):
        if c.tag != Q("c"):
            at = min(at, i)
            continue
        k = _col(c.get("r"))
        if k == col:
            _text(c, text)
            return c
        if k > col:
            at = i
            break
    c = etree.Element(Q("c"))
    c.set("r", f"{get_column_letter(col + 1)}{row.get('r')}")
    if style:
        c.set("s", style)
    row.insert(at, c)
    _text(c, text)
    return c


def _numbered(data):
    """Every row and cell with its number (a file may leave them out)."""
    from openpyxl.utils import get_column_letter
    n = 0
    for row in data:
        n = int(row.get("r") or n + 1); row.set("r", str(n))
        k = -1
        for c in row.iter(Q("c")):
            k = _col(c.get("r")) if c.get("r") else k + 1
            c.set("r", f"{get_column_letter(k + 1)}{n}")


def _plain(data):
    """A formula filled down is written out in each cell: its rows no longer move together."""
    from openpyxl.formula.translate import Translator
    first = {}
    for c in data.iter(Q("c")):
        f = c.find(Q("f"))
        if f is not None and f.get("t") == "shared":
            if f.text:
                first[f.get("si")] = (f.text, c.get("r"))
            elif f.get("si") in first:
                text, at = first[f.get("si")]
                f.text = Translator("=" + text, origin=at).translate_formula(c.get("r"))[1:]
            for k in ("t", "si", "ref"):
                f.attrib.pop(k, None)


def _sheet(b, sheet, S, new, more, head):
    root = _parse(b)
    data = root.find(Q("sheetData"))
    if data is None:                                  # Excel's "Strict" kind has other names inside
        raise ValueError("the workbook is saved in a kind this cannot copy")
    _numbered(data); _plain(data)
    rows = {int(r.get("r")): r for r in data}
    made = {}
    for after, cells in new:
        made.setdefault(after, []).append(cells)
    fixed = {}
    for n, r in rows.items():
        fixed[n] = [(c.get("r"), c.get("s")) for c in r if c.tag == Q("c")]
    for n, r in rows.items():
        k = S.row(n)
        r.set("r", str(k))
        for c in r.iter(Q("c")):
            c.set("r", re.match(r"[A-Z]+", c.get("r")).group(0) + str(k))
    for after, xs in sorted(made.items(), reverse=True):  # from the foot up: Excel wants the rows stored in order
        at = sum(1 for n in rows if n <= after)
        like = after + 1 if after == head else after  # the new row looks like the one it goes under, never like the headings
        base = rows.get(like)
        for j, cells in enumerate(xs):
            r = etree.Element(Q("row"))
            for a, v in (base.attrib.items() if base is not None else ()):
                if a not in ("ht", "customHeight", "hidden", "spans"):
                    r.set(a, v)
            r.set("r", str(S.row(after) + j + 1))
            style = dict((_col(ref), s) for ref, s in fixed.get(like, ()))
            for col in sorted(set(style) | set(cells)):
                if col in cells:
                    _put(r, col, cells[col], style.get(col))
                elif style.get(col):
                    from openpyxl.utils import get_column_letter
                    c = etree.SubElement(r, Q("c")); c.set("r", f"{get_column_letter(col + 1)}{r.get('r')}"); c.set("s", style[col])
            data.insert(at + j, r)
    for n, col, text, like in more:                   # a heading of ours beside theirs
        if n in rows:
            _put(rows[n], col, text, dict((_col(ref), s) for ref, s in fixed[n]).get(like))
    for x in root.iter():
        if not isinstance(x.tag, str):
            continue
        t = etree.QName(x).localname
        if t in ("f", "formula", "formula1", "formula2"):
            if x.text and x.tag.startswith(f"{{{NS}}}") or x.tag == f"{{{XM}}}f":
                x.text = S.formula(x.text, sheet, sheet)
            if x.get("ref"):
                x.set("ref", S.ref(x.get("ref")))
        elif x.tag == f"{{{XM}}}sqref":
            x.text = S.refs(x.text)
        elif t in ("mergeCell", "autoFilter", "hyperlink", "sortState", "sortCondition"):
            if x.get("ref"):
                x.set("ref", S.ref(x.get("ref"), grow=t != "mergeCell"))
        elif t in ("conditionalFormatting", "dataValidation", "ignoredError", "protectedRange", "selection"):
            for a in ("sqref", "activeCell"):
                if x.get(a):
                    x.set(a, S.refs(x.get(a)))
        elif t == "pane" and x.get("topLeftCell"):
            x.set("topLeftCell", S.ref(x.get("topLeftCell")))
        elif t == "brk" and x.getparent().tag == Q("rowBreaks"):
            x.set("id", str(S.row(int(x.get("id") or 0))))
    dim = root.find(Q("dimension"))
    if dim is not None:
        root.remove(dim)                              # Excel works it out again
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _other(b, sheet, S, here):
    """A sheet that is not the one changed: its formulas about it."""
    if b"<f" not in b and b":f>" not in b and b"formula" not in b:
        return b
    root = _parse(b)
    for x in root.iter(Q("f"), Q("formula"), Q("formula1"), Q("formula2"), f"{{{XM}}}f"):
        if x.text:
            x.text = S.formula(x.text, sheet, here)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _beside(kind, b, S):
    """What hangs on the sheet: notes, their boxes, tables, pictures."""
    if kind == "vmlDrawing":
        s = b.decode("utf-8", "replace")
        s = re.sub(r"(<(?:\w+:)?Row>)\s*(\d+)\s*(</(?:\w+:)?Row>)", lambda m: f"{m.group(1)}{S.row(int(m.group(2)) + 1) - 1}{m.group(3)}", s)

        def anchor(m):
            n = [x.strip() for x in m.group(2).split(",")]
            if len(n) == 8 and all(x.lstrip("-").isdigit() for x in n):
                by = S.row(int(n[2]) + 1) - 1 - int(n[2])
                n[2], n[6] = str(int(n[2]) + by), str(int(n[6]) + by)
            return m.group(1) + ", ".join(n) + m.group(3)
        return re.sub(r"(<(?:\w+:)?Anchor>)(.*?)(</(?:\w+:)?Anchor>)", anchor, s, flags=re.S).encode("utf-8")
    root = _parse(b)
    if kind in ("comments", "threadedComment"):
        for x in root.iter():
            if isinstance(x.tag, str) and etree.QName(x).localname in ("comment", "threadedComment") and x.get("ref"):
                x.set("ref", S.ref(x.get("ref")))
    elif kind == "table":
        for x in root.iter():
            if isinstance(x.tag, str) and x.get("ref"):
                x.set("ref", S.ref(x.get("ref")))
    elif kind == "drawing":
        for a in root:
            top = a.find(f"{{{XDR}}}from/{{{XDR}}}row")
            if top is None:
                continue
            by = S.row(int(top.text) + 1) - 1 - int(top.text)
            for x in (top, a.find(f"{{{XDR}}}to/{{{XDR}}}row")):
                if x is not None:
                    x.text = str(int(x.text) + by)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _workbook(b, sheet, S):
    root = _parse(b)
    for x in root.iter(Q("definedName")):
        if x.text:
            x.text = S.formula(x.text, sheet, "")
    calc = root.find(Q("calcPr"))
    if calc is None:
        calc = etree.Element(Q("calcPr"))
        after = [x for x in root if etree.QName(x).localname in ("sheets", "functionGroups", "externalReferences", "definedNames")]
        after[-1].addnext(calc)
    calc.set("fullCalcOnLoad", "1")                   # the totals are worked out again when it opens
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def merged(path, sheet):
    """[(first row, last row, first column, last column)] of the cells merged down rows, columns from 0."""
    with zipfile.ZipFile(path) as z:
        root = _parse(z.read(_sheets(z)[sheet]))
    out = []
    for m in root.iter(Q("mergeCell")):
        a, _c, b = m.get("ref").partition(":")
        x, y = (int(re.sub(r"\D", "", v)) for v in (a, b or a))
        if y > x:
            out.append((x, y, _col(a), _col(b)))
    return out


def insert(src, out, sheet, new, more=(), head=0):
    """A copy of src at out with rows put into a sheet. new: [(the row it goes under, {column from 0: text})], those under
    the same row in this order; more: [(row, column, text, the column it should look like)]; head: under this row a new
    one looks like the row below it (the headings, or a line above the first row)."""
    S = Shift([a for a, _c in new])
    tmp = out + ".tmp"
    try:
        with zipfile.ZipFile(src) as z, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as o:
            parts = _sheets(z)
            mine = parts[sheet]
            names = {p: n for n, p in parts.items() if p}
            beside = {p: k for k, p, _i in _rels(z, mine)}
            for info in z.infolist():
                n = info.filename
                b = z.read(n)
                if n == mine:
                    b = _sheet(b, sheet, S, new, more, head)
                elif n in names and n.endswith(".xml"):
                    b = _other(b, sheet, S, names[n])
                elif beside.get(n) in ("comments", "threadedComment", "table", "drawing", "vmlDrawing"):
                    b = _beside(beside[n], b, S)
                elif n == "xl/workbook.xml":
                    b = _workbook(b, sheet, S)
                elif re.match(r"xl/charts/chart(Ex)?\d+\.xml$", n):
                    root = _parse(b)
                    for x in root.iter("{*}f"):
                        x.text = S.formula(x.text or "", sheet, "")
                    b = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                elif n.startswith("xl/pivotCache/pivotCacheDefinition") and n.endswith(".xml"):
                    root = _parse(b)
                    for x in root.iter(Q("worksheetSource")):
                        if x.get("ref") and (x.get("sheet") or "").casefold() == sheet.casefold():
                            x.set("ref", S.ref(x.get("ref")))
                    b = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                elif n == "xl/calcChain.xml":         # Excel makes it again
                    continue
                elif n == "[Content_Types].xml":
                    b = re.sub(rb"<Override[^>]*calcChain[^>]*/>", b"", b)
                elif n == "xl/_rels/workbook.xml.rels":
                    b = re.sub(rb"<Relationship [^>]*calcChain[^>]*/>", b"", b)
                o.writestr(info, b, compress_type=zipfile.ZIP_DEFLATED)
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return out
