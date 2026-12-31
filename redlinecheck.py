"""The word-for-word checks of a redline (4.8.0; claude/stationkeeper-redline-plan-4.6.md, step 2; decisions 3 and 7).

faithful(pdf, copy): the PDF's words (every line but the running headers, footers and page numbers) against the copy's
words. Each difference is listed as Added, Dropped or Changed, with its page and the heading above it. A line the person
set aside in Fix text is listed as "Set aside on purpose", not as dropped. Word cannot check its own conversion.

returned(copy, redline): the returned redline with every tracked change rejected, against the clean copy's words. Any
difference is an edit made with Track Changes off, which Word cannot see; each is listed with the heading above it.

Words are compared as written (case and punctuation kept; spaces and line breaks are not words). Rules only (No AI);
nothing leaves the PC."""
import difflib, re

import pagesent as PS
import redlinecopy as RC
import redlinetables as RT

_W = re.compile(r"\S+")


def words(text):
    return _W.findall(text or "")


def _diff(a, b, where_a, where_b):
    """[{"kind": "Added"|"Dropped"|"Changed", "was", "now", "page", "heading"}] from two word lists. where_x(i) -> (page,
    heading) of word i."""
    out = []
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        kind = {"insert": "Added", "delete": "Dropped", "replace": "Changed"}[tag]
        page, head = where_a(i1) if i1 < len(a) else where_b(j1)
        out.append({"kind": kind, "was": " ".join(a[i1:i2]), "now": " ".join(b[j1:j2]), "page": page, "heading": head})
    return out


def _index(paras):
    """Words of a paragraph list, with each word's (page, heading above)."""
    ws, where, head = [], [], ""
    for p in paras:
        if p.get("kind") == "heading":
            head = p["text"]
        for w in words(p["text"]):
            ws.append(w)
            where.append((p.get("page", 0), head))
    return ws, where


def pdf_words(pdf, name=None):
    """The PDF's words in reading order (running headers, footers and page numbers left out), with (page, heading), and
    the lines set aside on purpose."""
    name = name or pdf.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
    doc = PS.doc_of(pdf)
    extra, force = PS.decided(pdf, name)
    auto = set(doc.get("skip") or ())
    skip = auto - set(force)                               # the set-asides stay in: they are listed apart below
    aside = set(extra)
    import redlinelayout as RL
    tables = RL.tables(pdf, doc, skip | aside)             # 4.11.0: a table's words row by row, cell by cell, as the copy
    in_tables = {x for t in tables for x in t["lines"]}
    import redlinepics as RP                               # 4.22.0: a drawing's labels stay in its picture
    kept0 = {(pi, li) for pi, p in enumerate(doc["pages"]) for li in range(len(p["lines"])) if (pi, li) not in (skip | aside)}
    regs, _rules = RP.regions(pdf, doc, skip | aside | in_tables, tables, RL.setup(doc, kept0, tables))
    in_pics = {(pi, li) for pi, rs in regs.items() for r in rs for li in r["lines"]}
    paras = RC.ends_on(doc, PS.paragraphs(doc, skip | in_tables | in_pics, force))
    plist = []
    for p in paras:
        kept = [(pi, li) for pi, li in p["lines"] if (pi, li) not in aside]
        if not kept:
            continue
        plist.append({"kind": p["kind"], "page": p["page"], "at": kept[0],
                      "text": RC.join_lines([doc["pages"][pi]["lines"][li]["text"] for pi, li in kept])})
    for t in tables:
        plist.append({"kind": "table", "page": t["page"] + 1, "at": t["lines"][0], "text": RL.text_of(t["grid"])})
    plist.sort(key=lambda p: tuple(p["at"]))
    gone = [(pi + 1, doc["pages"][pi]["lines"][li]["text"].strip()) for pi, li in sorted(aside)
            if pi < len(doc["pages"]) and li < len(doc["pages"][pi]["lines"])]
    pics = [(pi + 1, doc["pages"][pi]["lines"][li]["text"].strip()) for pi, li in sorted(in_pics)]
    return plist, gone, pics


def docx_paragraphs(path, reject=False):
    """[{"kind", "text", "level"}] of a Word file: its heading styles kept; reject=True reads it with every tracked
    change rejected (insertions left out, deletions kept)."""
    import zipfile
    from lxml import etree
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
    out = []
    for p in root.iter(W + "p"):
        sty = p.find(f"{W}pPr/{W}pStyle")
        sid = sty.get(W + "val") if sty is not None else ""
        parts = []
        for x in p.iter(W + "t", W + "delText", W + "tab"):
            anc = {a.tag for a in x.iterancestors()}
            if x.tag == W + "delText" and not reject:
                continue
            if reject and W + "ins" in anc:
                continue
            if W + "moveFrom" in anc and not reject:
                continue
            if reject and W + "moveTo" in anc:
                continue
            parts.append("\t" if x.tag == W + "tab" else (x.text or ""))
        text = "".join(parts)
        m = re.match(r"(?i)heading\s*(\d)", sid or "")
        out.append({"kind": "heading" if m else "text", "level": int(m.group(1)) if m else 0, "text": text, "style": sid})
    return out


def faithful(pdf, copy, name=None):
    """{"differences": [...], "set_aside": [(page, text)], "in_pictures": [(page, text)] (4.22.0: a drawing's labels,
    kept in its picture), "tables": n, "words": (pdf, copy)}. A slide copy (4.15.0) is
    checked against the slides' words read the way the copy holds them."""
    side = RC.sidecar(copy) or {}
    if side.get("layout") == "slides":
        import redlineslides as SL
        _s, src, gone = SL.plan(pdf, name)
        pics = []
    else:
        src, gone, pics = pdf_words(pdf, name)
    a, wa = _index(src)
    cp = [p for p in docx_paragraphs(copy, reject=bool(side.get("comments"))) if p["text"].strip()]   # 4.16.0: the
    b, wb = _index(cp)                                     # PDF's comments are tracked changes; read them undone
    diffs = _diff(a, b, lambda i: wa[i] if i < len(wa) else (0, ""), lambda j: wb[j] if j < len(wb) else (0, ""))
    tables = sum(1 for p in src if p.get("kind") == "table")
    return {"differences": diffs, "set_aside": gone, "tables": tables, "words": (len(a), len(b)),
            "comments": side.get("comments") or [], "in_pictures": pics}


def returned(copy, redline):
    """{"differences": edits made with Track Changes off, "words": (copy, redline)}. The clean copy's words come from its
    sidecar when it is there (so the copy may have been edited since), else from the copy itself."""
    side = RC.sidecar(copy)
    clean = side["paragraphs"] if side else [p for p in docx_paragraphs(copy) if p["text"].strip()]
    a, wa = _index(clean)
    back = [p for p in docx_paragraphs(redline, reject=True) if p["text"].strip()]
    b, wb = _index(back)
    diffs = _diff(a, b, lambda i: wa[i] if i < len(wa) else (0, ""), lambda j: wb[j] if j < len(wb) else (0, ""))
    return {"differences": diffs, "words": (len(a), len(b))}
