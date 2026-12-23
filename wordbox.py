"""Where a Word file's finds are on its own pages (4.288.0, step WP-A of claude/stationkeeper-acronyms-direction.md,
"Word files on Decide in their own look"; his card answers 2026-12-21 17:42 to 17:45 MT).

The rule that keeps today's accuracy (his words 17:40 MT: "the text-finding feature is very accurate, and I don't want to
lose that"): the finds, their counts and their decisions always come from the Word file's own text, as the scan reads
it. The page copy Word makes on this PC (office_pdf, the effort's page copies folder, the one Shred uses) only draws the
pages and says where to put each box. Nothing here reads the copy to find a term.

How a find gets its box: each paragraph of the file (counted as the scan counts them, wordplace) is found on the copy
by its first words, in order (as wordpages does for page numbers). Inside its paragraph a find is the n-th time its
words are written; the same n-th time is looked for on the copy just after the paragraph's start, and its letters'
boxes on the page are joined. A find that cannot be placed (a word split by a hyphen at a line's end, an automatic
number or field, a text box, a header or footer, hidden text) has no box: it still counts and is listed beside the
page. Rules only (No AI); files are only read; nothing leaves the PC."""
import bisect
import os
import re
import unicodedata

_WORD = re.compile(r"\w+")
KEY = 6                      # words of a paragraph looked for on the copy
WINDOW = 20000               # how far ahead of the last paragraph found a paragraph is looked for
SHORT_WINDOW = 400           # a paragraph of one or two words is looked for only close by
NEAR = 400                   # a paragraph found further ahead than this is checked against the next one
_COPIES = {}                 # (pdf, mtime, size) -> the copy's words
_PLACES = {}                 # (path, mtime, pdf, mtime) -> {paragraph n: first word on the copy}


def norm(s):
    return unicodedata.normalize("NFKC", s or "").casefold()


def words_of(text):
    """[(word, start, end)] of a text, the words compared folded (case, ligatures)."""
    return [(norm(m.group()), m.start(), m.end()) for m in _WORD.finditer(text or "")]


def _stamp(path):
    st = os.stat(path)
    return (os.path.abspath(path), st.st_mtime, st.st_size)


def read_copy(pdf):
    """The copy's pages and words: {"sizes": [(w, h)], "texts": [page text], "words": [(word, page index, a, b)]}.
    a and b are the word's letters in its page's text (PDFium's own count, so a letter's box is get_charbox(a))."""
    ck = _stamp(pdf)
    if ck in _COPIES:
        return _COPIES[ck]
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf)
    sizes, texts, words = [], [], []
    try:
        for i in range(len(doc)):
            page = doc[i]
            sizes.append(tuple(page.get_size()))
            tp = page.get_textpage()
            n = tp.count_chars()
            t = (tp.get_text_range(0, n) if n else "").replace("\ufffe", "-")
            texts.append(t)
            words += [(w, i, a, b) for w, a, b in words_of(t)]
            tp.close()
            page.close()
    finally:
        doc.close()
    got = {"sizes": sizes, "texts": texts, "words": words}
    if len(_COPIES) > 4:
        _COPIES.pop(next(iter(_COPIES)))
    _COPIES[ck] = got
    return got


def _find(toks, key, start, window):
    first, n = key[0], len(key)
    end = min(len(toks), start + window)
    j = start
    while j < end:
        try:
            j = toks.index(first, j, end)
        except ValueError:
            return None
        if toks[j:j + n] == key:
            return j
        j += 1
    return None


def anchors(path, pdf, copy=None):
    """{paragraph n: index of its first word among the copy's words}, for every paragraph found on the copy in order."""
    ck = _stamp(path) + _stamp(pdf)
    if ck in _PLACES:
        return _PLACES[ck]
    import wordplace as WP
    copy = copy or read_copy(pdf)
    toks = [w for w, *_x in copy["words"]]
    out, cur = {}, 0
    paras = [(p["n"], [w for w, _a, _b in words_of(p["text"])]) for p in WP.paragraphs(path)]
    paras = [(n, pt) for n, pt in paras if pt]
    for i, (n, pt) in enumerate(paras):
        key = pt[:KEY]
        j = _find(toks, key, cur, WINDOW if len(key) >= 3 else SHORT_WINDOW)
        if j is not None and j - cur > NEAR and not _next_near(toks, paras, i, j):
            j = None                                 # far ahead and the next paragraph is not after it: a false match
        if j is not None:
            out[n] = j
            cur = j + len(key)
    if len(_PLACES) > 4:
        _PLACES.pop(next(iter(_PLACES)))
    _PLACES[ck] = out
    return out


def _next_near(toks, paras, i, j):
    """True when the paragraph after paras[i] (anchored at j) starts soon after it on the copy, or there is none to
    check (the last, or only short ones follow)."""
    for _n, pt in paras[i + 1:i + 4]:
        if len(pt) >= 3:
            nxt = pt[:KEY]
            start = max(j + 1, j + len(paras[i][1]) - 20)       # a word split or joined on the copy
            return _find(toks, nxt, start, NEAR + 20 + len(nxt)) is not None
    return True


def _pattern(pw, a, b):
    """The words a find covers in its paragraph: (first word's index, the words, letters cut off the first word's start
    and off the last word's end), or None when it covers no word."""
    idx = [k for k, (_w, s, e) in enumerate(pw) if e > a and s < b]
    if not idx:
        return None
    i0, i1 = idx[0], idx[-1]
    return i0, tuple(pw[k][0] for k in range(i0, i1 + 1)), max(0, a - pw[i0][1]), max(0, pw[i1][2] - b)


def _nth(seq, pat, start, stop):
    """The places in seq[start:stop] where the words pat start, in order."""
    n = len(pat)
    return [j for j in range(start, max(start, stop - n + 1)) if tuple(seq[j:j + n]) == pat]


def passage_finds(path, key, terms):
    """Every find of the terms in a Word passage ("file (... para a-b)"), as the scan counts them: [{term, n (its
    paragraph), a, b (letters in that paragraph's text), k (its order in the passage)}]. The same rule as the text view
    (acrpages.all_spans), on each paragraph."""
    import acrpages as AG
    import wordplace as WP
    m = WP.SPAN.search(key or "")
    if not m:
        return []
    lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
    tw = AG.twins(terms)
    out = []
    for p in WP.paragraphs(path)[max(0, lo - 1):hi]:
        for t in terms:
            for a, b in AG.spans(p["text"], t, t in tw):
                out.append({"term": t, "n": p["n"], "a": a, "b": b})
    out.sort(key=lambda f: (f["n"], f["a"], -f["b"]))
    for k, f in enumerate(out):
        f["k"] = k
    return out


def place_finds(path, pdf, finds, copy=None, marks=None):
    """Each find's place on the copy: sets f["page"] (index) and f["chars"] (a, b in that page's text), or leaves it
    without (not on the page). Returns how many were placed."""
    import wordplace as WP
    copy = copy or read_copy(pdf)
    toks = [w for w, *_x in copy["words"]]
    anc = marks if marks is not None else anchors(path, pdf, copy)
    paras = {p["n"]: p for p in WP.paragraphs(path)}
    starts = sorted(anc.values())
    placed = 0
    for f in finds:
        p, j0 = paras.get(f["n"]), anc.get(f["n"])
        if p is None or j0 is None:
            continue
        pw = words_of(p["text"])
        k = bisect.bisect_right(starts, j0)
        stop = min(j0 + len(pw) + 40, starts[k] if k < len(starts) else len(toks))   # never into the next paragraph
        pat = _pattern(pw, f["a"], f["b"])
        if pat is None:
            continue
        i0, words, cut0, cut1 = pat
        nth = len(_nth([w for w, _s, _e in pw], words, 0, i0))           # the same words written before it in the paragraph
        here = _nth(toks, words, j0, stop)
        if nth >= len(here):
            continue
        j = here[nth]
        first, last = copy["words"][j], copy["words"][j + len(words) - 1]
        if first[1] != last[1]:
            continue                                                       # split across two pages: not boxed
        a, b = first[2] + cut0, last[3] - cut1
        if b <= a:
            continue
        f["page"], f["chars"] = first[1], (a, b)
        placed += 1
    return placed


def boxes(pdf, wanted):
    """{(page, a, b): [(l, t, r, b) in points from the page's top, one for each line the letters are on]} (PDFium's
    letter boxes joined). wanted: [(page, a, b)]."""
    import pypdfium2 as pdfium
    out = {}
    by = {}
    for pg, a, b in wanted:
        by.setdefault(pg, []).append((a, b))
    doc = pdfium.PdfDocument(pdf)
    try:
        for pg, spans in sorted(by.items()):
            page = doc[pg]
            h = page.get_size()[1]
            tp = page.get_textpage()
            n = tp.count_chars()
            for a, b in spans:
                lines = []
                for k in range(a, min(b, n)):
                    try:
                        l, bo, r, t = tp.get_charbox(k)
                    except Exception:  # noqa: BLE001  a letter with no box (a space PDFium made)
                        continue
                    if r <= l:
                        continue
                    bx = [l, h - t, r, h - bo]
                    mid = (bx[1] + bx[3]) / 2                  # a letter on the same line: its middle inside the line's height
                    if lines and lines[-1][1] - 2 <= mid <= lines[-1][3] + 2 and bx[0] >= lines[-1][0] - 1:
                        ln = lines[-1]
                        ln[0], ln[1], ln[2], ln[3] = min(ln[0], bx[0]), min(ln[1], bx[1]), max(ln[2], bx[2]), max(ln[3], bx[3])
                    else:
                        lines.append(bx)
                if lines:
                    out[(pg, a, b)] = [tuple(x) for x in lines]
            tp.close()
            page.close()
    finally:
        doc.close()
    return out


def page_words(pdf, pg):
    """The words of one page of the copy with their boxes (points from the top): [((l, t, r, b), word)], for a box
    dragged on the page (the words inside it)."""
    copy = read_copy(pdf)
    t = copy["texts"][pg] if 0 <= pg < len(copy["texts"]) else ""
    spans = [(pg, m.start(), m.end()) for m in re.finditer(r"\S+", t)]
    got = boxes(pdf, spans)
    return [(bx[0], t[a:b]) for (p_, a, b), bx in sorted(got.items(), key=lambda kv: kv[0][1]) if bx]


def words_on(pdf, pg):
    """page_words for one page of a PDF, without reading its other pages (4.300.0: a customer's PDF can be long)."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf)
    try:
        tp = doc[pg].get_textpage()
        n = tp.count_chars()
        t = tp.get_text_range(0, n) if n else ""
    finally:
        doc.close()
    got = boxes(pdf, [(pg, m.start(), m.end()) for m in re.finditer(r"\S+", t)])
    return [(bx[0], t[a:b]) for (_p, a, b), bx in sorted(got.items(), key=lambda kv: kv[0][1]) if bx]


def images(pdf, copy=None):
    """The pictures on the copy's pages, in order, without the ones repeated on two or more pages at the same spot (a
    logo in a header): [(page index, (l, t, r, b) in points from the top)]."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as R
    doc = pdfium.PdfDocument(pdf)
    got = []
    try:
        for i in range(len(doc)):
            page = doc[i]
            h = page.get_size()[1]
            for ob in page.get_objects(filter=[R.FPDF_PAGEOBJ_IMAGE], max_depth=2):
                l, bo, r, t = ob.get_bounds()
                got.append((i, (l, h - t, r, h - bo)))
            page.close()
    finally:
        doc.close()
    spot = lambda b: tuple(round(v / 4) for v in b)                      # noqa: E731
    seen = {}
    for i, b in got:
        seen.setdefault(spot(b), set()).add(i)
    return [(i, b) for i, b in got if len(seen[spot(b)]) < 2 and (b[2] - b[0]) * (b[3] - b[1]) > 400]


def layout(path, pdf, wants, pics=True):
    """Everything the pages view needs, read off the window's thread (one PDFium user at a time: foundview.READ_LOCK):
    {"sizes": [(w, h)], "finds": {key: [find with "boxes" when placed]}, "images": [(page, box)]}.
    wants: {passage key: [terms]}. pics=False: no picture markers (a few passages laid out again)."""
    copy = read_copy(pdf)
    anc = anchors(path, pdf, copy)
    finds = {}
    for key, terms in wants.items():
        fs = passage_finds(path, key, terms)
        place_finds(path, pdf, fs, copy, anc)
        finds[key] = fs
    spans = [(f["page"], *f["chars"]) for fs in finds.values() for f in fs if "page" in f]
    got = boxes(pdf, spans) if spans else {}
    for fs in finds.values():
        for f in fs:
            if "page" in f:
                bx = got.get((f["page"], *f["chars"]))
                if bx:
                    f["boxes"] = bx
                else:
                    f.pop("page", None)
    marks = []
    try:
        marks = images(pdf, copy) if pics else []
    except Exception:  # noqa: BLE001  the pages show without picture markers
        __import__("diag").swallowed()
    return {"sizes": copy["sizes"], "finds": finds, "images": marks}
