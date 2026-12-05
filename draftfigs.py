"""The figures of a draft read in the same check as its text (4.119.0; claude/stationkeeper-acronyms-direction.md, AC2's
first part, and his words of 2026-12-05: a large document with images in one pass, "fast and seemless").

Check the drafts used to read a volume's text only. It now reads the figures inside the same Word file too: the words
stored in the file exactly (SmartArt, charts) and the pictures by OCR, several at a time, a picture read at an earlier
check with the same reader taken from what was kept (picpool, pictext). Each figure is named by its caption ("Figure
3-2") where one sits under or over it, else by its name in Word ("Picture 7").

read(path, say=None) -> [{"label", "text", "how"}]          how: "exact" or "picture"
terms(figs, listed, reads=None) -> {"use": {term: n}, "unlisted": [{"term", "where"}], "pictures": n, "kept": n,
                                     "where": {term: [figure names]}}   (4.121.0: where, for Found in)
add_to(report, path, listed, reads=None, say=None) -> report with "figures" added, and "only_in_figure": the listed
terms a draft uses only in its figures (each still needs a spelled-out first use in the text)
First use is judged in running text only, as before (a figure is never a first use). Rules only (No AI); nothing leaves
the PC."""
import posixpath, re, zipfile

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


def read(path, say=None):
    import app_gui as A
    import picpool
    out = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        part = "word/document.xml"
        body = A._xml(z, part)
        rels = A.zip_rels(z, part)
        W_P = A._q("w", "p")
        for kind, target, external in rels.values():          # exact words: SmartArt and charts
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
                            "text": "\n".join(lines), "how": "exact"})
        pics, seen, k = [], set(), 0
        for blip in body.iter(A._q("a", "blip")):
            if A._in_fallback(blip):
                continue
            rid = blip.get(A._q("r", "embed"))
            if not rid or rid not in rels or rels[rid][2]:
                continue
            target = rels[rid][1]
            if target not in names or posixpath.splitext(target)[1].lower() not in A.IMAGE_EXTS:
                continue
            k += 1
            if target in seen or z.getinfo(target).file_size > A.MAX_EMBEDDED_IMAGE_BYTES:
                continue
            seen.add(target)
            p = next(blip.iterancestors(W_P), None)
            name = _caption_near(p, A) if p is not None else ""
            pics.append((name or A.shape_name(blip) or f"Picture {k}", z.read(target)))
        if pics:
            r = picpool.Reader(say, "Reading the figures")
            try:
                keys = [(name, r.submit(data)) for name, data in pics]
                r.finish()
            finally:
                r.close()
            out += [{"label": name, "text": A._OCR_CACHE.get(key, ""), "how": "picture"} for name, key in keys]
            out.append({"label": "", "text": "", "how": "count", "n": len(pics), "read": r.n})
    return out


def terms(figs, listed, reads=None):
    import acrfix as F
    import app_gui as A
    common = A.common_words()
    use, unlisted, seen, where = {}, [], set(), {}
    rxs = {t: F._term_rx(t) for t in listed}
    pictures = kept = 0
    for f in figs:
        if f["how"] == "count":
            pictures, kept = f["n"], f["n"] - f["read"]
            continue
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
    return {"use": use, "unlisted": unlisted, "pictures": pictures, "kept": kept, "where": where}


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
    return report
