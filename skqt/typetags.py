"""The type on a document's row (4.172.0, step DH3 of the Documents hub; rules in typemarks.py). The Type column shows each
of a document's types as a small colored tag with its word; a click on it opens the types, ticked as the document has
them. Show picks one type. The right-click's Type repeats the tag's menu. A folder's right-click sets the type its files
take (Files Here Are...); the folder's tooltip says it. 4.337.0 (step AD-1): an effort offers its six types and the
person's own labels, a program its own list, where a document has one type; New Type... names another and Edit My Types...
renames and removes them (owntypes). The Used By column, and every word on which tool reads a type, are gone (his words
of 2026-12-23: "I just want to be able to add docs and label them as needed for use by the tools I decide as I need").

set_type(page, key, ids=None, answer=None, deliverable=None)   tick or untick one type on the selected documents
menu(page, m, d) / tag_menu(page, r, run)                      the Type list
new_type(page, ids, name=None) / edit_types(page, run)         the person's own labels
folder_items(page, m, place) / set_folder(page, place, key)    a folder's type
landed(page, made, auto)                                       new documents take their folder's type
Rules only; nothing leaves the PC."""
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QInputDialog, QListWidget, QMenu, QStyle, QStyledItemDelegate,
                               QVBoxLayout)

import diag
import owntypes as OT
import typemarks as T
from counted import s as _pl

COL_TYPE = 4
KEYS = Qt.UserRole + 5               # on the Type cell: the document's types
EVERY = ("", "Every Type")
NO_TYPE = "No Type"
NO_DRAFT = "A draft is a Word file or a PowerPoint deck of your own (Source: Internal)."
NO_REF = "Untick its other types first."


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
            word = T.name(k)
            w = fm.horizontalAdvance(word) + 14
            if x + w > opt.rect.right() - 2 and x > opt.rect.x() + 6:
                p.setPen(QColor(t["muted"])); p.drawText(QRect(x, y, 16, h), Qt.AlignVCenter, "...")
                break
            tone = T.tone(k)
            p.setPen(QColor(t[tone])); p.setBrush(QColor(t[tone + "_soft"]))
            p.drawRoundedRect(QRect(x, y, w, h), 4, 4)
            p.drawText(QRect(x, y, w, h), Qt.AlignCenter, word)
            x += w + 5
        p.restore()


def install(page):
    """Called at the end of dochub.install: the tags, and the click on Type."""
    t = page.table
    page._tags = Tags(t)
    t.setItemDelegateForColumn(COL_TYPE, page._tags)
    t.cellClicked.connect(lambda r, c: clicked(page, r, c))
    t.horizontalHeaderItem(COL_TYPE).setToolTip("What the file is. Click a type to change it.")


def fill_cells(page, r, d, item):
    """The Type cell of a document's row."""
    from . import design as D
    keys = T.of(page.lib, d)
    words = ", ".join(T.name(k) for k in keys)
    it = item(words or NO_TYPE, None, (words + ". " if len(keys) > 1 else "") + "Click to change the type")
    it.setData(KEYS, keys)
    if not keys:
        it.setForeground(D.color("muted"))
    page.table.setItem(r, COL_TYPE, it)


def _doc(page, r):
    from . import dochub as DH
    d, v = DH.row_info(page, r)
    return d if v is None else None


def _on_words(page, r, c):
    """The click was on the cell's words (the tag), with no Ctrl or Shift held: a click beside them, or one
    that adds to the selection, only selects."""
    from PySide6.QtGui import QCursor, QFontMetrics
    from PySide6.QtWidgets import QApplication
    if QApplication.keyboardModifiers() & (Qt.ControlModifier | Qt.ShiftModifier):
        return False
    it = page.table.item(r, c)
    keys = it.data(KEYS) or []
    fm = QFontMetrics(it.font())
    wide = sum(fm.horizontalAdvance(T.name(k)) + 19 for k in keys) if keys else fm.horizontalAdvance(it.text()) + 8
    x = page.table.viewport().mapFromGlobal(QCursor.pos()).x() - page.table.visualItemRect(it).x()
    return 0 <= x <= wide + 10


def clicked(page, r, c, anywhere=False):
    """A click on a row's Type tag opens the types. anywhere (tests): not asked where."""
    if c != COL_TYPE or _doc(page, r) is None or not (anywhere or _on_words(page, r, c)):
        return None
    return tag_menu(page, r)


def tag_menu(page, r, run=True):
    """The types, under the tag that was clicked. run False (tests): the menu, not shown."""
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
    return tm


def _items(page, m, d, ids):
    import draftvols as DVL
    have, words = T.of(page.lib, d), {n.casefold() for n in T.names(page.lib, d)}
    m.setToolTipsVisible(True)
    rows = T.offered(page.lib)
    rows += [(k, T.name(k)) for k in have if T.name(k).casefold() not in {n.casefold() for _k, n in rows}]     # a label off the list
    for i, (k, n) in enumerate(rows):
        if T.is_own(k) and i and not T.is_own(rows[i - 1][0]):
            m.addSeparator()
        a = m.addAction(n.replace("&", "&&"), lambda k=k: set_type(page, k, ids))
        a.setCheckable(True); a.setChecked(n.casefold() in words)
        if k == "draft" and k not in have and not DVL.can_mark(page.lib, d):
            a.setEnabled(False); a.setToolTip(NO_DRAFT)
        if k == "reference" and k not in have and [x for x in have if x != "customer"]:
            a.setEnabled(False); a.setToolTip(NO_REF)
    m.addSeparator()
    m.addAction("New Type...", lambda: new_type(page, ids))
    if OT.names(T.side(page.lib)):
        m.addAction("Edit My Types...", lambda: edit_types(page))
    return m


def new_type(page, ids=None, name=None):
    """A label of the person's own, on the selected documents and offered from now on. Returns its key, or ""."""
    ids = list(ids or page.selected_ids())
    if name is None:
        name, ok = QInputDialog.getText(page, "New Type", "Name of the type:")
        name = name if ok else ""
    key = T.key_for(page.lib, name) if page.lib is not None and ids else ""
    if not key:
        return ""
    if T.is_own(key):
        OT.add(T.side(page.lib), T.name(key))
        why = OT.why()                                       # 4.378.0 (D42 z)
        if why:
            page.host.status(why)
    if any(not T.matches(page.lib, d, key) for d in (page.lib.doc(i) for i in ids) if d is not None):
        set_type(page, key, ids, on=True)
    return key


class EditTypes(QDialog):
    """The person's own types: renamed for every document that has them, or taken off the list."""

    def __init__(self, page):
        super().__init__(page)
        from . import design as D
        self.side = T.side(page.lib)
        program = self.side == "program"
        self.setWindowTitle("My Program Types" if program else "My Types")
        self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        v.addWidget(D.label("Offered in every " + ("program" if program else "effort") + ". A document keeps a type you remove until you change it.", "muted"))
        self.list = QListWidget(); self.list.setAccessibleName("My types")
        v.addWidget(self.list, 1)
        h = QHBoxLayout(); v.addLayout(h)
        self.b_rename = D.button("Rename...", None, lambda: self.rename())
        self.b_remove = D.button("Remove", None, lambda: self.remove())
        h.addWidget(self.b_rename); h.addWidget(self.b_remove); h.addStretch(1)
        h.addWidget(D.button("Done", "primary", self.accept))
        self.say = D.label("", "crit"); self.say.hide(); v.addWidget(self.say)
        self.list.currentRowChanged.connect(lambda _r: self._on())
        self.list.itemDoubleClicked.connect(lambda _i: self.rename())
        self.fill()

    def fill(self, at=0):
        self.list.clear()
        self.list.addItems(OT.names(self.side))
        self.list.setCurrentRow(min(at, self.list.count() - 1))
        self._on()

    def _on(self):
        for b in (self.b_rename, self.b_remove):
            b.setEnabled(self.list.currentItem() is not None)

    def rename(self, name=None):
        it = self.list.currentItem()
        if it is None:
            return False
        if name is None:
            name, ok = QInputDialog.getText(self, "Rename the Type", "Its new name:", text=it.text())
            if not ok:
                return False
        done = OT.rename(self.side, it.text(), name)
        why = OT.why() if done else ""
        self.say.setText(why if done else "There is already a type with that name." if OT.clean(name) else "Give the type a name.")
        self.say.setVisible(bool(self.say.text()))
        if done:
            self.fill(self.list.currentRow())
        return done

    def remove(self):
        it = self.list.currentItem()
        done = it is not None and OT.remove(self.side, it.text())
        self.say.setText(OT.why() if done else ""); self.say.setVisible(bool(self.say.text()))
        if done:
            self.fill(self.list.currentRow())
        return done


def edit_types(page, run=True):
    dlg = EditTypes(page)
    if run:
        dlg.exec()
        from . import doctree as DT
        DT.refill(page)
    return dlg


def set_type(page, key, ids=None, answer=None, deliverable=None, volume=None, taken=None, on=None):
    """4.236.0 (NR3, his card N2): a type change that leaves a tool's list asks what of that tool's results go
    (skqt/toolask; page.tool_answer answers it in tests). The change itself is _set_type."""
    lib = page.lib
    ids = list(ids or page.selected_ids())
    if T.is_own(key) or lib is not None and T.side(lib) == "program":
        return _set_own(page, key, ids, on)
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


def _set_own(page, key, ids, on=None):
    """An own label, or any type in a program: ticked or unticked (on: as told) on these documents. No tool depends on it, so
    nothing is asked. Returns how many changed."""
    lib = page.lib
    first = lib.doc(ids[0]) if lib is not None and ids else None
    if first is None or not T.name(key):
        return 0
    on = not T.matches(lib, first, key) if on is None else on
    n = sum(T.set_own(lib, i, T.name(key) if on else "", save=False) for i in ids if on or T.matches(lib, lib.doc(i), key))
    if n:
        lib.save()
        diag.activity("library_type_set", n=n)
        page.host.toast(f"{n} document{_pl(n)}: " + ("" if on else "not ") + T.name(key))
        page.fill_tree(); page.fill()
    return n


def _set_type(page, key, ids=None, answer=None, deliverable=None, volume=None, taken=None):
    """Tick or untick one of the six types on the selected documents (ids: these ones). Customer Doc and Reference take each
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
                    from .draftofask import names_follow
                    names_follow(page.host, lib, lambda d=d: DVL.set_draft(lib, d, on)); n += 1
    diag.activity("library_type_set", n=n)
    page.host.toast(f"{n} document{_pl(n)}: " + ("" if on else "not ") + T.NAMES[key])
    if not n and on and key == "draft":
        page.host.toast(NO_DRAFT)
    page.fill_tree(); page.fill()
    return n


# ---------------------------------------------------------------------------------------------- Show
def fill_show(page):
    """Show: Every Type, the types here (the ones offered and the ones its documents have), then whose the documents are."""
    from .dochub import SIDE_SHOWS
    cb = page.type_f
    cb.addItem(EVERY[1], EVERY[0])
    rows = T.offered(page.lib)
    for d in page.lib.all:
        rows += [(k, T.name(k)) for k in T.of(page.lib, d) if T.name(k).casefold() not in {n.casefold() for _k, n in rows}]
    for k, n in rows:
        cb.addItem(n, "type:" + k)
    if T.side(page.lib) == "program":                       # all of a program's documents are its own
        return
    cb.insertSeparator(cb.count())
    for k, n in SIDE_SHOWS[1:]:
        cb.addItem(n, k)


def shown(page, docs, k):
    return [d for d in docs if T.matches(page.lib, d, k[5:])] if k.startswith("type:") else docs


# ---------------------------------------------------------------------------------------------- a folder's type
def folder_items(page, m, place):
    """Files Here Are..., in a folder's right-click: No Type, or one of the types."""
    lib = page.lib
    fm = m.addMenu("Files Here Are...")
    fm.setToolTipsVisible(True)
    own, got = T.folder_type(lib, place), T.gives(lib, place)
    a = fm.addAction(NO_TYPE, lambda: set_folder(page, place, ""))
    a.setCheckable(True); a.setChecked(not got)
    fm.addSeparator()
    rows = T.offered(lib)
    for k, n in rows + ([(got, T.name(got))] if got and got not in dict(rows) else []):
        a = fm.addAction(n.replace("&", "&&"), lambda k=k: set_folder(page, place, k))
        a.setCheckable(True); a.setChecked(k == got)
        if k == got and not own:
            a.setToolTip("From the folder above")
    return fm


def set_folder(page, place, key):
    if not T.set_folder_type(page.lib, place, key):
        return False
    name = place.split("/")[-1]
    page.host.toast(f"{name}: a file put here is " + (T.name(key) if key else "given no type")
                    + ". The files already here keep theirs.")
    page.fill_tree()
    return True


def folder_tip(lib, place):
    k = T.gives(lib, place)
    return ("\nA file put here is: " + T.name(k)) if k else ""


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
