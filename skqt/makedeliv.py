"""Make it a deliverable, from Documents (4.114.0). His words of 2026-12-05: "I need to be able to assign documents as
deliverables from the documents menu." Until now a document became a deliverable only by ticking Form to fill in, File to
submit or Redline to return under Purpose, two levels down its right-click menu. Now the menu says it at the top: Make it a
deliverable..., one window asking what has to happen to it and which deliverable it is (the app's suggestion, another of
that kind, or a new one). It is the same mark as Purpose (usedfor.toggle, the Documents door of 4.83.0): the file still
lives once, in Documents, and the deliverable points at it. Rules only (No AI); nothing leaves the PC."""
import diag

HAPPENS = (("fill", "We fill it in and return it"), ("submit", "We hand it in as it is"),
           ("redline", "We mark it up (redline) and return it"))


def _first_kind(page, d):
    """The kind to start on: one the document lacks; a form for a spreadsheet, a file for one of ours."""
    from . import usedfor as UF
    lacking = [k for k, _w in HAPPENS if not UF.has(page.lib, d, k)]
    if not lacking:
        return ""
    name = (d.get("name") or "").lower()
    cust = d.get("category", "customer") in ("customer", "bidders", "qa")
    if not cust and "submit" in lacking:
        return "submit"
    if name.endswith((".xlsx", ".xls", ".xlsm")) and "fill" in lacking:
        return "fill"
    return lacking[0]


def ask(page, d, run=True):
    """The window: What has to happen to it, and Which deliverable. Returns (mark, deliverable id or "new"), or None when
    cancelled. run False (tests): the window, not shown, with dlg.kind and dlg.which."""
    import delivdoor as DD
    from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout
    from . import design as D
    from . import usedfor as UF
    rec = UF._rec(page)
    dlg = QDialog(page); dlg.setWindowTitle(f"{d.get('name', '')}: make it a deliverable"); dlg.setMinimumWidth(480)
    f = QFormLayout(dlg)
    f.addRow(D.label("The file stays in Documents; the deliverable points at it and shows on the Deliverables page.", "muted"))
    kind, which = QComboBox(), QComboBox()
    for k, words in HAPPENS:
        kind.addItem(words + ("  (already)" if UF.has(page.lib, d, k) else ""), k)
    start = _first_kind(page, d)
    kind.setCurrentIndex(max(0, kind.findData(start)) if start else 0)

    def fill_which():
        k = kind.currentData()
        which.clear()
        sugg = DD.suggest(rec, d.get("name", ""), k)
        opts = DD.options(rec, k)
        if sugg:
            which.addItem(dict(opts).get(sugg, "") + "  (suggested)", sugg)
        for did, words in opts:
            if did != sugg:
                which.addItem(words, did)
        which.addItem("A new deliverable, named after the file", DD.NEW)
        which.setCurrentIndex(0 if sugg else which.count() - 1)          # no suggestion: new, never a guess
    kind.currentIndexChanged.connect(lambda _i: fill_which())
    fill_which()
    f.addRow("What happens to it:", kind)
    f.addRow("Which deliverable:", which)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText("Make it a deliverable")
    bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
    f.addRow(bb)
    dlg.kind, dlg.which = kind, which
    if not run:
        return dlg
    if dlg.exec() != QDialog.Accepted:
        return None
    return kind.currentData(), which.currentData()


def make(page, ids=None, mark=None, deliverable=None, run=True):
    """Make the selected documents deliverables. One document: asked (or mark and deliverable given, for tests). Several:
    asked what happens to them; each takes the deliverable the app suggests for it, or a new one. A document that already
    carries the mark keeps it as it is. Returns how many documents changed."""
    from . import usedfor as UF
    lib = page.lib
    ids = list(ids or page.selected_ids())
    if lib is None or not ids:
        return 0
    if page.host.ws is None:
        page.host.toast("Open an effort first: a deliverable belongs to an effort.")
        return 0
    first = lib.doc(ids[0])
    if first is None:
        return 0
    if mark is None:
        got = ask(page, first, run=run)
        if not run or got is None:
            return 0
        mark, pick = got
        deliverable = pick if len(ids) == 1 else None
    todo = [i for i in ids if lib.doc(i) is not None and not UF.has(lib, lib.doc(i), mark)]
    if not todo:
        page.host.toast(f"Already: {dict(UF.MARKS)[mark]}. Open its deliverable from the right-click menu.")
        return 0
    if len(todo) == 1 and deliverable is None:
        deliverable = UF._auto(page, lib.doc(todo[0]), mark)
    n = UF.toggle(page, mark, ids=todo, deliverable=deliverable if len(todo) == 1 else None)
    diag.activity("documents_made_deliverable", n=n)
    return n


def menu_item(page, m, ids):
    """The first line after Open on a document's right-click menu."""
    words = "Make it a deliverable..." if len(ids) == 1 else f"Make these {len(ids)} deliverables..."
    a = m.addAction(words, lambda: make(page, ids))
    a.setToolTip("Say what has to happen to it (fill in, hand in, redline) and which deliverable it is")
    return a
