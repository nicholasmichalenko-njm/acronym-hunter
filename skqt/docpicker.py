"""Select a Document in every tool, and the document that goes along to the next tool (4.338.0; step AD-3 of
claude/stationkeeper-documents-hub-direction.md, calls j and k; Nicholas's card of 2026-12-23 20:19 MT: "Every tool gets
the same Select a Document list, read from Documents. The next tool you open has the document you were just working on
ready to pick").

The list is docchoice's. A page with one document at a time (Copy Review, Readability) shows it in its Draft chooser; a
tool with a list of its own (Acronyms, Shred, Redlining, Check a Draft, Fix Formatting, Graphics Review) opens it as a
window with a box beside each. Both end with Add a File From This PC..., which files it on Documents first.

The document carried is only picked, never run. It is kept for the effort or program that is open and forgotten when
another opens; a page takes it once, so a later pick of his own on that page stays.

fill(page, tool)                       the page's Draft chooser (page.draft), filled and picked. Returns the rows
window(page, tool, rows) / choose(...) the window / asked: the rows ticked
add_from_pc(page, tool, paths=None)    Documents files it, then the tool opens on it
carry(host, doc_id) / carried(host)    leaving(main) / arriving(main, step)   called by the main window's go()
Plain Qt; rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QFileDialog, QLineEdit, QListWidget, QListWidgetItem,
                               QVBoxLayout)

import diag
import docchoice as DC
from . import design as D

TITLE, ADD = "Select a Document", "Add a File From This PC..."
FIRST, REST, PROGRAM = "Suggested by type", "Other documents in this effort", "Program documents"
ROW, IS_ADD = Qt.UserRole + 2, Qt.UserRole + 3


# ---------------------------------------------------------------------------------------------- the document that goes along
def carry(host, doc_id):
    ws = getattr(host, "ws", None)
    if ws is not None and doc_id:
        host.doc_carried = (ws.root, doc_id)


def carried(host):
    ws, got = getattr(host, "ws", None), getattr(host, "doc_carried", None)
    return got[1] if ws is not None and got and got[0] == ws.root else ""


def fresh(page):
    """The document carried here, once: "" when this page has taken it already."""
    got = carried(page.host)
    if not got or got == getattr(page, "_took", ""):
        return ""
    page._took = got
    return got


def carry_path(page, path):
    """A document picked or worked on in this tool: it goes along, and this page has it already."""
    did = DC.of_path(getattr(page.host, "ws", None), path)
    if did:
        carry(page.host, did); page._took = did


def _on(main):
    """The document the open page is on, or ""."""
    page = main.stack.currentWidget()
    if page is getattr(main, "library_page", None):
        ids = page.selected_ids()
        return ids[0] if len(ids) == 1 else ""
    if page is getattr(main, "acronym_page", None):
        from . import acrdoclist as AL, programdocpick as PP
        return (PP.doc(page) or {}).get("id", "") if PP.on(page) else AL.doc_of(page) or ""
    if page is getattr(main, "assign_page", None):
        return DC.of_name(main.ws, page.file or "")
    if page is getattr(main, "redline_page", None):
        if page.work is not None:                              # 4.354.0: open on its page
            return page.doc_id
        r = page.table.currentRow()
        return page.rows[r][0] if 0 <= r < len(page.rows) and page.table.selectedItems() else ""
    if page is getattr(main, "audit_page", None):
        it = page.files.selectedItems()
        return DC.of_path(main.ws, it[0].data(Qt.UserRole)) if len(it) == 1 else ""
    if page is getattr(main, "fixcopy_page", None):
        return DC.of_path(main.ws, page.path)
    return ""


def leaving(main):
    """Called as the main window leaves a page: what he was on there goes along."""
    if getattr(main, "ws", None) is None:
        return
    try:
        did = _on(main)
        if did:
            carry(main, did); main.stack.currentWidget()._took = did
    except Exception:  # noqa: BLE001  nothing goes along
        diag.swallowed()


def arriving(main, step):
    """Called as a page opens, before it reads: Acronyms in a program opens the document carried (its finds are shown, nothing
    is read). The other pages take it when they fill."""
    if step not in ("acronyms", "acrlist", "acrfirst") or getattr(main, "ws", None) is None:
        return
    try:
        from . import programdocpick as PP
        page = main.acronym_page
        did = fresh(page) if PP.on(page) and page.session is not None else ""
        if did:
            PP.open_doc(main, did)
    except Exception:  # noqa: BLE001
        diag.swallowed()


# ---------------------------------------------------------------------------------------------- the Draft chooser of a page
def drafts_folder(host):
    """The effort's folder for drafts, looked for and never made."""
    import effortfolders as EF
    if not getattr(host, "effort_path", None):
        return ""
    return (host.efforts.get(host.effort_name) or {}).get("volumes_dir") or EF.folder(host.effort_path, "volumes", make=False)


def rows_for(host, tool):
    try:
        return DC.rows(getattr(host, "ws", None), tool, drafts_folder(host))
    except Exception:  # noqa: BLE001  Documents could not be read: the page still opens
        diag.swallowed()
        return []


def _mine(page):
    """Another effort or program is open now: the page forgets the files it had."""
    root = getattr(getattr(page.host, "ws", None), "root", None)
    if getattr(page, "_docs_root", root) != root:
        page.extra_files, page._took = [], ""
        page._nothing = False
        page._docs_root = root
        box = getattr(page, "draft", None)
        if box is not None:                              # and the one it had picked
            box.blockSignals(True); box.setCurrentIndex(-1); box.blockSignals(False)
            page._had = None
        return False
    page._docs_root = root
    return True


NEWEST = ("readability",)            # 4.363.0 (LU-2): starts on our newest draft; a customer's document does not go along


def newest(host, tool, got=None):
    """The newest draft of each volume, the newest first."""
    try:
        return DC.newest(getattr(host, "ws", None), got if got is not None else rows_for(host, tool))
    except Exception:  # noqa: BLE001  Documents could not be read: the page still opens
        diag.swallowed()
        return []


def fill(page, tool, hold=False):
    """Fill page.draft: each line's value is the file's path. hold: the page has work open on its file, so it stays."""
    from .draftfollow import follow
    box = page.draft
    _mine(page)
    keep = box.currentData()
    got = rows_for(page.host, tool)
    have = {os.path.normcase(r.path) for r in got}
    extra = [p for p in getattr(page, "extra_files", []) if os.path.isfile(p) and os.path.normcase(p) not in have]
    new = fresh(page)
    if new and tool in NEWEST and not any(r.id == new and r.suggested for r in got):
        new = ""
    box.blockSignals(True)
    box.clear(); box.setPlaceholderText(TITLE)
    last = None
    for r in got:
        if last and not r.suggested:
            box.insertSeparator(box.count())
        last = r.suggested
        box.addItem(DC.words(r), r.path)
        box.setItemData(box.count() - 1, r.path, Qt.ToolTipRole); box.setItemData(box.count() - 1, r, ROW)
    for p in extra:
        box.addItem(f"{os.path.basename(p)}  (not on Documents)", p); box.setItemData(box.count() - 1, p, Qt.ToolTipRole)
    if getattr(page.host, "ws", None) is not None:
        if box.count():
            box.insertSeparator(box.count())
        box.addItem(ADD); box.setItemData(box.count() - 1, True, IS_ADD)
    want = follow(page, keep) if keep else None
    page.next_held = ""
    if hold:
        page.next_held = want if want != keep else ""
        want = keep
    elif new:
        want = next((r.path for r in got if r.id == new), None)
        page._nothing = want is None
    elif want is None and not getattr(page, "_nothing", False):
        first = newest(page.host, tool, got) if tool in NEWEST else []
        want = next((r.path for r in first + got if r.suggested), extra[0] if extra else None)
    box.setCurrentIndex(box.findData(want) if want else -1)
    page._had = box.currentData()
    box.blockSignals(False)
    if want:
        follow(page, want)
    return got


def wire(page, tool):
    """His own pick goes along; the last line adds a file."""
    box = page.draft

    def picked(i):
        if box.itemData(i, IS_ADD):
            box.setCurrentIndex(box.findData(page._had) if getattr(page, "_had", None) else -1)   # 4.371.0 (D93): said, so the page and its done line are the draft's again
            add_from_pc(page, tool)
            return
        page._nothing = False
        carry_path(page, box.currentData())
    box.activated.connect(picked)
    box.currentIndexChanged.connect(lambda _i: setattr(page, "_had", box.currentData() or getattr(page, "_had", None)))


# ---------------------------------------------------------------------------------------------- the window
class Window(QDialog):
    """groups: [(heading, [Row])]. many False: one document, picked by its line."""

    def __init__(self, page, groups, ticked="", many=True, go="Add", line="", add=None):
        super().__init__(page)
        self.setWindowTitle(TITLE); self.setMinimumSize(620, 420)
        self.many = many
        v = QVBoxLayout(self)
        if line:
            v.addWidget(D.label(line, "muted"))
        self.find = QLineEdit(); self.find.setPlaceholderText("Find a document"); self.find.setAccessibleName("Find a document")
        self.find.textChanged.connect(self._narrow); v.addWidget(self.find)
        self.list = QListWidget(); self.list.setAccessibleName(TITLE); v.addWidget(self.list, 1)
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.heads = []
        for head, rows in groups:
            if not rows:
                continue
            h = QListWidgetItem(head); h.setFlags(Qt.NoItemFlags); self.list.addItem(h); self.heads.append(head)
            f = h.font(); f.setBold(True); h.setFont(f)
            for r in rows:
                it = QListWidgetItem(DC.words(r)); it.setData(ROW, r); it.setToolTip(r.path)
                if many:
                    it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
                    it.setCheckState(Qt.Checked if ticked and r.id == ticked else Qt.Unchecked)
                self.list.addItem(it)
                if ticked and r.id == ticked:
                    self.list.setCurrentItem(it)
        bb = QDialogButtonBox()
        self.go = bb.addButton(go, QDialogButtonBox.AcceptRole); bb.addButton(QDialogButtonBox.Cancel)
        self.b_add = bb.addButton(ADD, QDialogButtonBox.ResetRole)
        self.adding = False
        self.b_add.clicked.connect(self._add)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        self.list.itemDoubleClicked.connect(lambda it: self.accept() if not many and it.data(ROW) else None)
        if many:                                       # 4.356.0 (D58, 2): the whole line ticks; the box itself already did
            self._was = None
            self.list.itemPressed.connect(lambda it: setattr(self, "_was", it.checkState()))
            self.list.itemClicked.connect(self._line_clicked)
        self.list.itemChanged.connect(lambda _i: self._ready()); self.list.currentItemChanged.connect(lambda *_a: self._ready())
        v.addWidget(bb)
        self._ready()

    def _line_clicked(self, it):
        if it.data(ROW) is not None and it.checkState() == self._was:
            it.setCheckState(Qt.Unchecked if it.checkState() == Qt.Checked else Qt.Checked)

    def _items(self):
        return [self.list.item(i) for i in range(self.list.count())]

    def _narrow(self, text):
        t, head, some = text.casefold().strip(), None, False
        for it in self._items() + [None]:
            if it is None or it.data(ROW) is None:
                if head is not None:
                    head.setHidden(not some)
                head, some = it, False
                continue
            it.setHidden(t not in it.text().casefold())
            some = some or not it.isHidden()

    def _ready(self):
        self.go.setEnabled(bool(self.picked()))

    def _add(self):
        self.adding = True
        self.reject()

    def shown(self):
        return [it.data(ROW) for it in self._items() if it.data(ROW) is not None and not it.isHidden()]

    def tick(self, ids):
        for it in self._items():
            if it.data(ROW) is not None and it.data(ROW).id in ids:
                it.setCheckState(Qt.Checked) if self.many else self.list.setCurrentItem(it)

    def picked(self):
        if self.many:
            return [it.data(ROW) for it in self._items() if it.data(ROW) is not None and it.checkState() == Qt.Checked]
        it = self.list.currentItem()
        return [it.data(ROW)] if it is not None and it.data(ROW) is not None else []


def groups_of(page, rows):
    import typemarks as T
    if T.side(getattr(getattr(page.host, "library_page", None), "lib", None)) == "program":
        return [(PROGRAM, rows)]
    return [(FIRST, [r for r in rows if r.suggested]), (REST, [r for r in rows if not r.suggested])]


def window(page, tool, rows, many=True, go="Add", line="", groups=None):
    return Window(page, groups or groups_of(page, rows), carried(page.host), many, go, line)


def choose(page, tool, skip=(), many=True, go="Add", line="", rows=None, then=None):
    """The window, asked. Returns the rows picked ([] when closed, or when a file is added from the PC instead; then(ids) is
    what the tool does with that one)."""
    rows = [r for r in (rows if rows is not None else rows_for(page.host, tool)) if (r.id or r.path) not in set(skip)]
    dlg = window(page, tool, rows, many, go, line)
    ok = dlg.exec() == QDialog.Accepted
    if dlg.adding:
        add_from_pc(page, tool, then=then)
        return []
    return dlg.picked() if ok else []


# ---------------------------------------------------------------------------------------------- a file from this PC
def add_from_pc(page, tool, paths=None, then=None):
    """The file goes to Documents first (Add Documents asks its type and folder); then the tool opens again with it ready to
    pick. then(ids): what the tool does with it once filed."""
    host = page.host
    if paths is None:
        paths, _f = QFileDialog.getOpenFileNames(page, "Add a File From This PC", "", "Documents (*.docx *.pdf *.pptx *.xlsx *.png *.jpg "
                                                 "*.jpeg *.tif *.tiff);;Every file (*)")
    if not paths:
        return None
    lp, step = host.library_page, next((k for k, p in host.pages.items() if p is page), "")
    host.go("library")
    want = {os.path.normcase(os.path.abspath(p)) for p in paths}

    def filed(made):
        mine = [e for e in getattr(lp, "_plan", None) or [] if os.path.normcase(os.path.abspath(e.get("path") or "")) in want]
        if not mine:
            return                                          # another add's end: this one was closed without adding
        ids = [d["id"] for d, _v in made or []]
        if not ids and lp.lib is not None:                  # Documents has the very file already
            ids = [hit[0]["id"] for hit in (lp.lib.find_sha(e["sha"]) for e in mine if e.get("sha")) if hit]
        if not ids:
            return
        carry(host, ids[0])
        if step:
            lp.table.clearSelection()                       # what goes along is the file just added
            host.go(step)
        if then is not None:
            then(ids)
    lp.then = filed
    diag.activity("select_document_from_pc", n=len(paths))
    got = lp.add(list(paths))
    if got is None:                                         # Documents is reading other files, and says so
        lp.then = None
    return got
