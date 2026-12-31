"""Reads the customer's Q&A file (4.321.0, QA-2; claude/stationkeeper-overview-direction.md, "Customer questions and their answers"; his
card 2026-12-23 "Read their file, every question"): every question in it with its answer, ours and other companies'.

read(path) -> [{"no", "question", "answer", "ref": where in the RFP they say it is}], in the file's order. An empty answer: the
    customer has not answered it there. ValueError when the file cannot be opened; [] when it holds no questions and answers.
of_text(lines) -> the same from words already read (a scanned file)

A customer lays these out two ways: a table with a question column and an answer column (Excel, Word, or a PDF of either, over
many pages), or one after the other ("Question 4: ... Government Response: ...", "Q4. ... A4. ..."). A table is tried first.
Rules only (No AI); the file is only read; nothing leaves the PC."""
import os
import re
import zipfile

import custqa as Q

FIELDS = ("no", "question", "answer", "ref")
HEAD_ROWS = 40                                        # a header is looked for this far down a sheet or a table


def _s(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return " ".join(str("" if v is None else v).split())


def read(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".xlsx", ".xlsm"):
            tables = _excel(path)
            return _of_tables(tables) or of_text([" ".join(x for x in map(_s, r) if x) for t in tables for r in t])
        if ext == ".docx":
            tables, lines = _word(path)
            return _of_tables(tables) or of_text(lines, whole=True)
        if ext == ".pdf":
            tables, lines = _pdf(path)
            return _of_tables(tables) or of_text(lines)
    except Exception as e:  # noqa: BLE001  a damaged, locked or protected file
        raise ValueError(f"{os.path.basename(path)} could not be opened.") from e
    return []


# ------------------------------------------------------------------ a table
def _header(row, below):
    """{field: column} of a header row, or None. Two columns of one name ("Answer Date", "Answer"): the one with the words."""
    found = {}
    for c, h in enumerate(row):
        f = Q.column_of(h) if len(h) <= 80 else ""
        if f:
            found.setdefault(f, []).append(c)
    if "question" not in found or "answer" not in found:
        return None
    size = lambda c: sum(len(r[c]) for r in below if c < len(r))
    out = {f: max(cs, key=size) for f, cs in found.items()}
    if "n" not in out:                                # "Question #" reads as a question column too
        rest = [c for c in found["question"] if c != out["question"]]
        if rest:
            out["n"] = rest[0]
    ref = next((out[k] for k in ("section", "para", "page", "doc") if k in out), None)
    return {"no": out.get("n"), "question": out["question"], "answer": out["answer"], "ref": ref}


def _of_tables(tables):
    out, cols, width = [], None, 0
    for t in tables:
        rows = [[_s(c) for c in r] for r in t]
        at = next((k for k, r in enumerate(rows[:HEAD_ROWS]) if _header(r, rows[k + 1:])), None)
        if at is not None:
            cols, width, head, rows = _header(rows[at], rows[at + 1:]), len(rows[at]), rows[at], rows[at + 1:]
        elif cols is None or not rows or max(len(r) for r in rows) != width:
            cols = None                               # another table; one of the same width goes on with the one before
            continue
        for r in rows:
            if r == head:                             # the header again, at the top of a page
                continue
            x = {f: r[c] if c is not None and c < len(r) else "" for f, c in cols.items()}
            if not x["question"] and not x["answer"]:
                continue
            on = out and not x["no"] and (not x["question"] or (cols["no"] is not None and out[-1]["no"]))
            if on:                                    # the rest of the row above: cut by a page, or split over two rows
                out[-1]["question"] = _s(out[-1]["question"] + " " + x["question"])
                out[-1]["answer"] = _s(out[-1]["answer"] + " " + x["answer"])
            elif x["question"]:
                out.append(x)
    return out


# ------------------------------------------------------------------ one after the other
_QW = re.compile(r"^(?:(?:industry|vendor|offeror|contractor)\s+)?(?:question|q)\s*(?:(?:no\.?|number|#)\s*)?(\d+[a-z]?(?:\.\d+)*)?\s*([.:)\-\u2013\u2014]*)\s*(.*)$", re.I | re.S)
_AW = re.compile(r"^(?:(?:government|agency|customer)(?:['\u2019]s)?\s+)?(?:answer|response|reply|a|r)\s*(?:(?:no\.?|number|#)\s*)?(\d+[a-z]?(?:\.\d+)*)?\s*([.:)\-\u2013\u2014]*)\s*(.*)$", re.I | re.S)
_NUM = re.compile(r"^(\d{1,3})[.)]\s+(.*)$", re.S)


def _marked(rx, line):
    """(number, the words after the mark), or None: a mark has a number or a colon after it ("Question the need" has none)."""
    m = rx.match(line)
    if not m or not (m.group(1) or m.group(2)):
        return None
    return m.group(1) or "", m.group(2), m.group(3)


def of_text(lines, whole=False):
    """whole: each line is a whole paragraph, so with no mark on the questions, the paragraph above an answer is one."""
    lines = [x for x in (_s(v) for v in lines) if x]
    qmarks = sum(1 for x in lines if _marked(_QW, x))
    answers = sum(1 for x in lines if (_marked(_AW, x) or ("", "", ""))[1] and not re.match(r"^[ar]\s*[.)]", x, re.I))
    if not answers and not qmarks:
        return []
    first = next((k for k, x in enumerate(lines) if (_marked(_AW, x) or ("", "", ""))[1]), 0)
    numbered = any(_NUM.match(x) for x in lines[:first])   # the first question has a number, so a list in an answer is a list
    out, cur, last, spare = [], None, 0, []           # spare: the lines of the open answer, for a question with no mark

    def open_(no, words):
        nonlocal cur
        cur = {"no": no, "question": words, "answer": "", "ref": "", "_in": "question"}
        out.append(cur)
        spare.clear()
    for x in lines:
        a = _marked(_AW, x)
        if a and re.match(r"^[ar]\b", x, re.I) and not a[0] and a[1] != ":" and (cur is None or cur["_in"] == "answer" or not qmarks):
            a = None                                  # "A. Scope" is a list
        q = _marked(_QW, x) if qmarks else None
        n = _NUM.match(x) if numbered and not qmarks else None
        if a:
            if cur is not None and cur["_in"] == "question":
                cur["_in"] = "answer"; cur["answer"] = a[2]
            elif not qmarks and whole and (cur is None or spare):
                words = spare.pop() if spare else ""
                if cur is not None and words:
                    cur["answer"] = _s(cur["answer"][:-len(words)])
                if words:
                    open_("", words); cur["_in"] = "answer"; cur["answer"] = a[2]
            elif cur is not None:
                cur["answer"] = _s(cur["answer"] + " " + x)
            continue
        if q:
            open_(q[0], q[2])
        elif n and (cur is None or cur["_in"] == "answer") and int(n.group(1)) == last + 1 and answers:
            last = int(n.group(1)); open_(n.group(1), n.group(2))
        elif cur is None:
            if whole and not qmarks:
                spare[:] = [x]
        else:
            cur[cur["_in"]] = _s(cur[cur["_in"]] + " " + x)
            if cur["_in"] == "answer":
                spare.append(x)
    if not any(x["answer"] for x in out):
        return []
    return [{f: x[f] for f in FIELDS} for x in out if x["question"]]


# ------------------------------------------------------------------ the files
def _excel(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    try:
        return [[list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets if ws.sheet_state == "visible"]
    finally:
        wb.close()


def _word(path):
    """(its tables, its paragraphs outside a table). A merged cell takes the room of the columns it covers."""
    from lxml import etree
    W = Q._W
    with zipfile.ZipFile(path) as z:
        body = etree.fromstring(z.read("word/document.xml"), etree.XMLParser(resolve_entities=False, no_network=True)).find(W + "body")

    def words(el):
        return "".join(t.text or "" if t.tag == W + "t" else " " for t in el.iter(W + "t", W + "tab", W + "br"))

    def row(tr):
        out = []
        for tc in tr.iter(W + "tc"):
            if next(tc.iterancestors(W + "tr")) is not tr:
                continue                              # a table inside a cell
            span = tc.find(f"{W}tcPr/{W}gridSpan")
            out.append(" ".join(words(p) for p in tc.iter(W + "p")))
            out += [""] * (int(span.get(W + "val") or 1) - 1 if span is not None else 0)
        return out
    tables = [[row(tr) for tr in t.iter(W + "tr") if next(tr.iterancestors(W + "tbl")) is t] for t in body.iter(W + "tbl")]
    lines = [words(p) for p in body.iter(W + "p") if next(p.iterancestors(W + "tbl"), None) is None]
    return tables, lines


NEAR = 3.0                                            # points: a line drawn twice, or a hair off


def _rules(page):
    """The page's drawn lines: ([(y, x0, x1)], [(x, y0, y1)])."""
    import ctypes
    import pypdfium2.raw as R
    across, down = [], []
    for o in page.get_objects(filter=[R.FPDF_PAGEOBJ_PATH], max_depth=5):
        n = R.FPDFPath_CountSegments(o)
        m = o.get_matrix()
        pts = []
        for i in range(max(0, n)):
            seg = R.FPDFPath_GetPathSegment(o, i)
            x, y = ctypes.c_float(), ctypes.c_float()
            R.FPDFPathSegment_GetPoint(seg, x, y)
            pts.append((R.FPDFPathSegment_GetType(seg), *m.on_point(x.value, y.value), bool(R.FPDFPathSegment_GetClose(seg))))
        start = None
        for k, (kind, x, y, close) in enumerate(pts):
            if kind == R.FPDF_SEGMENT_MOVETO:
                start = (x, y)
                continue
            ends = [((pts[k - 1][1], pts[k - 1][2]), (x, y))] + ([((x, y), start)] if close and start else [])
            for (x0, y0), (x1, y1) in ends:
                if abs(y0 - y1) <= 1 and abs(x0 - x1) > NEAR:
                    across.append(((y0 + y1) / 2, min(x0, x1), max(x0, x1)))
                elif abs(x0 - x1) <= 1 and abs(y0 - y1) > NEAR:
                    down.append(((x0 + x1) / 2, min(y0, y1), max(y0, y1)))
    return across, down


def _apart(vals):
    out = []
    for v in sorted(vals):
        if not out or v - out[-1] > NEAR:
            out.append(v)
    return out


def _pdf(path):
    """(its tables, its lines), the header and footer lines that repeat page after page left out. A table is what its drawn lines
    say it is, so a cell's words stay in the cell."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(path)
    tables, pages = [], []
    try:
        for i in range(len(doc)):
            page = doc[i]
            tp = page.get_textpage()
            pages.append([x for x in (_s(v) for v in tp.get_text_bounded().splitlines()) if x])
            across, down = _rules(page)
            ys = _apart(y for y, _a, _b in across)
            t = []
            for lo, hi in reversed(list(zip(ys, ys[1:]))):
                mid = (lo + hi) / 2
                xs = _apart(x for x, a, b in down if a - 1 <= mid <= b + 1)
                r = [_s(tp.get_text_bounded(a, lo, b, hi)) for a, b in zip(xs, xs[1:])]
                if t and len(r) != len(t[-1]):
                    tables.append(t); t = []
                if r:
                    t.append(r)
            if t:
                tables.append(t)
            tp.close(); page.close()
    finally:
        doc.close()
    same = lambda x: re.sub(r"\d+", "#", x)
    seen = {}
    for p in pages:
        for x in {same(v) for v in p[:3] + p[-3:]}:
            seen[x] = seen.get(x, 0) + 1
    often = {x for x, n in seen.items() if n > 1 and n >= len(pages) * 0.6}
    lines = [v for p in pages for k, v in enumerate(p) if not ((k < 3 or k >= len(p) - 3) and same(v) in often)]
    return tables, [v for v in lines if not re.fullmatch(r"(?:page\s*)?\d+(?:\s*(?:of|/)\s*\d+)?", v, re.I)]
