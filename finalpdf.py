"""Submission Check's section PDF against Word, and what the final PDF alone can tell (4.361.0, PW-1; open item 291).

alone(pdf): comments left in, blank pages, bookmarks missing or going to the wrong page, and page numbers in the contents
that differ from the page (4-39 and I-4 are read too, and a number on the page marking's line). lines(): the section's
lines for finalcheck, each problem with its place ("places") for the window that shows the PDF page beside the Word text
(skqt/pdfbeside.py). The comparison itself is pdfword.compare. Files are only read; rules only; nothing leaves the PC."""
import re

from pdfword import LABEL, _bare, _NUMBER, _Word, body_lines, compare, read

SECTION = "PDF against Word"
WORDS, PAGES, COMMENTS = "The same words, in order", "The same pages, in order", "Comments left in the PDF"
BLANK, MARKS, CONTENTS, NOT_WORD = "Blank pages", "Bookmarks", "Contents page numbers", "Pages not in the Word file"
SEARCH = "Searching in the PDF"
UNLIKE = "This PDF does not look like it was made from this Word file."
_ENTRY = re.compile(r"(?P<t>\S.{1,158}?)\s*(?:(?:\.\s?){3,}|\u2026+|\s{2,}|\t)\s*(?P<n>" + LABEL + r")(?=\s|$)")
_CONTENTS = re.compile(r"(?i)\s*(?:table of )?contents(?:\s*\(?(?:continued|cont\.?)\)?)?\s*")
_FIGURES = re.compile(r"(?i)^(?:figure|table|exhibit)\b")
MOST = 60                                     # places kept for one line of the report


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
                for key in {_bare(t2, doc.get("joined")), _bare(_NUMBER.sub("", t2), doc.get("joined"))}:
                    if key:
                        out.setdefault(key, []).append((i, t2))
    return out


def _find(heads, title, joined=None):
    got = heads.get(_bare(title, joined))
    if got:
        return got
    cut = _NUMBER.sub("", title)
    m = _NUMBER.match(title)
    own = _bare(m.group(0)) if m else ()
    # the same words under another number is another heading
    return [(i, t) for i, t in heads.get(_bare(cut, joined), ()) if not own or not _NUMBER.match(t) or _bare(_NUMBER.match(t).group(0)) == own]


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
    heads, joined = _headings(doc, set(toc)), doc.get("joined")
    want = []
    label = printed(doc)
    for e in entries:
        got = next((g for g in (_find(heads, t, joined) for t in e["titles"]) if g), None)
        if not got:
            continue
        title = next(t for t in e["titles"] if _find(heads, t, joined))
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
        out.append(dict(line(SECTION, check, status, detail), **({"places": list(places)[:MOST], "open": "pdfbeside"} if places else {})))
    try:
        doc = read(pdf)
    except Exception as e:  # noqa: BLE001
        add(WORDS if words else COMMENTS, FC.HUMAN, "The PDF needs a password, so it was not compared." if "password" in str(e).lower() else "The PDF could not be read, so it was not compared.")
        return out
    is_word = words and str(docx).lower().endswith((".docx", ".docm"))
    if is_word:
        try:
            _compared(compare(docx, pdf, marking, doc), add, FC, doc)
        except Exception as e:  # noqa: BLE001
            import diag
            diag.swallowed()
            add(WORDS, FC.HUMAN, f"The PDF could not be compared with the Word file ({type(e).__name__}).")
            is_word = False
    try:
        a = alone(pdf, docx if is_word else "", doc)
    except Exception as e:  # noqa: BLE001  a PDF one of the readers cannot follow: the rest of the report still comes
        import diag
        diag.swallowed()
        add("What the PDF alone can tell", FC.HUMAN, f"Comments, blank pages and bookmarks could not be read ({type(e).__name__}). Look for them in the PDF.")
        return out
    cs = a["comments"]
    who = [f"page {c['page']}" + (f", {c['author']}" if c["author"] else "") for c in cs]
    add(COMMENTS, FC.FAIL if cs else FC.PASS, f"{len(cs)} comment{'' if len(cs) == 1 else 's'} left in: " + "; ".join(who[:8]) + (f" and {len(who) - 8} more" if len(who) > 8 else "") + "."
        if cs else "No comment is left in the PDF.", [{"page": c["page"], "rects": [c["rect"]], "say": f"A comment is left in{', by ' + c['author'] if c['author'] else ''}" + (f": {c['note']}" if c["note"] else "")} for c in cs])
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


def unsearchable(doc):
    """4.378.0 (D81, 1): [(page, first char, end char, the word as a person sees it)]: the words of the PDF whose joined letters are kept as a
    wrong letter, so a search for the word does not find it. After compare."""
    rx, stands = doc.get("joined") or (None, {})
    return [(i + 1, m.start(), m.end(), stands[m.group(0)]) for i, p in enumerate(doc["pages"]) for m in rx.finditer(p["text"])
            if m.group(0) in stands] if rx else []


def _compared(r, add, FC, doc):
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
    bad = {}
    for page, a, b, word in unsearchable(doc):               # 4.378.0 (D81, 1; his card pick 2026-12-31 "Yes, as a warning")
        bad.setdefault(page, []).append((a, b, word))
    if bad:
        some = list(dict.fromkeys(w for ws in bad.values() for _a, _b, w in ws if "?" not in w))[:3]
        add(SEARCH, FC.HUMAN, f"Searching may miss words on {_list(sorted(bad))}"
            + (", such as " + ", ".join(some) if some else "") + ". The pages look right, but joined letters are kept as a wrong letter. Save the PDF from Word instead of Microsoft Print to PDF.",
            [{"page": n, "spans": [[n, a, b] for a, b, _w in ws], "say": f"Searching may miss {len(ws)} word{'' if len(ws) == 1 else 's'} on page {n}."}
             for n, ws in sorted(bad.items())])
    ps = r["pages"]
    if ps:
        add(PAGES, FC.FAIL, _some(ps) + (later if not ws else ""), ps)
    elif not unread:
        add(PAGES, FC.PASS, "No page is missing, repeated or out of order.")
    if r["extra"]:
        e = r["extra"]
        add(NOT_WORD, FC.HUMAN, (f"Page {e[0]} is not in the Word file." if len(e) == 1 else f"{len(e)} pages are not in the Word file: {_list(e)}.")
            + " Confirm it is meant to be there, such as a customer's form.", [{"page": n, "say": f"Page {n} is not in the Word file."} for n in e])
