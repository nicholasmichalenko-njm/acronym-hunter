"""Where first use is counted from, and what never counts (4.194.0, FU2; claude/stationkeeper-acronyms-direction.md,
"First use: front matter, headings, an export, and one set of answers", design 1 and 2; his answers FUD2 "First
Heading 1, shown and movable" and FUD3 "Neither counts", 2026-12-14).

First use is judged only in the body paragraphs of the running text, from the start on. The start is the first Heading
1 (a Heading 1 style, or Word's outline level 1), passing over one that heads the table of contents; he can move it,
kept per volume by its words (workspace "first_use_start"); when those words are gone the first Heading 1 is used again
and the line says so; with no Heading 1 the count starts at the top. Never the first use, wherever they sit: the table
of contents (Word's TOC field, a Table of Contents block, the TOC styles), headings (any Heading style, Title,
Subtitle, TOC Heading, a paragraph with an outline level), captions (the Caption style, or a paragraph holding Word's
caption numbering, a SEQ field). A term in any of them is still a use. Headers and footers are other parts of the file
and are only counted as uses (acrfix).

layout(root, styles) -> [kind per paragraph]   "toc", "heading", "heading1", "caption" or ""
start_of(paras, texts, kinds, skip, words) -> {"para", "words", "how", "page"?}   how: heading1, chosen, gone, none
get(ws, volume) / put(ws, volume, words or None)   the start kept for a volume
line(start) -> text                               the line above First use's findings
choices(path) -> [(para, text)]                   the paragraphs a start can be moved to
Rules only (No AI); nothing leaves the PC; the draft is only read."""
import re
import zipfile

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
KEY = "first_use_start"
_HEAD_NAMES = ("title", "subtitle", "toc heading")


def _w(t):
    return f"{{{W}}}{t}"


def norm(text):
    return " ".join(str(text or "").split())


# ---------------------------------------------------------------- styles
def styles(z):
    """{styleId: (name in lower case, outline level or None)}, the outline level followed through basedOn."""
    try:
        root = etree.fromstring(z.read("word/styles.xml"))
    except (KeyError, etree.XMLSyntaxError):
        return {}
    raw = {}
    for s in root.findall("w:style", NS):
        sid = s.get(_w("styleId")) or ""
        name = s.find("w:name", NS)
        based = s.find("w:basedOn", NS)
        lvl = s.find("w:pPr/w:outlineLvl", NS)
        raw[sid] = ((name.get(_w("val")) if name is not None else sid) or "").casefold(), \
            (based.get(_w("val")) if based is not None else None), (lvl.get(_w("val")) if lvl is not None else None)
    out = {}
    for sid, (name, _b, _l) in raw.items():
        seen, cur, lvl = set(), sid, None
        while cur in raw and cur not in seen:
            seen.add(cur)
            if raw[cur][2] is not None:
                lvl = raw[cur][2]
                break
            cur = raw[cur][1]
        out[sid] = (name, int(lvl) if lvl is not None and str(lvl).isdigit() else None)
    return out


# ---------------------------------------------------------------- what each paragraph is
def _instr_of(p):
    """The field codes that start in this paragraph: fldSimple and instrText, in order (with begin and end marks)."""
    out = []
    for el in p.iter(_w("fldChar"), _w("instrText"), _w("fldSimple")):
        if next(el.iterancestors(_w("p")), None) is not p:
            continue
        if el.tag == _w("fldChar"):
            out.append(("mark", el.get(_w("fldCharType")) or ""))
        elif el.tag == _w("instrText"):
            out.append(("instr", el.text or ""))
        else:
            out.append(("simple", el.get(_w("instr")) or ""))
    return out


def _in_toc_block(p):
    for a in p.iterancestors(_w("sdt")):
        g = a.find("w:sdtPr/w:docPartObj/w:docPartGallery", NS)
        if g is not None and "contents" in str(g.get(_w("val")) or "").casefold():
            return True
    return False


def layout(paras, st):
    """Each paragraph's kind: "toc", "heading1", "heading", "caption" or ""."""
    kinds, stack = [], []                     # stack: the instruction of each open complex field
    for p in paras:
        in_toc = any(s.lstrip().upper().startswith("TOC") for s in stack)
        seq = False
        for what, val in _instr_of(p):
            if what == "mark" and val == "begin":
                stack.append("")
            elif what == "mark" and val == "end":
                if stack:
                    stack.pop()
            elif what == "instr" and stack:
                stack[-1] += val
            elif what == "simple" and val.lstrip().upper().startswith("SEQ"):
                seq = True
            if any(s.lstrip().upper().startswith("TOC") for s in stack):
                in_toc = True
            if what == "instr" and val.lstrip().upper().startswith("SEQ"):
                seq = True
        ps = p.find("w:pPr/w:pStyle", NS)
        sid = ps.get(_w("val")) if ps is not None else ""
        name, lvl = st.get(sid, ((sid or "").casefold(), None))
        own = p.find("w:pPr/w:outlineLvl", NS)
        if own is not None and str(own.get(_w("val")) or "").isdigit():
            lvl = int(own.get(_w("val")))
        compact = name.replace(" ", "")
        if in_toc or _in_toc_block(p) or re.fullmatch(r"toc\d", compact):
            kinds.append("toc")
        elif name == "heading 1" or compact == "heading1" or lvl == 0:
            kinds.append("heading1")
        elif name.startswith("heading") or name in _HEAD_NAMES or (lvl is not None and lvl < 9):
            kinds.append("heading")
        elif name == "caption" or seq:
            kinds.append("caption")
        else:
            kinds.append("")
    return kinds


def pages(paras):
    """Each paragraph's page by the page breaks Word wrote when it last saved (its rendered breaks, page breaks and
    section breaks), or None for every paragraph when the file holds none of Word's rendered breaks."""
    if not any(True for p in paras for _x in p.iter(_w("lastRenderedPageBreak"))):
        return [None] * len(paras)
    out, n = [], 1
    for p in paras:
        lead, seen_text = 0, False
        for el in p.iter(_w("lastRenderedPageBreak"), _w("br"), _w("t")):
            if next(el.iterancestors(_w("p")), None) is not p:
                continue
            if el.tag == _w("t") and (el.text or "").strip():
                seen_text = True
            elif el.tag == _w("lastRenderedPageBreak") or (el.tag == _w("br") and el.get(_w("type")) == "page"):
                if seen_text:
                    lead += 1                  # a break after its first words: the next paragraph is on a later page
                else:
                    n += 1
        out.append(n)
        n += lead
        if p.find("w:pPr/w:sectPr", NS) is not None:
            n += 1
    return out


def start_of(paras, texts, kinds, skip, words=None):
    """The paragraph first use is counted from. skip(i): a paragraph that can never be the start (a table, a figure)."""
    pg = pages(paras)

    def at(i, how):
        out = {"para": i + 1, "words": norm(texts[i])[:300], "how": how}
        if pg[i] is not None:
            out["page"] = pg[i]
        return out
    ok = [i for i in range(len(paras)) if kinds[i] != "toc" and not skip(i) and norm(texts[i])]
    want = norm(words)
    if want:
        for i in ok:
            if norm(texts[i])[:300] == want[:300]:
                return at(i, "chosen")
    for n, i in enumerate(ok):
        if kinds[i] != "heading1":
            continue
        nxt = next((j for j in range(i + 1, len(paras)) if norm(texts[j]) or kinds[j] == "toc"), None)
        if nxt is not None and kinds[nxt] == "toc":
            continue                           # the heading of the table of contents
        return at(i, "gone" if want else "heading1")
    return {"para": 1, "words": "", "how": "none"}


# ---------------------------------------------------------------- kept per volume
def get(ws, volume):
    if ws is None:
        return None
    return (dict(ws.get(KEY, {}) or {})).get(volume or "") or None


def put(ws, volume, words):
    if ws is None:
        return None
    allv = dict(ws.get(KEY, {}) or {})
    w = norm(words)[:300]
    if w:
        allv[volume or ""] = w
    else:
        allv.pop(volume or "", None)
    ws.set(KEY, allv)
    return w or None


def line(start):
    st = start or {}
    page = f" (page {st['page']})" if st.get("page") else ""
    words = st.get("words", "")
    words = words if len(words) <= 70 else words[:67].rstrip() + "..."
    if st.get("how") == "none":
        return "No Heading 1 found: counted from the start"
    if st.get("how") == "gone":
        return f'The paragraph you counted from is gone: counted from the first Heading 1, "{words}"{page}'
    return f'Counted from: "{words}"{page}'


def choices(path):
    """[(para, text)]: the paragraphs a start can be moved to, in order (no TOC, table, text box or empty line)."""
    import acrfix as F
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
        st = styles(z)
    paras = F._paras(root)
    kinds = layout(paras, st)
    out = []
    for i, p in enumerate(paras):
        tx = norm(F._text(p))
        if tx and kinds[i] != "toc" and not F._in_table(p) and not F._in_figure(p):
            out.append((i + 1, tx))
    return out


# ---------------------------------------------------------------- FT-A: the body-use number (his answer FT3, 2026-12-18
# 20:05 MT: "Effort setting, default 3, per volume"): the uses in the body text a term needs before it is held to first use
NEED_KEY, NEED = "first_use_need", 3


def need(ws, volume=""):
    """The number for this volume: its own, else the effort's, else 3."""
    allv = dict((ws.get(NEED_KEY, {}) if ws is not None else {}) or {})
    for k in ((volume or "") , ""):
        try:
            n = int(allv.get(k) or 0)
        except (TypeError, ValueError):
            n = 0
        if 1 <= n <= 9:
            return n
    return NEED


def put_need(ws, n, volume=""):
    """volume "" sets the effort's number; a volume's own number None goes back to the effort's."""
    if ws is None:
        return None
    allv = dict(ws.get(NEED_KEY, {}) or {})
    if n is None:
        allv.pop(volume or "", None)
    else:
        allv[volume or ""] = max(1, min(9, int(n)))
    ws.set(NEED_KEY, allv)
    return need(ws, volume)


def own_need(ws, volume):
    """True when this volume has its own number."""
    return bool(volume) and str((dict((ws.get(NEED_KEY, {}) if ws is not None else {}) or {})).get(volume, "") or "") != ""


def need_line(ws, volume=""):
    n = need(ws, volume)
    return f"Needs first use at {n} use{'s' if n != 1 else ''} in the body text" + (" (this volume)" if own_need(ws, volume) else "")
