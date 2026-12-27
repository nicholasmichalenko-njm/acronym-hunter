"""The final PDF against its Word file (4.361.0, PW-1 of claude/stationkeeper-submission-check-one-report-direction-2026-11-25.md,
open item 291; his cards of 2026-12-27: "Every word, in order", "The serious ones").

compare(docx, pdf) reads both files (nothing is changed, Word is not needed) and names what differs:
- words that are not the same, by page, with the place on the page and the same place in the Word text;
- pages swapped, out of order, missing or repeated;
- pages that are not in the Word file (a customer's form): for a person, never a fail;
- pages with no searchable text: said not to be compared, never passed.
Left out, so they raise nothing: headers, footers and page markings, the numbers Word makes for headings and lists, a
line-break hyphen, text hidden in Word, a table's heading row printed again on the next page, words inside a picture.
Capitals and punctuation are not compared. Figures and layout are still looked at by eye.
What the PDF alone can tell (alone()): comments left in, blank pages, bookmarks missing or going to the wrong page, and
page numbers in the contents that differ from the page (4-39 and I-4 are read too). lines() makes the report's section.
Rules only; nothing leaves the PC."""
import bisect
import copy
import datetime
import os
import re
import statistics
import unicodedata
import zipfile
from difflib import SequenceMatcher

SECTION = "PDF against Word"
WORDS, PAGES, COMMENTS = "The same words, in order", "The same pages, in order", "Comments left in the PDF"
BLANK, MARKS, CONTENTS, NOT_WORD = "Blank pages", "Bookmarks", "Contents page numbers", "Pages not in the Word file"
UNLIKE = "This PDF does not look like it was made from this Word file."
_TOK = re.compile(r"[^\W\d_]+|\d+")          # a number is a word of its own: Word's "1." often runs into the text in a PDF
LABEL = r"(?:[A-Z]{1,4}[-\u2013.])?\d{1,4}(?:[-\u2013.]\d{1,4})?|[ivxl]{1,6}"           # 12, 4-39, I-4, iv
_ENTRY = re.compile(r"(?P<t>\S.{1,158}?)\s*(?:(?:\.\s?){3,}|\u2026+|\s{2,}|\t)\s*(?P<n>" + LABEL + r")(?=\s|$)")
_CONTENTS = re.compile(r"(?i)\s*(?:table of )?contents(?:\s*\(?(?:continued|cont\.?)\)?)?\s*")
_LIST_NO = re.compile(r"^(?:\d{1,3}|[a-z]|[ivxlc]{1,6})$")
_NUMBER = re.compile(r"^\s*(?:(?:section|volume|appendix|chapter)\s+)?(?:\d+(?:[.-]\d+)*\.?|[A-Z](?:\.\d+)+\.?|[IVX]+\.)\s+", re.I)
_LEFT_BLANK = re.compile(r"(?i)intentionally\s+(?:left\s+)?blank")
_FIGURES = re.compile(r"(?i)^(?:figure|table|exhibit)\b")
MOST = 60                                     # places kept for one line of the report


def toks(text):
    """[(word as compared, start, end)]"""
    return [(unicodedata.normalize("NFKC", m.group(0)).casefold(), m.start(), m.end()) for m in _TOK.finditer(text or "")]


def _bare(text):
    return tuple(t for t, _a, _b in toks(text))


# ------------------------------------------------------------------ the Word file
def _on(el, W):
    return el is not None and (el.get(W + "val") or "true").lower() not in ("0", "false", "off", "none")


class _Word:
    """The Word file's words in order. tok/para/a/b: each word with its paragraph (an index into paras) and its place in
    the paragraph's text; start: {word index: paragraph} of each paragraph's first word; loose: paragraphs whose place on the page is not their place in the
    text (text boxes, frames, notes); heads: the heading rows tables print again; margins: the headers' and footers' words."""

    def __init__(self, path):
        import app_gui as A
        import leftovers as LO
        import textcheck as TC
        W = LO.W
        self.paras, self.loose, self.heads, self.margins = [], [], set(), set()
        self.tok, self.para, self.a, self.b, self.start = [], [], [], [], {}
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            body = A._xml(z, "word/document.xml")
            styles = LO._styles(z)
            numbered = self._numbered_styles(A._xml(z, "word/styles.xml"), W) if "word/styles.xml" in names else set()
            self.level_words = set()
            if "word/numbering.xml" in names:
                for t in A._xml(z, "word/numbering.xml").iter(W + "lvlText"):
                    self.level_words |= set(_bare(re.sub(r"%\d", " ", t.get(W + "val") or "")))
            notes = [A._xml(z, n) for n in ("word/footnotes.xml", "word/endnotes.xml") if n in names]
            for n in names:
                if re.match(r"word/(?:header|footer)\d*\.xml$", n):
                    for p in A._xml(z, n).iter(W + "p"):
                        self.margins.add(_shape(_bare(TC.w_text(p, owner=p))))
        self.margins.discard(())

        def shown(p):
            """The paragraph's text without what is hidden in Word."""
            sid = p.find(W + "pPr/" + W + "pStyle")
            sid = sid.get(W + "val") if sid is not None else ""
            if LO._style_flag(styles, sid, "hidden"):
                return ""
            if not any(self._hidden(r, W, LO, styles) for r in p.iter(W + "r")):
                return TC.w_text(p, owner=p)
            q = copy.deepcopy(p)
            for r in list(q.iter(W + "r")):
                if self._hidden(r, W, LO, styles):
                    r.getparent().remove(r)
            return TC.w_text(q, owner=q)
        for el, _t, heading, kind in A.word_paragraph_items(body):
            text = " ".join(shown(el).split())
            pstyle = el.find(W + "pPr/" + W + "pStyle")
            pstyle = (pstyle.get(W + "val") or "") if pstyle is not None else ""
            num = el.find(W + "pPr/" + W + "numPr/" + W + "numId")
            tag = {"n": len(self.paras) + 1, "text": text, "kind": kind, "heading": heading, "style": pstyle,
                   "numbered": (num is not None and num.get(W + "val") != "0") or (num is None and pstyle in numbered),
                   "picture": any(True for x in el.iter() if isinstance(x.tag, str) and x.tag.rsplit("}", 1)[-1] in ("blip", "OLEObject", "chart", "relIds", "imagedata")),
                   "note": any(True for _x in el.iter(W + "footnoteReference", W + "endnoteReference")),
                   "math": any(isinstance(x.tag, str) and x.tag.endswith("}oMath") for x in el.iter())}
            self.paras.append(tag)
            tag["loose"] = kind == "figure" or el.find(W + "pPr/" + W + "framePr") is not None or self._floating(el, W)
            if tag["loose"]:
                if _bare(text):
                    self.loose.append((len(self.paras) - 1, _bare(text)))
                continue
            for k, (t, a, b) in enumerate(toks(text)):
                if k == 0:
                    self.start[len(self.tok)] = len(self.paras) - 1
                self.tok.append(t); self.para.append(len(self.paras) - 1); self.a.append(a); self.b.append(b)
        for tbl in body.iter(W + "tbl"):
            row = ()
            for tr in tbl.findall(W + "tr"):
                if not _on(tr.find(W + "trPr/" + W + "tblHeader"), W):
                    break
                row += tuple(t for p in tr.iter(W + "p") for t in _bare(shown(p)))
            if row:
                self.heads.add(row)
        for root in notes:
            for p in root.iter(W + "p"):
                if _bare(shown(p)):
                    self.loose.append((-1, _bare(shown(p))))

    @staticmethod
    def _hidden(r, W, LO, styles):
        rpr = r.find(W + "rPr")
        if rpr is None:
            return False
        v = rpr.find(W + "vanish")
        if v is not None:
            return _on(v, W)
        rs = rpr.find(W + "rStyle")
        return rs is not None and LO._style_flag(styles, rs.get(W + "val"), "hidden")

    @staticmethod
    def _floating(el, W):
        return any(t.find(W + "tblPr/" + W + "tblpPr") is not None for t in el.iterancestors(W + "tbl"))

    @staticmethod
    def _numbered_styles(root, W):
        own, based = {}, {}
        for s in root.iter(W + "style"):
            sid = s.get(W + "styleId")
            n = s.find(W + "pPr/" + W + "numPr")
            b = s.find(W + "basedOn")
            i = n.find(W + "numId") if n is not None else None
            own[sid] = None if n is None else (i is None or i.get(W + "val") != "0")
            based[sid] = b.get(W + "val") if b is not None else None
        out = set()
        for sid in own:
            at, seen = sid, set()
            while at and at not in seen:
                seen.add(at)
                if own.get(at) is not None:
                    if own[at]:
                        out.add(sid)
                    break
                at = based.get(at)
        return out


def _shape(words):
    """The words with each number as #, so "Page 3 of 12" is the same footer on every page."""
    return tuple("#" if re.fullmatch(r"\d+|[ivxl]+", w) else w for w in words)


# ------------------------------------------------------------------ the PDF
def read(pdf):
    """The PDF's pages as pagesent reads them, with "skip" (headers and footers) and "bare": {page: whether a picture or a
    drawing fills part of it} of each page with no words of its own."""
    import pagesent as PS
    import pypdfium2 as pdfium
    doc = PS.read(pdf)
    doc["skip"] = PS.running(doc)
    seen = {}
    for i, k in doc["skip"]:
        seen.setdefault(_shape(_bare(doc["pages"][i]["lines"][k]["text"])), set()).add(i)
    doc["once"] = {(i, k) for i, k in doc["skip"] for w in [_shape(_bare(doc["pages"][i]["lines"][k]["text"]))]     # stands apart, and is on no other
                   if len(seen[w]) == 1 and set(w) - {"#", "page", "of"}}                                          # page: a short heading, say
    doc["bare"] = {}
    empty = [i for i, p in enumerate(doc["pages"]) if not body_lines(doc, i, once=True)]
    d = pdfium.PdfDocument(pdf)
    try:
        doc["toc"] = []
        for b in d.get_toc():
            dest = b.get_dest()
            doc["toc"].append((" ".join((b.get_title() or "").split()), dest.get_index() if dest is not None else None))
        for i in empty:
            page = d[i]
            w, h = page.get_size()
            big = 0.0
            for o in page.get_objects(max_depth=3):
                if o.type == 1:                                     # text
                    continue
                try:
                    x1, y1, x2, y2 = o.get_bounds()
                except Exception:  # noqa: BLE001  an object with no box covers nothing
                    continue
                big = max(big, max(0.0, min(x2, w) - max(x1, 0)) * max(0.0, min(y2, h) - max(y1, 0)) / (w * h))
            doc["bare"][i] = big > 0.05
            page.close()
    finally:
        d.close()
    return doc


def body_lines(doc, i, margins=(), marking="", once=False, text=""):
    """The page's own lines (index, line): not its header, footer or page marking. once: with a line at the page's edge that
    is on no other page. text (all of Word's words): with a line at the edge that goes on into the page's text in Word, so a
    table row or a last line that reads like another page's is not taken for a header."""
    import finalcheck as FC
    p = doc["pages"][i]
    marks = [re.compile(r"\b" + r"\W+".join(map(re.escape, m.split()[:8])), re.I) for m in (FC.PAGE_MARK, marking) if m and m.split()]
    out = []
    for k, ln in enumerate(p["lines"]):
        if (i, k) in doc["skip"] and not text and not (once and (i, k) in doc["once"]):
            continue
        cut = min((m.start() for m in (rx.search(ln["text"]) for rx in marks) if m), default=None)
        if cut is not None:                                            # the marking, at times on the end of the text's last line
            ln = dict(ln, text=ln["text"][:cut], b=ln["a"] + cut)
        w = _bare(ln["text"])
        if not w:
            continue
        edge = ln["box"][1] < 0.15 * p["h"] or ln["box"][3] > 0.85 * p["h"]
        if edge and (margins and _shape(w) in margins or (i, k) in doc["skip"] and not set(_shape(w)) - {"#", "page", "of"}):
            continue
        out.append((k, ln))
    if text:
        own = [n for n, (k, _ln) in enumerate(out) if (i, k) not in doc["skip"]]
        if not own:
            return []
        lo, hi = own[0], own[-1]
        while lo and _goes_on(_bare(out[lo - 1][1]["text"]), _near_words(out[lo:]), text):
            lo -= 1
        while hi + 1 < len(out) and " " + " ".join(_near_words(out[:hi + 1], True) + _bare(out[hi + 1][1]["text"])) + " " in text:
            hi += 1
        out = [x for n, x in enumerate(out) if lo <= n <= hi and (n in own or n < own[0] or n > own[-1] or " " + " ".join(_bare(x[1]["text"])) + " " in text)]
    return out


def _near_words(rows, last=False, n=6):
    """The first (or last) words of the lines."""
    got = ()
    for _k, ln in (reversed(rows) if last else rows):
        got = _bare(ln["text"]) + got if last else got + _bare(ln["text"])
        if len(got) >= n:
            break
    return got[-n:] if last else got[:n]


def _goes_on(words, then, text):
    """Whether the line and what follows it are together in Word, with or without the number Word made for it."""
    for cut in range(0, min(6, len(words))):
        if cut and not _LIST_NO.match(words[cut - 1]):
            break
        if " " + " ".join(words[cut:] + then) + " " in text:
            return True
    return False


# ------------------------------------------------------------------ putting the two beside each other
def _run(a, i, b, j, most):
    n = 0
    while n < most and i + n < len(a) and j + n < len(b) and a[i + n] == b[j + n]:
        n += 1
    return n


def _resync(a, i, b, j, reach):
    """The nearest place after (i, j) where the two go on together: the more words are passed over, the longer the run
    that is asked for, so a phrase the volume often repeats is not taken for the place."""
    at = {}
    for q in range(j, min(len(b) - 2, j + reach)):
        at.setdefault((b[q], b[q + 1], b[q + 2]), []).append(q)
    best = None
    for p in range(i, min(len(a) - 2, i + reach)):
        if best is not None and p - i >= best[0]:
            break
        for q in at.get((a[p], a[p + 1], a[p + 2]), ()):
            cost = (p - i) + (q - j)
            if best is not None and cost >= best[0]:
                break
            need = max(3, min(30, cost // 3))
            n = _run(a, p, b, q, need)
            if n >= need or p + n == len(a) and q + n == len(b):
                best = (cost, p, q)
                break
    return best and best[1:]


def align(a, b):
    """[(a1, a2, b1, b2)] the stretches of the two word lists that are not the same."""
    out, i, j = [], 0, 0
    while True:
        while i < len(a) and j < len(b) and a[i] == b[j]:
            i += 1; j += 1
        if i == len(a) and j == len(b):
            return out
        got = None
        for reach in (400, 4000, max(len(a), len(b)) + 1):
            got = _resync(a, i, b, j, reach)
            if got:
                break
        p, q = got or (len(a), len(b))
        if p > i and q > j and (p - i) * (q - j) <= 1500000:
            for tag, x1, x2, y1, y2 in SequenceMatcher(None, a[i:p], b[j:q], autojunk=False).get_opcodes():
                if tag != "equal":
                    out.append((i + x1, i + x2, j + y1, j + y2))
        else:
            out.append((i, p, j, q))
        i, j = p, q


def _place_page(words, index, expected):
    """(where in the Word words the page begins, the share of it found there)."""
    n = len(words) - 3
    if n < 1:
        return expected, 1.0
    votes = {}
    for i in range(n):
        hits = index.get(tuple(words[i:i + 4]))
        if not hits:
            continue
        if len(hits) > 40:
            m = bisect.bisect_left(hits, expected + i)
            hits = hits[max(0, m - 10):m + 10]
        for h in hits:
            votes.setdefault((h - i) // 25, []).append(h - i)
    if not votes:
        return None, 0.0
    size = {k: len(v) + len(votes.get(k + 1, ())) for k, v in votes.items()}
    top = max(size.values())
    k = min((k for k, v in size.items() if v >= 0.9 * top), key=lambda k: abs(k * 25 - expected))
    offs = votes[k] + votes.get(k + 1, [])
    return int(statistics.median_low(offs)), min(1.0, top / n)


def _slides(words, i, j):
    """The same difference read a little earlier or later: [(i, j)], when the words before or after it repeat."""
    out = [(i, j)]
    x, y = i, j
    while x > 0 and y > x and words[x - 1] == words[y - 1] and len(out) < 40:
        x -= 1; y -= 1
        out.append((x, y))
    x, y = i, j
    while y < len(words) and y > x and words[x] == words[y] and len(out) < 80:
        x += 1; y += 1
        out.append((x, y))
    return out


def _sentence(pages, one, many):
    return one.format(pages[0]) if len(pages) == 1 else many.format(f"{pages[0]} to {pages[-1]}")


def _groups(nums):
    out = []
    for n in nums:
        if out and out[-1][-1] == n - 1:
            out[-1].append(n)
        else:
            out.append([n])
    return out


def compare(docx, pdf, marking="", doc=None):
    """{"words": [place], "pages": [{"kind", "page", "say"}], "extra": [pages], "unread": [pages], "unlike", "later"}
    place: {"page", "spans": [[page, first char, end char]], "pdf": the words there, "word": [{"n", "text", "marks"}]}"""
    doc = doc if doc is not None else read(pdf)
    w = _Word(docx)
    out = {"words": [], "pages": [], "extra": [], "unread": [i + 1 for i, big in sorted(doc["bare"].items()) if big], "unlike": False,
           "later": saved_later(docx, pdf)}
    pages, text = {}, " " + " ".join(w.tok) + " "
    for i in range(len(doc["pages"])):
        if i in doc["bare"]:
            continue
        pages[i] = [(t, i, ln["a"] + a, ln["a"] + b) for _k, ln in body_lines(doc, i, w.margins, marking, text=text) for t, a, b in toks(ln["text"])]
    pages = {i: v for i, v in pages.items() if v}
    loose = _pull(pages, w, text)
    pages = {i: v for i, v in pages.items() if v}
    index = {}
    for q in range(len(w.tok) - 3):
        index.setdefault(tuple(w.tok[q:q + 4]), []).append(q)
    starts, expected, found = {}, 0, 0
    for i, ws in pages.items():
        words = [x[0] for x in ws]
        at, share = _place_page(words, index, expected)
        if at is None or share < 0.3:
            blankish = _LEFT_BLANK.search(doc["pages"][i]["text"]) and len(ws) < 20
            if len(words) < 12 or blankish:
                at = expected                                          # too few words to say where: read in its place
                if blankish and not share:
                    continue
            else:
                out["extra"].append(i + 1)
                continue
        else:
            found += share * len(words)
        twin = next((k for k, s in starts.items() if len(words) >= 12 and abs(s - at) <= 0.2 * len(words)
                     and SequenceMatcher(None, [x[0] for x in pages[k]], words, autojunk=False).quick_ratio() > 0.8), None)
        if twin is not None:
            out["pages"].append({"kind": "repeated", "page": i + 1, "say": f"Page {i + 1} repeats page {twin + 1}."})
            continue
        starts[i] = at
        expected = at + len(words)
    total = sum(len(v) for v in pages.values())
    if total and found < 0.5 * total and found < 0.5 * len(w.tok) and total >= 30:
        return dict(out, unlike=True, pages=[], extra=[])
    order = _order(starts, out)
    _words(doc, w, pages, order, starts, out, loose)
    out["pages"].sort(key=lambda x: x["page"])
    return out


def _order(starts, out):
    """The pages in the Word file's order; the ones that are not in theirs are named in out."""
    now = list(starts)
    want = sorted(now, key=lambda i: (starts[i], i))
    here = dict(zip(now, want))                                        # the page that belongs where each one is
    swapped = {i for i in now if here[i] != i and here[here[i]] == i}
    for i in sorted(swapped):
        if i < here[i]:
            out["pages"].append({"kind": "swapped", "page": i + 1, "also": here[i] + 1, "say": f"Pages {i + 1} and {here[i] + 1} are swapped."})
    rank = {p: k for k, p in enumerate(want)}
    rest = [p for p in now if p not in swapped]
    tails, chain = [], []                                              # the longest run already in order stays; the others moved
    for p in rest:
        k = bisect.bisect_left(tails, rank[p])
        run = (chain[k - 1] if k else []) + [p]
        if k == len(tails):
            tails.append(rank[p]); chain.append(run)
        else:
            tails[k] = rank[p]; chain[k] = run
    stay = set(chain[-1]) if chain else set()
    for g in _groups([p + 1 for p in rest if p not in stay]):
        k = rank[g[0] - 1]
        where = f"after page {want[k - 1] + 1}" if k else f"before page {next(p for p in want if p + 1 not in g) + 1}"
        out["pages"].append({"kind": "order", "page": g[0], "say": _sentence(g, "Page {} is out of order: it belongs ", "Pages {} are out of order: they belong ") + where + "."})
    return want


def _pull(pages, w, text):
    """Takes the words of text boxes, frames and notes out of the pages, where they stand among the text of another
    paragraph. Returns them with whether each was found: [[paragraph or -1, words, found]]."""
    out = [[n, words, False] for n, words in w.loose]
    whole = "".join(text.split())                                      # with no spaces, so a word broken over two lines is found

    def flat(ws):
        ends, n = {0: 0}, 0
        for k, x in enumerate(ws):
            n += len(x[0]); ends[n] = k + 1
        return "".join(x[0] for x in ws), ends
    have = {i: flat(ws) for i, ws in pages.items()}
    for x in sorted(out, key=lambda x: -len(x[1])):
        say = "".join(x[1])
        if len(x[1]) < 3 or say in whole:                              # too short, or in the text too: settled word by word
            continue
        for i, (run, ends) in have.items():
            at = run.find(say)
            if at < 0 or at not in ends or at + len(say) not in ends:
                continue
            k, j = ends[at], ends[at + len(say)]
            if x[0] < 0 and k and pages[i][k - 1][0].isdigit():        # a note's own number
                k -= 1
            del pages[i][k:j]
            have[i] = flat(pages[i])
            x[2] = True
            break
    return out


def _words(doc, w, pages, order, starts, out, loose):
    flow = [x for i in order for x in pages[i]]
    A, B = [x[0] for x in flow], w.tok
    first = {}                                                         # where each page begins in the flow
    n = 0
    for i in order:
        first[n] = i; n += len(pages[i])
    usual = max(40, 0.5 * statistics.median([len(pages[i]) for i in order])) if order else 40
    furniture, text = {}, " " + " ".join(B) + " "

    def edge_words(i):
        if i not in furniture and 0 <= i < len(doc["pages"]):
            own = {k for k, _ln in body_lines(doc, i, w.margins, text=text)}
            furniture[i] = " " + " ".join(t for k, ln in enumerate(doc["pages"][i]["lines"]) if k not in own for t in _bare(ln["text"])) + " "
        return furniture.get(i, "")

    def page_at(k):
        return flow[min(max(k, 0), len(flow) - 1)][1] if flow else 0
    found = []
    for a1, a2, b1, b2 in align(A, B):
        if "".join(A[a1:a2]) == "".join(B[b1:b2]):                     # a hyphen at a line's end, a word set in two pieces
            continue
        ks = _only_pdf(w, A, a1, a2, B, b1, b2, loose)
        if not ks and b1 == b2 or ks and _same(w, A, a1, a2, B, b1, b2):
            continue
        if not ks:                                                     # only in Word
            if _gone(w, order, first, len(flow), doc, B, a1, b1, b2, usual, out, a1 == a2):
                continue
            say = " " + " ".join(B[b1:b2]) + " "
            if any(say in edge_words(page_at(a1) + d) for d in (0, 1, -1)):
                continue                                               # a line taken for a header: it is on the page
        paras = [w.paras[w.para[q]] for q in range(b1, min(b2, len(B)))] or [w.paras[w.para[min(b1, len(B) - 1)]]] if B else []
        if any(p["math"] for p in paras):
            continue
        contents = paras and all(p["kind"] == "toc" or re.search(r"\.{4,}", p["text"]) for p in paras)
        if contents and all(re.fullmatch(LABEL, x, re.I) for x in [A[k] for k in ks] + B[b1:b2]):
            continue                                                   # the contents check has its own line
        found.append((ks or list(range(a1, a2)), a1, b1, b2))
    # words of a text box or a note that the page has in pieces
    extra = {}
    for f in found:
        if f[2] == f[3]:
            for k in f[0]:
                extra.setdefault(flow[k][1], []).append(k)
    for x in loose:
        if x[2]:
            continue
        for page, ks in extra.items():
            have = [A[k] for k in ks]
            if all(have.count(t) >= x[1].count(t) for t in set(x[1])):
                for t in x[1]:
                    k = next(k for k in ks if A[k] == t)
                    ks.remove(k)
                    for f in found:
                        if k in f[0]:
                            f[0].remove(k)
                x[2] = True
                break
    found = [f for f in found if f[0] or f[3] > f[2]]
    whole = " " + " ".join(A) + " "
    joined = []
    for f in found:                                                    # a few words apart is one place
        if joined and f[2] - joined[-1][3] <= 3 and f[1] - (joined[-1][0][-1] + 1 if joined[-1][0] else joined[-1][1]) <= 3 \
                and page_at(f[1]) == page_at(joined[-1][1]):
            joined[-1] = (joined[-1][0] + f[0], joined[-1][1], joined[-1][2], f[3])
        else:
            joined.append(f)
    for ks, a1, b1, b2 in joined:
        near = ks or [k for k in (a1 - 1, a1) if 0 <= k < len(flow)]
        page = flow[near[0]][1] + 1 if near else 1
        out["words"].append({"page": page, "spans": _spans(flow, near), "pdf": " ".join(doc["pages"][flow[k][1]]["text"][flow[k][2]:flow[k][3]] for k in ks[:40]),
                             "word": _beside(w, b1, b2)})
    for n_, words, used in loose:
        if used or n_ < 0 or f" {' '.join(words)} " in whole or any(f" {' '.join(words)} " in edge_words(i) for i in range(len(doc["pages"]))):
            continue
        q = next((q for q in range(len(B)) if w.para[q] >= n_), len(B) - 1)
        page = next((i for i in reversed(order) if starts[i] <= q), order[0]) + 1 if order else 1
        p = w.paras[n_]
        if page in out["unread"] or not flow:
            continue
        out["words"].append({"page": page, "spans": [], "pdf": "", "word": [{"n": p["n"], "text": p["text"], "marks": [[a, b] for _t, a, b in toks(p["text"])]}]})
    out["words"].sort(key=lambda x: x["page"])


def _gone(w, order, first, end, doc, B, a1, b1, b2, usual, out, slide):
    """Words only in Word where one page ends and the next begins: a page that is missing, or one that could not be read."""
    for x, y in _slides(B, b1, b2) if slide else [(b1, b2)]:
        k = a1 + (x - b1)
        if k not in first and k != end:
            continue
        after = first.get(k)
        before = next((order[n - 1] for n, i in enumerate(order) if i == after and n), None) if after is not None else (order[-1] if order else None)
        lo, hi = (before if before is not None else -1), (after if after is not None else len(doc["pages"]))
        if any(lo < u - 1 < hi for u in out["unread"]):
            return True
        if y - x < usual:
            return False
        each = 2 * usual if usual > 40 else y - x
        n = max(1, round((y - x) / each))
        where = f"after page {before + 1}" if before is not None else "before page 1"
        out["pages"].append({"kind": "missing", "page": (before if before is not None else 0) + 1, "word": _beside(w, x, y),
                             "say": f"A page is missing {where}." if n == 1 else f"About {n} pages are missing {where}."})
        return True
    return False


def _only_pdf(w, A, a1, a2, B, b1, b2, loose):
    """The words of the PDF in a difference that Word does not account for (their places in A)."""
    if a1 == a2:
        return []
    if b1 == b2:
        for x, y in _slides(A, a1, a2):                                # the same insertion, read where it means something
            if tuple(A[x:y]) in w.heads:
                return []
    at = w.start.get(b1)
    if at is None and b1 == b2:
        for x, y in _slides(A, a1, a2):
            q = b1 + (x - a1)
            if q in w.start and w.paras[w.start[q]]["numbered"]:
                a1, a2, at = x, y, w.start[q]
                break
    ks = list(range(a1, a2))
    heads = sorted(w.heads, key=len, reverse=True)
    i, left = 0, []
    while i < len(ks):
        rest = tuple(A[k] for k in ks[i:])
        head = next((h for h in heads if rest[:len(h)] == h), None)
        if head:
            i += len(head)
            continue
        hit = None
        for x in loose:
            if x[2]:
                continue
            for cut in (0, 1):                                         # a note's own number comes first
                if rest[cut:cut + len(x[1])] == x[1] and (not cut or rest[0].isdigit()):
                    hit = (x, cut + len(x[1]))
                    break
            if hit:
                break
        if hit:
            hit[0][2] = True
            i += hit[1]
            continue
        left.append(ks[i])
        i += 1
    ks = left
    if at is not None and w.paras[at]["numbered"]:
        n = 0
        while n < len(ks) and n < 9 and (_LIST_NO.match(A[ks[n]]) or A[ks[n]] in w.level_words) and A[ks[n]] != (B[b1] if b2 > b1 else None):
            n += 1
        ks = ks[n:]
    then = w.start.get(b2) if b2 > b1 else None                        # the number of the paragraph that comes next
    if then is not None and w.paras[then]["numbered"]:
        while ks and ks[-1] == a2 - 1 and (_LIST_NO.match(A[ks[-1]]) or A[ks[-1]] in w.level_words) and A[ks[-1]] != B[b2 - 1]:
            ks.pop(); a2 -= 1
    if b1 == b2 and ks and B:
        here = w.para[min(b1, len(B) - 1)]
        if w.paras[here]["note"] and all(A[k].isdigit() for k in ks):
            return []                                                  # a note's raised number
        prev = w.para[b1 - 1] if b1 else 0
        if (b1 in w.start or b1 >= len(B)) and any(p["picture"] or p["loose"] for p in w.paras[max(0, prev - 1):here + 2]) \
                and not (b1 >= len(B) and not any(p["picture"] for p in w.paras[max(0, prev - 1):])):
            return []                                                  # words drawn inside a picture: Word's text does not hold them
    return ks


def _same(w, A, a1, a2, B, b1, b2):
    """A difference that is only a number Word made, or a note's number set against the word."""
    mine, theirs = "".join(A[a1:a2]), "".join(B[b1:b2])
    if w.paras[w.para[b1]]["note"] and mine.startswith(theirs) and mine[len(theirs):].isdigit():
        return True
    at = w.start.get(b1)
    return at is not None and w.paras[at]["numbered"] and mine.endswith(theirs) and bool(re.fullmatch(r"\d+|[a-z]|[ivxl]+", mine[:len(mine) - len(theirs)]))


def _spans(flow, ks):
    out = []
    for k in ks:
        _t, page, a, b = flow[k]
        if out and out[-1][0] == page + 1 and 0 <= a - out[-1][2] <= 3:
            out[-1][2] = b
        else:
            out.append([page + 1, a, b])
    return out[:40]


def _beside(w, b1, b2, most=8):
    """The Word paragraphs at a place, one before and one after, with the words there marked."""
    if not w.tok:
        return []
    qs = list(range(b1, b2)) or [q for q in (b1 - 1, b1) if 0 <= q < len(w.tok)]
    marks = {}
    for q in qs:
        m = marks.setdefault(w.para[q], [])
        if m and w.a[q] - m[-1][1] <= 3:
            m[-1][1] = w.b[q]
        else:
            m.append([w.a[q], w.b[q]])
    here = sorted(marks)[:most]
    lo = next((i for i in range(here[0] - 1, -1, -1) if w.paras[i]["text"]), None)
    hi = next((i for i in range(here[-1] + 1, len(w.paras)) if w.paras[i]["text"]), None)
    return [{"n": w.paras[i]["n"], "text": w.paras[i]["text"], "marks": marks.get(i, [])} for i in ([lo] if lo is not None else []) + here + ([hi] if hi is not None else [])]


def saved_later(docx, pdf):
    """Whether the Word file was saved after the PDF was made: by the times inside the two files, else the files' own."""
    def word():
        with zipfile.ZipFile(docx) as z:
            m = re.search(r"<dcterms:modified[^>]*>([^<]+)<", z.read("docProps/core.xml").decode("utf8", "replace"))
        return datetime.datetime.fromisoformat(m.group(1).strip().replace("Z", "+00:00"))

    def made():
        import pypdfium2 as pdfium
        d = pdfium.PdfDocument(pdf)
        try:
            meta = d.get_metadata_dict() or {}
        finally:
            d.close()
        m = re.match(r"D:(\d{14})(?:([+-])(\d\d)'?(\d\d)|Z)?", meta.get("CreationDate") or "")
        t = datetime.datetime.strptime(m.group(1), "%Y%m%d%H%M%S")
        if m.group(2):
            off = datetime.timedelta(hours=int(m.group(3)), minutes=int(m.group(4)))
            return t.replace(tzinfo=datetime.timezone(off if m.group(2) == "+" else -off))
        return t.astimezone() if not (meta.get("CreationDate") or "").endswith("Z") else t.replace(tzinfo=datetime.timezone.utc)
    try:
        return word() > made() + datetime.timedelta(minutes=1)
    except Exception:  # noqa: BLE001  no times inside: the files' own
        try:
            return os.path.getmtime(docx) > os.path.getmtime(pdf) + 60
        except OSError:
            return False


# ------------------------------------------------------------------ what the PDF alone can tell
def printed(doc):
    """[the page number printed on each page, or ""]: alone on its line, or at the end or start of a line with other words
    (the page marking) when the page before or after goes on from it."""
    import finalcheck as FC
    alone_, mixed = [], []
    for i, p in enumerate(doc["pages"]):
        one, more = [], []
        for k, ln in enumerate(p["lines"]):
            if not (ln["box"][1] < 0.13 * p["h"] or ln["box"][3] > 0.87 * p["h"]):
                continue
            t = " ".join(ln["text"].split())
            m = re.fullmatch(r"(?:page\s+)?[-\u2013]?\s*(" + LABEL + r")\s*[-\u2013]?(?:\s+of\s+\d+)?", t, re.I)
            if m:
                one.append(m.group(1))
                continue
            if (i, k) not in doc["skip"] and not FC._MARKLINE.search(t):
                continue                                               # a line of the text that ends with a number
            for rx in (r"(?:^|\s)(" + LABEL + r")(?:\s+of\s+\d+)?$", r"^(?:page\s+)?(" + LABEL + r")(?=\s)"):
                m = re.search(rx, t, re.I if "page" in rx else 0)
                if m:
                    more.append(m.group(1))
        alone_.append(one); mixed.append(more)

    def split(x):
        m = re.match(r"^(.*?)(\d+)$", x.replace("\u2013", "-"))
        return (m.group(1), int(m.group(2))) if m else None
    out = []
    for i in range(len(alone_)):
        def follows(x):
            s = split(x)
            if s is None:
                return False
            for d in (-1, 1):
                for y in (alone_[i + d] + mixed[i + d]) if 0 <= i + d < len(alone_) else ():
                    if split(y) == (s[0], s[1] + d):
                        return True
            return False
        got = next((x for x in alone_[i] if follows(x)), None) or next((x for x in mixed[i] if follows(x)), None) \
            or (alone_[i][-1] if alone_[i] else "")
        out.append(got.replace("\u2013", "-"))
    return out


def contents(doc):
    """(the contents pages, [{"titles": [the entry's words, read alone and with the line before], "n": its page number}])"""
    pages, out, on = [], [], False
    for i, p in enumerate(doc["pages"]):
        lines = [ln["text"].strip() for _k, ln in body_lines(doc, i)]
        head = any(_CONTENTS.fullmatch(t) for t in lines[:4])
        if not head and not on:
            continue
        got, buf = [], ""
        for t in lines:
            if _CONTENTS.fullmatch(t):
                continue
            whole, last = (buf + " " + t).strip(), 0
            for m in _ENTRY.finditer(whole):
                title = m.group("t").strip(" .")
                own = [title]
                if buf and last == 0 and len(title) > len(buf) and title.startswith(buf):
                    own.append(title[len(buf):].strip())
                got.append({"titles": own, "n": m.group("n").replace("\u2013", "-")})
                last = m.end()
            buf = whole[last:].strip()[-300:]
        if head and got or on and len(got) >= 3:
            pages.append(i); out += got; on = True
        elif not head:
            on = False
    return pages, out


def _headings(doc, skip):
    """{the words of a line, and of the line without its number: [(page index, the line)]}: where each heading could be."""
    out = {}
    for i in range(len(doc["pages"])):
        if i in skip:
            continue
        rows = [" ".join(ln["text"].split()) for _k, ln in body_lines(doc, i, once=True)]
        for k, t in enumerate(rows):
            for t2 in (t, (t + " " + rows[k + 1]) if k + 1 < len(rows) else ""):
                if not t2 or len(t2) > 200:
                    continue
                for key in {_bare(t2), _bare(_NUMBER.sub("", t2))}:
                    if key:
                        out.setdefault(key, []).append((i, t2))
    return out


def _find(heads, title):
    got = heads.get(_bare(title))
    if got:
        return got
    cut = _NUMBER.sub("", title)
    m = _NUMBER.match(title)
    own = _bare(m.group(0)) if m else ()
    # the same words under another number is another heading
    return [(i, t) for i, t in heads.get(_bare(cut), ()) if not own or not _NUMBER.match(t) or _bare(_NUMBER.match(t).group(0)) == own]


def alone(pdf, docx="", doc=None):
    """{"comments": [{"page", "author"}], "blank": [pages], "marks": [{"page", "say"}], "no_marks": True when there are none
    and there should be, "contents": [{"page", "say"}], "has_contents", "numbered": how many entries were compared}"""
    import pdfcomments as PC
    doc = doc if doc is not None else read(pdf)
    out = {"comments": [], "blank": [], "marks": [], "no_marks": False, "contents": [], "has_contents": False, "numbered": 0}
    for c in PC.read(pdf):
        if not c["hidden"] and c.get("reply_to") is None and not c.get("group") and not c.get("state"):
            out["comments"].append({"page": c["page"], "author": c["author"] or "", "note": c["note"] or "", "rect": list(c["rect"])})
    out["blank"] = [i + 1 for i, big in sorted(doc["bare"].items()) if not big]
    toc, entries = contents(doc)
    out["has_contents"] = bool(entries)
    heads = _headings(doc, set(toc))
    want = []
    label = printed(doc)
    for e in entries:
        got = next((g for g in (_find(heads, t) for t in e["titles"]) if g), None)
        if not got:
            continue
        title = next(t for t in e["titles"] if _find(heads, t))
        if not _FIGURES.match(title):
            want.append((title, got))
        have = [label[i] for i, _t in got if label[i]]
        if have:
            out["numbered"] += 1
            if e["n"].casefold() not in [x.casefold() for x in have]:
                page = next(i for i, _t in got if label[i])
                out["contents"].append({"page": page + 1, "say": f"Contents says {e['n']} for {title}; it is on {have[0]}."})
    if not entries and docx:
        seen = set()
        for p in _Word(docx).paras:
            if p["heading"] and re.fullmatch(r"(?i)heading\s?[12]", p["style"]) and p["text"] and p["text"] not in seen:
                seen.add(p["text"])
                got = _find(heads, p["text"])
                if got:
                    want.append((got[0][1] if _bare(_NUMBER.sub("", got[0][1])) == _bare(_NUMBER.sub("", p["text"])) else p["text"], got))
    marks = {}
    for title, page in doc["toc"]:
        for key in {_bare(title), _bare(_NUMBER.sub("", title))}:
            marks.setdefault(key, []).append((page, title))
    if want and not doc["toc"]:
        out["no_marks"] = True
        return out
    for title, got in want:
        if not _find(marks, title):
            out["marks"].append({"page": got[0][0] + 1, "say": f"No bookmark for {title}."})
    for title, page in doc["toc"]:
        got = _find(heads, title)
        if got and page is not None and page not in [i for i, _t in got]:
            out["marks"].append({"page": page + 1, "say": f"The bookmark {title} goes to page {page + 1}; the heading is on page {got[0][0] + 1}."})
    return out


# ------------------------------------------------------------------ the report's section
def _list(nums, k=12):
    nums = list(dict.fromkeys(nums))
    return ", ".join(f"page {n}" for n in nums[:k]) + (f" and {len(nums) - k} more" if len(nums) > k else "")


def _some(rows, k=6):
    return " ".join(x["say"] for x in rows[:k]) + (f" And {len(rows) - k} more." if len(rows) > k else "")


def lines(docx, pdf, line, marking="", words=True):
    """The section's lines. line: finalcheck._line. words False: only what the PDF alone can tell (one file from Quick
    Tools, or a volume that is not a Word file)."""
    import finalcheck as FC
    if not pdf:
        return [line(SECTION, "The PDF against its Word file" if words else "What the PDF alone can tell", FC.NEEDPDF, "Set this volume's PDF to check this. Not a fail: the Word file is checked without it.")]
    out = []

    def add(check, status, detail, places=()):
        out.append(dict(line(SECTION, check, status, detail), **({"places": list(places)[:MOST]} if places else {})))
    try:
        doc = read(pdf)
    except Exception as e:  # noqa: BLE001
        add(WORDS if words else COMMENTS, FC.HUMAN, "The PDF needs a password, so it was not compared." if "password" in str(e).lower() else "The PDF could not be read, so it was not compared.")
        return out
    is_word = words and str(docx).lower().endswith((".docx", ".docm"))
    if is_word:
        try:
            _compared(compare(docx, pdf, marking, doc), add, FC)
        except Exception as e:  # noqa: BLE001
            import diag
            diag.swallowed()
            add(WORDS, FC.HUMAN, f"The PDF could not be compared with the Word file ({type(e).__name__}).")
            is_word = False
    a = alone(pdf, docx if is_word else "", doc)
    cs = a["comments"]
    who = [f"page {c['page']}" + (f", {c['author']}" if c["author"] else "") for c in cs]
    add(COMMENTS, FC.FAIL if cs else FC.PASS, f"{len(cs)} comment{'' if len(cs) == 1 else 's'} left in: " + "; ".join(who[:8]) + (f" and {len(who) - 8} more" if len(who) > 8 else "") + "."
        if cs else "No comment is left in the PDF.", [{"page": c["page"], "rects": [c["rect"]], "say": f"A comment is left in{', by ' + c['author'] if c['author'] else ''}: {c['note']}".rstrip(": ") } for c in cs])
    b = a["blank"]
    add(BLANK, FC.FAIL if b else FC.PASS, (f"Page {b[0]} is blank." if len(b) == 1 else f"{len(b)} pages are blank: {_list(b)}.") if b else "No page is blank.",
        [{"page": n, "say": f"Page {n} is blank."} for n in b])
    add(MARKS, FC.FAIL if a["marks"] or a["no_marks"] else FC.PASS, "This PDF has no bookmarks." if a["no_marks"] else _some(a["marks"]) or "Every heading in the contents has its bookmark."
        if a["has_contents"] or a["marks"] or a["no_marks"] else "Every main heading has its bookmark." if doc["toc"] else "No headings to look for.", a["marks"])
    c = a["contents"]
    if c:
        add(CONTENTS, FC.FAIL, _some(c), c)
    elif not a["has_contents"]:
        add(CONTENTS, FC.HUMAN, "No table of contents found in the PDF.")
    elif not a["numbered"]:
        add(CONTENTS, FC.HUMAN, "No page numbers were found on the pages to hold the contents to.")
    else:
        add(CONTENTS, FC.PASS, "The page numbers match the PDF.")
    return out


def _compared(r, add, FC):
    unread = r["unread"]
    no_text = (f"Page {unread[0]} has no searchable text, so it could not be compared. Look at it beside the Word file." if len(unread) == 1
               else f"{len(unread)} pages have no searchable text, so they could not be compared: {_list(unread)}. Look at them beside the Word file.") if unread else ""
    later = " The Word file was saved after the PDF was made." if r["later"] else ""
    if r["unlike"]:
        add(WORDS, FC.FAIL, UNLIKE + later + (" " + no_text if no_text else ""))
        return
    ws = r["words"]
    if ws:
        add(WORDS, FC.FAIL, f"Different words in {len(ws)} place{'' if len(ws) == 1 else 's'}: {_list([x['page'] for x in ws])}." + later + (" " + no_text if no_text else ""), ws)
    elif unread:
        add(WORDS, FC.HUMAN, no_text, [{"page": n, "say": f"Page {n} has no searchable text."} for n in unread])
    else:
        add(WORDS, FC.PASS, "Every word of the Word file is in the PDF, in order.")
    ps = r["pages"]
    if ps:
        add(PAGES, FC.FAIL, _some(ps) + (later if not ws else ""), ps)
    elif not unread:
        add(PAGES, FC.PASS, "No page is missing, repeated or out of order.")
    if r["extra"]:
        e = r["extra"]
        add(NOT_WORD, FC.HUMAN, (f"Page {e[0]} is not in the Word file." if len(e) == 1 else f"{len(e)} pages are not in the Word file: {_list(e)}.")
            + " Confirm it is meant to be there, such as a customer's form.", [{"page": n, "say": f"Page {n} is not in the Word file."} for n in e])
