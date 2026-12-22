"""Text check (2.40.0): prove that every piece of text in a customer document reached the review.

Two independent reads are compared word for word:
1. raw_text(path): the file's text read straight from its parts, separately from the program's reader: Word body,
   tables, text boxes, headers, footers, footnotes and endnotes; PowerPoint slides (shapes, tables, SmartArt) and
   speaker notes; Excel cells (shared and inline strings); PDF text on every page.
2. What the review holds: the sentences in Assign (and the headings used as sections).
check() counts the words in each, lists the lines whose words are missing, and says which of them are headings.
Text inside pictures is read only by OCR (AI and ML) and is not part of the typed text check.
Rules only (No AI); nothing leaves the PC.
"""
import collections, os, re, zipfile

WORD = re.compile(r"[A-Za-z0-9]+")
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
S_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def _parse(data):
    from lxml import etree
    return etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False))


def _in_fallback(el):
    return any(a.tag == MC_FALLBACK for a in el.iterancestors())


_W = "{%s}" % W_NS
_W_SPACE = {_W + "tab", _W + "br", _W + "cr", _W + "ptab"}


def w_text(el, owner=None):
    """2.55.0: a Word element's text as it reads: a tab or a line break inside a paragraph is a space (before, the words
    on either side ran together: "pages.Pages", "Offerorsshall"), a non-breaking hyphen is a hyphen. owner: only the
    text of that paragraph (not of a text box paragraph inside it). Works with lxml and the standard library."""
    out = []
    space = (_W + "tab", _W + "br", _W + "cr", _W + "ptab")

    def walk(node):
        for ch in node:
            tag = ch.tag
            if tag == MC_FALLBACK or (owner is not None and tag == _W + "p" and ch is not owner):
                continue
            if tag == _W + "t":
                t = ch.text or ""
                if t and node.tag == _W + "r" and _raised(node):   # UP-A: in, then a raised 3, reads in³ (same length)
                    t = __import__("unitpower").raised_run("".join(out[-8:]), t)
                out.append(t)
            elif node.tag == _W + "r" and tag in space:         # a tab stop in the paragraph's settings is not text
                out.append(" ")
            elif node.tag == _W + "r" and tag == _W + "noBreakHyphen":
                out.append("-")
            walk(ch)
    walk(el)
    return "".join(out)


def _raised(run):
    """Whether a Word run is set Superscript (its own formatting, w:vertAlign)."""
    va = run.find(_W + "rPr/" + _W + "vertAlign")
    return va is not None and va.get(_W + "val") == "superscript"


def w_lines(el):
    """4.204.0 (CF-A): a Word table cell's text with its lines kept: each paragraph is a line, and a line break inside a
    paragraph is one too, so a term cell typed "DEV", line break, "Dev" reads "DEV\nDev" (not "DEVDev" or "DEV Dev").
    Works with lxml and the standard library."""
    out = []

    def walk(node):
        for ch in node:
            tag = ch.tag
            if tag == MC_FALLBACK:
                continue
            if tag == _W + "p" and out:
                out.append("\n")
            if tag == _W + "t":
                out.append(ch.text or "")
            elif node.tag == _W + "r" and tag in (_W + "br", _W + "cr"):
                out.append("\n")
            elif node.tag == _W + "r" and tag in (_W + "tab", _W + "ptab"):
                out.append(" ")
            elif node.tag == _W + "r" and tag == _W + "noBreakHyphen":
                out.append("-")
            walk(ch)
    walk(el)
    return "\n".join(x.strip() for x in "".join(out).split("\n")).strip()


def a_text(p):
    """A DrawingML (PowerPoint) paragraph's text: a line break (a:br) inside it is a space."""
    A = "{%s}" % A_NS
    return "".join((x.text or "") if x.tag == A + "t" else " " for x in p.iter() if x.tag in (A + "t", A + "br"))


def _para_text(root, p_tag, t_tags):
    out = []
    for p in root.iter(p_tag):
        if _in_fallback(p):
            continue
        # a paragraph inside a text box inside a paragraph: count it once, as its own line
        if p_tag == _W + "p":
            txt = w_text(p, owner=p)
        elif p_tag == "{%s}p" % A_NS:
            txt = "".join((x.text or "") if x.tag.endswith("}t") else " " for x in p.iter(*t_tags, "{%s}br" % A_NS)
                          if not _in_fallback(x) and _owner_para(x, p_tag) is p)
        else:
            txt = "".join(t.text or "" for t in p.iter(*t_tags) if not _in_fallback(t) and _owner_para(t, p_tag) is p)
        if txt.strip():
            out.append(txt)
    return out


def _owner_para(t, p_tag):
    for a in t.iterancestors():
        if a.tag == p_tag:
            return a
    return None


def raw_text(path):
    """[(where, line)] read straight from the file."""
    ext = os.path.splitext(path)[1].lower()
    out = []
    if ext in (".docx", ".docm"):
        with zipfile.ZipFile(path) as z:
            for n in sorted(z.namelist()):
                m = re.match(r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$", n)
                if not m:
                    continue
                root = _parse(z.read(n))
                for line in _para_text(root, f"{{{W_NS}}}p", (f"{{{W_NS}}}t",)):
                    out.append((m.group(1), line))
    elif ext in (".pptx", ".pptm"):
        with zipfile.ZipFile(path) as z:
            def num(n):
                d = re.findall(r"\d+", n)
                return int(d[-1]) if d else 0
            for n in sorted(z.namelist(), key=lambda n: (n.split("/")[1] if "/" in n else n, num(n))):
                m = re.match(r"ppt/(slides/slide|notesSlides/notesSlide|diagrams/data)(\d+)\.xml$", n)
                if not m:
                    continue
                where = {"slides/slide": "slide", "notesSlides/notesSlide": "notes", "diagrams/data": "SmartArt"}[m.group(1)] + " " + m.group(2)
                root = _parse(z.read(n))
                for line in _para_text(root, f"{{{A_NS}}}p", (f"{{{A_NS}}}t",)):
                    if where.startswith("notes") and re.fullmatch(r"\d+", line.strip()):
                        continue                              # the slide number placeholder on the notes page
                    out.append((where, line))
    elif ext in (".xlsx", ".xlsm"):
        with zipfile.ZipFile(path) as z:
            if "xl/sharedStrings.xml" in z.namelist():
                root = _parse(z.read("xl/sharedStrings.xml"))
                for si in root.iter(f"{{{S_NS}}}si"):
                    txt = "".join(t.text or "" for t in si.iter(f"{{{S_NS}}}t") if t.getparent().tag != f"{{{S_NS}}}rPh")
                    if txt.strip():
                        out.append(("cells", txt))
            for n in sorted(z.namelist()):
                if re.match(r"xl/worksheets/sheet\d+\.xml$", n):
                    root = _parse(z.read(n))
                    for is_ in root.iter(f"{{{S_NS}}}is"):
                        txt = "".join(t.text or "" for t in is_.iter(f"{{{S_NS}}}t"))
                        if txt.strip():
                            out.append((os.path.basename(n), txt))
    elif ext == ".pdf":
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(path)
        try:
            for i in range(len(pdf)):
                page = pdf[i]
                tp = page.get_textpage()
                for line in (tp.get_text_range() or "").splitlines():
                    if line.strip():
                        out.append((f"p.{i + 1}", line))
                tp.close(); page.close()
        finally:
            pdf.close()
    return out


def content_text(path):
    """raw_text without page furniture (2.57.0, user 2026-10-28): headers and footers are not text of the review, so
    they are not checked, not shown as text to add and never part of a selection. Word: the header and footer parts.
    PDF: the lines pagesent.running finds (repeated at the top or bottom of pages, page numbers, short lines standing
    apart in the margins)."""
    raw = raw_text(path)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".docx", ".docm"):
        return [(w, l) for w, l in raw if not re.match(r"(header|footer)\d*$", w)]
    if ext == ".pdf":
        try:
            import pagesent as PS
            d = PS.doc_of(path)
            furn = {(f"p.{pi + 1}", PS._norm(d["pages"][pi]["lines"][li]["text"])) for pi, li in d.get("skip", ())}
        except Exception:
            return raw
        return [(w, l) for w, l in raw if (w, PS._norm(l)) not in furn]
    return raw


LIST_MARK = re.compile(r"^\s*(?:\(?(?:[a-z]|[ivx]{1,4}|\d{1,2})[.)]|[-\u2022\u25aa\u25cf\u2013*])\s+", re.I)   # 2.51.0: (719) is not a list mark
TRAIL = re.compile(r"[;,]\s*(?:and|or)\s*$", re.I)


def norm(line):
    """What the reader keeps of a line: list markers ((a), 1., bullets) and a trailing '; and' are not text."""
    return TRAIL.sub("", LIST_MARK.sub("", line or ""))


def line_words(line):
    return [w.lower() for w in WORD.findall(norm(line))]


def words(lines):
    return collections.Counter(w for _where, t in lines for w in line_words(t))


def _looks_heading(line):
    """The compliance reader's own heading test (numbered sections, SECTION L, all-caps titles)."""
    try:
        import compliance as C
        return bool(C._is_heading(line) or C._section_from_line(line, ("", "")))
    except Exception:
        return False


TRIVIAL = {"and", "or", "the", "of", "a", "an", "to", "in", "on", "for", "by", "with"}


def _seq(raw):
    """The file's words in reading order, with where each came from: [(word, line index, start, end)] and the lines."""
    seq, lines = [], []
    for where, line in raw:
        n = norm(line)
        li = len(lines)
        lines.append((where, n.strip(), n))
        for m in WORD.finditer(n):
            seq.append((m.group(0).lower(), li, m.start(), m.end()))
    return seq, lines


def check(path, items, headings=(), reader_chunks=None):
    """Compare one file's text with what the review holds for it, word by word in reading order.
    items: the matrix rows of this file (text and lead); headings: [{num, title}] used as sections.
    Each review sentence is matched to its place in the file; headings the reader uses as section titles are marked;
    what is left is missing. Returns {"file", "words", "in_review", "in_headings", "missing", "pct",
    "lines": [(where, text, kind)], "reader_missing"}: kind "missing" (text = the words not in the review, as written)
    or "heading" (a section title)."""
    raw = content_text(path)
    seq, lines = _seq(raw)
    words_ = [w for w, *_ in seq]
    n = len(words_)
    cover = [0] * n                                   # 0 not in the review, 1 a sentence, 2 a section title
    # 4.102.3 (open item B23): where each word and each pair of words stands, and each line's own words, found once.
    # Before, every sentence looked through every place its first word stands and every heading line through every
    # word of the file, so the time grew with the square of the document (28 to 50 s for 300 pages; now under a second).
    at, at2 = collections.defaultdict(list), collections.defaultdict(list)
    for i, w in enumerate(words_):
        at[w].append(i)
        if i + 1 < n:
            at2[w, words_[i + 1]].append(i)
    by_line = collections.defaultdict(list)
    for k, (w, li, s0, e0) in enumerate(seq):
        by_line[li].append((k, w, s0, e0))
    resume = {}                                       # a run of words asked for before: its first place, and where to go on

    def mark(ws, val, split=True):
        if not ws:
            return False
        if split and not _mark_exact(ws, val) and len(ws) > 6:
            # 2.51.0: the reader and the raw read can differ in a word or two (a list mark, a joined line): mark the
            # sentence in pieces so a small difference does not leave the whole sentence looking missing
            for k in range(0, len(ws), 4):            # six-word pieces: long enough not to match some other sentence
                piece = ws[k:k + 6]
                if len(piece) >= 4:
                    mark(piece, val, split=False)
            return True
        return _mark_exact(ws, val) if not split else True

    def _places(ws):
        """Every place ws could start, in reading order: where its rarest pair of words stands (its one word, if one)."""
        if len(ws) == 1:
            return at.get(ws[0], ()), 0
        j = min(range(len(ws) - 1), key=lambda i: len(at2.get((ws[i], ws[i + 1]), ())))
        return at2.get((ws[j], ws[j + 1]), ()), j

    def _mark_exact(ws, val):
        # the first place the words stand with a word not yet in the review; else the first place they stand at all.
        # A place wholly in the review stays so: the same words asked for again go on from where the last look stopped.
        key = tuple(ws)
        first, i = resume.get(key, (None, 0))
        places, j = _places(ws)
        best = None
        while i < len(places):
            p = places[i] - j
            if p >= 0 and words_[p:p + len(ws)] == ws:
                first = p if first is None else first
                if any(c == 0 for c in cover[p:p + len(ws)]):
                    best = p
                    break
            i += 1
        resume[key] = (first, i)
        best = first if best is None else best
        if best is None:
            return False
        for k in range(best, best + len(ws)):
            if cover[k] == 0:
                cover[k] = val
        return True

    for li, (where, text, _n) in enumerate(lines):     # headings the reader uses as section titles
        if text and _looks_heading(text):
            for k, *_x in by_line.get(li, ()):
                if cover[k] == 0:
                    cover[k] = 2
    for it in items:
        # 2.70.0: a list's lead-in is a sentence of its own; the lead its items carry no longer counts as reading it
        mark(line_words(it.get("orig_text") or it.get("text") or ""), 1)   # 2.55.0: a fixed sentence matches the page as read
    titles = set()
    for it in items:
        titles.add(((it.get("section") or "") + " " + (it.get("section_title") or "")).strip())
    for h in headings:
        titles.add(((h.get("num") or "") + " " + (h.get("title") or "")).strip())
    for t in titles:
        mark(line_words(t), 2)
    out_lines, missing = [], 0
    # 2.56.1: a line the review already holds elsewhere (a header or footer on every page of a PDF, boilerplate said
    # again) is a repeat, not missing text: counted as in the review, never added a second time
    bank = "|" + "|".join(" " + " ".join(line_words(it.get("orig_text") or it.get("text") or "")) + " " for it in items) + "|"
    for li, ks in by_line.items():
        gap = [k for k, *_x in ks if cover[k] == 0]
        if gap and (" " + " ".join(words_[k] for k in gap) + " ") in bank:
            for k in gap:
                cover[k] = 1
    for li, (where, text, nline) in enumerate(lines):
        ks = by_line.get(li, [])
        gap = [(k, w, s0, e0) for k, w, s0, e0 in ks if cover[k] == 0]
        real = [g for g in gap if g[1] not in TRIVIAL and not (len(g[1]) == 1 and g[1].isalpha())]
        if real and len(ks) == 1 and len(gap) == 1 and gap[0][1].isdigit() and len(gap[0][1]) <= 4:
            real = []                                  # 2.51.0: a line of one short number (a page number) is not text to assign
        if real:
            missing += len(real)
            out_lines.append((where, (nline.strip() if len(gap) == len(ks) else nline[gap[0][2]:gap[-1][3]].strip()), "missing"))
        elif ks and all(cover[k] == 2 for k, *_ in ks):
            out_lines.append((where, text, "heading"))
    trivial_gaps = sum(1 for k, (w, *_x) in enumerate(seq) if cover[k] == 0) - missing
    counted = n - trivial_gaps
    res = {"file": os.path.basename(path), "words": counted, "in_review": sum(1 for c in cover if c == 1),
           "in_headings": sum(1 for c in cover if c == 2), "missing": missing, "lines": out_lines,
           "pct": 100.0 if not counted else round(100.0 * (counted - missing) / counted, 1)}
    if reader_chunks is not None:                     # the program's reader against the raw read
        rd = collections.Counter(w.lower() for _l, t in reader_chunks for w in WORD.findall(t))
        res["reader_missing"] = sum((words(raw) - rd).values())
    return res


def positions(path, items, new_lines):
    """Where things sit in the file's reading order (2.47.0), so a line added to the review goes in its place and not
    at the end. items: the review rows of this file, in review order; new_lines: the texts being added. Returns
    ({item id: word position}, [word position or None per new line]). Items are matched in order, each after the one
    before when it can be; a new line is matched to text not yet covered by the review."""
    seq, _lines = _seq(content_text(path))
    words_ = [w for w, *_ in seq]
    at = collections.defaultdict(list)
    for i, w in enumerate(words_):
        at[w].append(i)
    cover = [False] * len(words_)

    def find(ws, after=-1, free=False):
        if not ws:
            return None
        hits = [p for p in at.get(ws[0], ()) if words_[p:p + len(ws)] == ws]
        if free:
            hits = [p for p in hits if not all(cover[p:p + len(ws)])] or hits
        later = [p for p in hits if p > after]
        return (later or hits or [None])[0]
    pos, last = {}, -1
    for it in items:
        ws = line_words(it.get("orig_text") or it.get("text") or "")
        p = find(ws, last)
        if p is None:
            continue
        pos[it["id"]] = p
        for k in range(p, min(p + len(ws), len(cover))):
            cover[k] = True
        last = p
    return pos, [find(line_words(t), free=True) for t in new_lines]


def insert_at(all_items, file_name, pos, new_pos):
    """The index in all_items (the whole review) where a new row of file_name at word position new_pos goes: before the
    first row of that file that comes later in the file, else right after the file's last row (else at the end)."""
    last = None
    for i, it in enumerate(all_items):
        if it.get("file") != file_name:
            continue
        p = pos.get(it.get("id"))
        if new_pos is not None and p is not None and p > new_pos:
            return i
        last = i
    return len(all_items) if last is None else last + 1


def summary_text(r):
    if not r["words"]:
        return f"{r['file']}: no typed text (pictures or a scanned file: read with OCR)."
    if not r["missing"]:
        return (f"{r['file']}: all {r['words']} words are in the shred" +
                (f" ({r['in_headings']} as section headings)." if r["in_headings"] else "."))
    return f"{r['file']}: {r['missing']} of {r['words']} words are not in the shred yet ({r['pct']}% covered)."
