"""The Customer Doc Structure tree (4.88.0; step S5 of claude/stationkeeper-shred-structure-and-customer-facts-
direction-2026-11-24.md): the customer headings marked in the open document, beside the page in the three Shred passes
(Submission Formatting Requirements, Compliance, Deliverables). Closed each time Shred opens; the Customer Doc Structure
button on the row above the page opens it, and it stays open while he moves between the passes and the documents.

Each heading shows how many pieces under it something was captured from; clicking one goes to it on the page.
Double-click renames it; dragging it onto another heading puts it one level under that heading, and above or below one
gives it that heading's level (the customer's order never changes); right-click has Level, Merge with the heading above
and Take it off. Every fix is one Undo step and says on the status line how many references it changed; deliverables
marked in Shred keep the reference that follows. custstruct holds the rules. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QFrame, QMenu, QTreeWidget, QTreeWidgetItem, QVBoxLayout

import custstruct as CS
import diag
from . import design as D

TITLE = "Customer Doc Structure"
WIDTH = 360


def M_of(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def _pass_on(page):
    return __import__("skqt.comppass", fromlist=["x"]).on(page)


class HeadTree(QTreeWidget):
    """The headings in the customer's order. A drop never moves a heading among the pieces: it only sets its level."""
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda pos: menu(page, self.itemAt(pos), run=True, at=self.viewport().mapToGlobal(pos)))

    def dropEvent(self, e):
        src = self.currentItem()
        tgt = self.itemAt(e.position().toPoint() if hasattr(e, "position") else e.pos())
        where = {QAbstractItemView.OnItem: "into", QAbstractItemView.AboveItem: "before",
                 QAbstractItemView.BelowItem: "after"}.get(self.dropIndicatorPosition())
        e.setDropAction(Qt.IgnoreAction); e.accept()
        if src is not None and tgt is not None and where:
            dropped(self.page, src.data(0, Qt.UserRole), tgt.data(0, Qt.UserRole), where)


def install(page):
    """Once: the button on the row above the page, and the pane beside the page (after the outline's)."""
    if getattr(page, "cds_panel", None) is not None:
        return page.cds_panel
    page.cds_btn = D.button(TITLE, "ghost", lambda: toggle(page), "The sections, headings and subheads marked in this document. Fix, merge or take one off")
    page.cds_btn.setCheckable(True)
    page.cds_btn.setVisible(False)
    page.top_bar.addWidget(page.cds_btn)
    f = QFrame(); f.setObjectName("card")
    v = QVBoxLayout(f); v.setContentsMargins(D.SPACE["m"], D.SPACE["m"], D.SPACE["m"], D.SPACE["m"]); v.setSpacing(D.SPACE["s"])
    v.addWidget(D.label(TITLE, "h3"))
    page.cds_state = D.label("", "muted")
    v.addWidget(page.cds_state)
    page.cds_accept = D.button("Accept the suggested", None, lambda: __import__("skqt.headlines", fromlist=["x"]).accept_all(page),
                               "Mark every heading the app suggests in this document (the dashed boxes on the page). One Undo step")
    page.cds_accept.setVisible(False)                                # 4.90.0: only while something is suggested
    v.addWidget(page.cds_accept)
    t = page.cds_tree = HeadTree(page)
    t.setHeaderLabels(["Heading", "Under it"])
    t.headerItem().setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)        # 4.292.0: as its numbers
    t.setIndentation(14)
    _columns(t)
    t.itemClicked.connect(lambda it, _c=0: show(page, it.data(0, Qt.UserRole)))
    t.itemChanged.connect(lambda it, c: renamed(page, it) if c == 0 else None)
    v.addWidget(t, 1)
    page.cds_hint = D.label("Double-click to rename. Drag onto a heading to put it under that heading. Right-click for more.", "muted")
    v.addWidget(page.cds_hint)
    page.cds_panel = f
    page._cds_open = False
    f.setVisible(False)
    page.page_split.addWidget(f)
    return f


def _columns(t):
    """The heading takes the width; Under it, only what its numbers need (set again on every fill: the page's own
    column fitting can reset a tree's header)."""
    from PySide6.QtWidgets import QHeaderView
    hd = t.header(); hd.setStretchLastSection(False)
    hd.setSectionResizeMode(0, QHeaderView.Stretch); hd.setSectionResizeMode(1, QHeaderView.ResizeToContents)


def apply(page, want, was_pass=False):
    """Called by comppass.apply. In a pass the button shows; out of the passes the pane is put away, so it is closed
    the next time Shred opens."""
    try:
        install(page)
        if not want or not (was_pass or getattr(page, "_cds_in_pass", False)):
            page._cds_open = False                                   # Shred opened: closed by default
        page._cds_in_pass = bool(want)
        page.cds_btn.setVisible(bool(want))
        _show(page)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def _show(page):
    vis = bool(_pass_on(page) and page._cds_open)
    page.cds_btn.blockSignals(True); page.cds_btn.setChecked(vis); page.cds_btn.blockSignals(False)
    was = page.cds_panel.isVisibleTo(page)
    page.cds_panel.setVisible(vis)
    if vis and not was:
        sp = page.page_split
        sp.setSizes([1000 if i == 0 else WIDTH if sp.widget(i) is page.cds_panel else 0 for i in range(sp.count())])
    if vis:
        fill(page)


def toggle(page, on=None):
    install(page)
    page._cds_open = (not page._cds_open) if on is None else bool(on)
    _show(page)
    return page._cds_open


def _marked(page, M):
    """The pieces something was captured from in Shred: a requirement type, a deliverable, a key date, For the setup,
    or a capture from More."""
    import compmark as CM
    import keydatemark as KD
    out = {it["id"] for it in M.items if it.get("id") and (CM.kinds_of(it) or KD.of_piece(M, it))}
    for key in ("comp_marks", "deliv_marks", "subm_marks"):
        out |= {i for i, v in CM.marks(M, key).items() if v == CM.FOR_SETUP}
    try:
        import deliverables as DL
        import effortrec as RR
        import excerpts as EX
        rec = RR.Record(page.host.ws.root)
        out |= {p.get("sid") for d in DL.items(rec) for p in d.get("pieces", [])}
        out |= {p.get("sid") for x in EX.excerpts(rec) for p in x.get("parts", [])}
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return out


def fill(page):
    """The tree for the open document, from the matrix as it is now."""
    M = M_of(page)
    t = page.cds_tree
    t.blockSignals(True)
    t.clear()
    rows = CS.tree(M, page.file) if M is not None and page.file else []
    n = CS.under(M, _marked(page, M), page.file) if rows else {}
    stack = []
    for r in rows:
        it = QTreeWidgetItem([r["label"], str(n.get(r["id"], 0))])
        it.setData(0, Qt.UserRole, r["id"])
        it.setFlags(it.flags() | Qt.ItemIsEditable)
        it.setToolTip(0, f"{CS.NAME.get(r['level'], 'Heading')}: {r['label']}")
        it.setToolTip(1, "Pieces under it that something was captured from")
        it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
        while stack and stack[-1][0] >= r["level"]:
            stack.pop()
        (stack[-1][1].addChild(it) if stack else t.addTopLevelItem(it))
        stack.append((r["level"], it))
    t.expandAll()
    _columns(t)
    t.blockSignals(False)
    k = len(rows)
    try:
        ns = len(__import__("skqt.headlines", fromlist=["x"]).suggestions(page)) if _pass_on(page) else 0
    except Exception:  # noqa: BLE001
        diag.swallowed()
        ns = 0
    page.cds_state.setText((f"This document: {k} heading{'s' if k != 1 else ''} marked" if k else
                            "No heading marked in this document yet. Select one on the page and press H.")
                           + (f", {ns} more suggested" if ns and k else f" {ns} suggested (the dashed boxes)." if ns else ""))
    page.cds_accept.setText(f"Accept the {ns} suggested"); page.cds_accept.setVisible(bool(ns))
    page.cds_hint.setVisible(bool(k))
    return k


def show(page, iid):
    M = M_of(page)
    if CS.is_line(iid):                                              # 4.90.0: a heading line, not a piece
        return __import__("skqt.headlines", fromlist=["x"]).show(page, iid)
    it = CS.by_id(M, iid) if M is not None and iid else None
    if it is None:
        return None
    if it.get("file") and it["file"] != page.file:
        page.open_file(it["file"])
    page.select(iid)
    return iid


# ------------------------------------------------------------------ the fixes: one Undo step each
def _fix(page, what, fn):
    M = M_of(page)
    if M is None:
        return None
    before = CS.refs(M)
    with page.R.group():
        page.R.snap(what)
        out = fn(M)
    if not out:
        fill(page)
        return out
    n = CS.changed(before, CS.refs(M))
    refresh(page, sync=True)
    msg = f"{what}. References changed: {n} item{'s' if n != 1 else ''}. Ctrl+Z undoes it." if n else f"{what}. No reference changed."
    page.after(msg)
    __import__("skqt.comppass", fromlist=["x"]).done(page)
    return out


def renamed(page, item):
    M = M_of(page)
    iid = item.data(0, Qt.UserRole)
    if M is None or iid not in CS.heads(M):
        return None
    text = item.text(0)
    if not text.strip():
        fill(page)
        page.host.status("A heading needs a number or a title.")
        return None
    return _fix(page, f"Renamed {text.strip()[:60]}", lambda M_: CS.rename(M_, iid, text))


def set_level(page, iid, level):
    return _fix(page, f"{CS.label(CS.heads(M_of(page)).get(iid, {}))[:60]} is a {CS.NAME[level]}",
                lambda M_: CS.set_level(M_, iid, level))


def merge_up(page, iid):
    M = M_of(page)
    up = CS.above_head(M, iid) if M is not None else None
    if up is None:
        page.host.status("There is no heading above it in this document to merge with.")
        return None
    return _fix(page, f"Merged into {CS.label(CS.heads(M)[up])[:60]}", lambda M_: CS.merge_up(M_, iid))


def take_off(page, iid):
    M = M_of(page)
    lab = CS.label(CS.heads(M).get(iid, {})) if M is not None else ""
    return _fix(page, f"{lab[:60]}: no longer a customer heading", lambda M_: CS.take_off(M_, iid))


def dropped(page, src, tgt, where):
    M = M_of(page)
    lv = CS.dropped_level(M, src, tgt, where) if M is not None else None
    if lv is None:
        fill(page)
        return None
    if lv == CS.heads(M)[src].get("level"):
        fill(page)
        page.host.status("Its level is unchanged. A heading keeps its place in the customer's document; dragging sets only its level.")
        return None
    return set_level(page, src, lv)


def menu(page, item, run=True, at=None):
    """Right-click a heading: Level, Merge with the heading above, Take it off."""
    if item is None:
        return None
    M = M_of(page)
    iid = item.data(0, Qt.UserRole)
    h = CS.heads(M).get(iid) if M is not None else None
    if h is None:
        return None
    m = QMenu(page.cds_tree)
    lv = m.addMenu("Level")
    for n, name in CS.LEVELS:
        a = lv.addAction(name, lambda n_=n: set_level(page, iid, n_))
        a.setCheckable(True); a.setChecked(h.get("level") == n)
    m.addAction("Rename", lambda: edit(page, iid))
    a = m.addAction("Merge with the heading above", lambda: merge_up(page, iid))
    a.setEnabled(CS.above_head(M, iid) is not None)
    if not a.isEnabled():
        a.setToolTip("It is the first heading in this document")
    m.addAction("Take it off", lambda: take_off(page, iid))
    m.setToolTipsVisible(True)
    if run:
        from PySide6.QtGui import QCursor
        m.exec(at or QCursor.pos())
        m.deleteLater()
    return m


def item_of(page, iid):
    """The tree's row for a heading (looked up when needed: a row is drawn again after every change)."""
    from PySide6.QtWidgets import QTreeWidgetItemIterator
    itr = QTreeWidgetItemIterator(page.cds_tree)
    while itr.value():
        if itr.value().data(0, Qt.UserRole) == iid:
            return itr.value()
        itr += 1
    return None


def edit(page, iid):
    it = item_of(page, iid)
    if it is not None:
        page.cds_tree.editItem(it, 0)
    return it


def refresh(page, sync=False):
    """After any change on the page (assign.after) and after Undo: the tree drawn again when it shows; with sync, the
    deliverables marked in Shred take the references that now follow."""
    if getattr(page, "cds_panel", None) is None:
        return 0
    M = M_of(page)
    n = 0
    if sync and M is not None:
        try:
            import delivmark as DM
            import effortrec as RR
            n = DM.sync_refs(RR.Record(page.host.ws.root), M)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    try:
        __import__("skqt.headlines", fromlist=["x"]).restyle(page)   # 4.90.0: the heading lines as they now stand
    except Exception:  # noqa: BLE001
        diag.swallowed()
    if page.cds_panel.isVisibleTo(page):
        fill(page)
    return n
