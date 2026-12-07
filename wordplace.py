"""A find's own place in a Word file (4.134.1, step F1 of claude/stationkeeper-acronyms-direction.md).

The scan names a passage ("table, para 917-958"), counted with every paragraph, empty ones too
(app_gui.word_paragraph_items). Here the same count finds the paragraphs inside that passage that hold the term, so
the preview shows the place the scan named and not the first place in the file with the term:
  running text: the paragraph with the one before and the one after;
  a table: the table's heading row and the find's whole row, with the caption or paragraph above the table;
  a caption or a text box: the paragraph before it and the find's own.
Nothing saved changes: places scanned before work as they are. Files are only read. Rules only (No AI)."""
import os
import re
import zipfile

SPAN = re.compile(r"para (\d+)(?:-(\d+))?\)")
_CACHE = {}                       # (path, size, mtime) -> paragraphs


def _w(tag):
    import app_gui as A
    return A._q("w", tag)


def _row_cells(tr):
    """The text of each cell of a table row (its own cells, not a table inside one)."""
    import textcheck as TC
    out = []
    for tc in tr.findall(_w("tc")):
        out.append(" ".join(" ".join(TC.w_text(p, owner=p).split()) for p in tc.iter(_w("p"))).strip())
    return out


def _table_of(el):
    tr = tbl = None
    for anc in el.iterancestors():
        if tr is None and anc.tag == _w("tr"):
            tr = anc
        if anc.tag == _w("tbl"):
            tbl = anc
            break
    return tbl, tr


def paragraphs(path):
    """Every paragraph of the body as the scan counts them: dicts with n (1-based), text, kind, and for a table its
    table and row elements."""
    st = os.stat(path)
    key = (os.path.abspath(path), st.st_size, st.st_mtime)
    if key in _CACHE:
        return _CACHE[key]
    import app_gui as A
    with zipfile.ZipFile(path) as z:
        body = A._xml(z, "word/document.xml")
    out = []
    for n, (el, text, heading, kind) in enumerate(A.word_paragraph_items(body), 1):
        tbl, tr = _table_of(el) if kind == "table" else (None, None)
        out.append({"n": n, "text": " ".join((text or "").split()), "kind": kind, "heading": heading, "tbl": tbl, "tr": tr})
    if len(_CACHE) > 8:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = out
    return out


def hits(text, term, fold=False):
    """(start, end) of each place the term is in the text as the scan counts it (acrpages.spans: a hyphen is a boundary,
    so NASA is in NASA-STD-8739.8; RFPs holds RFP). 4.138.3: the preview used its own rule (no hyphen, no plural), so a
    term found only there showed with nothing highlighted. Written exactly as the term first; in any case with fold."""
    import acrpages as AG
    got = AG.spans(text or "", term)
    return got if fold else [(a, b) for a, b in got if text[a:b] == term]


def finds(paras, loc, term):
    """Indexes (into paras) of the paragraphs in the named passage that hold the term, in order; a paragraph that holds
    it twice is listed twice. Falls back to the term in any case, then to the passage's first paragraph with words."""
    m = SPAN.search(loc or "")
    if not m:
        return []
    a = int(m.group(1)); b = int(m.group(2) or a)
    span = [i for i in range(max(0, a - 1), min(len(paras), b))]
    for fold in (False, True):
        got = [i for i in span for _h in hits(paras[i]["text"], term, fold)]
        if got:
            return got
    return [next((i for i in span if paras[i]["text"]), span[0])] if span else []


def _near(paras, i, d, outside=None):
    """The nearest paragraph with words before (d=-1) or after (d=1) paragraph i; outside: not in that table."""
    j = i + d
    while 0 <= j < len(paras):
        p = paras[j]
        if p["text"] and (outside is None or p["tbl"] is not outside):
            return j
        j += d
    return None


def place(path, loc, term, nth=0):
    """The find's own place: a dict with kind ("text", "table", "caption", "figure", "toc"), count (finds in the
    passage), k (the one shown), find (its paragraph's text), before and after (texts or ""), and for a table: header
    (cells of its heading row), row (cells of the find's row), above (the caption or paragraph above the table),
    row_no and rows. None when the place cannot be read."""
    paras = paragraphs(path)
    got = finds(paras, loc, term)
    if not got:
        return None
    k = len(got) - 1 if nth < 0 else min(nth, len(got) - 1)
    i = got[k]
    p = paras[i]
    out = {"kind": p["kind"], "count": len(got), "k": k, "n": p["n"], "find": p["text"], "before": "", "after": "",
           "fold": not hits(p["text"], term)}
    if p["kind"] == "table" and p["tbl"] is not None and p["tr"] is not None:
        tbl, tr = p["tbl"], p["tr"]
        rows = tbl.findall(_w("tr"))
        heads = [r for r in rows if r.find("%s/%s" % (_w("trPr"), _w("tblHeader"))) is not None] or rows[:1]
        out["header"] = [] if tr in heads else _row_cells(heads[0]) if heads else []
        out["row"] = _row_cells(tr)
        out["row_no"] = rows.index(tr) + 1 if tr in rows else 0
        out["rows"] = len(rows)
        first = next((j for j, q in enumerate(paras) if q["tbl"] is tbl), i)
        ab = _near(paras, first, -1, outside=tbl)
        out["above"] = paras[ab]["text"] if ab is not None else ""
        return out
    b = _near(paras, i, -1)
    out["before"] = paras[b]["text"] if b is not None else ""
    if p["kind"] not in ("caption", "figure"):
        a = _near(paras, i, 1)
        out["after"] = paras[a]["text"] if a is not None else ""
    return out


def html_of(pl, term, tokens):
    """The place as HTML for the preview: the term highlighted, the rest muted."""
    import html as H
    on = f"<span style='background:{tokens['warn_soft']};outline:2px solid {tokens['warn']};font-weight:700'>"

    def mark(s, most=None):
        """The text with each find highlighted (4.138.3: found before the text is escaped, so TT&C is marked too);
        cut to most characters around the first find."""
        got = hits(s, term, pl.get("fold"))
        lead = ""
        if most and len(s) > most:
            a0 = max(0, (got[0][0] if got else 0) - most // 3)
            lead, s, got = ("..." if a0 else ""), s[a0:a0 + most], [(a - a0, b - a0) for a, b in got if a0 <= a and b <= a0 + most]
        out, k = [lead], 0
        for a, b in got:
            out += [H.escape(s[k:a]), on, H.escape(s[a:b]), "</span>"]; k = b
        return "".join(out + [H.escape(s[k:])])

    muted = lambda s: f"<p style='color:{tokens['muted']}'>{H.escape(s[:600])}</p>" if s else ""                  # noqa: E731
    parts = []
    if pl["kind"] == "table" and "row" in pl:
        parts.append(muted(pl.get("above", "")))
        cell = "border:1px solid #9AA3AE;padding:3px 6px;vertical-align:top"
        rows = ""
        if pl.get("header"):
            rows += "<tr>" + "".join(f"<th style='{cell};background:#E5EAF2;text-align:left'>{H.escape(c)}</th>" for c in pl["header"]) + "</tr>"
        rows += "<tr>" + "".join(f"<td style='{cell}'>{mark(c)}</td>" for c in pl["row"]) + "</tr>"
        parts.append(f"<table style='border-collapse:collapse' cellspacing='0'>{rows}</table>")
        parts.append(f"<p style='color:{tokens['muted']}'>Row {pl['row_no']} of {pl['rows']} in the table</p>")
    else:
        parts.append(muted(pl.get("before", "")))
        parts.append(f"<p>{mark(pl['find'], 1600)}</p>")
        parts.append(muted(pl.get("after", "")))
    return "".join(x for x in parts if x)
