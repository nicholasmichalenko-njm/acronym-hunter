"""Page numbers for Word places (4.136.0, step P1 of claude/stationkeeper-acronyms-direction.md; his words 2026-12-06
21:06 MT: "I need the page number where things were found").

A Word file holds no page numbers until Word lays it out. The page copy Word makes on this PC (office_pdf, kept in the
effort's page copies folder, the one Assign, Verify, Compare and Redlining use) does: each paragraph of the file, counted
as the scan counts (wordplace), is found on the copy's pages by its first words, in order, so a place gets its page.
Where the number printed on the page differs (a "2-6" in the footer), both are said: "page 14 (printed 2-6)". With no
copy yet, or on a PC without Word: "page not known yet". Kept for the session only; nothing new is saved.
Files are only read. Rules only (No AI); nothing leaves the PC."""
import os
import re

NOT_YET = "page not known yet"
_NAME = re.compile(r"^(.+?\.[A-Za-z0-9]{2,5})(?=\s+\(|$)")
_WORD = re.compile(r"\w+")
_LABEL = re.compile(r"^(?:page\s+)?([A-Z]{0,3}[-–]?\d{1,4}(?:[-–.]\d{1,4})?)(?:\s+of\s+\d+)?$", re.I)
_CACHE = {}                         # (copy path, mtime) -> {"pages": {paragraph n: page}, "printed": {page: label}}
KEY = 6                             # words of a paragraph looked for on the pages
WINDOW = 20000                      # how far ahead of the last paragraph found a paragraph is looked for


def toks(text):
    return _WORD.findall((text or "").casefold())


def copy_of(path, folder):
    """The page copy of a Word file in folder, when it has been made; else ""."""
    if not folder or not path or not path.lower().endswith((".docx", ".docm")) or not os.path.isfile(path):
        return ""
    import office_pdf as OP
    c = OP.copy_path(path, folder)
    return c if os.path.isfile(c) else ""


def _printed(page, h):
    """The number printed in the page's top or bottom band, when the band holds only a page number."""
    tp = page.get_textpage()
    w = page.get_size()[0]
    for y0, y1 in ((0, h * 0.09), (h * 0.91, h)):
        band = tp.get_text_bounded(left=0, bottom=y0, right=w, top=y1) or ""
        for line in band.replace("\r", "\n").split("\n"):
            m = _LABEL.match(" ".join(line.split()))
            if m:
                return m.group(1).replace("–", "-")
    return ""


def read_copy(pdf):
    """Every word of the copy with its page (1-based), and the printed numbers that differ from the page's."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf)
    words, pages, printed = [], [], {}
    try:
        for i in range(len(doc)):
            page = doc[i]
            t = toks(page.get_textpage().get_text_range())
            words += t; pages += [i + 1] * len(t)
            lab = _printed(page, page.get_size()[1])
            if lab and lab != str(i + 1):
                printed[i + 1] = lab
    finally:
        doc.close()
    return words, pages, printed


def _find(words, key, start):
    first, n = key[0], len(key)
    end = min(len(words), start + WINDOW)
    j = start
    while j < end:
        try:
            j = words.index(first, j, end)
        except ValueError:
            return None
        if words[j:j + n] == key:
            return j
        j += 1
    return None


def pages_of(path, pdf):
    """{paragraph n: page} for the Word file, from its copy; the paragraphs not found take the page before them."""
    st = os.stat(pdf)
    ck = (pdf, st.st_mtime, st.st_size)
    if ck in _CACHE:
        return _CACHE[ck]
    import wordplace as WP
    words, pages, printed = read_copy(pdf)
    out, cur, last = {}, 0, 1 if pages else None
    for p in WP.paragraphs(path):
        key = toks(p["text"])[:KEY]
        j = _find(words, key, cur) if key else None
        if j is not None:
            last = pages[j]
            cur = j + len(key)
        if last is not None:
            out[p["n"]] = last
    got = {"pages": out, "printed": printed, "count": max(pages) if pages else 0}
    if len(_CACHE) > 8:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[ck] = got
    return got


def say(page, printed=""):
    if not page:
        return NOT_YET
    return f"page {page}" + (f" (printed {printed})" if printed and printed != str(page) else "")


def page_label(path, loc, folder, term="", nth=0):
    """The page of a Word place in words ("page 14", "page 14 (printed 2-6)", "page not known yet"); "" for a place that
    is not a Word paragraph (a PDF place names its page already)."""
    import wordplace as WP
    if not path or not path.lower().endswith((".docx", ".docm")) or not WP.SPAN.search(loc or ""):
        return ""
    pdf = copy_of(path, folder)
    if not pdf:
        return NOT_YET
    try:
        pl = WP.place(path, loc, term, nth) if term else None
        n = pl["n"] if pl else int(WP.SPAN.search(loc).group(1))
        got = pages_of(path, pdf)
        pg = got["pages"].get(n)
        return say(pg, got["printed"].get(pg, ""))
    except Exception:  # noqa: BLE001  the place is still shown, without its page
        import diag
        diag.swallowed()
        return NOT_YET


def with_page(path_of, folder):
    """A function that says a place with its page, for the exports: "file (para 3-9), page 14"."""
    def place(loc):
        try:
            m = _NAME.match((loc or "").strip())                  # as whereview.parse_loc reads a place's file
            name = m.group(1).strip() if m else (loc or "").split(" (")[0].strip()
            pg = page_label(path_of(name) or "", loc, folder)
        except Exception:  # noqa: BLE001  the place as it was
            pg = ""
        return f"{loc}, {pg}" if pg else loc
    return place
