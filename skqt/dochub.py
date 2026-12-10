"""Documents, the page's shape (4.170.0; step DH1 of claude/stationkeeper-documents-hub-direction.md, approved by
Nicholas 2026-12-10: "The documents menu needs to be a robust place to simply hold documents related to the effort. No
what changed menu or customer q&a ... No More menu ... Double clicking the documents should work").

- One row: Add documents... (the main button), New folder, Move to..., Show and Find. There is no More. While a program
  is open its two checks are buttons on the same row (they were in More).
- Show takes the place of the All, Customer and Internal buttons and of the folder filter.
- Under the list, one line: how many documents, the effort's folder, the Trash.
- A document's older versions sit under it behind an arrow, indented and grey, newest first. A draft's are open, any
  other document's closed. Each older row has Compare with the version after it (what the What changed tab showed).
- A double-click, or Enter, opens the file in its own program.
- New folder asks where; it is never made somewhere the person did not pick. Move to... moves every selected row.

Nothing saved changes. SK_DOCS_CLASSIC=1 leaves the page as it was (the tests written before 4.6.0). Rules only;
nothing leaves the PC."""
import os

from PySide6.QtCore import QEvent, QObject, QSize, Qt
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QSizePolicy

import diag

VERSION = Qt.UserRole + 2            # on an older version's row: the version's id
ARROW = Qt.UserRole + 3              # on a document's row with older versions: "open" or "closed"
SIDE_SHOWS = (("", "Everything"), ("side:customer", "From the customer"), ("side:ours", "Internal"))
INDENT = "        "
_ICONS = {}


# ---------------------------------------------------------------------------------------------- the row and the foot
def install(page):
    """Called at the end of docfocus.install (never under SK_DOCS_CLASSIC)."""
    from . import design as D
    from . import onefile as OF
    bar = page.bar
    bar.more_menu.clear(); bar.b_more.setVisible(False)
    page.a_check = page.a_submit = None                          # they were More's; the buttons below take their place
    bar.row.insertWidget(0, bar.main); bar._n += 1               # the main button first, as the page is drawn
    page.b_newfolder = bar.add("New folder", lambda: new_folder(page), "A folder in the effort's folders. You say where.")
    page.b_move = bar.add("Move to...", lambda: move_to(page), "Move the selected documents, and their files, to another folder")
    page.b_check = bar.add(OF.CHECK, lambda: OF.check_draft(page.host, OF.selected_docs(page, (".docx", ".xlsx", ".pptx")) or None),
                           "The selected program documents against the standards. Changes nothing.")
    page.b_submit = bar.add(OF.SUBMIT, lambda: OF.submission_check(page.host, OF.selected_docs(page, (".docx",)) or None),
                            "The selected Word file checked before it goes")
    for b in (page.b_check, page.b_submit):
        b.setVisible(False)
    bar.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
    from .docfocus import _bar_of
    row = _bar_of(page)
    row.insertWidget(0, bar)
    page.show_lbl = D.label("Show", "muted", wrap=False)
    page.show_f = page.type_f
    page.show_f.setAccessibleName("Show"); page.show_f.setToolTip("Which documents the list shows")
    page.show_lbl.setBuddy(page.show_f)
    row.insertWidget(1, page.show_lbl); row.insertWidget(2, page.show_f)
    page.show_f.setSizeAdjustPolicy(QComboBox.AdjustToContents)
    page.p_docs.setVisible(False)
    page.foot = D.label("", "muted", wrap=False)
    page.foot.setTextFormat(Qt.RichText)
    page.foot.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
    page.foot.linkActivated.connect(lambda href: foot_go(page, href))
    lay = page.table.parentWidget().layout()
    lay.insertWidget(lay.indexOf(page.table) + 1, page.foot)
    page.ver_open, page.opened = {}, None
    t = page.table
    t.setIconSize(QSize(12, 12))
    t.cellDoubleClicked.connect(lambda r, c: _double(page, r, c))
    t.cellClicked.connect(lambda r, c: _clicked(page, r, c))
    page._hub_keys = _Keys(page)
    t.installEventFilter(page._hub_keys); t.viewport().installEventFilter(page._hub_keys)


def show_changed(page):
    """Show was changed: From the customer and Internal are the side; anything else shows every side."""
    k = page.type_f.currentData() or ""
    page.doc_side = k[5:] if k.startswith("side:") else "all"
    page.fill()


def fill_foot(page, shown):
    """The line under the list. shown: how many documents the list shows now."""
    lib = page.lib
    if lib is None or not hasattr(page, "foot"):
        return ""
    n = len(lib.all)
    count = (f"{n} document" + ("" if n == 1 else "s")) if shown >= n else f"{shown} of {n} documents"
    try:
        import doctrash as T
        k = len(T.entries(page.host.ws)) if page.host.ws is not None else 0
    except Exception:  # noqa: BLE001
        diag.swallowed(); k = 0
    gap = "&nbsp;&nbsp;&nbsp;·&nbsp;&nbsp;&nbsp;"
    page.foot.setText(count + gap + "<a href='folder'>Open the effort's folder</a>" + gap
                      + f"<a href='trash'>Trash{f' ({k})' if k else ''}</a>")
    try:
        import effortfolders as EF
        root = EF.root(page.host.effort_path) if page.host.effort_path else ""
    except Exception:  # noqa: BLE001
        diag.swallowed(); root = ""
    page.foot.setToolTip((f"The effort's folder: {root}\n" if root else "") + "A file you put in it is added here by itself. "
                         "Trash holds what was deleted or replaced here, with Restore.")
    return page.foot.text()


def foot_go(page, href, run=True):
    if href == "trash":
        from . import docmanage as DM
        return DM.show_trash(page, run)
    if run:
        page.host.open_effort_folder()
    return "folder"


# ---------------------------------------------------------------------------------------------- older versions
def is_open(page, d):
    """Its older versions show: as the person left it, else open for a draft and closed for anything else."""
    got = getattr(page, "ver_open", {}).get(d["id"])
    if got is not None:
        return got
    if d.get("draft"):
        return True
    from . import programsview as PV                 # a program's Word documents are its drafts (WF3, 4.167.2)
    f = str(((d.get("versions") or [{}])[-1]).get("file") or "").lower()
    return f.endswith(".docx") and PV.is_open(page.host)


def toggle(page, doc_id, on=None):
    d = page.lib.doc(doc_id) if page.lib is not None else None
    if d is None or len(d.get("versions") or []) < 2:
        return None
    page.ver_open[doc_id] = (not is_open(page, d)) if on is None else bool(on)
    page.fill()
    page.select(doc_id)
    return page.ver_open[doc_id]


def _arrow(state):
    """A small triangle: pointing right (closed) or down (open); a clear one keeps the names in line."""
    if state not in _ICONS:
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPolygonF
        from . import design as D
        pm = QPixmap(24, 24); pm.fill(Qt.transparent)
        if state:
            p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen); p.setBrush(QColor(D.color("muted")))
            pts = [(7, 4), (19, 12), (7, 20)] if state == "closed" else [(4, 7), (20, 7), (12, 19)]
            p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts])); p.end()
        _ICONS[state] = QIcon(pm)
    return _ICONS[state]


def mark_row(page, r, d):
    """A document's row: the arrow when it has older versions, and what the arrow does, in words."""
    it = page.table.item(r, 0)
    if len(d.get("versions") or []) < 2:
        it.setIcon(_arrow(""))
        return None
    state = "open" if is_open(page, d) else "closed"
    say = "Hide older versions" if state == "open" else "Show older versions"
    it.setIcon(_arrow(state)); it.setData(ARROW, state)
    it.setData(Qt.AccessibleTextRole, f"{it.text()}. {say}")
    it.setToolTip((it.toolTip() + "\n" if it.toolTip() else "") + f"{say}: click the arrow, or press "
                  + ("Left" if state == "open" else "Right"))
    return state


def version_row(page, r, d, v, item, ncol):
    """An older version's row: indented, grey, its date, and Compare with the version after it."""
    from . import design as D
    t = page.table
    grey = D.color("faint")
    when = v.get("arrived_on") or (v.get("added") or "")[:10]
    it = item(INDENT + (v.get("label") or v.get("file", "")), d["id"], v.get("file", ""))
    it.setData(VERSION, v["id"]); it.setIcon(_arrow("")); it.setForeground(grey)
    it.setData(Qt.AccessibleTextRole, f"{d['name']}, older version {v.get('label') or v.get('file', '')}")
    t.setItem(r, 0, it)
    nxt = after(d, v)
    for c in range(1, ncol):
        ci = item((v.get("label") or "") + (f"  ·  {when}" if when else "") if c == 3 else "")
        ci.setForeground(grey)
        if c == ncol - 1 and nxt is not None:
            ci.setText(f"Compare with {nxt.get('label') or nxt.get('file', '')}")
            ci.setForeground(D.color("accent")); f = ci.font(); f.setUnderline(True); ci.setFont(f)
            ci.setToolTip(f"What changed between {v.get('label') or 'this version'} and {nxt.get('label') or 'the next'}")
        t.setItem(r, c, ci)


def after(d, v):
    """The version that came after v, or None for the newest."""
    vs = d.get("versions") or []
    i = next((k for k, x in enumerate(vs) if x["id"] == v["id"]), -1)
    return vs[i + 1] if 0 <= i < len(vs) - 1 else None


def row_info(page, r):
    """(document, version or None) of a row; (None, None) for a group's line."""
    it = page.table.item(r, 0) if 0 <= r < page.table.rowCount() else None
    d = page.lib.doc(it.data(Qt.UserRole)) if it is not None and page.lib is not None and it.data(Qt.UserRole) else None
    if d is None:
        return None, None
    vid = it.data(VERSION)
    return d, next((x for x in d.get("versions") or [] if x["id"] == vid), None) if vid else None


# ---------------------------------------------------------------------------------------------- open, compare
def open_path(page, p):
    if not p or not os.path.isfile(p):
        page.host.status("The original file is not here.")
        return ""
    if not os.environ.get("AH_TEST"):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(p))
    page.opened = p
    diag.activity("documents_opened_file")
    return p


def activate(page, r, c=0):
    """A double-click or Enter on a row: the file opens in its own program."""
    d, v = row_info(page, r)
    if d is None or (v is not None and c == page.table.columnCount() - 1):
        return ""
    v = v or (d.get("versions") or [None])[-1]
    return open_path(page, page.lib.path_of(v) if v else "")


def compare(page, r=None, d=None, v=None):
    """Compare a version with the one after it (r: its row; or the document and the older version). A customer
    document opens What changed on the two; any other document compares the two files. Returns which, or ''."""
    if d is None:
        d, v = row_info(page, r)
    if d is not None and v is None and len(d.get("versions") or []) > 1:
        v = d["versions"][-2]                                    # the newest with the one before it
    nxt = after(d, v) if d is not None and v is not None else None
    if nxt is None:
        return ""
    h = page.host
    if any(x["id"] == d["id"] for x in page.lib.docs):
        h.compare_space.tabs.setCurrentIndex(0)
        h.compare_page.sel = (d["id"], v["id"], nxt["id"])       # the page opens on the pair it was last asked for
        if h.go("compare") is False:                             # another role's page: the notice says so
            return ""
        diag.activity("documents_compare_versions")
        return "versions"
    pa, pb = page.lib.path_of(v), page.lib.path_of(nxt)
    if not (pa and pb and os.path.isfile(pa) and os.path.isfile(pb)):
        h.status("One of the two files is not here, so they cannot be compared.")
        return ""
    if h.go("compare") is False:
        return ""
    h.compare_space.show_files(pa, pb)
    diag.activity("documents_compare_files")
    return "files"


def _double(page, r, c):
    """A double-click opens the file, unless it was on the arrow (each click there opened or closed the versions)."""
    it = page.table.item(r, 0)
    if c == 0 and it is not None and it.data(ARROW) and page._hub_keys.on_arrow(r):
        return ""
    return activate(page, r, c)


def _clicked(page, r, c):
    d, v = row_info(page, r)
    if d is None:
        return None
    if v is not None and c == page.table.columnCount() - 1:
        return compare(page, r)
    if v is None and c == 0 and page.table.item(r, 0).data(ARROW) and page._hub_keys.on_arrow(r):
        return toggle(page, d["id"])
    return None


class _Keys(QObject):
    """Enter opens; Right and Left open and close a document's older versions; where the mouse went down, for the arrow."""
    def __init__(self, page):
        super().__init__(page)
        self.page, self.down = page, None

    def on_arrow(self, r):
        t = self.page.table
        x0 = t.visualItemRect(t.item(r, 0)).x()
        return self.down is not None and 0 <= self.down.x() - x0 <= 22

    def eventFilter(self, obj, e):
        try:
            return self._filter(obj, e)
        except RuntimeError:                         # the table is going away as the window closes
            return False

    def _filter(self, obj, e):
        page = self.page
        t = page.table
        if obj is t.viewport():
            if e.type() == QEvent.MouseButtonPress:
                self.down = e.position().toPoint()
            return False
        if e.type() != QEvent.KeyPress or page.lib is None:
            return False
        r = t.currentRow()
        d, v = row_info(page, r)
        if d is None:
            return False
        if e.key() in (Qt.Key_Return, Qt.Key_Enter):
            activate(page, r)
            return True
        if e.key() == Qt.Key_Right and v is None and t.item(r, 0).data(ARROW) == "closed":
            toggle(page, d["id"], True)
            return True
        if e.key() == Qt.Key_Left and (v is not None or t.item(r, 0).data(ARROW) == "open"):
            toggle(page, d["id"], False)
            return True
        return False


# ---------------------------------------------------------------------------------------------- the right-click
def menu_items(page, m, d):
    """On a document's right-click: Compare with the one before, and Show or Hide older versions."""
    if d is None or len(d.get("versions") or []) < 2:
        return
    m.addAction("Compare with the one before", lambda: compare(page, d=d))
    m.addAction("Hide older versions" if is_open(page, d) else "Show older versions", lambda: toggle(page, d["id"]))


def version_menu(page, r, at=None, run=True):
    """An older version's right-click: what its row offers. Returns the menu."""
    from PySide6.QtWidgets import QMenu
    from . import docmanage as DM
    m = QMenu(page)
    d, v = row_info(page, r)
    if d is not None and v is not None:
        m.addAction("Open", lambda: activate(page, r))
        nxt = after(d, v)
        if nxt is not None:
            m.addAction(f"Compare with {nxt.get('label') or nxt.get('file', '')}", lambda: compare(page, d=d, v=v))
        m.addAction("Delete this version...", lambda: DM.delete(page, d, v["id"]))
    page._vmenu = m
    if run and at is not None and m.actions():
        m.exec(at)
    return m


# ---------------------------------------------------------------------------------------------- folders
def places(page, for_new=False):
    """[((category, folder), "Our Documents > Pricing")]: every folder a document can be in. for_new: where a folder
    can be made (the customer's documents keep their one folder)."""
    import effortlib as EL
    lib = page.lib
    out = []
    if lib is None:
        return out
    for k, _n in lib.categories():
        if k == "customer":
            if not for_new:
                out.append(((k, ""), EL.CUSTOMER))
            continue
        top = EL.top(lib, k)
        out.append(((k, ""), top))
        for f in sorted(set(lib.folders(k)) | set(EL.disk_folders(lib, k)), key=str.lower):
            out.append(((k, f), top + " > " + f.replace("/", " > ")))
    return out


def default_place(page, for_new=False):
    """Where the selected document is; Our Documents when nothing is selected (or it is the customer's, for a new folder)."""
    d = page.lib.doc(page.current_id()) if page.lib is not None and page.current_id() else None
    got = (d.get("category", "customer"), d.get("folder", "") or "") if d else ("ours", "")
    return ("ours", "") if for_new and got[0] == "customer" else got


class PlaceDialog(QDialog):
    """New folder (a name and where) or Move to... (where)."""
    def __init__(self, page, title, where, choices, first, name=False):
        super().__init__(page)
        self.setWindowTitle(title)
        form = QFormLayout(self)
        self.name = QLineEdit() if name else None
        if name:
            form.addRow("Name", self.name)
        self.place = QComboBox()
        for p, n in choices:
            self.place.addItem(n, p)
        self.place.setCurrentIndex(max(0, next((i for i, (p, _n) in enumerate(choices) if tuple(p) == tuple(first)), 0)))
        form.addRow(where, self.place)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(title.rstrip("."))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        form.addRow(bb)
        (self.name or self.place).setFocus()

    def values(self):
        return (self.name.text() if self.name else ""), tuple(self.place.currentData())


def _refill(page):
    from . import docfocus as DF
    page.fill_tree(); DF.fill_types(page); page.fill()


def new_folder(page, name=None, place=None):
    """A real folder where the person says. Returns its folder text ('Team/Pricing'), or ''."""
    import effortlib as EL
    lib = page.lib
    if lib is None:
        return ""
    if name is None or place is None:
        dlg = PlaceDialog(page, "New folder", "Inside", places(page, True), default_place(page, True), name=True)
        if dlg.exec() != QDialog.Accepted:
            return ""
        name, place = dlg.values()
    cat, parent = place
    sub = EL.new_folder(lib, cat, parent, name)
    if not sub:
        page.host.status("Give the folder a name.")
        return ""
    diag.activity("library_folder_made")
    _refill(page)
    page.host.toast(f"Folder made: {EL.top(lib, cat)} > " + sub.replace("/", " > "))
    return sub


def move_to(page, place=None, ids=None):
    """The selected documents, and their files on disk, move to a folder. Returns how many moved."""
    import effortlib as EL
    lib = page.lib
    ids = [i for i in (ids if ids is not None else page.selected_ids()) if i] if lib is not None else []
    if not ids:
        page.host.status("Select the documents to move first.")
        return 0
    if place is None:
        dlg = PlaceDialog(page, "Move to...", f"Move {len(ids)} document" + ("" if len(ids) == 1 else "s") + " to",
                          places(page), default_place(page))
        if dlg.exec() != QDialog.Accepted:
            return 0
        place = dlg.values()[1]
    cat, folder = place
    n, stuck = 0, 0
    for i in ids:
        d = lib.doc(i)
        if d is None or (d.get("category", "customer"), d.get("folder", "") or "") == (cat, folder):
            continue
        try:
            EL.move_doc(lib, i, cat, folder)
            n += 1
        except OSError:
            diag.swallowed(); stuck += 1
    if n:
        diag.activity("library_moved", n=n)
        _refill(page)
        name = dict((tuple(p), nm) for p, nm in places(page)).get((cat, folder), folder)
        page.host.toast(f"{n} document" + ("" if n == 1 else "s") + f" moved to {name}")
    if stuck:
        page.host.status(f"{stuck} could not be moved (open in another program?). Close the file, then try again.")
    return n
