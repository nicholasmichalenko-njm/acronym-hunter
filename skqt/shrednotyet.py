"""Not Marked Yet on Shred's top line, and Not a Requirement in its menu (4.306.0; step SF-4). A click on the count goes
to the next sentence with shall, must, should or will that carries no mark; the count follows every mark. The rules are
notmarked.py. Rules only (No AI); nothing leaves the PC."""
import diag
import notmarked as NM
from . import design as D

DONE = "Everything is marked"


def _M(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def rows(page):
    M = _M(page)
    if M is None or not page.file:
        return []
    try:
        rec = __import__("skqt.shredmenu", fromlist=["x"])._rec(page)
    except Exception:  # noqa: BLE001
        rec = None
    return NM.left(M, page.file, rec, getattr(page, "marks", None))


def install(page):
    b = page.not_yet = D.button("", "ghost", lambda: go(page),
                                "Pieces with shall, must, should or will that nobody has marked. Click for the next one; mark it, or choose Not a "
                                "Requirement. The document can be ticked done with some left")
    page.top_bar.addWidget(b); b.setVisible(False)
    return b


def refresh(page):
    b = getattr(page, "not_yet", None)
    if b is None:
        return 0
    M = _M(page)
    n = len(rows(page))
    any_ = M is not None and any(it.get("file") == page.file and NM.obliges(it) for it in M.items)
    b.setText(f"Not Marked Yet: {n}" if n else DONE)
    __import__("skqt.titlecase", fromlist=["x"]).keep(b)
    b.setEnabled(bool(n)); b.setVisible(bool(any_) and bool(getattr(page, "menu_on", False)))
    return n


def go(page):
    """The next sentence not marked yet, after the one selected."""
    cur = page.selected()
    iid = NM.step(rows(page), [it["id"] for it in page.R.rows_of(page.file)], cur[-1]["id"] if cur else "")
    if not iid:
        page.host.status(DONE + " in this document.")
        return ""
    page.select(iid)
    page.view.setFocus()
    return iid


def is_not(page, it):
    M = _M(page)
    return M is not None and NM.is_not(M, it)


def pick(page, picked):
    """Not a Requirement: said of the pieces selected, or taken back when all of them have it. Returns how many."""
    import compmark as CM
    CP = __import__("skqt.comppass", fromlist=["x"])
    M = _M(page)
    take_back = all(is_not(page, it) for it in picked)
    todo = picked if take_back else [it for it in picked if not CM.kinds_of(it) and not is_not(page, it)]
    if not todo:
        page.host.status("It is marked as a requirement. Take that mark off first.")
        return 0
    with page.R.group():
        page.R.snap("Not a Requirement, taken back" if take_back else "Not a Requirement")
        for it in todo:
            CM.not_needed(M, it, not take_back)
    diag.activity("shred_not_requirement", n=len(todo))
    CP.done(page, "The mark is off." if take_back else "Not a Requirement. Choose it again to take it back.")
    if not take_back and len(picked) == 1:
        iid = NM.step(rows(page), [it["id"] for it in page.R.rows_of(page.file)], picked[0]["id"])
        if iid:
            page.select(iid)
    return len(todo)
