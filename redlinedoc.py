"""The Word file a redline is made on (4.354.0, RL-A, open item 275; claude/stationkeeper-redlining-in-the-app-direction-
2026-11-25.md, "The first release").

Doc(path)       the file read into memory, in its clean form: every tracked change undone and the comments taken off, so
                its words are the customer's. The file itself is only read.
  .blocks       its paragraphs, headings, table cells and text boxes in order: [{"n", "kind", "level", "text", "label",
                "table", "row", "col"}]; label is the number Word shows before a numbered paragraph
  .paras[n]     Para: its words by letter, and the runs that hold some of them
  .found        the redlines the file already had, as marks: [{"kind", "para", "s", "e", "words", "new", "note",
                "author", "date", "group"}], the places counted in the clean form
  .place(n)     where a paragraph is, in words: the heading above it, and a cell's table, row and column
  .own_red()    the customer's own red or struck words
A tab, a line break and a picture are one letter each (a picture is OBJ), so a place is the same number on the page, in
the workbook and in the copy. Rules only (No AI); nothing leaves the PC."""
import re, zipfile

from lxml import etree

import redlinelabels as RL
from redlinemarks import NS_MC, NS_W, W, XS

MC = "{%s}" % NS_MC
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
OBJ = "\ufffc"
_OBJECTS = {W + "drawing", W + "pict", W + "object", MC + "AlternateContent", M + "oMath", M + "oMathPara"}
_WORDS = {W + "t", W + "delText"}
_SPACES = {W + "tab", W + "br", W + "cr", W + "ptab"}
_KEPT = {W + x for x in ("footnoteReference", "endnoteReference", "fldChar", "instrText", "delInstrText", "commentReference",
                         "footnoteRef", "endnoteRef", "separator", "continuationSeparator")}
_IN, _OUT = {W + "ins", W + "moveTo"}, {W + "del", W + "moveFrom"}
_STORY = re.compile(r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$")
_TYPED = re.compile(r"\s*((?:[A-Z]\.|[A-Z]-)?\d+(?:[.\-]\d+)+[a-z]?|(?:[A-Z]\.)\d+|\([a-z0-9]{1,4}\))[.)]?\s")
_NOTES = re.compile(r"word/(comments\w*|people)\.xml$")
_NOTE_RELS = ("/comments", "/commentsExtended", "/commentsIds", "/commentsExtensible", "/people")


def typed(text):
    """The number a paragraph starts with when it was typed as words ("H.4.1 The Contractor ..."), or ""."""
    m = _TYPED.match(text)
    return m.group(1) if m else ""


def letters(el):
    """The letters one child of a run stands for."""
    if el.tag in _WORDS:
        return el.text or ""
    if el.tag in _SPACES:
        return " "
    if el.tag == W + "noBreakHyphen":
        return "-"
    if el.tag == W + "sym":
        try:
            c = chr(int(el.get(W + "char") or "2022", 16))
        except ValueError:
            c = "\u2022"
        return c if c < "\ue000" else "\u2022"
    return OBJ if el.tag in _OBJECTS else ""


def _runs_under(el):
    """The runs and equations of one paragraph, in order, not those of a text box inside it."""
    for c in el:
        if c.tag == W + "r" or c.tag in _OBJECTS:
            yield c
        elif c.tag not in (W + "p", W + "pPr", W + "rPr", W + "sdtPr") and isinstance(c.tag, str):
            yield from _runs_under(c)


class Para:
    def __init__(self, p):
        self.p = p

    def atoms(self):
        """[(element, run, start, end, letters)] for every child of a run that stands for letters."""
        pos, out = 0, []
        for r in _runs_under(self.p):
            for el in ([r] if r.tag in _OBJECTS else r):
                t = letters(el)
                if t:
                    out.append((el, r, pos, pos + len(t), t))
                    pos += len(t)
        return out

    def text(self):
        return "".join(a[4] for a in self.atoms())

    def split(self, off):
        """Cuts the run that has off inside it, so a run starts there. The words do not change."""
        for el, r, a, b, _t in self.atoms():
            if a < off < b and el.tag in _WORDS:
                rest = etree.Element(el.tag)
                rest.text = el.text[off - a:]; rest.set(XS, "preserve")
                el.text = el.text[:off - a]; el.set(XS, "preserve")
                el.addnext(rest)
                break
        at = self.atoms()
        for i, (el, r, a, _b, _t) in enumerate(at):
            if a == off and i and at[i - 1][1] is r and r.tag == W + "r":
                cut_before(r, el)
                return

    def runs(self, s, e, alone=False):
        """The runs holding exactly the letters s to e. alone: a footnote's mark or a field's code among them is moved
        to a run of its own and left out."""
        self.split(s); self.split(e)
        out = []
        for _el, r, a, b, _t in self.atoms():
            if a >= s and b <= e and not any(x is r for x in out):
                out.append(r)
        if not alone:
            return out
        cut = []
        for r in out:
            while r is not None and r.tag == W + "r":
                kids = [k for k in r if k.tag != W + "rPr"]
                i = next((i for i, k in enumerate(kids) if (k.tag in _KEPT) != (kids[0].tag in _KEPT)), None)
                rest = cut_before(r, kids[i]) if i is not None else None
                if kids and kids[0].tag not in _KEPT:
                    cut.append(r)
                r = rest
            if r is not None:
                cut.append(r)
        return cut


def cut_before(r, el):
    """The run cut in two before one of its children; returns the second run, with the same format."""
    right = etree.Element(W + "r", r.attrib)
    rpr = r.find(W + "rPr")
    if rpr is not None:
        right.append(_copy(rpr))
    kids = list(r)
    for k in kids[kids.index(el):]:
        right.append(k)
    r.addnext(right)
    return right


def _copy(el):
    import copy
    return copy.deepcopy(el)


def paragraphs(root):
    """Every paragraph in order; the older copy Word keeps of a text box (Fallback) is left out."""
    return [p for p in root.iter(W + "p") if next(p.iterancestors(MC + "Fallback"), None) is None]


# ------------------------------------------------------------------ the redlines a file already has
def _who(el):
    return el.get(W + "author") or "", el.get(W + "date") or ""


def _scan(p):
    """One paragraph's words in order, each piece kept, taken out ("out"), put in ("in") or put in and then taken out by
    another person ("gone", which is nobody's words): [[state, author, date, words, start, whose words they were]] with the places counted
    without what was put in; and [(id, "start" or "end" or "ref", place)] for its comments."""
    pieces, notes, pos = [], [], [0]

    def go(el, state, who, own):
        for c in el:
            if not isinstance(c.tag, str) or c.tag in (W + "pPr", W + "rPr", W + "sdtPr"):
                continue
            if c.tag in _IN or c.tag in _OUT:
                kind = "in" if c.tag in _IN else "out"
                go(c, "gone" if state and state != kind else kind, _who(c), own if state == "in" else _who(c)[0]); continue
            if c.tag in (W + "commentRangeStart", W + "commentRangeEnd"):
                notes.append((c.get(W + "id"), "start" if c.tag.endswith("Start") else "end", pos[0])); continue
            if c.tag == W + "commentReference":
                notes.append((c.get(W + "id"), "ref", pos[0])); continue
            if c.tag == W + "r" or (c.tag != W + "p" and c.tag not in _OBJECTS and not letters(c)):
                go(c, state, who, own); continue
            t = letters(c) if c.tag != W + "p" else ""
            if not t:
                continue
            if pieces and pieces[-1][:3] == [state, *who] and pieces[-1][5] == own:
                pieces[-1][3] += t
            else:
                pieces.append([state, *who, t, pos[0], own])
            if state not in ("in", "gone"):
                pos[0] += len(t)
    go(p, "", ("", ""), "")
    return pieces, notes


def _joined(pieces):
    """The words put in at one place, as the redlines they are: one when a person's words were changed by another (words
    taken out of them, or put in the middle) or were typed at two times, under the name of the last to change them; else
    one for each person. The last item of a piece is then everyone whose words were there."""
    out, i = [], 0
    while i < len(pieces):
        if pieces[i][0] not in ("in", "gone"):
            out.append([*pieces[i][:5], {pieces[i][5]}]); i += 1
            continue
        j = i
        while j < len(pieces) and pieces[j][0] in ("in", "gone"):
            j += 1
        run = pieces[i:j]
        i = j
        turns = [x[1] for k, x in enumerate(run) if not k or run[k - 1][1] != x[1]]
        if any(x[0] == "gone" for x in run) or len(turns) != len(set(turns)):
            groups = [run]
        else:
            groups = [[x for x in run if x[1] == who] for who in turns]
        for g in groups:
            words = "".join(x[3] for x in g if x[0] == "in")
            if words:
                last = max(g, key=lambda x: x[2])
                out.append(["in", last[1], last[2], words, g[0][4], {x[5] for x in g}])
    return out


def _changes(p):
    pieces, notes = _scan(p)
    pieces = _joined(pieces)
    out, i = [], 0
    while i < len(pieces):
        st, who, date, t, at, by = pieces[i]
        nxt = pieces[i + 1] if i + 1 < len(pieces) else None
        m = {"p": p, "author": who, "date": date, "note": "", "group": ""}
        if st and nxt is not None and nxt[0] and nxt[0] != st and by & nxt[5]:      # taken out and put in, side by side, by one person
            old, new = (pieces[i], nxt) if st == "out" else (nxt, pieces[i])
            m.update(author=new[1], date=new[2])
            out.append(dict(m, kind="Replace", s=old[4], e=old[4] + len(old[3]), words=old[3], new=new[3])); i += 2
            continue
        if st == "out":
            out.append(dict(m, kind="Strike", s=at, e=at + len(t), words=t, new=""))
        elif st == "in":
            out.append(dict(m, kind="Insert", s=at, e=at, words="", new=t))
        i += 1
    return out, notes, "".join(x[3] for x in pieces if x[0] != "in")


def _read_marks(paras, comments):
    """The marks of every paragraph, comments by their words. A comment over several paragraphs is one mark in each."""
    out, open_ = [], {}
    for p in paras:
        chg, notes, text = _changes(p)
        here = []
        starts = dict.fromkeys(open_, 0)
        ranged = set()
        for cid, what, at in notes:
            if what == "start":
                starts[cid] = at; open_[cid] = True
            elif what == "end" and cid in starts:
                here.append((cid, starts.pop(cid), at)); open_.pop(cid, None); ranged.add(cid)
            elif what == "ref" and cid not in ranged and not any(x["cid"] == cid for x in out if "cid" in x):
                here.append((cid, at, at)); starts.pop(cid, None); open_.pop(cid, None)
        here += [(cid, at, len(text)) for cid, at in starts.items() if len(text) > at]
        for cid, s, e in here:
            c = comments.get(cid)
            if c is None or c["parent"]:
                continue
            chg.append({"p": p, "kind": "Comment", "s": s, "e": e, "words": text[s:e], "new": "", "note": c["text"],
                        "author": c["author"], "date": c["date"], "group": "c" + cid, "cid": cid})
        out += sorted(chg, key=lambda x: (x["s"], x["kind"] == "Comment"))
    for m in out:
        if m.pop("cid", None) and sum(1 for x in out if x["group"] == m["group"]) < 2:
            m["group"] = ""
    return out


def _comments(data):
    """{id: {"text", "author", "date", "parent"}}, a comment's replies told after its own words."""
    if "word/comments.xml" not in data:
        return {}
    w14, w15 = "{http://schemas.microsoft.com/office/word/2010/wordml}", "{http://schemas.microsoft.com/office/word/2012/wordml}"
    above = {}
    if "word/commentsExtended.xml" in data:
        above = {x.get(w15 + "paraId"): x.get(w15 + "paraIdParent") for x in etree.fromstring(data["word/commentsExtended.xml"]).iter(w15 + "commentEx")}
    out, by = {}, {}
    for c in etree.fromstring(data["word/comments.xml"]).iter(W + "comment"):
        ps = list(c.iter(W + "p"))
        pid = ps[-1].get(w14 + "paraId") if ps else None
        by[pid] = c.get(W + "id")
        out[c.get(W + "id")] = {"text": "\n".join("".join(t.text or "" for t in p.iter(W + "t")) for p in ps).strip(),
                                "author": c.get(W + "author") or "", "date": c.get(W + "date") or "", "parent": above.get(pid)}
    for c in out.values():
        c["parent"] = by.get(c["parent"]) if c["parent"] else None
        if c["parent"] in out and c["text"]:
            out[c["parent"]]["text"] += f"; Reply from {c['author']}: {c['text']}"
    return out


# ------------------------------------------------------------------ the clean form
def _unwrap(el):
    for c in list(el):
        el.addprevious(c)
    _drop(el)


def _drop(el):
    """Takes an element out; words after it in the file (its tail) are only spaces between tags."""
    par = el.getparent()
    if par is not None:
        par.remove(el)


def _undo_formats(root):
    for el in list(root.iter()):
        if not isinstance(el.tag, str) or not el.tag.startswith(W) or not el.tag.endswith("Change"):
            continue
        now, was = el.getparent(), (el[0] if len(el) else None)
        name = el.tag[len(W):-6]
        if now is None or name == "numbering" or was is None:
            _drop(el); continue
        keep = {"pPr": ("rPr", "sectPr"), "sectPr": ("headerReference", "footerReference"), "trPr": ("ins", "del")}.get(name, ())
        kept = [c for c in now if c.tag in [W + k for k in keep]]
        for c in list(now):
            now.remove(c)
        old = [c for c in was if c.tag not in [W + k for k in keep]]
        for c in (kept + old if name == "sectPr" else old + kept):
            now.append(c)


def _undo(root, marks):
    """Every tracked change of one part undone, in place. marks (their paragraph element and places) follow the words
    when two paragraphs become one again."""
    _undo_formats(root)
    n = 0
    for tr in list(root.iter(W + "tr")):
        if tr.find(f"{W}trPr/{W}ins") is not None:
            _drop(tr); n += 1
    for tc in list(root.iter(W + "tc")):
        if tc.find(f"{W}tcPr/{W}cellIns") is not None:
            _drop(tc)
    for t in ("cellIns", "cellDel", "cellMerge"):
        for el in list(root.iter(W + t)):
            _drop(el)
    joined = []
    for el in list(root.iter(*_IN)):
        par = el.getparent()
        if par is None:
            continue
        if par.tag == W + "rPr" and par.getparent() is not None and par.getparent().tag == W + "pPr":
            joined.append(par.getparent().getparent())
        _drop(el); n += 1
    for el in list(root.iter(*_OUT)):
        n += 1
        if el.getparent().tag in (W + "rPr", W + "trPr"):
            _drop(el)
        else:
            _unwrap(el)
    for old, new in (("delText", "t"), ("delInstrText", "instrText")):
        for el in root.iter(W + old):
            el.tag = W + new
    for el in list(root.iter()):
        if isinstance(el.tag, str) and re.search(r"\}(moveFromRange|moveToRange|customXml(Ins|Del|MoveFrom|MoveTo)Range|commentRange)(Start|End)$", el.tag):
            _drop(el)
    for el in list(root.iter(W + "commentReference")):
        r = el.getparent()
        _drop(el)
        if r is not None and not [k for k in r if k.tag != W + "rPr"]:
            _drop(r)
    for p in joined:
        nxt = p.getnext()
        while nxt is not None and nxt.tag in (W + "bookmarkStart", W + "bookmarkEnd", W + "proofErr"):
            nxt = nxt.getnext()
        body = [c for c in p if c.tag != W + "pPr"]
        if nxt is not None and nxt.tag == W + "p" and p.find(f"{W}pPr/{W}sectPr") is None:
            shift = len(Para(p).text())
            for m in marks:
                if m["p"] is nxt:
                    m["s"] += shift; m["e"] += shift
                elif m["p"] is p:
                    m["p"] = nxt
            at = 1 if len(nxt) and nxt[0].tag == W + "pPr" else 0
            for k, c in enumerate(body):
                nxt.insert(at + k, c)
            _drop(p)
        elif not Para(p).text() and p.getparent() is not None and sum(1 for x in p.getparent() if x.tag == W + "p") > 1 \
                and p.find(f"{W}pPr/{W}sectPr") is None and p.getparent()[-1] is not p:
            _drop(p)
    return n


def dump(root):
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _take_off_notes(data, names):
    for n in [n for n in names if _NOTES.match(n)]:
        names.remove(n); data.pop(n)
    for n in [n for n in names if re.match(r"word/_rels/[^/]+\.rels$", n)]:
        rels = etree.fromstring(data[n])
        gone = [r for r in rels if (r.get("Type") or "").endswith(_NOTE_RELS)]
        for r in gone:
            rels.remove(r)
        if gone:
            data[n] = dump(rels)
    ct = etree.fromstring(data["[Content_Types].xml"])
    gone = [o for o in ct if _NOTES.match((o.get("PartName") or "").lstrip("/"))]
    for o in gone:
        ct.remove(o)
    if gone:
        data["[Content_Types].xml"] = dump(ct)


class Doc:
    def __init__(self, path):
        if not zipfile.is_zipfile(path):
            with open(path, "rb"):                          # one that is not there, or is held, says so by itself
                raise ValueError("This file is locked with a password, or is not a Word file the app can read.")
        with zipfile.ZipFile(path) as z:
            self.names = list(dict.fromkeys(z.namelist()))
            self.data = {n: z.read(n) for n in self.names}
        self.path = path
        self.root = etree.fromstring(self.data["word/document.xml"])
        marks = _read_marks(paragraphs(self.root), _comments(self.data))
        _undo(self.root, marks)
        self.clean_changes = 0                         # tracked changes in headers, footers and notes, undone too
        for n in self.names:
            if _STORY.match(n) and n != "word/document.xml":
                part = etree.fromstring(self.data[n])
                k = _undo(part, [])
                self.clean_changes += k
                if k:
                    self.data[n] = dump(part)
        _take_off_notes(self.data, self.names)
        if "word/settings.xml" in self.data:
            s = etree.fromstring(self.data["word/settings.xml"])
            for el in list(s.iter(W + "trackRevisions")):
                _drop(el); self.data["word/settings.xml"] = dump(s)
        self.data["word/document.xml"] = dump(self.root)
        els = paragraphs(self.root)
        self.paras = [Para(p) for p in els]
        self.styles = etree.fromstring(self.data["word/styles.xml"]) if "word/styles.xml" in self.data else None
        num = etree.fromstring(self.data["word/numbering.xml"]) if "word/numbering.xml" in self.data else None
        self.labels = RL.labels(els, self.styles, num)
        self._read_blocks(els)
        self.found = self._settle(marks, {id(p): i for i, p in enumerate(els)})

    def _settle(self, marks, where):
        """The marks by paragraph number. One in a row or line that is gone sits at the end of the paragraph before."""
        out, last = [], 0
        for m in marks:
            n = where.get(id(m.pop("p")))
            if n is None:
                m["s"] = m["e"] = len(self.paras[last].text()) if self.paras else 0
                n = last
            last = n
            out.append(dict(m, para=n))
        return out

    def _level(self, p):
        sid = p.find(f"{W}pPr/{W}pStyle")
        sid = (sid.get(W + "val") or "") if sid is not None else ""
        if not hasattr(self, "_levels"):
            self._levels = RL.heading_levels(self.styles)
        if sid in self._levels:
            return self._levels[sid]
        m = re.match(r"(?i)heading\s*([1-9])$", sid)
        return int(m.group(1)) if m else 0

    def _read_blocks(self, els):
        self.blocks, spots = [], {}
        cells, tables = [], []                         # held, so each stays the one object it is while they are counted
        for tb in self.root.iter(W + "tbl"):
            if next(tb.iterancestors(MC + "Fallback"), None) is not None:
                continue
            tables.append(tb)
        for k, tb in enumerate(tables, start=1):
            for i, tr in enumerate(x for x in tb.iter(W + "tr") if next(x.iterancestors(W + "tbl")) is tb):
                for j, tc in enumerate(x for x in tr.iter(W + "tc") if next(x.iterancestors(W + "tr")) is tr):
                    cells.append(tc); spots[id(tc)] = (k, i, j)
        for n, p in enumerate(els):
            b = {"n": n, "kind": "para", "level": 0, "text": self.paras[n].text(), "label": self.labels.get(n, ""),
                 "table": 0, "row": 0, "col": 0}
            up = next(p.iterancestors(W + "tc", W + "txbxContent"), None)
            if up is not None and up.tag == W + "tc":
                k, i, j = spots[id(up)]
                b.update(kind="cell", table=k, row=i, col=j)
            elif up is not None:
                b["kind"] = "box"
            else:
                b["level"] = self._level(p)
                if b["level"] and b["text"].strip():
                    b["kind"] = "heading"
            self.blocks.append(b)

    def heading(self, n):
        """The heading over a paragraph, with its number; a heading is its own."""
        for b in reversed(self.blocks[:n + 1]):
            if b["kind"] == "heading":
                return (b["label"] + " " if b["label"] else "") + b["text"].replace(OBJ, "").strip()
        return ""

    def place(self, n):
        b, h = self.blocks[n], self.heading(n)
        if b["kind"] == "cell":
            spot = f"table {b['table']}, row {b['row'] + 1}, column {b['col'] + 1}"
            return f"{h}, {spot}" if h else spot[0].upper() + spot[1:]
        if b["kind"] != "heading" and b["label"] and b["label"] != "\u2022":
            return f"{h}, {b['label']}" if h else b["label"]
        num = typed(b["text"]) if b["kind"] != "heading" else ""
        if num:
            return f"{h}, {num}" if h else num
        return h or f"Paragraph {n + 1}"

    def own_red(self):
        """[{"para", "s", "e", "words", "how"}]: words the customer's file already shows red, or struck through."""
        import redlinelabels
        look = redlinelabels.Look(self.styles)
        out = []
        for n, P in enumerate(self.paras):
            for _el, r, a, b, t in P.atoms():
                how = look.how(P.p, r) if r.tag == W + "r" and t.strip() else ""
                if not how and not t.strip() and out and out[-1]["para"] == n and out[-1]["e"] == a and r.tag == W + "r":
                    how = look.how(P.p, r)
                if not how:
                    continue
                if out and out[-1]["para"] == n and out[-1]["e"] == a and out[-1]["how"] == how:
                    out[-1]["e"] = b; out[-1]["words"] += t
                else:
                    out.append({"para": n, "s": a, "e": b, "words": t, "how": how})
        return out
