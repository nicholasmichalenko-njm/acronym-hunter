"""The type on a document's row (4.172.0, step DH3 of the Documents hub; rules in typemarks.py). The Type column shows
each of a document's types as a small colored tag with its word; a click on it opens the eight types, ticked as the
document has them. Used by, the last column, names the tool that reads the file and opens it. Show picks one type. The
right-click's Type repeats the tag's menu (it was Purpose, and Read as a draft beside it). A folder's right-click sets
the type its files take (Files here are...); the folder's tooltip says it.

set_type(page, key, ids=None, answer=None, deliverable=None)   tick or untick one type on the selected documents
menu(page, m, d) / tag_menu(page, r, run)                      the Type list
used(page, r) / open_tool(page, key)                           the Used by link
folder_items(page, m, place) / set_folder(page, place, key)    a folder's type
landed(page, made, auto)                                       new documents take their folder's type
Rules only; nothing leaves the PC."""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QMenu, QStyle, QStyledItemDelegate

import diag
import typemarks as T
from counted import s as _pl

COL_TYPE, COL_USED = 4, 6
KEYS = Qt.UserRole + 5               # on the Type cell: the document's types; on the Used by cell: [(tool, page)]
EVERY = ("", "Every type")
NO_DRAFT = "A draft is a Word file of your own (Source: Internal)."
NO_REF = "Reference is for a file no tool reads. Untick its other types first."


class Tags(QStyledItemDelegate):
    """Draws the Type cell's words as tags: a soft fill in the type's color, the word on it (never color alone)."""

    def paint(self, p, opt, idx):
        keys = idx.data(KEYS) or []
        if not keys:
            return super().paint(p, opt, idx)
        from . import design as D
        t = D.tokens()
        p.save()
        bg = idx.data(Qt.BackgroundRole)
        p.fillRect(opt.rect, QColor(t["accent"]) if opt.state & QStyle.State_Selected else (bg if bg is not None else QColor(t["surface"])))
        p.setRenderHint(QPainter.Antialiasing)
        f = p.font(); f.setPointSizeF(max(7.0, f.pointSizeF() - 0.5)); p.setFont(f)
        fm = p.fontMetrics()
        x, h = opt.rect.x() + 6, fm.height() + 4
        y = opt.rect.y() + (opt.rect.height() - h) // 2
        for k in keys:
            word = T.NAMES[k]
            w = fm.horizontalAdvance(word) + 14
            if x + w > opt.rect.right() - 2 and x > opt.rect.x() + 6:
                p.setPen(QColor(t["muted"])); p.drawText(QRect(x, y, 16, h), Qt.AlignVCenter, "...")
                break
            tone = T.TONES[k]
            p.setPen(QColor(t[tone])); p.setBrush(QColor(t[tone + "_soft"]))
            p.drawRoundedRect(QRect(x, y, w, h), 4, 4)
            p.drawText(QRect(x, y, w, h), Qt.AlignCenter, word)
            x += w + 5
        p.restore()


def install(page):
    """Called at the end of dochub.install: the tags, and the clicks on Type and Used by."""
    t = page.table
    page._tags = Tags(t)
    t.setItemDelegateForColumn(COL_TYPE, page._tags)
    t.cellClicked.connect(lambda r, c: clicked(page, r, c))
    t.horizontalHeaderItem(COL_TYPE).setToolTip("What the file is, which decides the tool that reads it. Click a type to change it.")
    t.horizontalHeaderItem(COL_USED).setToolTip("The tool that reads the file. Click to open it.")


def fill_cells(page, r, d, item):
    """The Type and Used by cells of a document's row."""
    from . import design as D
    keys = T.of(page.lib, d)
    words = ", ".join(T.NAMES[k] for k in keys)
    it = item(words or "No type", None, (words + ". " if len(keys) > 1 else "") + "Click to change the type"
              + ("" if keys else ". With no type, no tool reads the file."))
    it.setData(KEYS, keys)
    if not keys:
        it.setForeground(D.color("muted"))
    page.table.setItem(r, COL_TYPE, it)
    tools = T.used_by(keys)
    ui = item(", ".join(n for n, _k in tools), None, ("Open " + " or ".join(n for n, _k in tools)) if tools else "No tool reads this file")
    ui.setData(KEYS, [list(x) for x in tools])
    if tools:
        f = ui.font(); f.setUnderline(True); ui.setFont(f); ui.setForeground(D.color("accent"))
    page.table.setItem(r, COL_USED, ui)


def _doc(page, r):
    from . import dochub as DH
    d, v = DH.row_info(page, r)
    return d if v is None else None


def _on_words(page, r, c):
    """The click was on the cell's words (the tag, the link), with no Ctrl or Shift held: a click beside them, or one
    that adds to the selection, only selects."""
    from PySide6.QtGui import QCursor, QFontMetrics
    from PySide6.QtWidgets import QApplication
    if QApplication.keyboardModifiers() & (Qt.ControlModifier | Qt.ShiftModifier):
        return False
    it = page.table.item(r, c)
    keys = it.data(KEYS) or []
    fm = QFontMetrics(it.font())
    wide = sum(fm.horizontalAdvance(T.NAMES[k]) + 19 for k in keys) if c == COL_TYPE and keys else fm.horizontalAdvance(it.text()) + 8
    x = page.table.viewport().mapFromGlobal(QCursor.pos()).x() - page.table.visualItemRect(it).x()
    return 0 <= x <= wide + 10


def clicked(page, r, c, anywhere=False):
    """A click on a row's Type tag opens the types; on its Used by link, the tool. anywhere (tests): not asked where."""
    if c not in (COL_TYPE, COL_USED) or _doc(page, r) is None or not (anywhere or _on_words(page, r, c)):
        return None
    return tag_menu(page, r) if c == COL_TYPE else used(page, r)


def tag_menu(page, r, run=True):
    """The eight types, under the tag that was clicked. run False (tests): the menu, not shown."""
    d = _doc(page, r)
    if d is None:
        return None
    m = QMenu(page)
    _items(page, m, d, [d["id"]])
    page._tmenu = m
    if run:
        rect = page.table.visualItemRect(page.table.item(r, COL_TYPE))
        m.exec(page.table.viewport().mapToGlobal(rect.bottomLeft()))
    return m


def menu(page, m, d):
    """Type, in a document's right-click: the same list as the tag's."""
    tm = m.addMenu("Type")
    _items(page, tm, d, None)
    tools = T.used_by(T.of(page.lib, d))          # the Used by link, for the keyboard
    if tools:
        tm.addSeparator()
    for n, k in tools:
        tm.addAction("Open " + n, lambda k=k: open_tool(page, k))
    return tm


def _items(page, m, d, ids):
    import draftvols as DVL
    have = T.of(page.lib, d)
    m.setToolTipsVisible(True)
    for k, n in T.TYPES:
        a = m.addAction(n, lambda k=k: set_type(page, k, ids))
        a.setCheckable(True); a.setChecked(k in have)
        tools = T.used_by([k])
        a.setToolTip(("Read by " + " and ".join(x for x, _p in tools)) if tools else "No tool reads it")
        if k == "draft" and k not in have and not DVL.can_mark(page.lib, d):
            a.setEnabled(False); a.setToolTip(NO_DRAFT)
        if k == "reference" and k not in have and [x for x in have if x != "customer"]:
            a.setEnabled(False); a.setToolTip(NO_REF)
        if k in ("customer", "submit", "template"):
            m.addSeparator()
    return m


def set_type(page, key, ids=None, answer=None, deliverable=None, volume=None, taken=None):
    """4.236.0 (NR3, his card N2): a type change that leaves a tool's list asks what of that tool's results go
    (skqt/toolask; page.tool_answer answers it in tests). The change itself is _set_type."""
    lib = page.lib
    ids = list(ids or page.selected_ids())
    before = {i: list(T.of(lib, lib.doc(i))) for i in ids if lib is not None and lib.doc(i) is not None}
    n = _set_type(page, key, ids, answer, deliverable, volume, taken)
    if n and before:
        try:
            from . import toolask
            ans = getattr(page, "tool_answer", None)
            if ans is None and answer is not None:          # an answer given for the type change answers this too
                ans = toolask.REMOVE if answer else toolask.KEEP
            toolask.type_changed(page.host, ids, before, ans)
        except Exception:  # noqa: BLE001
            diag.swallowed()
    return n


def _set_type(page, key, ids=None, answer=None, deliverable=None, volume=None, taken=None):
    """Tick or untick one type on the selected documents (ids: these ones). Customer document and Reference take each
    other's place; the others add to what a document has. Returns how many changed. 4.193.0 (DV2, his card V2): ticking
    Draft asks Draft of first (skqt/draftofask); Cancel leaves it unticked. volume, taken (tests): the answers."""
    from . import usedfor as UF
    lib = page.lib
    ids = list(ids or page.selected_ids())
    if lib is None or not ids or key not in T.NAMES:
        return 0
    if key in ("customer", "reference", "redline", "fill", "submit"):
        return UF.toggle(page, {"customer": "shred"}.get(key, key), ids, answer, deliverable)
    first = lib.doc(ids[0])
    on = key not in T.of(lib, first)
    n = 0
    import draftvols as DVL
    for i in ids:
        d = lib.doc(i)
        if d is None:
            continue
        if key == "draft":
            if bool(d.get("draft")) != on and (not on or DVL.can_mark(lib, d)):
                if on:
                    from . import draftofask as DOA
                    n += bool(DOA.tick(page, d, volume, taken))
                else:
                    DVL.set_draft(lib, d, on); n += 1
        else:
            n += bool(T.set_flag(lib, i, key, on))
    diag.activity("library_type_set", n=n)
    tools = " and ".join(x for x, _p in T.used_by([key]))
    page.host.toast(f"{n} document{_pl(n)}: " + ("" if on else "not ") + T.NAMES[key]
                    + (f". {tools} can read " + ("it" if n == 1 else "them") if on and n and tools else ""))
    if not n and on and key == "draft":
        page.host.toast(NO_DRAFT)
    page.fill_tree(); page.fill()
    return n


# ---------------------------------------------------------------------------------------------- Used by
def used(page, r, run=True):
    """The Used by link was clicked: its tool opens (two tools: a short list of the two)."""
    it = page.table.item(r, COL_USED)
    tools = (it.data(KEYS) if it is not None else None) or []
    if not tools:
        return None
    if len(tools) == 1:
        return open_tool(page, tools[0][1])
    m = QMenu(page)
    for n, k in tools:
        m.addAction("Open " + n, lambda k=k: open_tool(page, k))
    page._umenu = m
    if run:
        m.exec(page.table.viewport().mapToGlobal(page.table.visualItemRect(it).bottomLeft()))
    return m


def open_tool(page, key):
    page.host.go(key)
    return key


# ---------------------------------------------------------------------------------------------- Show
def fill_show(page):
    """Show: Every type, the eight types, then whose the documents are."""
    from .dochub import SIDE_SHOWS
    cb = page.type_f
    cb.addItem(EVERY[1], EVERY[0])
    for k, n in T.TYPES:
        cb.addItem(n, "type:" + k)
    cb.insertSeparator(cb.count())
    for k, n in SIDE_SHOWS[1:]:
        cb.addItem(n, k)


def shown(page, docs, k):
    return [d for d in docs if T.matches(page.lib, d, k[5:])] if k.startswith("type:") else docs


# ---------------------------------------------------------------------------------------------- a folder's type
def folder_items(page, m, place):
    """Files here are..., in a folder's right-click: no type, or one of the eight."""
    lib = page.lib
    fm = m.addMenu("Files here are...")
    fm.setToolTipsVisible(True)
    own, got = T.folder_type(lib, place), T.gives(lib, place)
    a = fm.addAction("No type", lambda: set_folder(page, place, ""))
    a.setCheckable(True); a.setChecked(not got)
    fm.addSeparator()
    for k, n in T.TYPES:
        a = fm.addAction(n, lambda k=k: set_folder(page, place, k))
        a.setCheckable(True); a.setChecked(k == got)
        if k == got and not own:
            a.setToolTip("From the folder above")
    return fm


def set_folder(page, place, key):
    if not T.set_folder_type(page.lib, place, key):
        return False
    name = place.split("/")[-1]
    page.host.toast(f"{name}: a file put here is " + (T.NAMES[key] if key else "given no type")
                    + ". The files already here keep theirs.")
    page.fill_tree()
    return True


def folder_tip(lib, place):
    k = T.gives(lib, place)
    return ("\nA file put here is: " + T.NAMES[k]) if k else ""


# ---------------------------------------------------------------------------------------------- a new document
def landed(page, made, auto=False):
    """After files came into the effort's folders by themselves (auto), once the page has read the documents again:
    each new document takes its folder's type (its deliverable too, where the type has one). Returns {document id: type}."""
    out = {}
    if not auto or isinstance(made, Exception) or not made or page.lib is None:
        return out                                # added through Add documents: its type was picked there (DH4: the folder fills it)
    try:
        from . import usedfor as UF
        lib = page.lib
        for d0, _v in made:
            d = lib.doc(d0.get("id"))
            if d is None or len(d.get("versions") or []) != 1:
                continue
            k = T.land(lib, d, auto=auto, save=False)
            if k:
                out[d["id"]] = k
        if out:
            lib.save()
            for i, k in out.items():
                if k in T.RETURNS and page.host.ws is not None:
                    UF._tile(page, lib, lib.doc(i), k, UF._auto(page, lib.doc(i), k))
            page.fill_tree(); page.fill()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return out
