"""A copy of our draft that a reviewer marked up, read into comments (4.359.0, RL-C, open item 275; claude/stationkeeper-
redlining-in-the-app-direction-2026-11-25.md, "RL-C"). A PDF: its cross-outs, inserts, replacements, highlights and notes
(pdfcomments). A Word file: its tracked changes and comments (redlinedoc).

read(path, ours, copies)  {"kind": "PDF" or "Word file", "items": [...], "texts": the copy's own paragraphs}
An item: {"kind": Strike, Replace, Insert or Comment, "words", "new", "note", "author", "date", "page", "near",
"before", "after", "rel"}. words is what the comment is on, in the copy; before, after and rel say where (reviewplace).
near: a note beside the words, not on them. ours: the marks our draft already had (redlinedoc's found), which a returned
Word copy still carries; they are not the reviewer's. The file is only read. Rules only (No AI); no Qt."""
import os

import reviewplace as PL

KINDS = ("Strike", "Replace", "Insert", "Comment")
WORD = (".docx", ".docm")
BESIDE_WORDS = ("note", "textbox", "stamp", "attachment")       # a PDF mark that stands beside words, not on them


def read(path, ours=(), copies=""):
    ext = os.path.splitext(path)[1].lower()
    if ext in WORD or ext == ".pdf":
        import redlineprep as RP
        with RP._opens(path):                          # 4.354.1: one that does not open is named, with the reason
            return _word(path, ours) if ext in WORD else _pdf(path, copies)
    raise ValueError("Choose a Word file or a PDF: the copy of your draft a reviewer marked up.")


def _item(full, a, b, **more):
    return dict({"new": "", "note": "", "author": "", "date": "", "page": 0, "near": False}, words=full[a:b],
                before=full[max(0, a - PL.BESIDE):a], after=full[b:b + PL.BESIDE], rel=round(a / max(1, len(full)), 5), **more)


# ------------------------------------------------------------------ a Word file
def _same(m):
    return (m["kind"], m["author"], m["date"], PL.norm(m["words"]), PL.norm(m["new"]), PL.norm(m["note"]))


def _word(path, ours):
    import redlinedoc as RD
    doc = RD.Doc(path)
    texts = [q.text() for q in doc.paras]
    full, starts = "\n".join(texts), []
    at = 0
    for t in texts:
        starts.append(at); at += len(t) + 1
    had = [_same(m) for m in ours]
    marks = []
    for m in doc.found:
        k = _same(m)
        if k in had:
            had.remove(k)
        else:
            marks.append(m)
    spots, by = [], {}
    for m in marks:
        a, b = starts[m["para"]] + m["s"], starts[m["para"]] + m["e"]
        g = m["group"] and by.get(m["group"])
        if g:                                              # one comment over several paragraphs
            g[1] = max(g[1], b)
            continue
        x = [a, b, m]
        spots.append(x)
        if m["group"]:
            by[m["group"]] = x
    used = set()
    for a, b, m in spots:                                  # a reviewer's note on exactly their own change goes with it
        if m["kind"] == "Comment":
            continue
        for i, (c, d, n) in enumerate(spots):
            if i not in used and n["kind"] == "Comment" and n["author"] == m["author"] and (c, d) == (a, b):
                m["note"] = n["note"]; used.add(i)
                break
    out = [_item(full, a, b, kind=m["kind"], new=m["new"], note=m["note"], author=m["author"] or "Reviewer", date=m["date"])
           for i, (a, b, m) in enumerate(spots) if i not in used]
    return {"kind": "Word file", "items": out, "texts": texts}


# ------------------------------------------------------------------ a PDF
def _pdf(path, copies):
    import pagesent as PS
    import pdfcomments as PC
    import redlinecheck as CK
    import redlineprep as RP
    if not PC.read(path):
        return {"kind": "PDF", "items": [], "texts": []}
    pdf = RP.page_form(path, copies) or path
    name = os.path.basename(path)
    src = CK.pdf_words(pdf, name)[0]
    d = PS.doc_of(pdf)
    extra, force = PS.decided(pdf, name)
    pinned, stream = PC.pin(pdf, PC.read(pdf) or PC.read(path), src, {"pages": d["pages"], "_out": (set(d.get("skip") or ()) - set(force)) | set(extra)})
    full, starts, last = "", [], None
    for w, n in zip(stream.words, stream.para):
        full += "" if last is None else " " if n == last else "\n"
        starts.append(len(full)); full += w; last = n
    texts = full.split("\n") if full else []
    return {"kind": "PDF", "items": _marks(pinned, full, starts), "texts": texts}


def _marks(comments, full, starts):
    import redlinemarks as RM
    by = {(c["page"], c["n"]): c for c in comments}
    pair, kids, inside = {}, {}, set()
    for c in comments:
        top = c.get("reply_to")
        if top not in by:
            continue
        inside.add((c["page"], c["n"]))
        if c.get("group") or by[top].get("group"):
            pair[top] = c
        else:
            kids.setdefault(top, []).append(c)
    out = []
    for c in sorted(comments, key=lambda c: (c["page"], c["n"])):
        k = (c["page"], c["n"])
        if k in inside:
            continue
        mate = pair.get(k)
        strike = c if c["kind"] == "strike" else mate if mate is not None and mate["kind"] == "strike" else None
        caret = c if c["kind"] == "caret" else mate if mate is not None and mate["kind"] == "caret" else None
        pin = (strike or c).get("pin") or c.get("pin")
        a = b = 0
        if pin:
            a, b = starts[pin[0]] + pin[1], starts[pin[2]] + pin[3]
        said = (c.get("note") or "").strip()
        own = said if RM._norm(said) != RM._norm(c.get("marked")) else ""
        new = ((caret or {}).get("note") or "").strip()
        more = {"author": c.get("author") or "PDF reviewer", "date": c.get("date") or "", "page": c["page"],
                "near": c["kind"] in BESIDE_WORDS or c.get("how") in ("left out", "not placed")}
        if strike is not None and new:
            x = _item(full, a, b, kind="Replace", **more)
            x.update(new=new, note=own if strike is c else "")
        elif strike is not None:
            x = _item(full, a, b, kind="Strike", **more)
            x["note"] = own if strike is c else ""
        elif caret is not None and new:
            at = a if c.get("point", "before") == "before" else b
            x = _item(full, at, at, kind="Insert", **more)
            x["new"] = new
        elif caret is not None:
            w = pin[0] if pin else 0
            end = full.find(" ", starts[w]) if starts else 0
            x = _item(full, starts[w] if starts else 0, end if end > 0 else len(full), kind="Comment", **more)
            x["note"] = "New paragraph here" if c.get("sy") == "P" else RM.SAID["caret"]
        else:
            x = _item(full, a, b, kind="Comment", **more)
            x["note"] = own or (f"Stamp: {c.get('name') or c.get('subject') or 'stamp'}".replace("#20", " ") if c["kind"] == "stamp"
                                else RM.SAID.get(c["kind"], "Comment"))
        for r in sorted(kids.get(k, []), key=lambda r: (r.get("date") or "", r["n"])):
            t = (r.get("note") or "").strip()
            if r.get("state") and RM._norm(t) in ("", RM._norm(r["state"])):
                t = f"Marked {r['state']}"
            if t:
                x["note"] = "\n".join(y for y in (x["note"], f"Reply from {r.get('author') or 'PDF reviewer'}: {t}") if y)
        out.append((a, len(out), x))
    return [x for _a, _n, x in sorted(out, key=lambda y: y[:2])]
