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
What the PDF alone can tell, and the report's section, are in finalpdf.py.
Rules only; nothing leaves the PC."""
import bisect
import copy
import datetime
import itertools
import os
import re
import statistics
import unicodedata
import zipfile
from collections import Counter
from difflib import SequenceMatcher

_TOK = re.compile(r"[^\W\d_]+|\d+")          # a number is a word of its own: Word's "1." often runs into the text in a PDF
LABEL = r"(?:[A-Z]{1,4}[-\u2013.])?\d{1,4}(?:[-\u2013.]\d{1,4})?|[ivxl]{1,6}"           # 12, 4-39, I-4, iv
_LIST_NO = re.compile(r"^(?:\d{1,3}|[a-z]|[ivxlc]{1,6})$")
_NUMBER = re.compile(r"^\s*(?:(?:section|volume|appendix|chapter)\s+)?(?:\d+(?:[.-]\d+)*\.?|[A-Z](?:\.\d+)+\.?|[IVX]+\.)\s+", re.I)
_LEFT_BLANK = re.compile(r"(?i)intentionally\s+(?:left\s+)?blank")


def _plain(word):
    return unicodedata.normalize("NFKC", word).casefold()


def toks(text, joined=None):
    """[(word as compared, start, end)]. joined: a printed PDF's (word pattern, {word there: the word it stands for}), from _joined."""
    rx, stands = joined or (_TOK, {})
    return [(stands.get(m.group(0)) or _plain(m.group(0)), m.start(), m.end()) for m in rx.finditer(text or "")]


def _bare(text, joined=None):
    return tuple(t for t, _a, _b in toks(text, joined))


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
                   "note": any(True for _x in el.iter(W + "footnoteReference", W + "endnoteReference")), "note_last": self._note_last(el, W),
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
    def _note_last(el, W):
        """How many notes' marks stand after the paragraph's last word."""
        n = 0
        for x in el.iter(W + "t", W + "footnoteReference", W + "endnoteReference"):
            n = n + 1 if x.tag != W + "t" else 0 if _TOK.search(x.text or "") else n
        return n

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
    seen, doc["same"] = {}, {}
    for i, k in doc["skip"]:
        w = _bare(doc["pages"][i]["lines"][k]["text"])
        doc["same"][w] = doc["same"].get(w, 0) + 1
        seen.setdefault(_shape(_bare(doc["pages"][i]["lines"][k]["text"])), set()).add(i)
    doc["once"] = {(i, k) for i, k in doc["skip"] for w in [_shape(_bare(doc["pages"][i]["lines"][k]["text"]))]     # stands apart, and is on no other
                   if len(seen[w]) == 1 and set(w) - {"#", "page", "of"}}                                          # page: a short heading, say
    doc["bare"] = {}
    empty = [i for i, p in enumerate(doc["pages"]) if not body_lines(doc, i, once=True)]
    d = pdfium.PdfDocument(pdf)
    try:
        doc["toc"], doc["printed"] = [], "print to pdf" in " ".join((d.get_metadata_dict() or {}).values()).lower()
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


# the letters a font draws as one, as Word uses them
_LIGATURES = ("ff", "fi", "fl", "ft", "tt", "ti", "ffi", "ffl", "fft", "tti", "fj", "ffj", "tf", "ttf", "fb", "ffb", "fh", "ffh", "fk", "ffk", "th", "ct", "st")


def _joined(doc, w):
    """Microsoft Print to PDF writes letters a font draws as one (the ff of "officer") as one wrong letter: U+01AF in Aptos,
    U+014C for Calibri's ft. The page looks right; only its text is wrong. A letter Word's file does not have at all is read
    as the letters it stands for when that gives a word the Word file has. For toks: (word pattern, {word there: word}), or None."""
    known = set(w.tok) | {t for _n, words in w.loose for t in words}
    own = {c for p in w.paras for c in p["text"]} | {c for t in known for c in t}
    odd = {c for p in doc["pages"] for c in p["text"] if ord(c) > 255 and c not in own and _plain(c) not in own
           and (unicodedata.category(c)[0] in "LM" or unicodedata.category(c) in ("Sk", "Cn"))}
    if not odd:
        return None
    rx = re.compile("(?:[^\\W\\d_]|[" + "".join(map(re.escape, sorted(odd))) + r"])+|\d+")
    could, votes = {}, Counter()
    for word in {m.group(0) for p in doc["pages"] for m in rx.finditer(p["text"])}:
        signs = sorted(set(word) & odd)
        if not signs or _plain(word) in known:
            continue
        could[word] = []
        for put in itertools.product(_LIGATURES, repeat=len(signs)) if len(signs) < 3 else ():
            as_word = _plain("".join(dict(zip(signs, put)).get(c, c) for c in word))
            if as_word in known:
                could[word].append((as_word, tuple(zip(signs, put))))
        for sign in {x for _t, pairs in could[word] for x in pairs}:
            votes[sign] += 1
    best = {}
    for (c, letters), _n in votes.most_common():
        best.setdefault(c, letters)
    stands = {}
    for word, ways in could.items():
        if ways:
            stands[word] = max(ways, key=lambda x: sum(votes[pair] for pair in x[1]))[0]
        elif best or doc.get("printed"):                               # half a word at a line's end, or a word that does differ. 4.379.0
            stands[word] = _plain("".join(best.get(c, "?" if c in odd else c) for c in word))    # (D81, 2): ? for letters no other word tells
    return (rx, stands) if stands else None


def body_lines(doc, i, margins=(), marking="", once=False, text=""):
    """The page's own lines (index, line): not its header, footer or page marking. once: with a line at the page's edge that
    is on no other page. text (all of Word's words): with a line at the edge that goes on into the page's text in Word, so a
    table row or a last line that reads like another page's is not taken for a header."""
    import finalcheck as FC
    p, joined = doc["pages"][i], doc.get("joined")
    marks = [re.compile(r"\b" + r"\W+".join(map(re.escape, m.split()[:8])), re.I) for m in (FC.PAGE_MARK, marking) if m and m.split()]
    out = []
    for k, ln in enumerate(p["lines"]):
        if (i, k) in doc["skip"] and not text and not (once and (i, k) in doc["once"]):
            continue
        cut = min((m.start() for m in (rx.search(ln["text"]) for rx in marks) if m), default=None)
        if cut is not None:                                            # the marking, at times on the end of the text's last line
            ln = dict(ln, text=ln["text"][:cut], b=ln["a"] + cut)
        w = _bare(ln["text"], joined)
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

        def whole(n):                                                  # a line of the text, and not one that every page has
            words = _bare(out[n][1]["text"], joined)
            return len(words) >= 5 and doc["same"].get(_bare(out[n][1]["text"]), 0) < 3 and " " + " ".join(words) + " " in text
        for n in range(lo - 1, -1, -1):                                # the lines between it and the text come with it
            if whole(n) or n == lo - 1 and _goes_on(_bare(out[n][1]["text"], joined), _near_words(out[lo:], joined=joined), text):
                lo = n
        for n in range(hi + 1, len(out)):
            if whole(n) or n == hi + 1 and " " + " ".join(_near_words(out[:hi + 1], True, joined) + _bare(out[n][1]["text"], joined)) + " " in text:
                hi = n
        out = [x for n, x in enumerate(out) if lo <= n <= hi and (n in own or n < own[0] or n > own[-1] or " " + " ".join(_bare(x[1]["text"], joined)) + " " in text)]
    return out


def _near_words(rows, last=False, joined=None, n=6):
    """The first (or last) words of the lines."""
    got = ()
    for _k, ln in (reversed(rows) if last else rows):
        here = _bare(ln["text"], joined)
        got = here + got if last else got + here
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
            votes.setdefault((h - i) // 25, []).append((i, h - i))
    if not votes:
        return None, 0.0
    size = {k: len({i for i, _o in v + votes.get(k + 1, [])}) for k, v in votes.items()}      # each word once: rows alike repeat nearby
    top = max(size.values())
    k = min((k for k, v in size.items() if v >= 0.9 * top), key=lambda k: abs(k * 25 - expected))
    offs = Counter(o for _i, o in votes[k] + votes.get(k + 1, []))
    return offs.most_common(1)[0][0], min(1.0, top / n)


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
    doc["joined"] = _joined(doc, w)
    pages, text = {}, " " + " ".join(w.tok) + " "
    edge = text + "".join("| " + " ".join(words) + " " for _n, words in w.loose)
    for i in range(len(doc["pages"])):
        if i in doc["bare"]:
            continue
        pages[i] = [(t, i, ln["a"] + a, ln["a"] + b) for _k, ln in body_lines(doc, i, w.margins, marking, text=edge) for t, a, b in toks(ln["text"], doc["joined"])]
    pages = {i: v for i, v in pages.items() if v}
    loose = _pull(doc, pages, w, text)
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
    for x in out["pages"]:                                             # the Word text where the page belongs, for the window
        at = max(0, min(starts.get(x["page"] - 1, 0), len(w.tok) - 1))
        x.setdefault("word", _beside(w, at, min(len(w.tok), at + 12)) if x["page"] - 1 in starts else [])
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


def _pull(doc, pages, w, text):
    """Takes the words of text boxes, frames and notes out of the pages, where they stand among the text of another
    paragraph. Returns them with whether each was found: [[paragraph or -1, words, found]]."""
    out = [[n, words, False] for n, words in w.loose]
    whole = "".join(text.split())                                      # with no spaces, so a word broken over two lines is found

    def flat(ws):
        ends, n = {0: 0}, 0
        for k, x in enumerate(ws):
            n += len(x[0]); ends[n] = k + 1
        return "".join(x[0] for x in ws), ends
    notes = sum(1 for n, _words in w.loose if n < 0)

    def own_number(i, k):
        """Whether the number before the note is the note's own: on its line, or alone on the line above. Printed PDFs put it on
        a line of its own, and it may be left out by now as a page's number: then the number is the last of the text above."""
        ws, text_ = pages[i], doc["pages"][i]["text"]
        if "\n" not in text_[ws[k - 1][3]:ws[k][2]]:
            return True
        alone_ = k < 2 or "\n" in text_[ws[k - 2][3]:ws[k - 1][2]]
        return alone_ and int(ws[k - 1][0]) <= notes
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
            if x[0] < 0 and k and pages[i][k - 1][0].isdigit() and own_number(i, k):        # a note's own number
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
            furniture[i] = " " + " ".join(t for k, ln in enumerate(doc["pages"][i]["lines"]) if k not in own for t in _bare(ln["text"], doc["joined"])) + " "
        return furniture.get(i, "")

    def page_at(k):
        return flow[min(max(k, 0), len(flow) - 1)][1] if flow else 0

    def prose(ks):
        """Whether 8 of the words or more stand on one line of the page: a sentence, not the labels of a picture."""
        n = 0
        for k, last in zip(ks, [None] + ks):
            gap = last is not None and flow[k][1] == flow[last][1] and "\n" not in doc["pages"][flow[k][1]]["text"][flow[last][3]:flow[k][2]]
            n = n + 1 if gap else 1
            if n >= 8:
                return True
        return False
    found = []
    for a1, a2, b1, b2 in align(A, B):
        if "".join(A[a1:a2]) == "".join(B[b1:b2]):                     # a hyphen at a line's end, a word set in two pieces
            continue
        ks = _only_pdf(w, A, a1, a2, B, b1, b2, loose, prose)
        if not ks and b1 == b2 or ks and _same(w, A, a1, a2, B, b1, b2):
            continue
        if not ks:                                                     # only in Word
            if _gone(w, order, first, len(flow), doc, B, a1, b1, b2, usual, out, a1 == a2):
                continue
            say = " " + " ".join(B[b1:b2]) + " "
            whole_line = b2 - b1 >= 4 or b1 in w.start and (b2 in w.start or b2 >= len(B))     # never a word or two a header has too
            if whole_line and any(say in edge_words(page_at(a1) + d) for d in (0, 1, -1)):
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
    stands = (doc.get("joined") or (None, {}))[1]                      # the letters a person sees, not the printed PDF's wrong one
    for ks, a1, b1, b2 in joined:
        near = ks or [k for k in (a1 - 1, a1) if 0 <= k < len(flow)]
        page = flow[near[0]][1] + 1 if near else 1
        out["words"].append({"page": page, "spans": _spans(flow, near), "pdf": " ".join(stands.get(t, t) for t in (doc["pages"][flow[k][1]]["text"][flow[k][2]:flow[k][3]] for k in ks[:40])),
                             "word": _beside(w, b1, b2), "differs": bool(ks), "in_word": b2 > b1})
    for n_, words, used in loose:
        if used or n_ < 0 or f" {' '.join(words)} " in whole or any(f" {' '.join(words)} " in edge_words(i) for i in range(len(doc["pages"]))):
            continue
        q = next((q for q in range(len(B)) if w.para[q] >= n_), len(B) - 1)
        page = next((i for i in reversed(order) if starts[i] <= q), order[0]) + 1 if order else 1
        p = w.paras[n_]
        if page in out["unread"] or not flow:
            continue
        out["words"].append({"page": page, "spans": [], "pdf": "", "differs": False, "in_word": True, "word": [{"n": p["n"], "text": p["text"], "marks": [[a, b] for _t, a, b in toks(p["text"])]}]})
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


def _only_pdf(w, A, a1, a2, B, b1, b2, loose, prose):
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
        if b1 in w.start:                                              # the mark after the last word of the paragraph before
            n = 0
            while n < min(w.paras[prev]["note_last"], len(ks)) and A[ks[n]].isdigit():
                n += 1
            ks = ks[n:]
            if not ks:
                return []
        if (b1 in w.start or b1 >= len(B)) and any(p["picture"] or p["loose"] for p in w.paras[max(0, prev - 1):here + 2]) \
                and not (b1 >= len(B) and not any(p["picture"] for p in w.paras[max(0, prev - 1):])) and not prose(ks):
            return []                                                  # words drawn inside a picture: Word's text does not hold them
    return ks


def _same(w, A, a1, a2, B, b1, b2):
    """A difference that is only a number Word made, or a note's number set against the word."""
    mine, theirs = "".join(A[a1:a2]), "".join(B[b1:b2])
    if b1 < len(B) and w.paras[w.para[b1]]["note"] and mine.startswith(theirs) and mine[len(theirs):].isdigit():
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
