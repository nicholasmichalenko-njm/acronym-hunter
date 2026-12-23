"""4.292.0 (his words 2026-12-21 20:08 MT, on the two drop-downs over Decide's term list: "This is entirely unreadable. I
think we need to reassess what needs to be up here in terms of drop-down. I rarely ever use them and for this screen they
may not be necessary"): one Filter button on Decide's bar holds both, and the list starts at its headings.

Filter > Show (every term, To decide, a kind...) and Filter > Document (one document's terms and pages), Add from
Documents..., Take out of Acronyms... for the document picked, and Back to everything to decide. While the list is
narrowed the button says to what, so a short list is never a surprise. The two choosers stay, unseen, as the state the
rest of the page reads (page.show_box, page.showing_box). Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QMenu

import diag
from . import acrdoclist as DL

USUAL = "To decide"
BACK = "Back to every term to decide"


def _bare(text):
    return str(text).removeprefix("Show: ")


def narrowed(page):
    """What the list is narrowed to, in the choosers' words without their counts; [] on the usual view."""
    out = []
    if page.showing_box.currentData():
        out.append(page.showing_box.currentText().rsplit(" (", 1)[0])
    if getattr(page, "only", None) is not None:             # Excluded, capitals...: the Show box itself goes on saying To decide
        out.append(str(getattr(page, "only_name", "") or "some terms"))
    elif page.show_box.currentData() != USUAL:
        out.append(_bare(page.show_box.currentText()).rsplit(" (", 1)[0])
    return out


def refresh(page):
    b = getattr(page, "b_filter", None)
    if b is None:
        return
    on = narrowed(page)
    words = ", ".join(on)
    b.setText("Filter" + (f": {words if len(words) <= 40 else words[:37] + '...'}" if on else ""))
    said = page.showing.text()
    b.setToolTip("Filter Button: " + (f"the Term List shows only: {words}. " if on else "show another kind of term, or one document's terms. ")
                 + (said + "." if said else ""))
    page.showing.setVisible(said.startswith("Nothing left"))


def _pick_show(page, i):
    page.show_box.setCurrentIndex(i)
    page.show_box.activated.emit(i)
    refresh(page)


def _pick_doc(page, i):
    page.showing_box.setCurrentIndex(i)
    refresh(page)


def back(page):
    if page.showing_box.currentIndex() != 0:
        page.showing_box.setCurrentIndex(0)
    if getattr(page, "only", None) is not None:
        page.only = None
        page.fill()
    i = page.show_box.findData(USUAL)
    if page.show_box.currentIndex() != i:
        _pick_show(page, i)
    refresh(page)


def _sub(m, title, box, pick, skip=(), now=None):
    sub = m.addMenu(title)
    for i in range(box.count()):
        if box.itemData(i) in skip:
            continue
        a = sub.addAction(_bare(box.itemText(i)).replace("&", "&&"))
        a.setCheckable(True); a.setChecked(i == box.currentIndex() if now is None else box.itemData(i) == now); a.setData(box.itemData(i))
        a.triggered.connect(lambda _c=False, i=i: pick(i))
    return sub


def ticks(page):
    """4.310.0 (the page audit, fix 5): the three tick boxes that stood on the page. The boxes stay, unseen, as their state."""
    return [b for b in (getattr(page, n, None) for n in ("comments_box", "show_not_box", "keep_view_box")) if b is not None]


def menu(page):
    """The Filter button's menu, made as it opens."""
    m = QMenu(page.b_filter)
    m.sub_show = _sub(m, "Show", page.show_box, lambda i: _pick_show(page, i),
                      now=getattr(page, "only_name", None) if getattr(page, "only", None) is not None else None)
    from . import programdocpick as PDP
    prog = PDP.on(page)                                     # 4.295.0 (PB-B): a program's Document list is on the tab row
    m.sub_doc = None if prog else _sub(m, "Document", page.showing_box, lambda i: _pick_doc(page, i), skip=(DL.ADD,))
    m.addSeparator()
    add = page.showing_box.findData(DL.ADD)
    if add >= 0:
        m.addAction(page.showing_box.itemText(add), lambda: _pick_doc(page, add))
    did = DL.doc_of(page)
    if did:
        from . import toolask
        m.addAction("Take out of Acronyms...", lambda: toolask.take_out(page.host, DL.TOOL, did))
    m.addSeparator()
    for box in ticks(page):
        a = m.addAction(box.text()); a.setCheckable(True); a.setChecked(box.isChecked()); a.setToolTip(box.toolTip())
        a.triggered.connect(lambda on, box=box: box.setChecked(on))
    m.setToolTipsVisible(True)
    m.addSeparator()
    m.addAction(BACK, lambda: back(page)).setEnabled(bool(narrowed(page)))
    return m


def open_menu(page):
    b = page.b_filter
    page._filter_menu = menu(page)
    diag.activity("acronym_filter")
    page._filter_menu.popup(b.mapToGlobal(b.rect().bottomLeft()))
    return page._filter_menu
