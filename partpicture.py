"""What a Quick Part looks like, read from its own file (QP-3, open item 269): its paragraphs and tables with the font
size, weight, color, fill, alignment, widths and merged cells the file gives them, its styles followed. The Quick Parts
page draws it (skqt/partpaint.py) until Word has drawn the part itself (libpreview). A reading for a small picture, not a
layout: pictures and text boxes are boxes, a field shows what it last showed. Nothing leaves the PC."""
import posixpath

from lxml import etree

import partvariant as PV

NS, q = PV.NS, PV.q
MOST = 60                       # blocks read: a picture shows the first page


def _on(el):
    return el is not None and el.get(q("val"), "1") not in ("0", "false", "off", "none")


def _hex(v):
    return v.upper() if isinstance(v, str) and len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v) else ""


def _run_look(rpr, to):
    if rpr is None:
        return to
    for tag, key in (("b", "bold"), ("i", "italic"), ("vanish", "hidden"), ("caps", "caps")):
        el = rpr.find(f"w:{tag}", NS)
        if el is not None:
            to[key] = _on(el)
    el = rpr.find("w:sz", NS)
    if el is not None and (el.get(q("val")) or "").isdigit():
        to["size"] = int(el.get(q("val"))) / 2
    el = rpr.find("w:color", NS)
    if el is not None:
        to["color"] = _hex(el.get(q("val")))
    el = rpr.find("w:rFonts", NS)
    if el is not None and el.get(q("ascii")):
        to["font"] = el.get(q("ascii"))
    return to


def _para_look(ppr, to):
    if ppr is None:
        return to
    el = ppr.find("w:jc", NS)
    if el is not None:
        to["align"] = {"center": "center", "right": "right", "end": "right"}.get(el.get(q("val")), "left")
    el = ppr.find("w:shd", NS)
    if el is not None:
        to["fill"] = _hex(el.get(q("fill")))
    return to


class _Styles:
    def __init__(self, xml):
        self.by, self.base, self.normal = {}, {"size": 10.0}, ""
        root = etree.fromstring(xml, PV._parser()) if xml else None
        if root is None:
            return
        _run_look(root.find("w:docDefaults/w:rPrDefault/w:rPr", NS), self.base)
        for s in root.findall("w:style", NS):
            self.by[s.get(q("styleId"))] = s
            if s.get(q("default")) == "1" and s.get(q("type")) == "paragraph":
                self.normal = s.get(q("styleId"))

    def look(self, sid, start=None):
        """A style's look with what it is based on under it."""
        chain, seen = [], set()
        while sid in self.by and sid not in seen:
            seen.add(sid); chain.append(self.by[sid])
            b = self.by[sid].find("w:basedOn", NS)
            sid = b.get(q("val")) if b is not None else None
        out = dict(self.base if start is None else start)
        for s in reversed(chain):
            _para_look(s.find("w:pPr", NS), out); _run_look(s.find("w:rPr", NS), out)
        return out


def _paragraph(p, styles, under=None):
    ps = p.find("w:pPr/w:pStyle", NS)
    look = styles.look(ps.get(q("val")) if ps is not None else styles.normal)
    if under and not look.get("color"):
        look["color"] = under
    _para_look(p.find("w:pPr", NS), look)
    runs, box = [], False
    for r in p.iter(q("r")):
        if r.find(".//w:drawing", NS) is not None or r.find(".//w:pict", NS) is not None:
            box = True
        lk = dict(look)
        rs = r.find("w:rPr/w:rStyle", NS)
        if rs is not None:
            lk = styles.look(rs.get(q("val")), lk)
        _run_look(r.find("w:rPr", NS), lk)
        text = "".join("\t" if e.tag == q("tab") else "\n" if e.tag == q("br") else (e.text or "") for e in r if e.tag in (q("t"), q("tab"), q("br")))
        if text and not lk.get("hidden"):
            runs.append((text.upper() if lk.get("caps") else text, lk))
    listed = p.find("w:pPr/w:numPr", NS) is not None
    return {"kind": "p", "runs": runs, "align": look.get("align", "left"), "fill": look.get("fill", ""), "size": look.get("size", 10.0),
            "list": listed, "picture": box}


def _int(el, att="w"):
    try:
        return int(el.get(q(att)))
    except (AttributeError, TypeError, ValueError):
        return 0


def _table(t, styles, deep=0, under=None):
    cols = [_int(c) for c in t.findall("w:tblGrid/w:gridCol", NS)]
    b = t.find("w:tblPr/w:tblBorders", NS)
    lines = b is not None and any(_on(x) and x.get(q("val")) != "nil" for x in b)
    rows = []
    for tr in t.findall("w:tr", NS):
        cells, at = [], _int(tr.find("w:trPr/w:gridBefore", NS), "val")
        for tc in tr.findall("w:tc", NS):
            pr = tc.find("w:tcPr", NS)
            get = lambda n: pr.find(f"w:{n}", NS) if pr is not None else None
            span = max(1, _int(get("gridSpan"), "val"))
            vm = get("vMerge")
            shd, tb = get("shd"), get("tcBorders")
            fill = _hex(shd.get(q("fill"))) if shd is not None else ""
            dark = bool(fill) and sum(int(fill[i:i + 2], 16) * w for i, w in ((0, 3), (2, 6), (4, 1))) < 1100
            cells.append({"at": at, "span": span, "under": vm is not None and vm.get(q("val")) != "restart", "fill": fill,
                          "lines": lines or (tb is not None and any(x.get(q("val")) not in ("nil", "none") for x in tb)),
                          "blocks": _blocks(tc, styles, deep + 1, "FFFFFF" if dark else None if fill else under)})
            at += span
        rows.append(cells)
    wide = max((c["at"] + c["span"] for r in rows for c in r), default=0)
    if len(cols) < wide:                                # a table with no grid: equal columns
        cols = [1000] * wide
    return {"kind": "table", "cols": [c or 1 for c in cols], "rows": rows}


def _blocks(el, styles, deep=0, under=None):
    out = []
    for c in el:
        if len(out) >= MOST:
            break
        if c.tag == q("p"):
            out.append(_paragraph(c, styles, under))
        elif c.tag == q("tbl") and deep < 3:
            out.append(_table(c, styles, deep, under))
        elif c.tag == q("sdt"):
            inner = c.find("w:sdtContent", NS)
            out += _blocks(inner, styles, deep, under) if inner is not None else []
    return out[:MOST]


def of_file(path, name):
    """The blocks of the Quick Part of this name in the file: [] when it cannot be read."""
    got = PV.load(path, name)
    if got is None:
        return []
    _n, data, g, _root, dp = got
    out = _blocks(PV.body(dp), _Styles(data.get(posixpath.join(posixpath.dirname(g), "styles.xml")) or data.get("word/styles.xml")))
    while out and out[-1]["kind"] == "p" and not out[-1]["runs"] and not out[-1]["picture"]:
        out.pop()                                       # the empty paragraph Word keeps last
    return out


def of_item(lib, item):
    return of_file(*PV.source_of(lib, item))
