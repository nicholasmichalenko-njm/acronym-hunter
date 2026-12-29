"""Copy Review reads a PowerPoint deck (4.367.0, LD-2; open item 300; claude/stationkeeper-technical-editing-direction.md, "Large
PowerPoint decks"): every word by slide, shape and paragraph, for the same rules as a Word draft (techedit), less those that are
off for slides (slideset). The deck is only read. What no macro fixes goes to the Technical Edit window beside PowerPoint with
its slide and shape (techword); the ids are PowerPoint's own (Slide.SlideID and Shape.Id), so Show finds the place.

is_deck(path)
read(path) -> {"slides": [{"n", "id", "title", "hidden"}], "paras": techedit's paragraphs, "pictures": [figure]}. Each paragraph
    and picture also has slide, slide_id, shape, in (text, table, notes, smartart, chart, picture), at (its place in the shape,
    the cell or the notes, from 0), hidden, and row and col (from 1) in a table.
review(deck, level, sheet, refs) -> findings, each with its place. Speaker notes are read as a text of their own.
figures(deck, path, say=None) -> the pictures with their words read, for figspell.check
picture_findings(finds, deck) -> its findings, each with its place

Left out: slide numbers, dates, headers and footers (the template's), what stands on masters and layouts, and a chart's figures.
A line break inside a paragraph is \\v while the rules read it, as PowerPoint gives it, and a space in a finding.
Rules only (No AI); no Qt; nothing leaves the PC."""
import posixpath
import zipfile

import diag
import techedit as T

DECKS = (".pptx", ".pptm")
TEMPLATES = {"sldNum", "dt", "ftr", "hdr", "sldImg"}               # placeholders whose words are not the author's
TITLES = {"title", "ctrTitle"}
PLACE = ("slide", "slide_id", "shape", "in", "at", "row", "col", "hidden")
DGM = "{http://schemas.openxmlformats.org/drawingml/2006/diagram}"


def is_deck(path):
    return str(path or "").lower().endswith(DECKS)


def _q(ns, tag):
    import app_gui as A
    return A._q(ns, tag)


# ------------------------------------------------------------------ the words
def _text(p):
    """A paragraph's text; a power raised after its unit reads raised (in\u00b3), as in a Word draft."""
    import unitpower as UP
    out = []
    for x in p.iter(_q("a", "t"), _q("a", "br")):
        if x.tag == _q("a", "br"):
            out.append("\v")
            continue
        t = x.text or ""
        rpr = x.getparent().find(_q("a", "rPr"))
        if t and rpr is not None and (rpr.get("baseline") or "0").lstrip("-").rstrip("%").isdigit() and not (rpr.get("baseline") or "0").startswith(("0", "-")):
            t = UP.raised_run("".join(out)[-16:], t)
        out.append(t)
    return "".join(out)


def _ph(sp):
    """(type, idx) of a placeholder, or None. A placeholder with no type is a body."""
    ph = sp.find(f"{_q('p', 'nvSpPr')}/{_q('p', 'nvPr')}/{_q('p', 'ph')}")
    return None if ph is None else (ph.get("type") or "obj", ph.get("idx") or "0")


def _id(el):
    c = next((x for x in el.iter(_q("p", "cNvPr"))), None)
    try:
        return (int(c.get("id")), c.get("name") or "") if c is not None else (0, "")
    except (TypeError, ValueError):
        return 0, ""


class _Bullets:
    """Whether a paragraph has a bullet or a number: its own settings, its shape's, its layout's, then its master's."""

    def __init__(self, layout, master):
        self.layout = [(_ph(s), s) for s in layout.iter(_q("p", "sp"))] if layout is not None else []
        self.master = [(_ph(s), s) for s in master.iter(_q("p", "sp"))] if master is not None else []
        self.body = master.find(f"{_q('p', 'txStyles')}/{_q('p', 'bodyStyle')}") if master is not None else None

    @staticmethod
    def _says(ppr):
        if ppr is None:
            return None
        if ppr.find(_q("a", "buNone")) is not None:
            return False
        return True if any(ppr.find(_q("a", t)) is not None for t in ("buChar", "buAutoNum", "buBlip")) else None

    def _styles(self, sp, ph):
        yield sp.find(f"{_q('p', 'txBody')}/{_q('a', 'lstStyle')}")
        if ph is None:
            return
        kind = ph[0]
        same = [(p, s) for p, s in self.layout if p and p[1] == ph[1]]
        # 4.368.0 (D87): PowerPoint matches by number; with no number written, the layout's title has the same one as a body
        up = next((s for p, s in same if p[0] == ph[0]), None) or next((s for p, s in same if (p[0] in TITLES) == (kind in TITLES)), None)
        if up is not None:
            yield up.find(f"{_q('p', 'txBody')}/{_q('a', 'lstStyle')}")
            kind = _ph(up)[0]
        if kind in TITLES or kind == "subTitle":
            return
        up = next((s for p, s in self.master if p and p[0] == "body"), None)
        if up is not None:
            yield up.find(f"{_q('p', 'txBody')}/{_q('a', 'lstStyle')}")
        yield self.body

    def of(self, sp, ph, p):
        own = p.find(_q("a", "pPr"))
        got = self._says(own)
        lvl = f"lvl{int(own.get('lvl') or 0) + 1 if own is not None else 1}pPr"
        for st in self._styles(sp, ph) if got is None else ():
            got = self._says(st.find(_q("a", lvl))) if st is not None else None
            if got is not None:
                break
        return bool(got)


# ------------------------------------------------------------------ the slides
class _Reader:
    def __init__(self, z):
        import app_gui as A
        self.A, self.z, self.names = A, z, set(z.namelist())
        self.paras, self.pictures, self.i, self.slide, self.above = [], [], 0, {}, {}
        self.seen = {}

    def part(self, name):
        return self.A._xml(self.z, name) if name in self.names else None

    def target(self, rels, kind):
        return next((t for k, t, ext in rels.values() if k == kind and not ext), "")

    def bullets(self, rels):
        """One for each layout, read once."""
        lay = self.target(rels, "slideLayout")
        if lay not in self.above:
            up = self.A.zip_rels(self.z, lay) if lay else {}
            self.above[lay] = _Bullets(self.part(lay), self.part(self.target(up, "slideMaster")))
        return self.above[lay]

    def add(self, text, shape, where, at, **more):
        s = self.slide
        self.paras.append(dict({"i": self.i, "text": text, "style": "", "heading": False, "table": False, "outline": None, "list": False,
                                "hide": [], "gaps": [], "slide": s["n"], "slide_id": s["id"], "hidden": s["hidden"], "shape": shape, "in": where,
                                "at": at, "box": (s["n"], where, shape, more.get("row"), more.get("col"))}, **more))
        self.i += 1

    def body(self, holder, shape, where, **more):
        for at, p in enumerate(holder.findall(_q("a", "p"))):
            self.add(_text(p), shape, where, at, **more)

    def shape(self, sp, bl):
        ph, tx = _ph(sp), sp.find(_q("p", "txBody"))
        if tx is None or (ph and ph[0] in TEMPLATES):
            return
        kind, sid = ph[0] if ph else "", _id(sp)[0]
        if kind in TITLES:
            if not self.slide["title"]:
                self.slide["title"] = " ".join(" ".join(_text(p) for p in tx.findall(_q("a", "p"))).split())
            return self.body(tx, sid, "text", heading=True, style="Heading 1")
        for at, p in enumerate(tx.findall(_q("a", "p"))):
            self.add(_text(p), sid, "text", at, list=bl.of(sp, ph, p), style="Subtitle" if kind == "subTitle" else "")

    def table(self, tbl, sid):
        for r, tr in enumerate(tbl.findall(_q("a", "tr")), 1):
            for c, tc in enumerate(tr.findall(_q("a", "tc")), 1):
                tx = tc.find(_q("a", "txBody"))
                if tx is not None and not {tc.get("hMerge"), tc.get("vMerge")} & {"1", "true"}:
                    self.body(tx, sid, "table", table=True, row=r, col=c)

    def frame(self, fr, rels):
        sid = _id(fr)[0]
        for tbl in fr.iter(_q("a", "tbl")):
            self.table(tbl, sid)
        for ref in fr.iter(DGM + "relIds", _q("c", "chart")):
            chart = ref.tag == _q("c", "chart")
            got = rels.get(ref.get(_q("r", "id" if chart else "dm")))
            root = self.part(got[1]) if got and not got[2] else None
            if root is None:
                continue
            if chart:
                for at, line in enumerate(dict.fromkeys(self.A.chart_lines(root))):
                    self.add(line, sid, "chart", at, table=True)
            else:
                ps = [p for p in root.iter(_q("a", "p")) if _text(p).strip()]
                for at, p in enumerate(ps):
                    self.add(_text(p), sid, "smartart", at, box=(self.slide["n"], "smartart", sid, at))
        for pic in fr.iter(_q("p", "pic")):                          # an embedded file shows its picture
            self.picture(pic, rels, sid)

    def picture(self, pic, rels, sid=None):
        blip = next(pic.iter(_q("a", "blip")), None)
        got = rels.get(blip.get(_q("r", "embed"))) if blip is not None else None
        if not got or got[2] or got[1] not in self.names:
            return
        if got[1] in self.seen:                                     # a logo on every slide is read once, and its slides kept
            had = self.seen[got[1]]
            if self.slide["n"] not in had["slides"]:
                had["slides"].append(self.slide["n"])
            had["hidden"] = had["hidden"] and self.slide["hidden"]
            return
        ext = posixpath.splitext(got[1])[1].lower()
        if ext not in self.A.IMAGE_EXTS | self.A.VECTOR_EXTS or self.z.getinfo(got[1]).file_size > self.A.MAX_EMBEDDED_IMAGE_BYTES:
            return
        own, name = _id(pic)
        s = self.slide
        label = f"{name or 'Picture'} on slide {s['n']}"
        n = sum(1 for f in self.pictures if f["slide"] == s["n"] and f["name"] == name) + 1
        self.pictures.append({"i": self.i, "name": name, "label": label + (f" ({n})" if n > 1 else ""), "part": got[1], "ext": ext, "slide": s["n"],
                              "slide_id": s["id"], "hidden": s["hidden"], "shape": sid or own, "in": "picture", "at": 0, "slides": [s["n"]]})
        self.seen[got[1]] = self.pictures[-1]
        self.i += 1

    def tree(self, node, rels, bl):
        for el in node:
            if el.tag == _q("p", "sp"):
                self.shape(el, bl)
            elif el.tag == _q("p", "grpSp"):
                self.tree(el, rels, bl)
            elif el.tag == _q("p", "graphicFrame"):
                self.frame(el, rels)
            elif el.tag == _q("p", "pic"):
                self.picture(el, rels)
            elif el.tag == _q("mc", "AlternateContent"):
                choice = el.find(_q("mc", "Choice"))
                if choice is not None:
                    self.tree(choice, rels, bl)

    def notes(self, rels):
        root = self.part(self.target(rels, "notesSlide"))
        for sp in root.iter(_q("p", "sp")) if root is not None else ():
            ph, tx = _ph(sp), sp.find(_q("p", "txBody"))
            if tx is not None and ph and ph[0] == "body":
                self.body(tx, _id(sp)[0], "notes")

    def read(self):
        main = "ppt/presentation.xml"
        root = self.part(main)
        if root is None:
            raise ValueError("not a PowerPoint file")
        rels, out = self.A.zip_rels(self.z, main), []
        for n, el in enumerate(root.iter(_q("p", "sldId")), 1):
            got = rels.get(el.get(_q("r", "id")))
            slide = self.part(got[1]) if got and not got[2] else None
            if slide is None:
                continue
            self.slide = {"n": n, "id": int(el.get("id") or 0), "title": "", "hidden": slide.get("show") in ("0", "false")}
            out.append(self.slide)
            srels = self.A.zip_rels(self.z, got[1])
            tree = slide.find(f"{_q('p', 'cSld')}/{_q('p', 'spTree')}")
            if tree is not None:
                self.tree(tree, srels, self.bullets(srels))
            self.notes(srels)
        return {"slides": out, "paras": self.paras, "pictures": self.pictures}


def read(path):
    with zipfile.ZipFile(path) as z:
        return _Reader(z).read()


# ------------------------------------------------------------------ the review
def on_slides(ns):
    """Slides 4 and 5; a picture on many names three and how many more."""
    if len(ns) == 1:
        return f"Slide {ns[0]}"
    first, last = (ns[:3], f"{len(ns) - 3} more") if len(ns) > 4 else (ns[:-1], ns[-1])
    return f"Slides {', '.join(map(str, first))} and {last}"


def section(deck, p):
    """What the list says a finding is on: its slide, or every slide its picture is on."""
    s = next(s for s in deck["slides"] if s["n"] == p["slide"])
    ns = p.get("slides") or [s["n"]]
    head = on_slides(ns) + (" (hidden)" if all(x["hidden"] for x in deck["slides"] if x["n"] in ns) else "")
    return head + ", notes" if p["in"] == "notes" else head + (f": {s['title']}" if s["title"] else "")


def _flat(s):
    return str(s or "").replace("\v", " ")


def _placed(f, p, said):
    f.update({k: p[k] for k in PLACE if k in p}, section=said)
    for k in ("hit", "sentence"):
        f[k] = _flat(f[k])
    return f


def review(deck, level="full", sheet=None, refs=None):
    said, by = {}, {p["i"]: p for p in deck["paras"]}
    for p in deck["paras"]:
        k = (p["slide"], p["in"] == "notes")
        if k not in said:
            said[k] = section(deck, p)
    out = []
    for notes in (False, True):
        ps = [p for p in deck["paras"] if (p["in"] == "notes") == notes]
        if ps:
            out += T.review((ps, {"tracked": 0, "comments": 0, "hidden": 0}), level, sheet, refs)
    return [_placed(f, by[f["para"]], said[(by[f["para"]]["slide"], by[f["para"]]["in"] == "notes")]) for f in sorted(out, key=lambda f: f["para"])]


# ------------------------------------------------------------------ the pictures
def figures(deck, path, say=None):
    """Each picture with its words, read by the app's own reader; a drawing's own words where it has them."""
    import app_gui as A
    import picpool
    out, wait = [], []
    with zipfile.ZipFile(path) as z:
        r = picpool.Reader(say, "Reading the pictures")
        try:
            for f in deck["pictures"]:
                f, data = dict(f, para=f["i"]), z.read(f["part"])
                if f["ext"] in A.VECTOR_EXTS:
                    try:
                        text, how = A.read_vector(data, f["ext"])
                    except Exception:  # noqa: BLE001  one drawing that cannot be read: the rest are
                        diag.swallowed()
                        continue
                    f.update(text=text, how="picture" if how == "OCR" else "exact", **({"data": data} if how == "OCR" else {}))
                    out.append(f)
                else:
                    wait.append((dict(f, how="picture", data=data), r.submit(data)))
            r.finish()
        finally:
            r.close()
    for f, key in wait:
        if key not in r.failed:
            out.append(dict(f, text=A._OCR_CACHE.get(key) or picpool.kept(key) or ""))
    return sorted(out, key=lambda f: f["i"])


def picture_findings(finds, deck):
    import figspell as FSP
    by = {f["label"]: f for f in deck["pictures"]}
    return [_placed(f, by[f["figure"]], section(deck, by[f["figure"]])) for f in FSP.findings(finds)]
