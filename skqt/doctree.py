"""Documents: the folders at the left (4.171.0, step DH2 of claude/stationkeeper-documents-hub-direction.md; Nicholas
2026-12-10: "I need to be able to create a file system in the documents page and select where things go when uploaded
and be able to move things around"; his card answer: "The effort's folder, plus four new").

The tree is the effort's folder as it is on disk (docfolders.py). All folders is first; then every folder, with how
many documents are in it or below; then Made by the app (the setups, exports, redline copies and workbooks the app
wrote, each with its earlier saves under it) and Trash (what was deleted or replaced, with Restore). A click shows that
folder's documents; Find looks in every folder. New folder makes one inside the folder that is open. Move to... and a
drag onto a folder move the selected documents and their files. A folder's right-click (F2, Delete): New folder
inside, Rename..., Move to..., Delete, Files here are..., Color... (DF1: each folder shows a folder icon in its color),
Show in File Explorer. Moving never changes what a document is.

An older effort's files kept in the app's working folder move into its Library folders once, by themselves, with the
list of every move written to the effort's folder (it was a button before). Rules only; nothing leaves the PC."""
import os

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QInputDialog, QMenu,
                               QPushButton, QTableWidget, QTableWidgetItem, QTreeWidgetItem, QVBoxLayout, QWidget)

import diag
import docfolders as F
import foldercolors as FC
from . import foldericons as FI
from . import typetags as DTY
from counted import s as _pl

KEY = Qt.UserRole
ALL, MADE, TRASH = "all", "made", "trash"
ROOT_NAME = "The effort's folder"


def key_of(place):
    return ALL if place is None else "p:" + place


def place_of_key(key):
    """The folder a key stands for; None for All folders, Made by the app and Trash."""
    return key[2:] if (key or "").startswith("p:") else None


def name_of(place, lib=None):
    """The folder in words (lib: whose; a program's top folder says program, 4.337.0, call i)."""
    if place in (None, ""):
        program = lib is not None and __import__("typemarks").side(lib) == "program"
        return "All folders" if place is None else "The program's folder" if program else ROOT_NAME
    return "Kept elsewhere on this PC" if place == F.ELSEWHERE else place.replace("/", " > ")


# ---------------------------------------------------------------------------------------------- the tree
def install(page):
    """Called at the end of dochub.install: the page's tree shows folders, with Made by the app and Trash at its foot."""
    from . import design as D
    t = page.tree
    t.parentWidget().setVisible(True)
    t.setHeaderLabels(["Folders", ""])
    t.setAccessibleName("Folders")
    try:
        t.itemClicked.disconnect()
    except (RuntimeError, TypeError):
        pass
    t.currentItemChanged.connect(lambda it, _old: pick(page, it.data(0, KEY)) if it is not None and not page._tree_fill else None)
    t.setContextMenuPolicy(Qt.CustomContextMenu)
    t.customContextMenuRequested.connect(lambda pos: folder_menu(page, t.itemAt(pos), t.viewport().mapToGlobal(pos)))
    page.place_key, page._tree_fill = ALL, False
    # the two other lists, in the table's place
    lay = page.table.parentWidget().layout()
    at = lay.indexOf(page.table) + 1
    page.made_panel = MadePanel(page); lay.insertWidget(at, page.made_panel, 1); page.made_panel.setVisible(False)
    page.trash_panel = None                         # made when Trash is first opened (it reads the effort's Trash)
    page.folder_empty = D.label("", "muted"); page.folder_empty.setAlignment(Qt.AlignCenter)
    lay.insertWidget(at, page.folder_empty); page.folder_empty.setVisible(False)
    # drag the selected documents onto a folder
    page.table.setDragEnabled(True)
    page.table.setDragDropMode(QAbstractItemView.DragOnly)
    t.setAcceptDrops(True)
    page._tree_keys = _TreeEvents(page)
    t.installEventFilter(page._tree_keys); t.viewport().installEventFilter(page._tree_keys)
    page.b_newfolder.setToolTip("A folder inside the folder that is open")


def _node(text, n, key, bold=False):
    it = QTreeWidgetItem([text, str(n) if n else ""])
    it.setData(0, KEY, key)
    it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
    if bold:
        f = it.font(0); f.setWeight(QFont.DemiBold); it.setFont(0, f)
    return it


def fill(page):
    """Fill the tree from the disk; keep the folder that was open (All folders when it is gone)."""
    lib, t = page.lib, page.tree
    at = F.where(lib)
    page._tree_fill = True
    try:
        t.clear()
        t.addTopLevelItem(_node("All folders", len(lib.all), ALL, True))
        nodes = {}
        for p in F.places(lib, at):
            it = _node(p.split("/")[-1], F.count(at, p), "p:" + p)
            it.setToolTip(0, F.path(lib, p) + DTY.folder_tip(lib, p))      # 4.172.0 (DH3): the type its files take
            it.setIcon(0, FI.icon(FC.of(lib, p)))                          # DF1: a folder icon in its color
            parent = nodes.get(p.rsplit("/", 1)[0]) if "/" in p else None
            parent.addChild(it) if parent is not None else t.addTopLevelItem(it)
            nodes[p] = it
        for p in ("", F.ELSEWHERE):                       # only while something is there
            n = F.count(at, p)
            if n:
                t.addTopLevelItem(_node(name_of(p, lib), n, "p:" + p))
        line = QTreeWidgetItem([""]); line.setFlags(Qt.NoItemFlags); line.setSizeHint(0, line.sizeHint(0).expandedTo(
            __import__("PySide6.QtCore", fromlist=["QSize"]).QSize(0, 8)))
        t.addTopLevelItem(line)
        t.addTopLevelItem(_node("Made by the app", 0, MADE))
        t.addTopLevelItem(_node("Trash", _trash_count(page), TRASH))
        t.expandToDepth(0)
        keep = find(page, page.place_key) or t.topLevelItem(0)
        page.place_key = keep.data(0, KEY)
        t.setCurrentItem(keep)
    finally:
        page._tree_fill = False
    _show_panels(page)
    return t.topLevelItemCount()


def _trash_count(page):
    try:
        import doctrash as T
        return len(T.entries(page.host.ws)) if page.host.ws is not None else 0
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return 0


def items(page):
    out, todo = [], [page.tree.topLevelItem(i) for i in range(page.tree.topLevelItemCount())]
    while todo:
        it = todo.pop(0)
        out.append(it)
        todo[0:0] = [it.child(i) for i in range(it.childCount())]
    return out


def find(page, key):
    return next((it for it in items(page) if it.data(0, KEY) == key), None)


def pick(page, key):
    """A folder (or Made by the app, or Trash) was picked."""
    if not isinstance(key, str):                     # the older tree's own entries, while it is being cleared
        return None
    page.place_key = key
    it = find(page, key)
    if it is not None and page.tree.currentItem() is not it:
        page._tree_fill = True
        page.tree.setCurrentItem(it)
        page._tree_fill = False
    _show_panels(page)
    if key not in (MADE, TRASH):
        page.fill()
    return key


def _trash(page):
    """The Trash's list, in the table's place: the Trash window's own content, with no Close."""
    if page.trash_panel is None:
        from . import docmanage as DM
        page.trash_panel = DM.TrashDialog(page)
        page.trash_panel.setWindowFlags(Qt.Widget)
        for b in page.trash_panel.findChildren(QPushButton):
            if b.text() == "Close":
                b.setVisible(False)
        lay = page.table.parentWidget().layout()
        lay.insertWidget(lay.indexOf(page.table) + 1, page.trash_panel, 1)
    return page.trash_panel


def _show_panels(page):
    key = page.place_key
    if key == MADE:
        page.made_panel.fill()
    if key == TRASH:
        _trash(page).fill()
    page.made_panel.setVisible(key == MADE)
    if page.trash_panel is not None:
        page.trash_panel.setVisible(key == TRASH)
    for w in (page.table, page.foot):
        w.setVisible(key not in (MADE, TRASH))
    if key in (MADE, TRASH):
        page.folder_empty.setVisible(False)


def shown(page, docs):
    """The documents of the open folder. Find looks in every folder."""
    if not hasattr(page, "place_key") or page.search.text().strip():
        return docs
    place = place_of_key(page.place_key)
    return docs if place is None else F.in_place(page.lib, docs, place)


def after_fill(page, n):
    """Called when the list is filled: an open folder with nothing in it says so in one sentence."""
    if not hasattr(page, "folder_empty") or page.place_key in (MADE, TRASH):
        return
    place = place_of_key(page.place_key)
    empty = place is not None and not n and bool(page.lib.all) and not page.search.text().strip()
    page.folder_empty.setText("Nothing in this folder yet. Drag documents onto it, select some and press Move to..., "
                              "or press Add Documents..." if empty else "")
    page.folder_empty.setVisible(empty)
    if empty:
        page.table.setVisible(False)


def settle(page):
    """Called last in a fill (docclean.apply): the folders show with the list, and the right list is in view."""
    if not hasattr(page, "place_key"):
        return
    page.tree.parentWidget().setVisible(bool(page.lib is not None and page.lib.all))
    _show_panels(page)
    after_fill(page, sum(1 for r in range(page.table.rowCount()) if page.table.item(r, 0) is not None
                         and page.table.item(r, 0).data(Qt.UserRole)))


def refill(page):
    from . import docfocus as DF
    page.fill_tree(); DF.fill_types(page); page.fill()


# ---------------------------------------------------------------------------------------------- new, move, rename, delete
def open_place(page):
    """Where New folder makes its folder: the folder that is open (the effort's folder for anything else)."""
    p = place_of_key(getattr(page, "place_key", ALL))
    return "" if p in (None, F.ELSEWHERE) else p


def new_folder(page, name=None, place=None):
    """A real folder inside the folder that is open (place: tests and the folder's own menu). Returns its place."""
    lib = page.lib
    if lib is None:
        return ""
    parent = open_place(page) if place is None else place
    if name is None:
        name, ok = QInputDialog.getText(page, "New folder", f"A folder in {name_of(parent, lib)}:")
        if not ok:
            return ""
    got = F.new_folder(lib, parent, name)
    if not got:
        page.host.status("Give the folder a name.")
        return ""
    diag.activity("library_folder_made")
    page.fill_tree()
    page.host.toast("Folder made: " + name_of(got))
    return got


OTHER, OTHER_KEY = "Another effort...", "\x00another effort"


class PlaceDialog(QDialog):
    """Move to...: pick the folder."""
    def __init__(self, page, title, where, choices, first, other=False):
        super().__init__(page)
        self.setWindowTitle(title)
        form = QFormLayout(self)
        self.place = QComboBox()
        for p in choices:
            self.place.addItem(name_of(p, page.lib), p)
        if other:                                  # 4.181.0 (DC5): one document can also go to another effort
            self.place.insertSeparator(self.place.count())
            self.place.addItem(OTHER, OTHER_KEY)
        self.place.setCurrentIndex(max(0, self.place.findData(first)))
        form.addRow(where, self.place)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Move")
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        form.addRow(bb)

    def value(self):
        return self.place.currentData()


def choices(page, but=None):
    """The folders a document or a folder can go to: the effort's folder, then every folder (not but or inside it)."""
    return [""] + [p for p in F.places(page.lib) if but is None or not (p == but or p.startswith(but + "/"))]


def move_to(page, place=None, ids=None):
    """The selected documents, and their files on disk, move to a folder. Returns how many moved."""
    lib = page.lib
    ids = [i for i in (ids if ids is not None else page.selected_ids()) if i] if lib is not None else []
    if not ids:
        page.host.status("Select the documents to move first.")
        return 0
    if place is None:
        d = lib.doc(ids[0])
        dlg = PlaceDialog(page, "Move to...", f"Move {len(ids)} document" + ("" if len(ids) == 1 else "s") + " to",
                          choices(page), F.place_of(lib, d) if d else "", other=len(ids) == 1 and d is not None)
        if dlg.exec() != QDialog.Accepted:
            return 0
        place = dlg.value()
        if place == OTHER_KEY:
            from . import docmoveeffort as DME
            return 1 if DME.run(page, d) else 0
    if place in (None, F.ELSEWHERE):
        return 0
    n, stuck = 0, 0
    for i in ids:
        d = lib.doc(i)
        if d is None or F.place_of(lib, d) == place:
            continue
        try:
            n += 1 if F.move(lib, i, place) else 0
        except OSError:
            diag.swallowed(); stuck += 1
    if n:
        diag.activity("library_moved", n=n)
        refill(page)
        page.host.toast(f"{n} document" + ("" if n == 1 else "s") + f" moved to {name_of(place, lib)}")
    if stuck:
        page.host.status(f"{stuck} could not be moved (open in another program?). Close the file, then try again.")
    return n


def _folder_done(page, place, got, said):
    """After a folder was renamed, moved or deleted: say so, or say why not."""
    if not got:
        page.host.status(F.last_error)
        return got
    if place_of_key(page.place_key) is not None and (page.place_key == "p:" + place or page.place_key.startswith("p:" + place + "/")):
        page.place_key = ("p:" + got + page.place_key[2 + len(place):]) if isinstance(got, str) else ALL
    diag.activity("library_folder_changed")
    refill(page)
    page.host.toast(said)
    return got


def rename_folder(page, place, name=None):
    if name is None:
        name, ok = QInputDialog.getText(page, "Rename the folder", "Its new name:", text=place.split("/")[-1])
        if not ok:
            return ""
    got = F.rename(page.lib, place, name)
    return _folder_done(page, place, got, f"Renamed to {got.split('/')[-1]}" if got else "")


def move_folder(page, place, parent=None):
    if parent is None:
        dlg = PlaceDialog(page, "Move the folder", f"Move {place.split('/')[-1]} into", choices(page, place),
                          "/".join(place.split("/")[:-1]))
        if dlg.exec() != QDialog.Accepted:
            return ""
        parent = dlg.value()
    got = F.move_folder(page.lib, place, parent)
    return _folder_done(page, place, got, f"Folder moved to {name_of(got, page.lib)}" if got else "")


def delete_folder(page, place):
    got = F.delete(page.lib, place)
    return _folder_done(page, place, got, "Folder deleted")


def show_in_explorer(page, place):
    p = F.path(page.lib, place)
    if p and os.path.isdir(p) and not os.environ.get("AH_TEST"):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(p))
    return p


def folder_menu(page, it, at=None, run=True):
    """A folder's right-click. Made by the app, Trash and All folders have none."""
    place = place_of_key(it.data(0, KEY)) if it is not None else None
    if place is None or place == F.ELSEWHERE or page.lib is None:
        return None
    m = QMenu(page)
    m.addAction("New folder inside...", lambda: new_folder(page, None, place))
    if place:
        why = F.fixed(page.lib, place)
        for text, fn in (("Rename...", lambda: rename_folder(page, place)), ("Move to...", lambda: move_folder(page, place)),
                         ("Delete", lambda: delete_folder(page, place))):
            a = m.addAction(text, fn)
            a.setEnabled(not why)
            if why:
                a.setToolTip(why)
        m.setToolTipsVisible(True)
    if place:
        DTY.folder_items(page, m, place)                  # 4.172.0 (DH3): Files here are...
        FI.color_items(page, m, place)                    # DF1: Color..., for this effort
    m.addAction("Show in File Explorer", lambda: show_in_explorer(page, place))
    page._fmenu = m
    if run and at is not None:
        m.exec(at)
    return m


def drop_on(page, it):
    """The documents dragged from the list were let go on a folder."""
    place = place_of_key(it.data(0, KEY)) if it is not None else None
    if place is None or place == F.ELSEWHERE:
        return 0
    return move_to(page, place)


def files_on(page, it, paths):
    """Files from outside were let go on a folder: Add documents opens with Put in set to it (All folders, Made by the
    app and Trash: as a drop on the page)."""
    place = place_of_key(it.data(0, KEY)) if it is not None else None
    page._put_in = place if place is not None and place != F.ELSEWHERE else None
    w = page.add_dropped(paths)
    if w is None:                                         # nothing was read: the folder is not kept for the next add
        page._put_in = None
    return w


class _TreeEvents(QObject):
    """A drag from the list onto a folder; F2 renames the folder and Delete removes it when it is empty."""
    def __init__(self, page):
        super().__init__(page)
        self.page = page

    def eventFilter(self, obj, e):
        try:
            return self._filter(obj, e)
        except RuntimeError:                         # the page is closing
            return False

    def _filter(self, obj, e):
        page = self.page
        t = page.tree
        if e.type() in (QEvent.DragEnter, QEvent.DragMove) and obj is t.viewport():
            e.acceptProposedAction() if e.source() is page.table or e.mimeData().hasUrls() else e.ignore()
            return True
        if e.type() == QEvent.Drop and obj is t.viewport():
            it = t.itemAt(e.position().toPoint())
            if e.source() is page.table:
                e.acceptProposedAction()
                drop_on(page, it)
            elif e.mimeData().hasUrls():                 # 4.173.0 (DH4): files from outside, dropped on a folder
                e.acceptProposedAction()
                files_on(page, it, [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])
            return True
        if e.type() == QEvent.KeyPress and obj is t:
            place = place_of_key((t.currentItem().data(0, KEY) if t.currentItem() else "") or "")
            if place and e.key() == Qt.Key_F2:
                rename_folder(page, place)
                return True
            if place and e.key() == Qt.Key_Delete:
                delete_folder(page, place)
                return True
        return False


# ---------------------------------------------------------------------------------------------- Made by the app
class MadePanel(QWidget):
    """The files the app wrote for this effort, newest first. A double-click, or Enter, opens one."""
    COLS = ["Name", "Folder", "Saved", "Earlier saves"]

    def __init__(self, page):
        super().__init__(page)
        from . import design as D
        self.page = page
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0)
        self.say = D.label("", "muted"); v.addWidget(self.say)
        self.table = QTableWidget(0, len(self.COLS)); self.table.setHorizontalHeaderLabels(self.COLS)
        self.table.verticalHeader().setVisible(False); self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.horizontalHeader().setStretchLastSection(True)
        for c, w in enumerate((340, 240, 130)):
            self.table.setColumnWidth(c, w)
        self.table.cellDoubleClicked.connect(lambda r, _c: self.open(r))
        self.table.cellActivated.connect(lambda r, _c: self.open(r))
        v.addWidget(self.table, 1)
        self.rows = []

    def fill(self):
        lib = self.page.lib
        self.rows = F.made(lib) if lib is not None else []
        self.table.setRowCount(len(self.rows))
        for r, e in enumerate(self.rows):
            n = len(e["earlier"])
            for c, val in enumerate((e["name"], name_of(e["place"], self.page.lib), e["when"], (f"{n} earlier" if n else ""))):
                it = QTableWidgetItem(val)
                it.setToolTip(e["path"] if c < 3 else "\n".join(os.path.basename(p) for p in e["earlier"]))
                self.table.setItem(r, c, it)
        self.say.setText(("What Stationkeeper wrote for this program: exports and workbooks. " if lib is not None and DTY.T.side(lib) == "program" else
                          "What Stationkeeper wrote for this effort: setups, exports, redline copies and the effort's workbooks. ")
                         + "Double-click one to open it." if self.rows else
                         "Nothing made yet. Exports and workbooks show here.")
        return len(self.rows)

    def open(self, r):
        from . import dochub as DH
        return DH.open_path(self.page, self.rows[r]["path"]) if 0 <= r < len(self.rows) else ""


# ---------------------------------------------------------------------------------------------- an older effort's kept files
def move_kept(page):
    """Once: files an older effort kept in the app's working folder move into its Library folders, with the list of
    every move written to the effort's folder. Returns how many moved."""
    import effortlib as EL
    lib = page.lib
    if lib is None or not getattr(page, "focus", False) or (getattr(lib, "extra", None) or {}).get("kept_moved"):
        return 0
    plan = EL.plan_moves(lib)
    if not plan:
        return 0
    lib.extra = dict(getattr(lib, "extra", None) or {}, kept_moved=True)
    n, note = EL.do_moves(lib, plan, page.host.effort_path)
    diag.activity("library_moved_into_folders", n=n)
    if n:
        page.host.toast(f"{n} file{_pl(n)} kept in the app's working folder moved into the effort's folders; the list is in "
                        f"{os.path.basename(note)}.")
    return n
