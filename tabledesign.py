"""A table Quick Part read as a design the Word macros can put on another table (QP-4, open item 269; his pick of
2026-12-23, "Copy it from your table Quick Part"). Read from the part as it is in the effort's made template, so its
styles are the template's own. Never a Word table style: when the part's source had one, what it draws is read into the
cells. Everything is in the units Word's macros take: points, wdLineStyle numbers, line widths in eighths of a point.

  read(tbl, names, styles)   {"columns", "widths", "width", "align", "margins", "foot", "rows": [...]}; foot is the edge
                             under the last row, cell by cell
  a row     {"role", "height", "exact", "keep", "repeat", "cells"}; role is caption, header, body, band, total or note
  a cell    {"span", "style", "align", "valign", "fill", "top", "left", "bottom", "right", and only where the part itself
             types them over the style: "font", "size", "bold", "color", "before", "after"}
  an edge   "line|width|color"; "0" for none

The words of the part are not in it. Nothing leaves the PC."""
import re

from prodengine.engine.pkg import NS
from prodengine.engine.ordered import q

LINES = {"nil": 0, "none": 0, "single": 1, "thick": 1, "dotted": 2, "dashSmallGap": 3, "dashed": 4, "dotDash": 5, "dotDotDash": 6,
         "double": 7, "triple": 8}
WIDTHS = (2, 4, 6, 8, 12, 18, 24, 36, 48)            # the line widths Word's macros take
VALIGN = {"top": 0, "center": 1, "both": 0, "bottom": 3}
ALIGN = {"left": 0, "start": 0, "center": 1, "right": 2, "end": 2, "both": 3}
EDGES = (("top", "insideH"), ("left", "insideV"), ("bottom", "insideH"), ("right", "insideV"))
CAPTION = re.compile(r"\s*(table|figure|exhibit)\b[\s\u00a0]*[\dA-Z]", re.I)


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def _on(el):
    return el is not None and el.get(q("val"), "1") not in ("0", "false", "off", "none")


def _hex(v):
    v = str(v or "")
    return v.upper() if re.fullmatch(r"[0-9A-Fa-f]{6}", v) else ""


def _edge(el):
    if el is None:
        return None
    line = LINES.get(el.get(q("val")) or "nil", 1)
    if not line:
        return "0"
    sz = _int(el.get(q("sz"))) or 4
    return f"{line}|{min(WIDTHS, key=lambda w: abs(w - sz))}|{_hex(el.get(q('color')))}"


def _chain(sid, styles):
    """A style and what it is based on, the base first."""
    out, seen = [], set()
    while sid in styles and sid not in seen:
        seen.add(sid)
        out.insert(0, styles[sid])
        b = styles[sid].find("w:basedOn", NS)
        sid = b.get(q("val")) if b is not None else None
    return out


def _kid(el, *path):
    for p in path:
        el = el.find(f"w:{p}", NS) if el is not None else None
    return el


def _margins(els):
    m = {"top": 0.0, "left": 5.4, "bottom": 0.0, "right": 5.4}
    for el in els:
        for side, tags in (("top", ("top",)), ("left", ("left", "start")), ("bottom", ("bottom",)), ("right", ("right", "end"))):
            for t in tags:
                x = _kid(el, t)
                if x is not None and x.get(q("type"), "dxa") == "dxa":
                    m[side] = _int(x.get(q("w"))) / 20
    return m


def _width(el, total):
    """The table's own width: "100%" of the text, "468" points, or the columns' total when the file leaves it to Word."""
    kind, w = (el.get(q("type")) or "dxa", str(el.get(q("w")) or "")) if el is not None else ("auto", "")
    if kind == "pct":
        return f"{float(w[:-1]) if w.endswith('%') else _int(w) / 50:g}%"
    return f"{(_int(w) if kind == 'dxa' and _int(w) else total) / 20:g}"


def _typed(p, sid, styles):
    """What the part types over its paragraph's style: only what differs from it."""
    out, ppr = {}, _kid(p, "pPr")
    sp = _kid(ppr, "spacing")
    for a, k in (("before", "before"), ("after", "after")):
        if sp is not None and sp.get(q(a)) is not None:
            out[k] = _int(sp.get(q(a))) / 20
    runs = [r for r in p.iter(q("r")) if "".join(t.text or "" for t in r.iter(q("t"))).strip()]
    if not runs:
        rp = _kid(ppr, "rPr")
        looks = [rp] if rp is not None else []
    else:
        looks = [_kid(r, "rPr") for r in runs]
    base = {}
    for s in _chain(sid, styles):
        base.update(_run(_kid(s, "rPr")))
    said = [_run(x) for x in looks]
    for k in ("font", "size", "bold", "color"):
        vals = {x.get(k) for x in said}
        if len(vals) == 1:                             # the whole cell, not one word in it
            v = vals.pop()
            if v not in (None, "") and v != base.get(k, False if k == "bold" else None):
                out[k] = v
    return out


def _run(rpr):
    out = {}
    if rpr is None:
        return out
    f, sz, b, c = (_kid(rpr, t) for t in ("rFonts", "sz", "b", "color"))
    if f is not None and f.get(q("ascii")):
        out["font"] = f.get(q("ascii"))
    if sz is not None and _int(sz.get(q("val"))):
        out["size"] = _int(sz.get(q("val"))) / 2
    if b is not None:
        out["bold"] = _on(b)
    if c is not None and _hex(c.get(q("val"))):
        out["color"] = _hex(c.get(q("val")))
    return out


def _roles(rows, names):
    """The role of every row. A caption row holds a caption's number or style; the header rows are the ones marked to
    repeat, else the first after the caption; the last row is a total or a note when it says so or looks different."""
    out, n = [], len(rows)
    for i, r in enumerate(rows):
        text = "".join(t.text or "" for t in r["el"].iter(q("t"))).strip()
        instr = " ".join(e.text or "" for e in r["el"].iter(q("instrText"))) + " ".join(e.get(q("instr")) or "" for e in r["el"].iter(q("fldSimple")))
        styled = {str(names.get(c["sid"], "")).casefold() for c in r["cells"]}
        if i == 0 and len(r["cells"]) == 1 and (re.search(r"\bSEQ\b", instr) or any("caption" in s for s in styled) or CAPTION.match(text)):
            out.append("caption")
        elif "header" not in out and "body" not in out or r["repeat"] and "body" not in out:
            out.append("header")
        else:
            out.append("body")
        r["text"] = text
    body = [i for i, x in enumerate(out) if x == "body"]
    if len(body) > 1 and re.match(r"(notes?|sources?|legend)\b", rows[-1]["text"], re.I) and len(rows[-1]["cells"]) == 1:
        out[-1] = "note"; body.pop()
    if len(body) > 1:
        last = rows[body[-1]]
        if re.match(r"(sub|grand )?total", last["text"], re.I) or _look(last) not in [_look(rows[i]) for i in body[:-1]] and len(body) > 2:
            out[body[-1]] = "total"
    return out


def _look(r):
    return [(c["style"], c["fill"], c.get("bold"), c.get("color")) for c in r["cells"][:1] + r["cells"][-1:]]


def read(tbl, names, styles):
    """names: {style id: name}; styles: {style id: element}."""
    pr = _kid(tbl, "tblPr")
    ts = _kid(pr, "tblStyle")
    chain = _chain(ts.get(q("val")), styles) if ts is not None else []
    boxes = [_kid(s, "tblPr", "tblBorders") for s in chain] + [_kid(pr, "tblBorders")]
    default = next((k for k, s in styles.items() if s.get(q("default")) == "1" and s.get(q("type")) == "paragraph"), "Normal")
    grid = [_int(c.get(q("w"))) for c in tbl.findall("w:tblGrid/w:gridCol", NS)]
    trs = tbl.findall("w:tr", NS)
    rows = []
    for i, tr in enumerate(trs):
        cells, at = [], _int((_kid(tr, "trPr", "gridBefore").get(q("val"))) if _kid(tr, "trPr", "gridBefore") is not None else 0)
        tcs = tr.findall("w:tc", NS)
        for j, tc in enumerate(tcs):
            tp = _kid(tc, "tcPr")
            gs, vm, shd, va = (_kid(tp, t) for t in ("gridSpan", "vMerge", "shd", "vAlign"))
            ps = tc.findall("w:p", NS)
            p = next((x for x in ps if "".join(x.itertext()).strip()), ps[0] if ps else None)
            st = _kid(p, "pPr", "pStyle")
            sid = st.get(q("val")) if st is not None else default
            jc = _kid(p, "pPr", "jc")
            for s in reversed(_chain(sid, styles)):
                jc = jc if jc is not None else _kid(s, "pPr", "jc")
            c = {"span": max(1, _int(gs.get(q("val"))) if gs is not None else 1), "sid": sid, "style": names.get(sid, sid),
                 "align": ALIGN.get(jc.get(q("val")) if jc is not None else "left", 0), "valign": VALIGN.get(va.get(q("val")) if va is not None else "top", 0),
                 "fill": _hex(shd.get(q("fill"))) if shd is not None else "", "under": vm is not None and vm.get(q("val")) != "restart"}
            first = {"top": i == 0, "left": j == 0, "bottom": i == len(trs) - 1, "right": j == len(tcs) - 1}
            for side, inside in EDGES:
                v = "0"
                for b in boxes:
                    v = _edge(_kid(b, side if first[side] else inside)) or v
                own = _edge(_kid(tp, "tcBorders", side))
                c[side] = own if own is not None else v
            if p is not None:
                c.update(_typed(p, sid, styles))
            cells.append(c); at += c["span"]
        h = _kid(tr, "trPr", "trHeight")
        rows.append({"el": tr, "cells": cells, "height": _int(h.get(q("val"))) / 20 if h is not None else 0,
                     "exact": h is not None and h.get(q("hRule")) == "exact", "keep": _on(_kid(tr, "trPr", "cantSplit")),
                     "repeat": _on(_kid(tr, "trPr", "tblHeader"))})
    wide = max([len(grid)] + [sum(c["span"] for c in r["cells"]) for r in rows]) if rows else len(grid)
    total = sum(grid)
    jc, ind = _kid(pr, "jc"), _kid(pr, "tblInd")
    out = {"columns": wide, "widths": [round(100 * g / total, 2) for g in grid] if total and len(grid) == wide and all(grid) else [],
           "align": ALIGN.get(jc.get(q("val")) if jc is not None else "left", 0), "indent": _int(ind.get(q("w"))) / 20 if ind is not None else 0,
           "width": _width(_kid(pr, "tblW"), total), "foot": [c["bottom"] for c in rows[-1]["cells"]] if rows else [],
           "margins": _margins([_kid(s, "tblPr", "tblCellMar") for s in chain] + [_kid(pr, "tblCellMar")]), "rows": []}
    roles, seen = _roles(rows, names), {}
    for r, role in zip(rows, roles):
        row = {"role": role, "height": r["height"], "exact": r["exact"], "keep": r["keep"], "repeat": r["repeat"],
               "cells": [{k: v for k, v in c.items() if k not in ("sid", "under")} for c in r["cells"]]}
        if any(c["under"] for c in r["cells"]) and role == "body" and "body" in seen:
            continue
        if role == "body":                             # the first body row; the second when it looks different (banded rows)
            if "body" in seen:
                if "band" in seen or [c["fill"] for c in row["cells"]] == [c["fill"] for c in seen["body"]["cells"]]:
                    seen.setdefault("band", None)
                    continue
                row["role"] = role = "band"
        elif role != "header" and role in seen:
            continue
        seen[role] = row
        out["rows"].append(row)
    return out
