"""Decide > On the page: where the page sits after each decision (4.187.7). Nicholas, 2026-12-14 11:25 MT: "everytime I
make a selection the preview on a graphic jumps up and away and it's very annoying to have to recneter the preview each
time. For each candidate, it should snap the item in question dead center to the users screen so they can see it without
moving around. This should be toggleable to so the user has the option to set the zoom and position themselves and it
not move at all for each candidate."

The cause: a decision that moved to the next page (a picture) fitted the new page again, then fitted it once more after
the find was centered, so the zoom was lost and the find was off center. Now:
- Off (the default): each find to decide is put in the middle of the view, at the zoom the person set; a new page keeps
  that zoom (the first page is fitted as before).
- Keep my zoom and place (a box beside Show Not a term, kept on this PC): the view does not move or zoom for a find; a
  new page opens at the same zoom and place.

keeps(op) / set_keep(op, on) / leaving(op) before another page is shown / arrive(op) when a picture is painted /
after_frame(op) once the view has its size. Plain Qt; rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QTimer
from PySide6.QtGui import QTransform

import diag

KEY = "acronym_keep_view"
LABEL = "Keep my zoom and place"
TIP = ("On: the page stays at your zoom and place after each decision. Off: each find to decide is put in the middle "
       "of the page, at your zoom")


def keeps(op):
    if "keep_view" not in op.__dict__:
        try:
            import app_gui as A
            op.keep_view = bool(A.load_settings().get(KEY, False))
        except Exception:  # noqa: BLE001
            diag.swallowed(); op.keep_view = False
    return op.keep_view


def set_keep(op, on):
    op.keep_view = bool(on)
    try:
        import app_gui as A
        st = A.load_settings(); st[KEY] = bool(on); A.save_settings(st)
    except Exception:  # noqa: BLE001  kept for this window only
        diag.swallowed()
    diag.activity("acronym_keep_view", n=int(bool(on)))
    return op.keep_view


def leaving(op):
    """The zoom and the middle of the view of the picture shown, kept for the next page."""
    v = op.view
    if getattr(op, "state", None) == "picture" and v.pix is not None:
        op._was = (QTransform(v.transform()), v.mapToScene(v.viewport().rect().center()))


def arrive(op):
    """A picture painted: the first page is fitted; a later one keeps the zoom (and, kept, the place)."""
    was = op.__dict__.pop("_was", None)
    v = op.view
    if was is None:
        op.frame()
        QTimer.singleShot(0, op._reframe)            # again once the view has its size
        return "fit"
    v.setTransform(was[0]); v._room()
    op._keep_at = was[1] if keeps(op) else None
    if op._keep_at is not None:
        v.centerOn(op._keep_at)
    QTimer.singleShot(0, lambda: after_frame(op))
    return "kept"


def after_frame(op):
    try:
        at = op.__dict__.pop("_keep_at", None)
        CC = __import__("skqt.cardclear", fromlist=["x"])
        if at is not None and keeps(op):             # again once the view has its size (its scroll bars may have come)
            CC.stop_glide(op.view); op.view.centerOn(at)
        op.place_bar()
        if op.sel and not keeps(op):
            op.into_view(op.sel[0])
        elif op.sel:
            CC.clear(op)                             # CC-A: only a find under the Decision Card moves it
    except (RuntimeError, IndexError):               # closed or drawn again meanwhile
        pass


def install(page):
    from PySide6.QtWidgets import QCheckBox
    box = QCheckBox(LABEL)
    box.setToolTip(TIP)
    box.setChecked(keeps(page.onpage))
    box.toggled.connect(lambda on: set_keep(page.onpage, on))
    page.onpage.legend_row.addWidget(box)
    page.keep_view_box = box
    return box
