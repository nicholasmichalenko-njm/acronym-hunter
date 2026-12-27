"""Reading one page for Decide (moved out of acrpageview in 4.288.0 to keep that file under 800 lines): a picture or
PDF page read off the window's thread, and why a place has no page to show. Rules and the trained readers only (No
AI); files are only read; nothing leaves the PC."""
import app_gui as A
import diag
from . import foundview as FV


def _none_here(view):
    """4.187.7: why a place has no page to show, in words. 4.356.0 (open item D55): with the finds themselves, each under the
    figure it was read in, so each has its card as on any page: (the words, True when finds are listed)."""
    DV = __import__("draftvols")                 # a draft's name alone: finds outside its sections
    vol = view.key[len(DV.FROM) + 2:] if (view.key or "").startswith(DV.FROM + ": ") and DV.SEP not in view.key else None
    if not vol:
        return "This place cannot be shown here. As a list shows each find and where it was found.", False
    by = {}
    for t in view.terms_here():
        fig = str(((view.session.results.get(t) or {}).get("from_figures") or {}).get(vol) or "").removeprefix("In ")
        by.setdefault(fig, []).append(t)
    why = ("These finds are in the draft's figures, not its text." if by and "" not in by
           else "These finds are in the draft's figures, text boxes, headers or footers, not its sections.")
    if not by:
        return why, False
    rows = ["\n".join([fig or "Elsewhere in the draft"] + sorted(by[fig])) for fig in sorted(by, key=lambda f: (not f, _in_order(f)))]
    return why + " Click one to decide it.\n\n" + "\n\n".join(rows), True


def _in_order(name):
    """Figure 2 before Figure 10."""
    import re
    return [(1, int(p), "") if p.isdigit() else (0, 0, p) for p in re.split(r"(\d+)", name)]


def _typed(path, key):
    """True when the PDF page has words of its own."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(path)
    try:
        return doc[int(key.rsplit("(p.", 1)[1].split(")")[0].split(",")[0]) - 1].get_textpage().count_chars() > 0
    except (IndexError, ValueError):
        return False
    finally:
        doc.close()


def read_page(path, loader, key, terms, ocr=True):
    """(QImage, readings, typed finds, note) for one page: a PDF page's typed text is found where it is written; a picture
    or a scanned page is read (the scan's readings, kept with the effort, are drawn without reading again).
    4.300.0 (WP-B): a page with no terms and words of its own (a box dragged on it) needs no reading; ocr=False (a page only
    scrolled past): None instead of a new reading."""
    img = loader()
    typed, lines, note = [], [], ""
    if path.lower().endswith(".pdf"):
        for t in terms:
            for b in FV.pdf_hits(path, key, img.height, t):
                typed.append({"term": t, "box": b, "conf": None, "line": t})
    if not typed and not (path.lower().endswith(".pdf") and not terms and _typed(path, key)):
        try:
            import picreadings as PR
            k = PR.key_of(img)
            kept = PR.get(k)
            if kept is None and not ocr:
                return None
            if kept is None:
                kept = A.scan_readings(A._pil_png(img))
                PR.put(k, kept); PR.flush()
            lines = [(b, t, c) for b, t, c, _how in kept]
        except Exception as e:  # noqa: BLE001  the page is still worth seeing
            diag.swallowed()
            note = f"The reader could not run here ({type(e).__name__}), so nothing is boxed."
    return FV._qimage(img), lines, typed, note


read_page = FV.one_at_a_time(read_page)       # 4.30.5: one picture is read at a time (foundview.READ_LOCK)
