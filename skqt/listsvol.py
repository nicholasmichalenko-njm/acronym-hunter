"""Acronyms > Lists: the Volume row and the page beside the list (4.213.0, AM4).

C34 (his words 2026-12-16 18:24 MT: "I need a different sollution for viewing the lists per volume"; his card pick 23:18
MT "Volume row plus a Volumes column"): a row of buttons, All volumes, each volume, In no volume, each with how many
terms. A term's volumes are its Used in volumes (from the drafts that use it). Per-volume export stays in Export the
list....

C24 (18:20 MT: "Need to be able to drag this right panel size small or wide and to collapse or open it"): the page beside
the list drags wider or narrower, and Hide the page / Show the page folds it away and back.

C9 (18:10 MT): a term added by hand that no scanned document holds says so in Found in.

4.214.0 (DP1; his words 2026-12-17 12:16 MT: "I need to be able to see the acronyms by document", his card pick "Decide
and Lists both"): a Document chooser at the end of the Volume row, All documents then each file, with how many listed
terms each holds; it narrows the list with the volume picked. Plain Qt; no AI."""
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QWidget

from . import design as D

ALL, NONE = "All volumes", "In no volume"
NOT_FOUND = "Added by hand. Not found in the scanned documents"


def vols_of(row):
    """The volumes that use the term; a "Written out in <volume>" mark (4.211.1, UO-B) is not a volume."""
    return [v.strip() for v in str((row or {}).get("Used in volumes") or "").split(";")
            if v.strip() and not v.strip().startswith("Written out in ")]


def install(page, layout):
    page.vol_row = QWidget()
    h = QHBoxLayout(page.vol_row); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["xs"])
    h.addWidget(D.label("Volume", "label", wrap=False))
    page.vol_box = h
    page.vol_group = QButtonGroup(page); page.vol_group.setExclusive(True)
    page.vol_buttons, page.vol_pick = [], ALL
    page.vol_group.buttonClicked.connect(lambda b: _pick(page, b.property("vol")))
    h.addStretch(1)
    from . import acrdocpick as DP                       # 4.214.0 (DP1): one document at a time
    page.doc_box = DP.box("Only the terms found in one document")
    page.doc_box.currentIndexChanged.connect(lambda _i: page.fill())
    h.addWidget(DP.row(page.doc_box))
    layout.addWidget(page.vol_row)
    return page.vol_row


def _pick(page, vol):
    page.vol_pick = vol
    page.fill()


def keep(page, row, term=None):
    """The term shows under the picked volume (and the picked document)."""
    box = getattr(page, "doc_box", None)
    if term is not None and box is not None and box.currentData():
        s = page.session
        if not __import__("skqt.acrdocpick", fromlist=["x"]).keep(box.currentData(), ((s.results if s else {}) or {}).get(term)):
            return False
    pick = getattr(page, "vol_pick", ALL)
    if pick == ALL:
        return True
    vols = vols_of(row)
    return not vols if pick == NONE else pick in vols


def counts(page, rows):
    """The row's buttons, made again with their counts (terms in the list, Not a term left out)."""
    if not hasattr(page, "vol_box"):
        return []
    listed = [r for r in rows.values() if page.status_of(r) != "Not a term"]
    names = sorted({v for r in listed for v in vols_of(r)}, key=str.casefold)
    want = [(ALL, len(listed))] + [(v, sum(v in vols_of(r) for r in listed)) for v in names] \
        + [(NONE, sum(not vols_of(r) for r in listed))]
    if page.vol_pick not in {k for k, _n in want}:
        page.vol_pick = ALL
    for b in page.vol_buttons:
        page.vol_group.removeButton(b); b.setParent(None); b.deleteLater()
    page.vol_buttons = []
    for i, (k, n) in enumerate(want):
        b = QPushButton(f"{k} ({n})"); b.setCheckable(True); b.setProperty("vol", k); b.setProperty("sk_switch", True)
        b.setChecked(k == page.vol_pick)
        page.vol_group.addButton(b); page.vol_box.insertWidget(1 + i, b)
        page.vol_buttons.append(b)
    if getattr(page, "doc_box", None) is not None:      # 4.214.0 (DP1): each document with its listed terms
        s = page.session
        __import__("skqt.acrdocpick", fromlist=["x"]).fill(page.doc_box, (s.results if s else {}) or {},
                                                          [t for t, r in rows.items() if page.status_of(r) != "Not a term"])
    prog = __import__("skqt.programdocpick", fromlist=["x"]).on(page)       # 4.295.0 (PB-B): the list is one document's
    if prog:
        page.vol_pick = ALL
        page.doc_box.setCurrentIndex(0)
    page.vol_row.setVisible(not prog and (len(want) > 2 or bool(listed)))
    return want


def not_found(page, term):
    """C9: a term added by hand with no place in the scanned documents."""
    s = page.session
    d = ((getattr(s, "results", None) or {}).get(term) or {}) if s is not None else {}
    return NOT_FOUND if d.get("manual") and not [x for x in d.get("locations") or [] if x] else ""


def side_toggle(page, row):
    """C24: the splitter's handle drags; the button folds the page away and back."""
    page.split.setChildrenCollapsible(True)
    page.split.setCollapsible(0, False)
    page._side_w = 0

    def flip():
        sizes = page.split.sizes()
        if sizes[1] > 0:
            page._side_w = sizes[1]
            page.split.setSizes([sizes[0] + sizes[1], 0])
        else:
            total = sum(sizes) or page.split.width()
            back = page._side_w or max(320, total * 2 // 5)
            page.split.setSizes([max(1, total - back), back])
        label()

    def label(*_a):
        page.b_side.setText("Show the page" if page.split.sizes()[1] == 0 else "Hide the page")
    page.b_side = D.button("Hide the page", "ghost", flip, "The page where the selected term was found, beside the list: "
                           "drag its edge to make it wider or narrower")
    page.split.splitterMoved.connect(label)
    row.addWidget(page.b_side)
    return page.b_side
