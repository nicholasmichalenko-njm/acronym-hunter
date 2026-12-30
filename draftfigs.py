"""The figures of a draft read in the same check as its text (4.119.0; claude/stationkeeper-acronyms-direction.md, AC2's
first part, and his words of 2026-12-05: a large document with images in one pass, "fast and seemless").

Check the drafts used to read a volume's text only. It now reads the figures inside the same Word file too: the words
stored in the file exactly (SmartArt, charts) and the pictures by OCR, several at a time, a picture read at an earlier
check with the same reader taken from what was kept (picpool, pictext). Each figure is named by its caption ("Figure
3-2") where one sits under or over it, else by its name in Word ("Picture 7").

read(path, say=None) -> [{"label", "text", "how"}]          how: "exact", "picture" or "unread"
4.122.0 (AC2): text boxes and Word drawings, embedded PowerPoint, Visio, Excel and Word files, and vector pictures
(EMF, WMF, SVG) are read too; a figure is named by its caption, with its Graphic ID ("SK G012" in its alt text).
terms(figs, listed, reads=None) -> {"use": {term: n}, "unlisted": [{"term", "where"}], "pictures": n, "kept": n,
                                     "where": {term: [figure names]}, "unread": [figure names],
                                     "info": {figure name: {"how", "hash"}}}   (4.121.0 where; 4.122.0 unread; 4.124.0 info)
add_to(report, path, listed, reads=None, say=None) -> report with "figures" added, and "only_in_figure": the listed
terms a draft uses only in its figures (each still needs a spelled-out first use in the text)
First use is judged in running text only, as before (a figure is never a first use). Rules only (No AI); nothing leaves
the PC."""
import hashlib, posixpath, re, zipfile

import diag

_FIG = re.compile(r"^\s*((?:Figure|Fig\.|Exhibit|Chart|Diagram)\s+[A-Z]?[\d.\-]+)", re.I)


def _caption_near(p, A):
    """The caption head ("Figure 3-2") of a picture's paragraph p: p itself, or the next two or the one before."""
    W_P = A._q("w", "p")
    near = [p]
    nxt = p.getnext()
    while nxt is not None and len(near) < 3:
        if nxt.tag == W_P:
            near.append(nxt)
        nxt = nxt.getnext()
    prev = p.getprevious()
    while prev is not None and prev.tag != W_P:
        prev = prev.getprevious()
    if prev is not None:
        near.append(prev)
    for q in near:
        m = _FIG.match(A._TC.w_text(q) or "")
        if m:
            return " ".join(m.group(1).split()).rstrip(".-")
    return ""


_GID = re.compile(r"\bSK\s*(G\d{2,4})\b")
_O = "urn:schemas-microsoft-com:office:office"


def _gid(el, A):
    """4.122.0: the Graphic ID of the graphics direction (alt text or title "SK G012" on the shape), or ""."""
    for anc in el.iterancestors():
        if anc.tag in (A._q("wp", "inline"), A._q("wp", "anchor")):
            pr = anc.find(A._q("wp", "docPr"))
            if pr is not None:
                m = _GID.search(" ".join(pr.get(k) or "" for k in ("descr", "title", "name")))
                return m.group(1) if m else ""
    return ""


def _caption_para(p, A):
    """GS1 (4.265.0): the caption paragraph near a figure's paragraph p (as _caption_near looks), or p itself."""
    W_P = A._q("w", "p")
    near, nxt = [p], p.getnext()
    while nxt is not None and len(near) < 3:
        if nxt.tag == W_P:
            near.append(nxt)
        nxt = nxt.getnext()
    prev = p.getprevious()
    while prev is not None and prev.tag != W_P:
        prev = prev.getprevious()
    if prev is not None:
        near.append(prev)
    return next((q for q in near if _FIG.match(A._TC.w_text(q) or "")), p)


def _anchor(el, A, index):
    """GS1 (4.265.0): the place in document.xml (every w:p in order, as techedit.read counts) of the figure's caption, or of
    the paragraph holding it when it has none; None when it sits in no paragraph. A comment on the figure goes there."""
    if el is None:
        return None
    p = next(el.iterancestors(A._q("w", "p")), None)
    while p is not None and next(p.iterancestors(A._q("w", "txbxContent")), None) is not None:
        p = next(p.iterancestors(A._q("w", "p")), None)
    if p is None:
        return None
    return index.get(_caption_para(p, A), index.get(p))


def _name(el, A, k, kind):
    """A figure's name: its caption ("Figure 3-2"), else its name in Word, else "<kind> k"; with its Graphic ID."""
    p = next(el.iterancestors(A._q("w", "p")), None)
    while p is not None and next(p.iterancestors(A._q("w", "txbxContent")), None) is not None:
        p = next(p.iterancestors(A._q("w", "p")), None)          # a text box's own paragraphs: the one holding the box
    name = (_caption_near(p, A) if p is not None else "") or A.shape_name(el) or f"{kind} {k}"
    g = _gid(el, A)
    return f"{name} ({g})" if g and g not in name else name


def _package_text(data, ext):
    """4.122.0: the words stored in an embedded PowerPoint, Visio, Excel or Word file, exactly. [] when none."""
    import io
    import app_gui as A
    out = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = sorted(z.namelist())
        if ext == ".pptx":
            for n in names:
                if re.match(r"ppt/(slides/slide|diagrams/data)\d+\.xml$", n):
                    out += A.drawingml_lines(A._xml(z, n))
        elif ext == ".vsdx":
            for n in names:
                if re.match(r"visio/pages/page\d+\.xml$", n):
                    for el in A._xml(z, n).iter():
                        if isinstance(el.tag, str) and el.tag.endswith("}Text"):
                            t = " ".join("".join(el.itertext()).split())
                            if t:
                                out.append(t)
        elif ext == ".xlsx" and "xl/sharedStrings.xml" in names:
            out += [" ".join("".join(si.itertext()).split()) for si in A._xml(z, "xl/sharedStrings.xml").iter(A._q("ss", "si"))]
        elif ext == ".docx" and "word/document.xml" in names:
            out += [A._TC.w_text(p) for p in A._xml(z, "word/document.xml").iter(A._q("w", "p"))]
    return [x for x in out if x and x.strip()]


def read(path, say=None, keep=False):
    """[{"label", "text", "how", "para"}]: how "exact" (SmartArt, charts, text boxes and drawings, embedded files, a vector
    picture's own words), "picture" (read by OCR) or "unread" (a figure whose words could not be read, 4.122.0).
    GS1 (4.265.0): para, the place of the figure's caption (or its own paragraph) for a comment on it; keep=True adds
    "data", a picture's own bytes, and "ext", for the graphics spelling check's cut-outs."""
    import app_gui as A
    import picpool
    out = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        part = "word/document.xml"
        body = A._xml(z, part)
        rels = A.zip_rels(z, part)
        W_P = A._q("w", "p")
        paras = list(body.iter(W_P))                           # GS1: kept alive, so each paragraph is one object
        index = {p: i for i, p in enumerate(paras)}
        by_rid, r_ns = {}, "{%s}" % A.NS["r"]
        for el in body.iter():
            for k_, v_ in el.attrib.items():
                if k_.startswith(r_ns):
                    by_rid.setdefault(v_, el)
        for rid_, (kind, target, external) in rels.items():   # exact words: SmartArt and charts
            if external or target not in names or kind not in ("diagramData", "chart"):
                continue
            try:
                root = A._xml(z, target)
                lines = A.chart_lines(root) if kind == "chart" else A.drawingml_lines(root)
            except Exception:                                   # noqa: BLE001
                diag.swallowed()
                continue
            if lines:
                out.append({"label": ("Chart " if kind == "chart" else "SmartArt ") + posixpath.basename(target),
                            "text": "\n".join(lines), "how": "exact", "para": _anchor(by_rid.get(rid_), A, index)})
        # 4.122.0 (AC2): a text box or a Word drawing's words are a figure's, never running text (acrfix leaves them out)
        for k, box in enumerate((b for b in body.iter(A._q("w", "txbxContent")) if not A._in_fallback(b)), start=1):
            if next(box.iterancestors(A._q("w", "txbxContent")), None) is not None:
                continue                                        # a box inside a box is read with the outer one
            text = "\n".join(t for t in (A._TC.w_text(p) for p in box.iter(W_P)) if t.strip())
            if text:
                out.append({"label": _name(box, A, k, "Text box"), "text": text, "how": "exact", "para": _anchor(box, A, index)})
        # 4.122.0 (AC2): an embedded PowerPoint, Visio, Excel or Word file: its stored words; else its picture in Word
        for k, obj in enumerate((o for o in body.iter(f"{{{_O}}}OLEObject") if not A._in_fallback(o)), start=1):
            rid = obj.get(A._q("r", "id"))
            target = rels.get(rid, ("", "", True))[1] if rid in rels and not rels[rid][2] else ""
            ext = posixpath.splitext(target)[1].lower()
            label = _name(obj, A, k, {".pptx": "Embedded slides", ".vsdx": "Embedded Visio drawing"}.get(ext, "Embedded object"))
            lines = []
            if target in names and ext in (".pptx", ".vsdx", ".xlsx", ".docx"):
                try:
                    lines = _package_text(z.read(target), ext)
                except Exception:                               # noqa: BLE001
                    diag.swallowed()
            if not lines:
                shape = obj.getparent()
                img = next((i for i in (shape.iter(A._q("v", "imagedata")) if shape is not None else [])), None)
                irid = img.get(A._q("r", "id")) if img is not None else None
                itarget = rels[irid][1] if irid in rels and not rels[irid][2] else ""
                iext = posixpath.splitext(itarget)[1].lower()
                if itarget in names and iext in A.VECTOR_EXTS:
                    try:
                        text, how = A.read_vector(z.read(itarget), iext)
                    except Exception:                           # noqa: BLE001
                        diag.swallowed(); text, how = "", ""
                    if text.strip():
                        out.append({"label": label, "text": text, "how": "picture" if how == "OCR" else "exact",
                                    "para": _anchor(obj, A, index)})
                        continue
                out.append({"label": label, "text": "", "how": "unread", "para": _anchor(obj, A, index)})
                continue
            out.append({"label": label, "text": "\n".join(lines), "how": "exact", "para": _anchor(obj, A, index)})
        pics, seen, k = [], set(), 0
        for blip in body.iter(A._q("a", "blip")):
            if A._in_fallback(blip):
                continue
            rid = blip.get(A._q("r", "embed"))
            if not rid or rid not in rels or rels[rid][2]:
                continue
            target = rels[rid][1]
            ext = posixpath.splitext(target)[1].lower()
            if target not in names or ext not in A.IMAGE_EXTS | A.VECTOR_EXTS:
                continue
            k += 1
            if target in seen or z.getinfo(target).file_size > A.MAX_EMBEDDED_IMAGE_BYTES:
                continue
            seen.add(target)
            name = _name(blip, A, k, "Picture")
            if ext in A.VECTOR_EXTS:                            # 4.122.0: a drawing's own words first, else drawn and read
                try:
                    text, how = A.read_vector(z.read(target), ext)
                except Exception:                               # noqa: BLE001
                    diag.swallowed(); text, how = "", ""
                f = {"label": name, "text": text, "how": ("picture" if how == "OCR" else "exact") if text.strip() or how else "unread",
                     "para": _anchor(blip, A, index)}
                if f["how"] == "picture" and getattr(A._typed_only, "poor", False):
                    f["poor"] = True
                if keep and f["how"] == "picture":
                    f.update(data=z.read(target), ext=ext)
                out.append(f)
                continue
            pics.append((name, z.read(target), _anchor(blip, A, index), ext))
        if pics:
            r = picpool.Reader(say, "Reading the figures")
            try:
                keys = [(name, r.submit(data), para, data, ext) for name, data, para, ext in pics]
                r.finish()
            finally:
                r.close()
            for name, key, para, data, ext in keys:
                text = A._OCR_CACHE.get(key)
                if text is None:                                # 4.176.0 (DC1): another read emptied the shared cache while this
                    text = picpool.kept(key) or ""             # draft was read in the background: the words kept with the effort
                f = {"label": name, "text": text, "how": "unread" if key in r.failed else "picture", "para": para}
                if key in A._POOR:                              # 4.373.0 (PR-2): named on Decide, its words still used
                    f["poor"] = True
                if keep:
                    f.update(data=data, ext=ext)
                out.append(f)
            out.append({"label": "", "text": "", "how": "count", "n": len(pics), "read": r.n})
    return out


def _sure(text, unlisted, sure):
    """sure: {term: (the reader's confidence, line)}, None once a figure has the term in its own words."""
    for t, got in __import__("picsure").of(text, [u["term"] for u in unlisted]).items():
        if t not in sure or sure[t] is not None and got[0] > sure[t][0]:
            sure[t] = got


def terms(figs, listed, reads=None):
    import acrfix as F
    import app_gui as A
    common = A.common_words()
    use, unlisted, seen, where, unread, info, sure, poor = {}, [], set(), {}, [], {}, {}, []
    rxs = {t: F._term_rx(t) for t in listed}
    pictures = kept = 0
    for f in figs:
        if f["how"] == "count":
            pictures, kept = f["n"], f["n"] - f["read"]
            continue
        if f["label"]:                                         # 4.124.0 (AC4): each figure, for Changed in a figure
            info[f["label"]] = {"how": f["how"], "hash": hashlib.sha1((f["text"] or "").encode("utf-8")).hexdigest()[:16]}
        if f["how"] == "unread":                               # 4.122.0: said, for Could not read (AC4)
            unread.append(f["label"])
            continue
        if f.get("poor"):
            poor.append([f["label"], f.get("para")])
        text = f["text"] or ""
        for t, rx in rxs.items():
            n = len(rx.findall(text))
            if n:
                use[t] = use.get(t, 0) + n
                if f["label"] and f["label"] not in where.setdefault(t, []):
                    where[t].append(f["label"])           # 4.121.0: which figures, for Found in on The list
        for m in F._ACR.finditer(text):
            t = m.group(1)
            if reads is not None and t not in listed:
                t = reads(t) or t
            if t in listed or t in F._SKIP or len(t) < 2 or t in seen or t.lower() in common:
                continue
            seen.add(t)
            unlisted.append({"term": t, "where": f"In {f['label']}" + (" (read from the picture)" if f["how"] == "picture" else "")})
        if f["how"] == "picture":
            _sure(text, unlisted, sure)
        else:
            sure.update({u["term"]: None for u in unlisted if u["term"] in text})
    for u in unlisted:                                         # 4.348.0 (HP-B): how sure the reader was, its surest figure
        if sure.get(u["term"]):
            u["read"] = list(sure[u["term"]])
    return {"use": use, "unlisted": unlisted, "pictures": pictures, "kept": kept, "where": where,
            "unread": unread, "info": info, "poor": poor}


def add_to(report, path, listed, reads=None, say=None):
    if report is None:
        return report
    try:
        got = terms(read(path, say), listed, reads)
    except Exception as e:                                      # noqa: BLE001  the text check stands on its own
        diag.swallowed()
        report["figures"] = {"use": {}, "unlisted": [], "pictures": 0, "kept": 0, "said": f"Figures not read ({type(e).__name__})"}
        return report
    in_text = report.get("use") or {}
    report["figures"] = got
    report["only_in_figure"] = sorted(t for t in got["use"] if t not in in_text)
    text_unlisted = {f["term"] for f in report.get("findings") or [] if f["kind"] == "unlisted"}
    got["unlisted"] = [u for u in got["unlisted"] if u["term"] not in text_unlisted]
    import acrfix as F
    return F.settle_once(report)                    # UO-A: a use in a figure counts toward used once


def pictures(path):
    """4.338.0 (AD-3, call l): [{"label", "data", "ext"}], the pictures inside a Word or PowerPoint file, in order and each
    once, for Graphics Review to pick from. Nothing is read by OCR. A drawing with no picture bytes (a chart, SmartArt, a
    Windows metafile) is left out."""
    import app_gui as A
    out, seen = [], set()
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if "word/document.xml" in names:
            parts = [("word/document.xml", "")]
        else:
            got = [(int(m.group(1)), n) for n in names for m in [re.fullmatch(r"ppt/slides/slide(\d+)\.xml", n)] if m]
            parts = [(n, f"Slide {i}, ") for i, n in sorted(got)]
        for part, head in parts:
            body, rels, k = A._xml(z, part), A.zip_rels(z, part), 0
            for blip in body.iter(A._q("a", "blip")):
                rid = blip.get(A._q("r", "embed"))
                if A._in_fallback(blip) or rid not in rels or rels[rid][2]:
                    continue
                k += 1
                target = rels[rid][1]
                ext = posixpath.splitext(target)[1].lower()
                if target in seen or target not in names or ext not in A.IMAGE_EXTS or z.getinfo(target).file_size > A.MAX_EMBEDDED_IMAGE_BYTES:
                    continue
                seen.add(target)
                out.append({"label": f"{head}Picture {k}" if head else _name(blip, A, k, "Picture"), "data": z.read(target), "ext": ext})
    return out
