"""4.22.0: Prepare for redline. Every PDF and picture in Documents can be prepared, one row each, with one button.

Three routes, all from the same reading of the PDF:
- a PDF (or a picture) becomes a Word copy that flows (redlinecopy): its pictures, headers and footers, fonts, tables;
- a PDF with a reviewer's comments becomes that copy with each comment where it was made: a tracked change for a
  cross-out, an insert or a replacement, a Word comment for a highlight or a note (pdfcomments, redlinemarks);
- a PDF's comments go into a Word file you already have (into_word): a dated copy of your file, never the file itself.
A picture or a scanned PDF is read from its page copy with words (ocrpdf), made when it is missing.
Rules only (No AI); nothing leaves the PC."""
import contextlib, datetime, json, os, re, shutil

import redlinecopy as RC
from counted import s as _pl


WORD = (".docx", ".docm")
EXCEL = (".xlsx", ".xlsm", ".xls")                 # 4.354.0 (RL-A; his words 2026-12-26: "Needs to work on word and excel")


def kind(path):
    """"pdf", "picture", "word" (4.228.0), "excel" (4.354.0), or "" for a file Redlining cannot prepare."""
    import ocrpdf
    low = (path or "").lower()
    if low.endswith(".pdf"):
        return "pdf"
    if ocrpdf.is_image(low):
        return "picture"
    return "word" if low.endswith(WORD) else "excel" if low.endswith(EXCEL) else ""


def sources(lib, marked=True):
    """[(doc id, name, path, kind)]. 4.25.3 (answer 25: "I only run redlines on things we mark as a Redlined
    Deliverable"): only those marked To redline, unless marked is False. 4.228.0 (Nicholas 2026-12-18: "it should be
    populating a list already from the document, for any document that's listed for redlines"): every marked document
    is a row, whatever its file: a PDF or a picture is prepared as before, a Word file gets a working copy, another file
    has kind "file", and one whose file is not on this PC has path "" and kind "missing". With marked False (the
    documents that could be marked), only the files Redlining can prepare."""
    out = []
    for d in lib.all:
        if not d.get("versions"):
            continue
        if marked and "redline" not in (d.get("returns") or []):
            continue
        p = lib.path_of(d["versions"][-1])
        here = bool(p) and os.path.isfile(p)
        k = kind(p) if here else ""
        if k:
            out.append((d["id"], d["name"], p, k))
        elif marked:
            out.append((d["id"], d["name"], p if here else "", "file" if here else "missing"))
    return out


def rows_of(lib, ids):
    """4.235.0 (NR2): the rows of the documents on Redlining's own list (toollists), in its order, as sources() makes
    a marked document's row (a file not on this PC: path "", kind "missing")."""
    out = []
    for i in ids or []:
        d = lib.doc(i)
        if d is None or not d.get("versions"):
            continue
        p = lib.path_of(d["versions"][-1])
        here = bool(p) and os.path.isfile(p)
        k = kind(p) if here else ""
        out.append((d["id"], d["name"], p if here else "", k or ("file" if here else "missing")))
    return out


def page_form(path, copies_folder="", make=True):
    """The PDF a file is read from: the PDF itself, or the page copy with words of a picture or a scanned PDF (made
    when missing and make is True). "" when there is none yet."""
    import ocrpdf
    if not ocrpdf.needs_copy(path):
        return path
    if not copies_folder:
        return path if kind(path) == "pdf" else ""
    c = ocrpdf.copy_path(path, copies_folder)
    if os.path.isfile(c) and os.path.getsize(c) > 0:
        return c
    return ocrpdf.make(path, copies_folder) if make else ""


def copies_of(folder, path):
    """The prepared Word files made from one source (newest first): [(copy path, its sidecar)]."""
    name = os.path.basename(path)
    out = []
    for c in RC.copies(folder) if folder else []:
        side = RC.sidecar(c) or {}
        if side.get("source") == name:
            out.append((c, side))
    out.sort(key=lambda x: x[1].get("made", ""), reverse=True)
    return out


def state(folder, path):
    """{"copy", "when", "comments", "changes", "listed", "into"} of the newest prepared file of a source; "copy" is ""
    when it has not been prepared."""
    if (path or "").lower().endswith((".xlsx", ".xlsm")):   # 4.354.0: an Excel file is redlined from the file itself
        return {"copy": path, "when": "", "comments": 0, "changes": 0, "listed": 0, "into": ""}
    got = copies_of(folder, path)
    if not got:
        return {"copy": "", "when": "", "comments": 0, "changes": 0, "listed": 0, "into": ""}
    c, side = got[0]
    recs = side.get("comments") or []
    return {"copy": c, "when": (side.get("made") or "")[:16].replace("T", " "), "comments": len(recs),
            "changes": sum(1 for r in recs if r.get("became") in ("deletion", "insertion", "replacement")),
            "listed": sum(1 for r in recs if r.get("became") == "listed only"), "into": side.get("into", "")}


def said(st):
    """A row's state in words."""
    if not st["copy"]:
        return "Not prepared"
    if not st["when"]:
        return "Ready"
    out = f"Prepared {st['when']}"
    if st["into"]:
        out += f", into {st['into']}"
    if st["comments"]:
        out += f", {st['comments']} comment{_pl(st['comments'])} placed" if not st["listed"] else \
            f", {st['comments'] - st['listed']} of {st['comments']} comment{_pl(st['comments'])} placed"
    return out


def _resource(path, pdf):
    """The sidecar names the document the person knows, not the page copy it was read from."""
    if os.path.abspath(pdf) == os.path.abspath(path):
        return {}
    return {"source": os.path.basename(path), "read_from": os.path.basename(pdf)}


def _side_update(copy, **more):
    side = RC.sidecar(copy) or {}
    side.update(more)
    with open(copy + RC.SIDE, "w", encoding="utf-8") as f:
        json.dump(side, f, indent=1, ensure_ascii=False)
    return side


MADE_AS = "copy_sha256"        # on a sidecar: the prepared file as it was made, to tell one worked on since


def _unused(out):
    """out, or out with (2), (3)... when there is a file of that name."""
    stem, ext = os.path.splitext(out)
    n = 2
    while os.path.exists(out):
        out = f"{stem} ({n}){ext}"
        n += 1
    return out


def _place(folder, name, **same):
    """4.353.2 (open item D61): where a prepared file goes. A file there is never written over, so a second reviewer's
    PDF, or work done in Word since, keeps its own: the new one gets (2). The one case made again in place is a file
    nobody touched since it was made from the very same thing (same: what its sidecar must say)."""
    first = os.path.join(folder, name)
    stem = os.path.splitext(name)[0]
    for c in RC.copies(folder):
        b = os.path.splitext(os.path.basename(c))[0]
        if b != stem and not re.fullmatch(re.escape(stem) + r" \(\d+\)", b):
            continue
        side = RC.sidecar(c) or {}
        if side.get(MADE_AS) and all(side.get(k) == v for k, v in same.items()) and side[MADE_AS] == RC._sha(c):
            return c
    return _unused(first)


@contextlib.contextmanager
def _whole(out):
    """4.378.0 (D65): a prepared file is made in a folder of its own and put in place when it is whole, so a stop halfway
    leaves the copy that was there."""
    import workspace as W
    W.make_folder(os.path.dirname(out))
    d = W.temp_folder(os.path.dirname(out), "~m")
    try:
        new = os.path.join(d, os.path.basename(out))
        yield new
        os.replace(new, out)
        os.replace(new + RC.SIDE, out + RC.SIDE)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def word_copy(path, folder):
    """4.228.0: a Word file marked To redline is redlined in a dated working copy in folder (the file itself is never
    changed), with the sidecar the checks read. Returns the same keys as redlinecopy.build."""
    import redlinecheck as CK
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, RC.copy_name(path))
    if os.path.abspath(out) == os.path.abspath(path):
        raise Told("This Word file is already today's working copy.")
    out = _unused(out)                             # a copy marked up today is never written over: Prepare again adds (2)
    shutil.copyfile(path, out)
    paras = [p for p in CK.docx_paragraphs(out, reject=True) if p["text"].strip()]
    side = {"format": RC.FORMAT, "layout": "word", "source": os.path.basename(path), "source_sha256": RC._sha(path),
            "made": datetime.datetime.now().isoformat(timespec="microseconds"), "paragraphs": paras, "set_aside": []}
    with open(out + RC.SIDE, "w", encoding="utf-8") as f:
        json.dump(side, f, indent=1, ensure_ascii=False)
    return {"path": out, "paragraphs": len(paras), "headings": 0, "tables": 0, "set_aside": 0, "pictures": 0,
            "word": True}


class Told(ValueError):
    """Its words say all of it: nothing to read in Shred first (4.356.0)."""


class Unreadable(Told):
    """4.354.1 (error E19): a file that does not open (damaged, cut short, locked). Its words name the file and say why."""


def unreadable(*paths):
    """Why the first of these files that cannot be read cannot be, in words for the person, or "" when all open."""
    import filecheck
    return next((f"{os.path.basename(p)} can't be used: {w}. Nothing was made of it." for p in paths for w in (filecheck.why(p),) if w), "")


def told(e):
    """What to say of a ValueError from here: a file with no words yet is read in Shred; one that does not open is not."""
    return str(e) + ("" if isinstance(e, Told) else " Read its pages in Shred first.")


@contextlib.contextmanager
def _opens(*paths):
    """Stops with Unreadable when one of the files does not open, or when one of the PDF's pages does not."""
    import filecheck
    import pypdfium2 as pdfium
    why = unreadable(*paths)
    if why:
        raise Unreadable(why)
    try:
        yield
    except pdfium.PdfiumError:
        raise Unreadable(f"{os.path.basename(paths[0])} can't be used: {filecheck.DAMAGED}. Nothing was made of it.") from None


def excel_copy(path, folder, convert=None):
    """4.354.0 (RL-A): an Excel file needs no copy (path is given back); an old one (.xls) is saved as today's kind by
    Excel, with the sidecar that names its source."""
    if not path.lower().endswith(".xls"):
        return {"path": path, "paragraphs": 0, "headings": 0, "tables": 0, "set_aside": 0, "pictures": 0, "excel": True}
    import oldexcel
    import workspace as W
    new = (convert or oldexcel.convert)(path)
    W.make_folder(folder)
    out = _unused(os.path.join(folder, os.path.splitext(RC.copy_name(path))[0] + os.path.splitext(new)[1]))
    shutil.copyfile(new, out)
    with open(out + RC.SIDE, "w", encoding="utf-8") as f:
        json.dump({"format": RC.FORMAT, "layout": "excel", "source": os.path.basename(path), "source_sha256": RC._sha(path),
                   "made": datetime.datetime.now().isoformat(timespec="microseconds"), "paragraphs": [], "set_aside": []}, f, indent=1)
    return {"path": out, "paragraphs": 0, "headings": 0, "tables": 0, "set_aside": 0, "pictures": 0, "excel": True}


def prepare(path, folder, copies_folder="", layout=None, comments=True):
    """Routes 1 and 2: the Word copy of a PDF or a picture, in folder, with the PDF's comments placed. Returns
    redlinecopy.build's result. Raises ValueError when the file has no words to read (Unreadable when it does not open).
    4.228.0: a Word file gets its working copy (word_copy)."""
    with _opens(path):
        return _prepare(path, folder, copies_folder, layout, comments)


def _prepare(path, folder, copies_folder, layout, comments):
    import ocrpdf
    if kind(path) == "word":
        return word_copy(path, folder)
    if kind(path) == "excel":
        return excel_copy(path, folder)
    if not copies_folder and ocrpdf.needs_copy(path):       # a file outside any effort: its page copy is not kept
        import tempfile
        copies_folder = tempfile.mkdtemp(prefix="sk_redline_")
    pdf = page_form(path, copies_folder)
    if not pdf:
        raise ValueError("This picture has not been read yet.")
    out = _place(folder, RC.copy_name(path), source_sha256=RC._sha(pdf))
    with _whole(out) as new:
        res = RC.build(pdf, new, name=os.path.basename(path), layout=layout, comments=comments)
        _side_update(new, **_resource(path, pdf), **{MADE_AS: RC._sha(new)})
    return dict(res, path=out) if "path" in res else res


def made_from(docx, lib=None):
    """4.378.0 (D75; his card 2026-12-31 06:35 MT: "Say so, and let me choose"): None, or for a copy the app prepared
    {"name": the file it was made from, "path": that Word file where it is now, "" when it is no Word file or is not found}."""
    side = RC.sidecar(docx)
    if not side:
        return None
    name, sha = (side["into"], side.get("into_sha256")) if side.get("into") else (side.get("source") or "", side.get("source_sha256"))
    out = {"name": name, "path": ""}
    if name.lower().endswith((".docx", ".docm")):
        near = os.path.dirname(os.path.abspath(docx))
        for p in [os.path.join(d, name) for d in (near, os.path.dirname(near))] + ([lib.path_of(v) or "" for d in lib.all for v in d.get("versions") or []] if lib else []):
            if os.path.basename(p).casefold() == name.casefold() and os.path.isfile(p) and (not sha or RC._sha(p) == sha):
                out["path"] = p
                break
    return out


def into_name(docx, when=None):
    stem = os.path.splitext(os.path.basename(docx))[0]
    return f"{stem} - redline copy - {(when or datetime.date.today()).isoformat()}.docx"


def into_word(path, docx, folder, copies_folder=""):
    """Route 3: the PDF's comments into a dated copy of a Word file you already have (the same text as the PDF).
    Returns {"path", "comments": [what each became], "changes", "word_comments", "listed", "nearby", "words": (in the
    PDF, found in the Word file)}; "comments" is empty when the PDF has none (nothing is written then)."""
    with _opens(path, docx):
        return _into_word(path, docx, folder, copies_folder)


def _into_word(path, docx, folder, copies_folder):
    import pdfcomments as PC
    import pagesent as PS
    import redlinecheck as CK
    import redlinemarks as RM
    pdf = page_form(path, copies_folder)
    if not pdf:
        raise ValueError("This picture has not been read yet.")
    found = PC.read(pdf)
    if not found:
        return {"path": "", "comments": [], "changes": 0, "word_comments": 0, "listed": 0, "nearby": 0, "words": (0, 0)}
    name = os.path.basename(path)
    src = CK.pdf_words(pdf, name)[0]
    d = PS.doc_of(pdf)
    extra, force = PS.decided(pdf, name)
    doc = {"pages": d["pages"], "_out": ((set(d.get("skip") or ()) - set(force)) | set(extra))}
    pinned, stream = PC.pin(pdf, found, src, doc)
    os.makedirs(folder, exist_ok=True)
    into, sha = os.path.basename(docx), RC._sha(pdf)
    out = _place(folder, into_name(docx), source_sha256=sha, into=into, into_sha256=RC._sha(docx))
    clean = [p for p in CK.docx_paragraphs(docx, reject=True) if p["text"].strip()]
    with _whole(out) as new:
        shutil.copyfile(docx, new)
        recs = RM.apply(new, pinned, stream, src)
        have = {w for p in clean for w in p["text"].split()}
        words = [w for w in stream.words]
        side = {"format": RC.FORMAT, "layout": "existing", "source": name, "source_sha256": sha,
                "made": datetime.datetime.now().isoformat(timespec="microseconds"), "paragraphs": clean, "set_aside": [],
                "comments": recs, "into": into, "into_sha256": RC._sha(docx), MADE_AS: RC._sha(new)}
        if os.path.abspath(pdf) != os.path.abspath(path):
            side["read_from"] = os.path.basename(pdf)
        with open(new + RC.SIDE, "w", encoding="utf-8") as f:
            json.dump(side, f, indent=1, ensure_ascii=False)
    became = [r["became"] for r in recs]
    return {"path": out, "comments": recs,
            "changes": sum(1 for b in became if b in ("deletion", "insertion", "replacement")),
            "word_comments": sum(1 for b in became if b == "comment"),
            "listed": sum(1 for b in became if b == "listed only"),
            "nearby": sum(1 for r in recs if r["how"] in ("position", "left out", "nearby words")),
            "words": (len(words), sum(1 for w in words if w in have))}
