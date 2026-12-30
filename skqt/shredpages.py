"""4.375.0 (E35): where Shred's pieces are on the pages, for a very large document.

A 400-page specification held the window for about 25 s when it was picked: every page was read for its boxes on the
window's own thread, and then all of it once more, because the page just drawn was drawn again (4.367.0, D83). Now a
large document's pages are read on a worker under the cover (offthread.run), a page whose pieces have not moved is not
read again (pagesent.page_maps), and a page that shows what was just read is left as it is. Nothing leaves the PC."""
import os

import diag
import pagesent as PS

from . import offthread as OT


def read(page, rows, heads):
    """(where each piece is, the map of each page) of the document on the page. Large ones off the window's thread."""
    pdf, pages, rows = page.pdf, len(page.tops), [dict(it) for it in rows]
    kept = page.__dict__.setdefault("_page_maps", {})

    def work():
        try:
            placed = PS.place_all(pdf, rows)
        except Exception:  # noqa: BLE001  as before: no piece has a box, and the page still shows
            diag.swallowed()
            placed = {}
        items = [dict(it, place=placed[it["id"]][0], lead_place=placed[it["id"]][1]) for it in rows if it["id"] in placed]
        try:
            return placed, PS.page_maps(pdf, pages, items, heads, kept)
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return placed, {}
    if len(rows) <= OT.SAVE_INLINE or _known(kept, pdf):
        return work()
    return OT.run(page.host, "Drawing the pages", f"{len(rows):,} pieces on {pages:,} pages", work)


def suggested(page, items, one):
    """[(piece id, one(piece))] for each: 2 s of the wait on a 400-page file, so many are worked out on a worker too."""
    if len(items) <= OT.SAVE_INLINE:
        return [(it["id"], one(it)) for it in items]
    return OT.run(page.host, "Working out the suggestions", f"{len(items):,} pieces", lambda: [(it["id"], one(it)) for it in items])


def _known(kept, pdf):
    """The document's pages are read already (a piece combined or split): only what moved is read again, in place."""
    return bool(kept.get("pages")) and kept.get("doc") is PS.doc_of(pdf)


def _state(page):
    try:
        st = os.stat(page.pdf)
    except (OSError, TypeError, ValueError):
        return None
    return (page.pdf, st.st_size, st.st_mtime_ns, page.file,
            [(it["id"], it.get("text"), it.get("place"), it.get("lead_place"), it.get("area")) for it in page.R.rows_of(page.file)],
            [(h.get("num"), h.get("title"), h.get("file")) for h in page.M.headings])


def drawn(page):
    """The page has just been drawn: remember what of."""
    page._drawn = (page.canvas, page.M, _state(page)) if page.cx is None and page.R is not None else None


def fresh(page):
    """True when the page shows just this document as it is now."""
    had = getattr(page, "_drawn", None)
    return bool(had and page.cx is None and page.R is not None and page.canvas is not None and page.view.boxes
                and had[0] is page.canvas and had[1] is page.M and had[2] is not None and had[2] == _state(page))
