"""In our drafts (3.92.0; claude/stationkeeper-acronyms-on-the-page-3.92.md): one volume's Word draft checked against the
effort's acronym list, and the fixes written as tracked changes into a copy. The draft itself is only read.

check(path, entries) -> {"findings": [...], "table": {...}, "use": {term: count}}
  a finding: {"term", "definition", "kind", "first": (para, start, end), "spelled": [(para, start, end)], "where": text}
  kinds: "before"  used before it is spelled out (or never spelled out): the first use gets the words, a later
                   spelled-out place loses them
         "again"   spelled out again after its first spelled-out use: those places lose the words
         "unlisted" an acronym used in the draft that is not in the list (said, not fixed)
         "once"    4.155.0: spelled out at its first use and never used again (fixed only when he says: words, no (TERM))
  each finding has "edits" (4.155.0): its fix as text Word can find again, for the macros' Apply first-use fixes
  table: the volume's own list (4.206.0: every list table, listtables): {"rows", "listed_not_used", "used_not_listed"}
fix(path, out_path, findings, author) -> out_path    a copy with each finding's fix as tracked changes (insertions and
                                                       deletions Word shows with Track Changes; accept or reject there)
Rules only (No AI); nothing leaves the PC."""
import copy, datetime, io, os, re, zipfile

from lxml import etree
import alt_forms as AF


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
_ACR = re.compile(r"(?<![A-Za-z0-9&-])([A-Z][A-Z0-9&]{1,7}(?:-[A-Z0-9&]{1,7})*)s?(?![A-Za-z0-9&])")   # 4.211.0: RFPs is RFP
_SKIP = {"I", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII", "OK", "TBD", "NOTE", "AND", "OR", "THE", "SHALL", "WILL"}


def _w(t):
    return f"{{{W}}}{t}"


# ---------------------------------------------------------------- reading
# 4.211.0 (the first-use golden test): what Word writes between words besides text. A line break inside a run is
# Word's character 11 and a non-breaking hyphen its character 30, as Word's own Range.Text gives them (so the macros'
# edits find their words again); left out, "Contract Data<br/>Requirements" read as one word and "MRO-led" as "MROled",
# and both hid a first use. Text moved away (Track Changes' moveFrom) is gone like deleted text: its new place is read.
_CHARS = {"tab": "\t", "br": "\x0b", "cr": "\x0b", "noBreakHyphen": "\x1e"}
_GONE = ("del", "moveFrom")


def _atom_text(t):
    return (t.text or "") if t.tag == _w("t") else _CHARS.get(etree.QName(t).localname, "")


def _atoms(p):
    """[(run, t element, start, end)] for the visible text of a paragraph (deleted and moved-away text left out)."""
    out, pos = [], 0
    for r in p.iter(_w("r")):
        if any(a.tag in (_w(g) for g in _GONE) for a in r.iterancestors()):
            continue
        if next(r.iterancestors(_w("p")), None) is not p:
            continue                       # 4.122.0: a text box's runs belong to its own paragraphs, not the one holding it
        for t in r:
            if t.tag != _w("t") and etree.QName(t).localname not in _CHARS:
                continue
            s = _atom_text(t)
            out.append((r, t, pos, pos + len(s)))
            pos += len(s)
    return out


def _text(p):
    return "".join(_atom_text(t) for _r, t, _a, _b in _atoms(p))


def show(text):
    """Text as a person reads it: Word's line break as a space, its non-breaking hyphen as a hyphen."""
    return str(text or "").replace("\x0b", " ").replace("\x1e", "-")


def _paras(root):
    body = root.find("w:body", NS)
    return list(body.iter(_w("p"))) if body is not None else []


def _acr_table(root):
    """The volume's own list: the rows [(term, definition)] of every list table (listtables: a top row that names
    Acronym, Abbreviation, Unit, Symbol or Measurement; 4.206.0, FL-A, his CF2: all of them, not only the first Acronyms
    table), the paragraphs inside them and, 4.204.0, the other forms typed in a term's cell {form: term} (a cell
    "DEV/Dev" is the row DEV with the form Dev)."""
    import listtables as LT
    import textcheck
    out, paras, forms = [], set(), {}
    for tbl in root.iter(_w("tbl")):
        rows = tbl.findall("w:tr", NS)
        if not rows:
            continue
        top = [" ".join(_text(p) for p in tc.iter(_w("p"))) for tc in rows[0].findall("w:tc", NS)]
        if not LT.is_head(top):
            continue
        ti = LT.term_column(top)                                  # "No. | Acronym | Meaning": the second column
        for tr in rows[1:]:
            tcs = tr.findall("w:tc", NS)
            cells = [" ".join(_text(p) for p in tc.iter(_w("p"))).strip() for tc in tcs]
            if len(cells) > ti and cells[ti]:
                term, alts = AF.split_term(textcheck.w_lines(tcs[ti]))  # 4.204.0 (CF-A): DEV/Dev, DEV or Dev
                out.append((term, cells[ti + 1] if len(cells) > ti + 1 else ""))
                for a in alts:
                    forms.setdefault(a, term)
        paras |= set(tbl.iter(_w("p")))
    return out, paras, forms


def _in_figure(p):
    """4.122.0 (AC2): a paragraph inside a text box or Word drawing (read with the figures, draftfigs), or Word's
    second copy of one kept for older readers (mc:Fallback), is not running text."""
    for a in p.iterancestors():
        if a.tag == _w("txbxContent") or a.tag == "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback":
            return True
    return False


def _in_table(p):
    """4.169.0: a paragraph inside any table (first use is judged in the paragraphs outside them)."""
    return any(a.tag == _w("tbl") for a in p.iterancestors())


def _term_rx(term, plural=True):
    """A use of the term: alone, or 4.211.0 as a plural (RFPs) or possessive (DoD's), joined by any hyphen. plural
    False when the plural is a listed term of its own."""
    return re.compile(r"(?<![A-Za-z0-9&])" + __import__("acrheld").guard(term) + re.escape(term)    # PT-A
                      + (r"s?" if plural else "") + r"(?![A-Za-z0-9&])")


def meanings(definition):
    """4.167.5 (Keep both): a term kept with two meanings holds them as "Program Manager; Project Management"."""
    return [m for m in (" ".join(x.split()) for x in re.split(r"\s*;\s*", str(definition or ""))) if m] or [""]


_GAP = r"[\s\-\u2010\u2011\u2012\u2013]+"


def _spelled_rx(term, definition):
    """ "Meaning (TERM)". 4.211.0: the meaning's words may be joined by spaces, a line break or hyphens (Commercial
    off-the-shelf), each word may be plural (Statements of Work (SOWs)), and so may the term in the brackets."""
    alts = [_GAP.join(re.escape(w) + "(?:e?s)?" for w in re.split(_GAP, m) if w) for m in meanings(definition)]
    return re.compile("(?:" + "|".join(alts) + r")\s*\(\s*" + re.escape(term) + r"s?\s*\)", re.I)


def _doc_meaning(term, texts):
    """4.211.0: a listed term with no meaning yet takes the one the draft itself spells out first ("Words (TERM)"), so
    its first use is still checked; "" when the draft spells it out nowhere."""
    import app_gui as A
    prx = re.compile(r"\(\s*" + re.escape(term) + r"s?\s*\)")
    for tx in texts:
        for m in prx.finditer(tx):
            lf = " ".join(show(A._long_form_before(term, show(tx), m.start()) or "").split())
            if lf:
                return lf
    return ""


def check(path, entries, reads=None, acronyms=None, start=None):
    """reads (4.96.0, acrkeep.reads): gives the term a word reads as in this effort (OPGA for OPGA-8), or "". Such a
    word is a use of that term (the term's own search counts it already), so it is not said as unlisted itself.
    acronyms (4.150.0, FU0): the listed terms of Type Acronym. Only they are held to first use; an abbreviation, unit or
    symbol in the list is counted as used and listed, never said as used before it is spelled out. None = every term.
    start (4.194.0, FU2): the words of the paragraph first use is counted from, kept for the volume (firstusestart);
    None = the first Heading 1. The report's "start" says where it counted from."""
    import firstusestart as FS
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
        styles = FS.styles(z)
        margins = [etree.fromstring(z.read(n)) for n in z.namelist()
                   if re.fullmatch(r"word/(header|footer)\d*\.xml", n)]
    paras = _paras(root)
    table_rows, in_table, table_forms = _acr_table(root)
    texts = [("" if p in in_table or _in_figure(p) else _text(p)) for p in paras]   # 4.122.0: a text box is a figure
    # 4.169.0 (his answer 2026-12-09: "Tables do NOT count for first use: body text only"): first use, spelled out
    # again and never used again are judged in the paragraphs; a use in a table is still a use.
    # 4.194.0 (FU2, his answers FUD2 and FUD3): and only from the start on (the first Heading 1, or where he moved it),
    # never in the table of contents, a heading or a caption. A term in any of them is still a use.
    kinds = FS.layout(paras, styles)
    begin = FS.start_of(paras, [_text(p) for p in paras], kinds, lambda i: paras[i] in in_table or _in_table(paras[i])
                        or _in_figure(paras[i]), start)
    body = [("" if tx and (_in_table(p) or i < begin["para"] - 1 or kinds[i]) else tx)
            for i, (p, tx) in enumerate(zip(paras, texts))]
    listed = {t: (dfn or "") for t, dfn in entries if t}
    findings, use, unused = [], {}, {}
    # UO-A (open item 177): a use anywhere but the table of contents and the volume's Acronyms table counts toward used
    # once: the text, tables, headings, captions, the cover, text boxes, and the headers and footers
    elsewhere = _box_uses(paras, listed)
    _margin_uses(margins, listed, elsewhere)
    for term, dfn in sorted(listed.items(), key=lambda x: x[0].casefold()):
        rx = _term_rx(term, term + "s" not in listed)
        hits = [(i, m.start(), m.end()) for i, tx in enumerate(texts) for m in rx.finditer(tx)]
        if hits and not dfn.strip() and (acronyms is None or term in acronyms):
            dfn = _doc_meaning(term, body)               # 4.211.0: no meaning listed yet: the draft's own
        held = bool(dfn.strip()) and (acronyms is None or term in acronyms)
        counted = [h for h in hits if kinds[h[0]] != "toc"]
        if held and len(counted) == 1 and not elsewhere.get(term):          # UO-A: used once, every place counted
            findings.append(_once(term, dfn, counted[0], texts, body))
        if not hits:
            if held and not elsewhere.get(term):
                unused[term] = dfn                     # UO-A: may be used once in a picture (settle_once)
            continue
        use[term] = len(hits)
        if not held or (len(counted) == 1 and not elsewhere.get(term)):
            continue
        srx = _spelled_rx(term, dfn)
        spelled = [(i, m.start(), m.end()) for i, tx in enumerate(body) for m in srx.finditer(tx)]
        in_body = [h for h in hits if body[h[0]]]
        if not in_body:                                    # used only in tables: nothing to hold to first use
            continue
        first = in_body[0]
        inside = lambda h, s: h[0] == s[0] and s[1] <= h[1] and h[2] <= s[2]
        where = show(texts[first[0]][max(0, first[1] - 50): first[2] + 50]).strip()
        if not spelled or not inside(first, spelled[0]):
            findings.append({"term": term, "definition": dfn, "kind": "before", "first": first, "spelled": spelled[:1],
                             "where": where, "para": first[0] + 1})
        if len(spelled) > 1 or (spelled and not inside(first, spelled[0]) and len(spelled) > 1):
            extra = spelled[1:]
            if extra:
                findings.append({"term": term, "definition": dfn, "kind": "again", "first": first, "spelled": extra,
                                 "where": show(texts[extra[0][0]][max(0, extra[0][1] - 20): extra[0][2] + 20]).strip(),
                                 "para": extra[0][0] + 1})
    seen, unl, skipped = {}, {}, __import__("exclusionlists").leaves_out()       # 4.139.0 (SK1): a term Left out always is not said as unlisted
    for i, tx in enumerate(texts):
        for m in _ACR.finditer(tx):
            t = m.group(1)
            if reads is not None and t not in listed:
                t = reads(t) or t                      # 4.96.0: OPGA-8 reads as OPGA here
            if t not in listed and t not in _SKIP and t not in skipped and len(t) >= 2:
                seen.setdefault(t, (i, m.start(), m.end()))
                unl[t] = unl.get(t, 0) + 1             # WF5 (4.167.2): its uses, so Found in reads the draft once listed
    for t, at in sorted(seen.items()):
        findings.append({"term": t, "definition": "", "kind": "unlisted", "first": at, "spelled": [],
                         "where": show(texts[at[0]][max(0, at[1] - 40): at[2] + 40]).strip(), "para": at[0] + 1})
    _margin_uses(margins, listed, use)
    tab = {"rows": table_rows, "listed_not_used": [], "used_not_listed": []}
    if table_rows:
        in_tab = {t for t, _d in table_rows}
        used_as = {}                                     # 4.204.0: a term is used when one of its forms typed in the table is
        for a, t in table_forms.items():
            if a in use or a in seen:
                used_as[t] = a
        tab["listed_not_used"] = sorted(t for t in in_tab if t not in use and t not in seen and t not in used_as)
        tab["used_not_listed"] = sorted(t for t in use if t not in in_tab and t not in table_forms)
    for f in findings:                                  # 4.155.0 (FU1): what the macro changes, found by its words
        f["edits"] = edits_of(f, texts)
        if f["kind"] == "once" and f["bare"]:            # UO-A: Keep the acronym spells it out there (running text only)
            f["keep_edits"] = edits_of(dict(f, kind="before", spelled=[]), texts) if body[f["first"][0]] else []
    return {"findings": findings, "table": tab, "use": use, "unlisted_use": unl, "start": begin, "not_in_text": unused,
            **_where_first(paras, texts, use, seen, listed, body, FS.pages(paras))}


def _box_uses(paras, listed):
    """UO-A: each listed term's uses in text boxes and Word drawings (Word's second copy for older readers left out)."""
    out = {}
    for p in paras:
        if not _in_figure(p) or any(a.tag == "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
                                    for a in p.iterancestors()):
            continue
        tx = _text(p)
        for term in listed:
            if term in tx:
                n = len(_term_rx(term).findall(tx))
                if n:
                    out[term] = out.get(term, 0) + n
    return out


def _once(term, dfn, at, texts, body):
    """UO-A: the finding Used once at a term's one place: spelled out there ("Meaning (TERM)") or bare."""
    i = at[0]
    sp = [(i, m.start(), m.end()) for m in _spelled_rx(term, dfn).finditer(texts[i]) if m.start() <= at[1] and at[2] <= m.end()]
    return {"term": term, "definition": dfn, "kind": "once", "bare": not sp, "first": at, "spelled": sp[:1],
            "where": texts[i][max(0, at[1] - 50): at[2] + 50].strip(), "para": i + 1, "outside": not body[i]}


def settle_once(report):
    """UO-A: the figures read (report["figures"]["use"], draftfigs) settle Used once. A term used once in the text and
    again in a figure is not used once: a bare one is Used before it is spelled out again (its fix, Keep the
    acronym's), a spelled-out one has no finding. A term used once, only in a picture, is Used once there: no tracked
    change can reach a picture, so it is changed in the graphic."""
    if report is None:
        return report
    figs = report.get("figures") or {}
    fuse, where = figs.get("use") or {}, figs.get("where") or {}
    out = []
    for f in report.get("findings") or []:
        if f.get("kind") == "once" and fuse.get(f["term"]) and not f.get("figure"):
            if f.get("bare") and not f.get("outside"):
                out.append(dict({k: v for k, v in f.items() if k not in ("bare", "keep_edits", "outside")},
                                kind="before", spelled=[], edits=list(f.get("keep_edits") or [])))
            continue
        out.append(f)
    have = {f["term"] for f in out if f.get("kind") == "once"}
    for term, dfn in sorted((report.get("not_in_text") or {}).items()):
        if fuse.get(term) == 1 and term not in have:
            lab = (where.get(term) or [""])[0]
            out.append({"term": term, "definition": dfn, "kind": "once", "bare": True, "figure": lab, "first": (10 ** 6, 0, 0),
                        "spelled": [], "where": f"In {lab}" if lab else "In a figure", "para": 0, "outside": True,
                        "edits": [], "keep_edits": []})
    report["findings"] = out
    return report


def _margin_uses(margins, listed, use):
    """4.194.0 (FU2; his words 2026-12-14 20:54 MT: "And first uses are never in headers or footers"): a listed term in a
    header or footer is a use (counted) and never a first use. Each header or footer part is counted once."""
    for root in margins:
        for p in root.iter(_w("p")):
            tx = _text(p)
            for term in listed:
                if term in tx:
                    n = len(_term_rx(term, term + "s" not in listed).findall(tx))
                    if n:
                        use[term] = use.get(term, 0) + n


def _ctx(tx, a, b, room=40):
    """The words around a to b in a paragraph (at most about 120 characters), and where a falls in them."""
    s0 = max(0, a - room)
    return tx[s0:min(len(tx), b + room)], a - s0


def edits_of(f, texts):
    """4.155.0 (FU1): a finding's fix as text edits Word can find again: [{"para", "context", "at", "find", "replace"}].
    The macro finds context in the paragraph, then find at "at" inside it, and puts replace in its place."""
    term, dfn, out = f["term"], meanings(f["definition"])[0], []

    def one(i, a, b, new):
        tx = texts[i] if 0 <= i < len(texts) else ""
        ctx, at = _ctx(tx, a, b)
        out.append({"para": i + 1, "context": ctx, "at": at, "find": tx[a:b], "replace": new})
    def form(j, a2, b2):                 # 4.211.0: the term as the brackets write it ("Statements of Work (SOWs)": SOWs)
        tx = texts[j][a2:b2] if 0 <= j < len(texts) else ""
        m = re.search(re.escape(term) + "s?", tx[tx.rfind("("):]) if "(" in tx else None
        return m.group(0) if m else term
    if f["kind"] == "before":
        i, a, b = f["first"]
        tx = texts[i] if 0 <= i < len(texts) else ""
        one(i, a, b, f"{dfn} ({tx[a:b] or term})")       # 4.211.0: a plural first use stays plural: (RFPs)
        for j, a2, b2 in f["spelled"]:
            one(j, a2, b2, form(j, a2, b2))
    elif f["kind"] == "again":
        for j, a2, b2 in f["spelled"]:
            one(j, a2, b2, form(j, a2, b2))
    elif f["kind"] == "once" and f.get("spelled"):
        j, a2, b2 = f["spelled"][0]
        words = texts[j][a2:b2]
        one(j, a2, b2, words[:words.rfind("(")].rstrip() if "(" in words else words)
    elif f["kind"] == "once" and not f.get("figure"):      # UO-A: a bare single use written out: the meaning alone
        i, a, b = f["first"]
        one(i, a, b, dfn)
    return out


def _where_first(paras, texts, use, seen, listed, body=None, pages=None):
    """4.123.0 (AC3, the Changes tab): each term's first use (its paragraph and the heading it sits under) and every
    spelled-out form the draft writes before "(TERM)", as written. {"first_at": {term: {"para", "head"}},
    "spelled_as": {term: [forms]}}."""
    import app_gui as A
    heads, head = [], ""
    for p, tx in zip(paras, texts):
        st = p.find("w:pPr/w:pStyle", NS)
        if st is not None and str(st.get(_w("val")) or "").lower().startswith(("heading", "title")) and tx.strip():
            head = " ".join(tx.split())[:120]
        heads.append(head)
    first_at, spelled_as = {}, {}
    for t in list(use) + [x for x in seen if x not in use]:
        rx = _term_rx(t, t + "s" not in listed)
        at = next(((i, m.start(), k) for k, src in enumerate((body or texts, texts)) for i, tx in enumerate(src)
                   for m in [rx.search(tx)] if m), None)   # 4.169.0: a paragraph before a table
        if at is not None:          # 4.196.0 (FU3): "text" (in the running text, or only outside it) and its page
            first_at[t] = {"para": at[0] + 1, "head": heads[at[0]], "text": at[2] == 0}
            if pages and pages[at[0]] is not None:
                first_at[t]["page"] = pages[at[0]]
        prx = re.compile(r"\(\s*" + re.escape(t) + r"s?\s*\)")
        forms = []
        for tx in texts:
            for m in prx.finditer(tx):
                lf = " ".join(str(A._long_form_before(t, tx, m.start()) or "").split())
                if lf and lf.casefold() not in {f.casefold() for f in forms}:
                    forms.append(lf)
        if forms:
            spelled_as[t] = forms
    return {"first_at": first_at, "spelled_as": spelled_as}


# ---------------------------------------------------------------- writing tracked changes
class _Ids:
    def __init__(self, root):
        ids = [int(x) for x in root.xpath("//@w:id", namespaces=NS) if str(x).lstrip("-").isdigit()]
        self.n = max(ids + [0]) + 1000

    def next(self):
        self.n += 1
        return str(self.n)


def _split(p, at):
    """A run boundary at character `at` of the paragraph's visible text. Returns the atom list after the split."""
    for r, t, a, b in _atoms(p):
        if a < at < b and t.tag == _w("t"):
            head, tail = (t.text or "")[: at - a], (t.text or "")[at - a:]
            new = etree.Element(_w("r"))
            rpr = r.find("w:rPr", NS)
            if rpr is not None:
                new.append(copy.deepcopy(rpr))
            nt = etree.SubElement(new, _w("t")); nt.text = tail; nt.set(XML_SPACE, "preserve")
            after = list(r)[list(r).index(t) + 1:]
            for x in after:                                      # what came after the text in the run moves with it
                new.append(x)
            t.text = head; t.set(XML_SPACE, "preserve")
            r.addnext(new)
            break
    else:                                    # 4.211.0: at falls between two pieces of one run (text, then a line break
        for r, t, a, _b in _atoms(p):        # or a non-breaking hyphen): the run is cut there, so a mark goes between
            if a != at:
                continue
            kids = list(r)
            k = kids.index(t)
            if any(x.tag != _w("rPr") for x in kids[:k]):
                new = etree.Element(_w("r"))
                rpr = r.find("w:rPr", NS)
                if rpr is not None:
                    new.append(copy.deepcopy(rpr))
                for x in kids[k:]:
                    new.append(x)
                r.addnext(new)
            break
    return _atoms(p)


def _mark(tag, ids, author, when):
    el = etree.Element(_w(tag))
    el.set(_w("id"), ids.next()); el.set(_w("author"), author); el.set(_w("date"), when)
    return el


def insert(p, at, text, ids, author, when):
    """Tracked insertion of text at character `at`, in the look of the run there."""
    atoms = _split(p, at)
    after = next(((r, t) for r, t, a, _b in atoms if a == at), None)
    before = next(((r, t) for r, t, _a, b in atoms if b == at), None)
    host = (after or before or (None, None))[0]
    ins = _mark("ins", ids, author, when)
    r = etree.SubElement(ins, _w("r"))
    rpr = host.find("w:rPr", NS) if host is not None else None
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t = etree.SubElement(r, _w("t")); t.text = text; t.set(XML_SPACE, "preserve")
    if after is not None:
        _outer(after[0]).addprevious(ins)
    elif before is not None:
        _outer(before[0]).addnext(ins)
    else:
        p.append(ins)
    return ins


def _outer(r):
    """The run, or the tracked insertion holding it (so a new mark sits beside it, never inside it)."""
    par = r.getparent()
    return par if par is not None and par.tag == _w("ins") else r


def delete(p, a, b, ids, author, when):
    """Tracked deletion of characters a to b."""
    _split(p, a)
    atoms = _split(p, b)
    runs = []
    for r, t, s, e in atoms:
        if s >= a and e <= b and r not in runs:
            runs.append(r)
    for r in runs:
        d = _mark("del", ids, author, when)
        r.addprevious(d)
        d.append(r)
        for t in r.findall("w:t", NS):
            t.tag = _w("delText")
    return len(runs)


def fix(path, out_path, findings, author="Stationkeeper"):
    """A copy of the draft with each finding's fix as tracked changes; the draft itself is only read."""
    with zipfile.ZipFile(path) as zin:
        names = zin.namelist()
        root = etree.fromstring(zin.read("word/document.xml"))
        parts = {n: zin.read(n) for n in names}
        infos = zin.infolist()
    paras = _paras(root)
    ids = _Ids(root)
    when = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    edits = []                                                   # (para, at, kind, payload), done right to left
    for f in findings:
        term, dfn = f["term"], meanings(f["definition"])[0]      # 4.167.5: two meanings: the first is spelled out
        if f["kind"] == "before":
            i, s, e = f["first"]
            edits.append((i, e, "ins", ")"))
            edits.append((i, s, "ins", f"{dfn} ("))
            for (j, a, b) in f["spelled"]:                         # the later spelled-out place keeps the acronym alone
                edits += _strip_spelled(paras[j], j, a, b, term)
        elif f["kind"] == "again":
            for (j, a, b) in f["spelled"]:
                edits += _strip_spelled(paras[j], j, a, b, term)
        elif f["kind"] == "once" and f.get("figure"):         # UO-A: changed in the graphic, never in the copy
            continue
        elif f["kind"] == "once" and f.get("keep"):           # UO-A: Keep the acronym: a bare one spelled out there
            if f.get("bare") and not f.get("outside"):
                i, s, e = f["first"]
                edits.append((i, e, "ins", ")"))
                edits.append((i, s, "ins", f"{dfn} ("))
        elif f["kind"] == "once" and not f.get("spelled"):    # UO-A: Write it out here: the acronym becomes the meaning
            i, s, e = f["first"]
            edits.append((i, e, "ins", dfn))
            edits.append((i, s, "del", e))
        elif f["kind"] == "once":                            # 4.155.0 (FU1): written out, the (TERM) taken off
            for (j, a, b) in f["spelled"][:1]:
                tx = _text(paras[j])[a:b]
                k = tx.rfind("(")
                while k > 0 and tx[k - 1].isspace():
                    k -= 1
                if k > 0:
                    edits.append((j, a + k, "del", b))
    for i, at, kind, payload in sorted(edits, key=lambda x: (x[0], x[1]), reverse=True):
        if kind == "ins":
            insert(paras[i], at, payload, ids, author, when)
        else:
            delete(paras[i], at, payload, ids, author, when)
    parts["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for i in infos:
            z.writestr(i, parts[i.filename])
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".part"
    with open(tmp, "wb") as fh:
        fh.write(out.getvalue())
    os.replace(tmp, out_path)
    return out_path


def _strip_spelled(p, j, a, b, term):
    """The deletions that leave "TERM" from "Definition words (TERM)" between a and b."""
    tx = _text(p)[a:b]
    k = tx.rfind("(")
    m = re.search(re.escape(term) + "s?", tx[k:]) if k >= 0 else None     # 4.211.0: (SOWs) keeps SOWs
    if k < 0 or m is None:
        return []
    ts = a + k + m.start()
    te = a + k + m.end()
    return [(j, te, "del", b), (j, a, "del", ts)]


def heading_at(path, para):
    """4.138.0 (FL2): the heading a paragraph of a draft sits under (para counted as check counts), or ""."""
    try:
        with zipfile.ZipFile(path) as z:
            root = etree.fromstring(z.read("word/document.xml"))
    except Exception:  # noqa: BLE001  a flag is kept without its section
        return ""
    head = ""
    for i, p in enumerate(_paras(root), 1):
        st = p.find("w:pPr/w:pStyle", NS)
        tx = _text(p)
        if st is not None and str(st.get(_w("val")) or "").lower().startswith(("heading", "title")) and tx.strip():
            head = " ".join(tx.split())[:120]
        if i >= (para or 0):
            break
    return head


def draft_text(path):
    """4.138.0 (FL2): the draft's running text, one string (to see whether a flagged passage is still there)."""
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
    return "\n".join(_text(p) for p in _paras(root))
