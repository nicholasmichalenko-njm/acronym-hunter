"""The rows of a Word file's tables, and rows and a column put into them in a copy, with everything else as it was
(4.370.0, open item 302, MO-3). Only the document's own part is written again. Standard library and lxml."""
import copy
import os
import zipfile

from lxml import etree

from xlsxrows import clean

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
Q = lambda t: f"{{{W}}}{t}"
PART = "word/document.xml"
_GONE = {Q("del"), Q("moveFrom"), "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"}
_XML = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True)


def load(path):
    with zipfile.ZipFile(path) as z:
        return etree.fromstring(z.read(PART), _XML)


def _own(x, tag, stop):
    """The elements called tag inside x, not those of a table inside it."""
    out = []
    for c in x:
        if c.tag == tag:
            out.append(c)
        elif c.tag not in stop and c.tag not in _GONE:
            out += _own(c, tag, stop)
    return out


def tables(root):
    """The document's tables, those inside another table left out."""
    return _own(root, Q("tbl"), ())


def rows(tbl):
    """Its rows, one struck out with changes tracked left out."""
    return [r for r in _own(tbl, Q("tr"), (Q("tbl"),)) if r.find(f"{Q('trPr')}/{Q('del')}") is None]


def text(tc):
    out = []

    def walk(x):
        for c in x:
            if c.tag in _GONE or not isinstance(c.tag, str):
                continue
            if c.tag == Q("t"):
                out.append(c.text or "")
            elif c.tag in (Q("br"), Q("cr")):
                out.append("\n")
            elif c.tag == Q("tab"):
                out.append(" ")
            elif c.tag == Q("noBreakHyphen"):
                out.append("-")
            else:
                walk(c)
                if c.tag == Q("p"):
                    out.append("\n")
    walk(tc)
    return "".join(out).strip()


def _val(x, path, no):
    e = x.find(path) if x is not None else None
    v = e.get(Q("val")) if e is not None else None
    return int(v) if v and v.lstrip("-").isdigit() else no


def cells(tr):
    """[(its first column, the cell, "start", "on" or "": merged down)]."""
    k = _val(tr, f"{Q('trPr')}/{Q('gridBefore')}", 0)
    out = []
    for tc in _own(tr, Q("tc"), (Q("tbl"),)):
        pr = tc.find(Q("tcPr"))
        m = pr.find(Q("vMerge")) if pr is not None else None
        out.append((k, tc, "" if m is None else "start" if m.get(Q("val")) == "restart" else "on"))
        k += max(1, _val(pr, Q("gridSpan"), 1))
    return out


# ------------------------------------------------------------------ rows put in
def _fill(tc, words, like):
    """A new cell that looks like this one, with these words."""
    new = etree.Element(Q("tc"), nsmap=tc.nsmap)
    pr = tc.find(Q("tcPr"))
    if pr is not None:
        pr = copy.deepcopy(pr)
        for t in ("cellIns", "cellDel", "cellMerge", "tcPrChange"):
            for x in pr.findall(Q(t)):
                pr.remove(x)
        new.append(pr)
    p = etree.SubElement(new, Q("p"))
    first = next(iter(_own(tc, Q("p"), (Q("tbl"),))), None)
    ppr = first.find(Q("pPr")) if first is not None else None
    if ppr is not None:
        ppr = copy.deepcopy(ppr)
        for t in ("sectPr", "pPrChange"):
            for x in ppr.findall(Q(t)):
                ppr.remove(x)
        for t in ("ins", "del", "moveFrom", "moveTo"):
            for x in ppr.findall(f"{Q('rPr')}/{Q(t)}"):
                x.getparent().remove(x)
        p.append(ppr)
    if words:
        r = etree.SubElement(p, Q("r"))
        mine = _own(tc, Q("r"), (Q("tbl"),))
        rpr = next((x.find(Q("rPr")) for x in mine if x.find(Q("rPr")) is not None), None)
        if rpr is None and not mine and like is not None:       # an empty cell: as the row's own words look
            rpr = like
        if rpr is not None:
            rpr = copy.deepcopy(rpr)
            for t in ("ins", "del", "rPrChange", "rStyle"):
                for x in rpr.findall(Q(t)):
                    rpr.remove(x)
            r.append(rpr)
        t = etree.SubElement(r, Q("t"))
        t.text = clean(words)
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return new


def new_row(like, words, below):
    """A row that looks like this one: {column: words}; below: the row it will stand on (None at the end), whose cells merged
    down go on through it."""
    tr = etree.Element(Q("tr"), nsmap=like.nsmap)
    for t in ("tblPrEx", "trPr"):
        x = like.find(Q(t))
        if x is not None:
            x = copy.deepcopy(x)
            for y in list(x):
                if y.tag in (Q("tblHeader"), Q("ins"), Q("del"), Q("trPrChange"), Q("tblPrExChange")) or (y.tag == Q("trHeight") and y.get(Q("hRule")) == "exact"):
                    x.remove(y)
            tr.append(x)
    on = {k for k, _tc, m in cells(below) if m == "on"} if below is not None else set()
    runs = [r.find(Q("rPr")) for r in _own(like, Q("r"), (Q("tbl"),)) if r.find(Q("rPr")) is not None]
    for k, tc, _m in cells(like):
        new = _fill(tc, words.get(k, ""), runs[0] if runs else None)
        pr = new.find(Q("tcPr"))
        if pr is not None:
            m = pr.find(Q("vMerge"))
            if m is not None and k in on and k not in words:
                m.attrib.pop(Q("val"), None)
            elif m is not None:
                pr.remove(m)
        tr.append(new)
    return tr


def add_column(tbl, words):
    """A column at the end, the others a little narrower so that the table is no wider. words: {row's place in rows(): text}."""
    grid = tbl.find(Q("tblGrid"))
    cols = grid.findall(Q("gridCol")) if grid is not None else []
    wide = [int(c.get(Q("w")) or 0) for c in cols]
    total = sum(wide)
    share = 1 - 1 / (len(wide) + 1) if wide else 1
    mine = total - int(total * share)
    if total:
        for c, w in zip(cols, wide):
            c.set(Q("w"), str(int(w * share)))
    if grid is not None:
        etree.SubElement(grid, Q("gridCol")).set(Q("w"), str(mine))
    for k, tr in enumerate(rows(tbl)):
        tcs = cells(tr)
        if not tcs:
            continue
        for _k, tc, _m in tcs:
            w = tc.find(f"{Q('tcPr')}/{Q('tcW')}")
            if w is not None and w.get(Q("type")) in (None, "dxa", "pct") and (w.get(Q("w")) or "").isdigit():
                w.set(Q("w"), str(int(int(w.get(Q("w"))) * share)))
        last = tcs[-1][1]
        new = _fill(last, words.get(k, ""), None)
        pr = new.find(Q("tcPr"))
        if pr is not None:
            for t in ("vMerge", "gridSpan"):
                for x in pr.findall(Q(t)):
                    pr.remove(x)
            w = pr.find(Q("tcW"))
            if w is not None:
                w.set(Q("w"), str(mine)); w.set(Q("type"), "dxa")
        last.addnext(new)


def save(src, out, root):
    """src at out, with this in place of its text."""
    tmp = out + ".tmp"
    try:
        with zipfile.ZipFile(src) as z, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as o:
            for i in z.infolist():
                b = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True) if i.filename == PART else z.read(i.filename)
                o.writestr(i, b, compress_type=zipfile.ZIP_DEFLATED)
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return out
