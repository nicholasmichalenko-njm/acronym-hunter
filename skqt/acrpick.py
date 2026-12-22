"""A term picked on the page, in The list (4.30.4; Nicholas 2026-11-13 20:20: "If I'm looking at the page and I click on
a highlighted selection, I want to be able to make a decision for the item that I clicked on, not the item in the list
at that time ... and then if I click back into the list, go back to making a decision on that").

The page beside the list shows the selected term's place, with the scan's other readings boxed in green. A click on one
of those boxes that holds another of the scan's terms makes that term the one on the card: its definition, its buttons,
its keys, on the same page. The list is left as it is and nothing in it is selected; a click on any row of the list
goes back to the list's own term. A click on a box that holds no term does what it did: it shows what was read there.
Rules only (No AI); nothing leaves the PC."""
import re

from PySide6.QtCore import QEvent, QObject, QTimer

import diag


def clear_layout(lay):
    """Take everything out of a layout, at every depth. 4.30.7 (Nicholas 2026-11-13 20:30: "the buttons move up over top
    of each other as I'm making decisions"): the card was cleared one level down only, so a row inside a row (the
    Definition box with its symbols button) stayed on the card with no place of its own, and each new card drew over it."""
    while lay.count():
        it = lay.takeAt(0)
        w = it.widget()
        if w is not None:
            w.hide(); w.setParent(None); w.deleteLater()
        elif it.layout() is not None:
            clear_layout(it.layout())
            it.layout().deleteLater()


def term_in(session, reading, loc, but="", at=None):
    """The scan's term a clicked reading holds: one found at this place, written in the reading as a whole word. When
    the reading holds several, the one nearest the click (at: how far along the reading the click was, 0 to 1), or the
    longest when that is not known. None when it holds none (or only the term already on the card)."""
    text = str(reading or "")
    if not text.strip() or session is None:
        return None
    hits = []
    for t, d in session.results.items():
        if t == but or d.get("file_error") or loc not in (d.get("locations") or []):
            continue
        for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", text):
            hits.append((t, (m.start() + m.end()) / 2.0))
    if not hits:
        return None
    if at is None:
        return max(hits, key=lambda h: len(h[0]))[0]
    spot = min(max(float(at), 0.0), 1.0) * len(text)
    return min(hits, key=lambda h: (abs(h[1] - spot), -len(h[0])))[0]


def picked(page, current, reading, loc, at=None):
    """A box clicked on the page beside the list. Returns the term now on the card, or None when nothing changed."""
    t = term_in(page.session, reading, loc, but=current, at=at)
    if t is None:
        return None
    page.open_at = (t, loc)
    diag.activity("acronym_picked_on_page")
    if page.select(t):                                    # 4.30.7: it is in the list as filtered: the list focuses it too,
        return t                                          # so the page and the list always show the same term
    page.pinned = t
    was = page.table.blockSignals(True)
    try:
        page.table.clearSelection()                       # not in the list as filtered: the card alone shows it
    finally:
        page.table.blockSignals(was)
    page.show_detail()
    page.host.status(f"{t} is not in the list as it is filtered. It is on the Decision Card; click a row of the list to go back.")
    return t


def terms(page):
    """The term or terms the card is for: the list's selection, or the term picked on the page while the list has none."""
    sel = page.selected_terms()
    if sel:
        page.pinned = None                                # a click in the list goes back to the list
        return sel
    t = getattr(page, "pinned", None)
    return [t] if t and page.session is not None and t in page.session.results else []


def where(view, pt=None):
    """4.138.1: the picture view's zoom, the scene point at its top left corner, and the point clicked (scene)."""
    c = view.mapToScene(0, 0)
    return (view.transform().m11(), c.x(), c.y(), pt.x() if pt is not None else c.x(), pt.y() if pt is not None else c.y())


class _Keep(QObject):
    """Keeps a picture where it was while the new card settles: each resize of the view in that time (the card filling in
    under it) puts the top left corner back. The first press, wheel or key of the person ends it; so do 1.5 seconds."""
    def __init__(self, view, keep):
        super().__init__(view)
        self.view, self.keep = view, keep
        view.viewport().installEventFilter(self)
        QTimer.singleShot(1500, self.stop)

    def eventFilter(self, obj, e):
        t = e.type()
        if t in (QEvent.MouseButtonPress, QEvent.Wheel, QEvent.KeyPress):
            self.stop()
        elif t == QEvent.Resize:
            QTimer.singleShot(0, lambda: _put(self.view, self.keep) if self.keep is not None else None)
        return False

    def stop(self):
        if self.keep is not None:
            self.keep = None
            try:
                self.view.viewport().removeEventFilter(self)
            except RuntimeError:
                pass


def _put(view, keep):
    try:
        view.resetTransform(); view.scale(keep[0], keep[0]); view._room()
        vp = view.viewport()                              # the same top left corner, whatever the view's size
        view.centerOn(keep[1] + vp.width() / 2 / keep[0], keep[2] + vp.height() / 2 / keep[0])
    except RuntimeError:                                  # closed meanwhile
        pass


def hold(view, keep):
    """4.138.1 (Nicholas 2026-12-07: "The preview should remain exactly in the view I have it when I click on an
    item"): the picture back at the zoom and corner kept by where(), and kept there while the card settles."""
    _put(view, keep)
    if getattr(view, "_keep", None) is None or view._keep.keep is None:
        view._keep = _Keep(view, keep)
    else:
        view._keep.keep = keep


def nearest(finds, keep):
    """The find (a box) nearest the point clicked."""
    return min(range(len(finds)), key=lambda i: abs(finds[i][0] + finds[i][2] - 2 * keep[3]) + abs(finds[i][1] + finds[i][3] - 2 * keep[4]))


def hook(page, view, term):
    """The card's page view: clicks pick; a term picked on the page opens on the place it was picked at, the picture
    held at the zoom and position it had (4.138.1: it opened framed on the term's first find, so the page jumped)."""
    def pick(reading, loc, at=None):
        pt = getattr(view, "last_click", None)
        page.keep_view = where(view.view, pt) if getattr(view, "state", "") == "picture" else None
        return picked(page, term, reading, loc, at)
    view.on_pick = pick
    at = getattr(page, "open_at", None)
    if at and at[0] == term and at[1] in view.locs:
        page.open_at = None
        view.keep_view, page.keep_view = getattr(page, "keep_view", None), None
        view.show_place(view.locs.index(at[1]))
    return view
