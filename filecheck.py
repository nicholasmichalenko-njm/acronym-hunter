"""4.313.0 (UF-2, G9 of claude/stationkeeper-user-flows.md): why a file cannot be read, in plain words, asked before it is
added. An empty, locked or damaged file was "added" like any other, and only Shred said so later, in the same words for each
and with a code name. Looks at the start of the file and at whether it opens; nothing in it is read or kept. Rules only
(No AI); nothing leaves the PC."""
import os
import zipfile

EMPTY = "it is empty"
LOCKED = "it needs a password to open; save a copy without one"
DAMAGED = "it is damaged or was cut short"
OFFICE = (".docx", ".pptx", ".xlsx")
_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_PARTS = (("word/", "a Word file", ".docx"), ("ppt/", "a PowerPoint file", ".pptx"), ("xl/", "an Excel file", ".xlsx"))


def _really(what, ext):
    return f"it is really {what}; rename it to end in {ext}"


def _office(path, ext, head):
    if head.startswith(b"%PDF"):
        return _really("a PDF", ".pdf")
    if head.startswith(_OLE):                            # a locked Office file is kept in an old Office wrapper
        with open(path, "rb") as f:
            data = f.read()
        return LOCKED if "EncryptedPackage".encode("utf-16-le") in data else _really("an old Office file", {".docx": ".doc", ".pptx": ".ppt"}.get(ext, ".xls"))
    kind = _inside(path)
    if kind is None:
        return DAMAGED
    return "" if not kind or kind[1] == ext else _really(*kind)


def _inside(path):
    """What an Office zip holds: (words, ending), () for another zip, None when it does not open."""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
    except (zipfile.BadZipFile, OSError, ValueError):
        return None
    return next(((w, e) for p, w, e in _PARTS if any(n.startswith(p) for n in names)), ())


def _pdf(path, head):
    import pypdfium2 as pdfium
    try:
        doc = pdfium.PdfDocument(path)
        try:
            return "" if len(doc) else EMPTY
        finally:
            doc.close()
    except pdfium.PdfiumError as e:
        if "password" in str(e).lower():
            return LOCKED
    return _really(*_inside(path)) if head.startswith(b"PK") and _inside(path) else DAMAGED


def why(path):
    """Why this file cannot be read ("it is empty"), or "" when it opens or is a kind this does not look at."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if not os.path.getsize(path):
            return EMPTY
        with open(path, "rb") as f:
            head = f.read(1024)
    except PermissionError:
        return "another program has it open, or this PC may not read it"
    except OSError:
        return "it is not there any more"
    if ext in OFFICE:
        return _office(path, ext, head)
    return _pdf(path, head) if ext == ".pdf" else ""


def unread(path, error=None):
    """The words for a read that stopped: this file's own reason, else plain words with no code name."""
    return why(path) or ("it is not there any more" if isinstance(error, FileNotFoundError) else "it does not open the way its kind should")
