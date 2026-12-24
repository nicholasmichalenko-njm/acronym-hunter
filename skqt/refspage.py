"""Words and Terms (4.336.0, GM-2 of claude/stationkeeper-template-sets-direction.md, "The Global menu"; his card 2026-12-23
18:24 MT: "One page, one table"). The Global lists, read by every space that needs them: how we write it, acronyms, and
reading pictures. Pick a list at the left; it is a table at the right, with the same buttons for every list.

A cell is changed in place and saved at once. Add puts an empty row at the top, saved once it has what its list needs.
Undo takes back the last change made here, on any list. The line over the table says how many rows there are and which
file they are kept in; while Excel holds that file the list can be read but not changed, and the line says why. The page
looks at the file every two seconds while it shows, so what was changed in Excel appears by itself.

What each list is and how it is written is wordlists.py. A change to a list that a Global version carries (the database,
the banned phrases, the dictionaries, the misread text fixes) is shared with the other PCs a few seconds after the last
one, or when the page is left. Rules only; nothing leaves the PC."""
import os

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QTimer
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLineEdit,
                               QMessageBox, QPushButton, QStyledItemDelegate, QTableView, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout, QWidget)

import diag
import wordlists as WL
from counted import s as _pl
from . import design as D
from .commandbar import CommandBar
from .titlecase import tc

LOOK_MS, SHARE_MS = 2000, 5000                     # how often the file is looked at; how long after the last change it is shared


class Rows(QAbstractTableModel):
    """The list in view: its rows, the ones the search shows, and at most one row being added (new), at the top."""

    def __init__(self, page):
        super().__init__(page)
        self.page, self.lst, self.rows, self.shown, self.new, self.held = page, None, [], [], None, ""

    def load(self, lst, rows, held, words=""):
        self.beginResetModel()
        self.lst, self.rows, self.new, self.held = lst, list(rows), None, held
        self._search(words)
        self.endResetModel()

    def _search(self, words):
        q = " ".join(words.casefold().split())
        self.shown = [i for i, r in enumerate(self.rows) if q in "\n".join(r.vals).casefold()] if q else list(range(len(self.rows)))

    def search(self, words):
        self.beginResetModel()
        self._search(words)
        self.endResetModel()

    def row_at(self, n):
        """The list's row shown at n; None for the one being added."""
        n -= self.new is not None
        return self.rows[self.shown[n]] if 0 <= n < len(self.shown) else None

    def start_new(self):
        if self.new is None:
            self.beginInsertRows(QModelIndex(), 0, 0)
            self.new = self.lst.blank()
            self.endInsertRows()

    def drop_new(self):
        if self.new is not None:
            self.beginRemoveRows(QModelIndex(), 0, 0)
            self.new = None
            self.endRemoveRows()

    # ---- Qt's side
    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.shown) + (self.new is not None)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() or self.lst is None else len(self.lst.cols)

    def headerData(self, n, way, role=Qt.DisplayRole):
        if way != Qt.Horizontal or self.lst is None or n >= len(self.lst.cols):
            return None
        if role == Qt.DisplayRole:
            return tc(self.lst.cols[n].name)
        if role == Qt.ToolTipRole:
            return self.lst.cols[n].tip or None
        return int(Qt.AlignLeft | Qt.AlignVCenter) if role == Qt.TextAlignmentRole else None

    def data(self, ix, role=Qt.DisplayRole):
        if not ix.isValid():
            return None
        adding = self.new is not None and ix.row() == 0
        r = None if adding else self.row_at(ix.row())
        v = self.new[ix.column()] if adding else r.vals[ix.column()] if r else ""
        if role in (Qt.DisplayRole, Qt.EditRole):
            if role == Qt.DisplayRole and adding and not v and self.lst.cols[ix.column()].need:
                return f"Type the {self.lst.cols[ix.column()].name[:1].lower()}{self.lst.cols[ix.column()].name[1:]}"
            return v
        if role == Qt.ToolTipRole:
            return v or None
        if role == Qt.ForegroundRole and ((adding and not v) or self.lst.cols[ix.column()].kind == "fixed"):
            return QColor(D.tokens()["muted"])
        if role == Qt.BackgroundRole and adding:
            return QColor(D.tokens()["accent_tint"])
        return None

    def flags(self, ix):
        f = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if ix.isValid() and not self.held and self.lst.cols[ix.column()].kind != "fixed":
            f |= Qt.ItemIsEditable
        return f

    def setData(self, ix, value, role=Qt.EditRole):
        if role != Qt.EditRole or not ix.isValid():
            return False
        return self.page.typed(ix.row(), ix.column(), str(value))

    def put(self, n, row):
        """The row at n is now this one, where it is; the next reading puts it in its place."""
        self.rows[self.shown[n - (self.new is not None)]] = row
        self.dataChanged.emit(self.index(n, 0), self.index(n, self.columnCount() - 1))

    def take_new(self, row):
        self.new = None
        self.rows.append(row)
        self.shown.insert(0, len(self.rows) - 1)
        self.dataChanged.emit(self.index(0, 0), self.index(0, self.columnCount() - 1))


class Cells(QStyledItemDelegate):
    """A drop-down for a cell with choices; a plain box for the rest."""

    def createEditor(self, parent, option, ix):
        c = ix.model().lst.cols[ix.column()]
        if c.kind != "choice":
            return super().createEditor(parent, option, ix)
        b = QComboBox(parent)
        b.addItems(list(c.choices))
        b.activated.connect(lambda _i, b=b: (self.commitData.emit(b), self.closeEditor.emit(b)))
        return b

    def setEditorData(self, b, ix):
        if isinstance(b, QComboBox):
            b.setCurrentText(ix.data(Qt.EditRole))
        else:
            super().setEditorData(b, ix)

    def setModelData(self, b, model, ix):
        model.setData(ix, b.currentText() if isinstance(b, QComboBox) else b.text(), Qt.EditRole)


class WordsPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.all = WL.lists(host.config_dir)
        self.by = {x.key: x for x in self.all}
        self.lst = self.all[0]
        self.hist = WL.History()
        self.seen = None                                   # the file's stamp and why it is held, when last read
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); h.setSpacing(D.SPACE["l"])
        h.addWidget(self._left()); h.addWidget(self._right(), 1)
        self.look_timer = QTimer(self, interval=LOOK_MS, timeout=lambda: self.poll())
        self.share_timer = QTimer(self, interval=SHARE_MS, timeout=lambda: self.share())
        self.share_timer.setSingleShot(True)
        k = QShortcut(QKeySequence.Undo, self, lambda: self.undo()); k.setContext(Qt.WidgetWithChildrenShortcut)
        self.show_list()

    # ------------------------------------------------------------------ laid out
    def _left(self):
        c = D.Card(); c.setFixedWidth(270)
        t = self.lists = QTreeWidget(); t.setColumnCount(2); t.setHeaderHidden(True); t.setRootIsDecorated(False); t.setIndentation(8)
        t.setItemsExpandable(False); t.setExpandsOnDoubleClick(False); t.setFrameShape(QTreeWidget.NoFrame)
        t.setAccessibleName("Lists")
        D.themed(t, lambda k: "QTreeWidget{border:none;background:transparent} QTreeWidget::item{padding:8px 4px}")
        t.header().setStretchLastSection(False)
        t.header().setSectionResizeMode(0, QHeaderView.Stretch); t.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.items, heads = {}, {}
        for x in self.all:
            g = heads.get(x.group)
            if g is None:
                g = heads[x.group] = QTreeWidgetItem(t, [x.group, ""]); g.setFlags(Qt.ItemIsEnabled)
                f = g.font(0); f.setBold(True); g.setFont(0, f)
            it = self.items[x.key] = QTreeWidgetItem(g, [x.title, ""])
            it.setTextAlignment(1, int(Qt.AlignRight | Qt.AlignVCenter)); it.setData(0, Qt.UserRole, x.key)
        t.expandAll()
        t.currentItemChanged.connect(lambda it, _was: it is not None and it.data(0, Qt.UserRole) and self.open_list(it.data(0, Qt.UserRole)))
        c.body.addWidget(t, 1)
        return c

    def _right(self):
        c = self.card = D.Card("Words and Terms")
        head = c.head.layout().itemAt(0).layout()
        D.themed(c.head, lambda t: f"QPushButton#wordSide{{border:1px solid {t['border_strong']};padding:4px 12px;background:{t['surface']};"
                                   f"color:{t['text']};border-radius:0;min-height:20px}}"
                                   f"QPushButton#wordSide:checked{{background:{t['accent_soft']};color:{t['accent']};font-weight:600}}")
        self.sides, self.side_group = [], QButtonGroup(self)
        side = QWidget(); sh = QHBoxLayout(side); sh.setContentsMargins(0, 0, 0, 0); sh.setSpacing(0)
        for i in range(2):                                 # Wall of Truth: Terms | Facts
            b = QPushButton(""); b.setObjectName("wordSide"); b.setCheckable(True); self.side_group.addButton(b)
            b.clicked.connect(lambda _c=False, i=i: self.pick_part(self.lst.picks()[i][0]))
            sh.addWidget(b); self.sides.append(b)
        self.pick_box = QComboBox(); self.pick_box.setMinimumWidth(200); self.pick_box.setAccessibleName("Dictionary")
        self.pick_box.currentIndexChanged.connect(lambda _i: self.pick_part(self.pick_box.currentData()))
        head.addWidget(side, 0, Qt.AlignTop); head.addWidget(self.pick_box, 0, Qt.AlignTop)
        self.read_by = c.add(D.label("", "muted"))
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); c.body.addLayout(row)
        self.find = QLineEdit(); self.find.setPlaceholderText("Search this list..."); self.find.setClearButtonEnabled(True)
        self.find.setMinimumWidth(180); self.find.textChanged.connect(lambda t: self.search(t))
        row.addWidget(self.find, 1)
        b = self.bar = CommandBar()
        self.b_add = b.add("Add", lambda: self.add()); self.b_add.setProperty("kind", "primary"); b.main = self.b_add
        self.b_remove = b.add("Remove", lambda: self.remove(), "Take the selected rows off the list")
        self.b_undo = b.add("Undo", lambda: self.undo())
        self.b_excel = b.add("Open in Excel", lambda: self.open_excel())
        row.addWidget(b)
        self.said = c.add(D.label("", None)); self.said.setVisible(False)
        D.themed(self.said, lambda t: f"QLabel{{color:{t['crit']}}}")
        self.kept = c.add(D.label("", "muted"))
        self.model = Rows(self)
        t = self.table = QTableView(); t.setModel(self.model); t.setItemDelegate(Cells(t))
        t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setSelectionMode(QAbstractItemView.ExtendedSelection)
        t.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed | QAbstractItemView.AnyKeyPressed
                          | QAbstractItemView.SelectedClicked)
        t.verticalHeader().setVisible(False); t.verticalHeader().setDefaultSectionSize(30); t.setWordWrap(False)
        t.horizontalHeader().setStretchLastSection(True); t.horizontalHeader().setHighlightSections(False)
        t.selectionModel().selectionChanged.connect(lambda *_a: self.buttons())
        k = QShortcut(QKeySequence(Qt.Key_Delete), t, lambda: self.remove()); k.setContext(Qt.WidgetShortcut)
        c.body.addWidget(t, 1)
        return c

    def std_actions(self):
        """The bar on top says how many cells of the Phrases tab could not be used; the lists open in Excel from here."""
        return {"tabs": ("Phrases",), "excel": False} if self.lst.key == "banned" else {}

    # ------------------------------------------------------------------ what is in view
    def refresh(self):
        """The page is opened: every count, and the list in view read again."""
        for x in self.all:
            self.count(x)
        self.show_list(keep=True)

    def count(self, x):
        try:
            self.items[x.key].setText(1, f"{x.count():,}")
        except Exception:  # noqa: BLE001  a list that cannot be read shows no count
            diag.swallowed()
            self.items[x.key].setText(1, "")

    def open_list(self, key):
        """The list with this key in the table. Returns it."""
        x = self.by.get(key)
        if x is None:
            return None
        if self.lists.currentItem() is not self.items[key]:
            self.lists.setCurrentItem(self.items[key])     # comes back here by currentItemChanged
        if x is not self.lst:
            self.lst = x
            self.show_list()
        return x

    def show_list(self, keep=False):
        """The list in view, from its first row (keep: with the search and the selection as they are)."""
        x = self.lst
        self.close_editor()
        if not keep:
            self.find.clear()
        self.tell("")
        self.lists.blockSignals(True); self.lists.setCurrentItem(self.items[x.key]); self.lists.blockSignals(False)
        picks = x.picks()
        chooser = x.key == "dictionaries"
        for i, b in enumerate(self.sides):
            b.setVisible(bool(picks) and not chooser)
            if picks and not chooser:
                b.setText(picks[i][1]); b.setChecked(picks[i][0] == x.pick)
        self.pick_box.blockSignals(True); self.pick_box.clear()
        for k, name in (picks if chooser else ()):
            self.pick_box.addItem(name, k)
        if chooser and picks:
            self.pick_box.setCurrentIndex(max(0, self.pick_box.findData(x.pick)))
        self.pick_box.blockSignals(False); self.pick_box.setVisible(chooser and bool(picks))
        self.card.title.setText(x.title)
        self.read_by.setText(f"Read by: {x.readers}")
        self.more_menu()
        self.read_again(keep)
        for i, c in enumerate(x.cols):
            self.table.setColumnWidth(i, c.width)
        if not keep:
            self.table.scrollToTop()
        try:
            if self.host.std_bar.page is self:             # its line on refused cells is for the Phrases tab only
                self.host.std_bar.show_for("refs")
        except AttributeError:
            pass                                           # the window is still being made

    def read_again(self, keep=True):
        """The rows from the file as it is now."""
        x, picked = self.lst, self.selected() if keep else []
        try:
            rows, held = x.rows(), x.held()
        except Exception:  # noqa: BLE001
            diag.swallowed()
            rows, held = [], f"{x.title} could not be read."
        self.seen = (x.stamp(), held)
        self.model.load(x, rows, held, self.find.text())
        if picked:
            want = {r.raw if r.raw is not None else tuple(r.vals) for r in picked}
            sm = self.table.selectionModel()
            for n in range(self.model.rowCount()):
                r = self.model.row_at(n)
                if (r.raw if r.raw is not None else tuple(r.vals)) in want:
                    sm.select(self.model.index(n, 0), sm.SelectionFlag.Select | sm.SelectionFlag.Rows)
        self.line(); self.buttons()

    def line(self):
        """How many rows, and where they are kept or why they cannot be changed now."""
        x, m = self.lst, self.model
        n = len(m.rows)
        many = f"{len(m.shown):,} of {n:,} {x.unit[n != 1]}" if self.find.text().strip() else f"{n:,} {x.unit[n != 1]}"
        none = x.key == "dictionaries" and not x.pick
        self.kept.setText(x.NONE if none else f"{many}. {m.held or x.where()}")

    def buttons(self):
        x, m = self.lst, self.model
        free = not m.held
        self.b_add.setEnabled(free and not (x.key == "dictionaries" and not x.pick))
        self.b_add.setToolTip(m.held or f"A new row: {x.cols[0].name.lower()} first")
        self.b_remove.setEnabled(free and self.table.selectionModel().hasSelection())
        last = self.hist.last()
        self.b_undo.setEnabled(bool(last))
        self.b_undo.setToolTip(f"Takes back: {last[1]}, in {last[0].title}" if last else "Nothing changed here yet")
        word = x.key == "dictionaries"
        self.b_excel.setEnabled(not word)
        self.b_excel.setToolTip("A dictionary is a Word file, not a workbook. More > Export for Word makes it." if word else
                                f"Opens {os.path.basename(x.books()[0])}")
        for a, need in self.needs:
            a.setEnabled((free or need == "read") and (need != "pick" or bool(x.pick)) and (need != "effort" or (bool(x.pick) and self.host.ws is not None)))

    def tell(self, words):
        """A change that was not made, and why; gone with the next one that is."""
        self.said.setText(words); self.said.setVisible(bool(words))

    def selected(self):
        got = [self.model.row_at(i.row()) for i in self.table.selectionModel().selectedRows()]
        return [r for r in got if r is not None]

    def search(self, words):
        self.close_editor(); self.model.drop_new()
        self.model.search(words)
        self.line(); self.buttons()

    def pick_part(self, part):
        """Terms or Facts; a dictionary."""
        if part and part != self.lst.pick:
            self.lst.pick = part
            self.show_list()

    def close_editor(self):
        """The cell being typed in is left as it was."""
        w = self.table.indexWidget(self.table.currentIndex()) if self.table.currentIndex().isValid() else None
        if w is None and self.table.state() == QAbstractItemView.State.EditingState:
            w = self.table.viewport().focusWidget()
        if w is not None:
            self.table.closeEditor(w, QStyledItemDelegate.EndEditHint.RevertModelCache)
        self.table.setState(QAbstractItemView.State.NoState)

    def busy(self):
        return self.model.new is not None or self.table.state() == QAbstractItemView.State.EditingState

    # ------------------------------------------------------------------ kept current while it shows
    def showEvent(self, ev):
        super().showEvent(ev)
        self.look_timer.start()

    def hideEvent(self, ev):
        super().hideEvent(ev)
        self.look_timer.stop()
        self.close_editor(); self.model.drop_new()
        if self.share_timer.isActive():
            self.share()

    def poll(self):
        """The file changed, or Excel took or let go of it: read again, unless a cell is being typed in."""
        if self.busy():
            return False
        x = self.lst
        now = (x.stamp(), x.held())
        if now == self.seen:
            return False
        files = self.seen is not None and now[0] != self.seen[0]
        if files and not now[1] and x.key == "banned":
            self.read_phrases()
        self.read_again(); self.count(x)
        if files and x.shared_by_version:
            self.share_timer.start()
        return True

    def read_phrases(self):
        """The Phrases tab was changed in Excel: the standards workbook is read, as the two-minute check does."""
        import effortset as ES
        import teamlib as T
        with ES.as_global():
            T.tick(self.host.config_dir)

    def share(self):
        self.share_timer.stop()
        return __import__("skqt.globalview", fromlist=["x"]).share_now(self.host)

    # ------------------------------------------------------------------ the changes
    def do(self, words, fn):
        """One change: made, kept for Undo, counted and shared. Returns (True, what fn returned) or (False, None), said."""
        x = self.lst
        try:
            got = self.hist.run(x, words, fn)
        except WL.WordsError as e:
            self.tell(str(e)); self.buttons()
            return False, None
        self.after(x)
        return True, got

    def after(self, x):
        self.tell("")
        self.seen = (x.stamp(), self.model.held)
        self.count(x)
        if x.shared_by_version:
            self.share_timer.start()
        self.line(); self.buttons()

    def typed(self, n, col, text):
        """What was typed in a cell. A row being added is written once it has every cell its list needs."""
        m, x = self.model, self.lst
        if m.new is not None and n == 0:
            m.new[col] = " ".join(text.split())
            m.dataChanged.emit(m.index(0, col), m.index(0, col))
            if any(c.need and not v for c, v in zip(x.cols, m.new)):
                return True
            ok, row = self.do(f"{m.new[0]} added", lambda: x.add(list(m.new)))
            if ok:
                diag.activity("words_row_added")
                many = len(m.new[0].split()) > 1 and x.key == "dictionaries"
                m.take_new(row)
                self.line()
                if many or x.key == "dictionaries":        # several words typed at once: all of them, in their place
                    self.read_again()
            return ok
        r = m.row_at(n)
        if r is None or " ".join(text.split()) == r.vals[col]:
            return False
        ok, row = self.do(f"{r.vals[0]} changed", lambda: x.change(r, col, text))
        if ok:
            diag.activity("words_cell_changed")
            m.put(n, row)
        elif "somewhere else" in self.said.text():
            QTimer.singleShot(0, lambda: self.reload_said())
        return ok

    def reload_said(self):
        said = self.said.text()
        self.read_again(); self.tell(said)

    def add(self):
        """An empty row at the top, its first cell ready to type in."""
        if not self.b_add.isEnabled():
            return
        self.close_editor()
        if self.find.text():
            self.find.clear()
        self.tell("")
        self.model.start_new()
        self.table.scrollToTop(); self.table.setCurrentIndex(self.model.index(0, 0)); self.table.setFocus()
        self.table.edit(self.model.index(0, 0))
        self.buttons()

    def remove(self):
        """The selected rows off the list. Undo brings them back, so nothing is asked."""
        if not self.b_remove.isEnabled():
            return 0
        rows = self.selected()
        self.close_editor(); self.model.drop_new()
        if not rows:
            self.buttons()
            return 0
        x = self.lst
        ok, n = self.do(f"{rows[0].vals[0]} removed" if len(rows) == 1 else f"{len(rows)} {x.unit[1]} removed", lambda: x.remove(rows))
        said = self.said.text()
        self.table.clearSelection()
        self.read_again(); self.tell(said)
        if ok:
            diag.activity("words_rows_removed", n=n)
            self.host.status(f"{n} {x.unit[n != 1]} removed from {x.title}. Undo brings {'it' if n == 1 else 'them'} back.")
        return n or 0

    def undo(self):
        """Takes back the last change made on this page, on whichever list, and shows that list."""
        if not self.b_undo.isEnabled():
            return False
        self.close_editor(); self.model.drop_new()
        x = self.hist.last()[0]
        try:
            _x, words = self.hist.undo()
        except WL.WordsError as e:
            self.open_list(x.key); self.reload_said(); self.tell(str(e)); self.buttons()
            return False
        diag.activity("words_undone")
        self.lst = x
        self.show_list()
        self.after(x)
        self.host.status(f"Taken back: {words}, in {x.title}.")
        return True

    def open_excel(self):
        """The file the list is kept in, made first when there is none. Returns its path."""
        x = self.lst
        try:
            p = x.make()
        except (WL.WordsError, OSError) as e:
            self.tell(str(e))
            return ""
        if not os.path.isfile(p):
            self.tell(f"{os.path.basename(p)} is not written yet. Try again in a moment.")
            return ""
        diag.activity("words_open_in_excel")
        self.host.status(f"Opened {os.path.basename(p)}. What you save there shows here once Excel closes it.")
        return __import__("skqt.teamlibview", fromlist=["x"])._open(p)

    # ------------------------------------------------------------------ More, where a list has more
    def more_menu(self):
        b, x = self.bar, self.lst
        b.more_menu.clear(); self.needs = []
        rows = ()
        if x.key == "database":
            rows = (("Load a Database...", self.load_db, "file", "A CSV or Excel file. What you added here stays."),
                    ("Save a Copy As...", self.save_db_as, "read", "The whole database as a file, where you say"),
                    ("Units...", self.units, "read", "The units of measurement in the database"))
        elif x.key == "dictionaries":
            rows = (("New Dictionary...", self.new_dict, "file", ""), ("Rename...", self.rename_dict, "pick", ""),
                    ("Remove Dictionary...", self.remove_dict, "pick", "The dictionary and its words. Undo brings it back."),
                    ("Import a .dic...", self.import_dic, "file", "Add the words of a Word custom dictionary"),
                    ("Export for Word...", self.export, "pick", "A .dic named with the date. In Word: File > Options > Proofing > Custom Dictionaries. "
                     "A dated copy is kept in your data folder."),
                    ("Add the Effort's Acronyms", self.add_effort, "effort", "The open effort's approved acronyms"))
        for text, fn, need, tip in rows:
            self.needs.append((b.more(text, lambda fn=fn: fn(), tip), need))
        b.b_more.setVisible(bool(rows))
        self.with_effort = None
        if x.key == "dictionaries":
            self.with_effort = b.more("Effort's Name in the File Name", lambda _on: None, "Export for Word names the file with the dictionary, the effort and the date", True)
            self.needs.append((self.with_effort, "effort"))

    def load_db(self, path=None):
        """More > Load a Database...: Settings' loader, one change that Undo can take back."""
        ok, info = self.do("Database loaded", lambda: self.host.settings_page.load_master(path))
        self.read_again()
        return info if ok else None

    def units(self):
        got = self.do("Units changed", lambda: self.host.settings_page.units())[1]
        self.read_again()
        return got

    def save_db_as(self, path=None):
        """4.168.3: the database, with every term added here, saved as a CSV where he says. Returns the file."""
        import acrdb
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Save a copy of the Acronym Database", "Acronym Database.csv", "CSV (*.csv)")
            if not path:
                return None
        try:
            got = acrdb.save_as(path)
        except ValueError:
            self.tell("That file is the Acronym Database itself. Pick another name or folder for the copy.")
            return None
        except OSError:
            self.tell(f"{os.path.basename(path)} could not be written: it is open in another program, or the folder cannot be written to.")
            return None
        n = got["rows"]
        self.tell("")
        self.host.status(f"{n} term{_pl(n)} saved to {os.path.basename(got['path'])}, in {os.path.dirname(got['path'])}.")
        return got["path"]

    def _ask(self, title, label, text=""):
        from .symbols import ask_text
        got, ok = ask_text(self, title, label, text)
        return got if ok else None

    def new_dict(self, name=None):
        name = self._ask("New dictionary", "Its name (for example: Global Custom):") if name is None else name
        if name is None:
            return ""
        ok, did = self.do(f"{name} started", lambda: self.lst.new(name))
        if ok:
            diag.activity("dict_created"); self.show_list()
        return did or ""

    def rename_dict(self, name=None):
        old = self.pick_box.currentText()
        name = self._ask("Rename the dictionary", "Its new name:", old) if name is None else name
        if name is None:
            return False
        ok, _got = self.do(f"{old} renamed", lambda: self.lst.rename(name))
        if ok:
            self.show_list(keep=True)
        return ok

    def remove_dict(self, sure=None):
        old, n = self.pick_box.currentText(), len(self.model.rows)
        if sure is None:
            sure = QMessageBox.question(self, "Remove the dictionary", f"Remove {old} and its {n} word{_pl(n)}? Files already "
                                        "exported stay where they are.") == QMessageBox.Yes
        if not sure:
            return False
        ok, _got = self.do(f"{old} removed", lambda: self.lst.drop())
        if ok:
            diag.activity("dict_removed"); self.show_list()
        return ok

    def import_dic(self, path=None):
        import customdict as CD
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "A Word custom dictionary", os.path.expanduser("~"), "Word dictionary (*.dic);;Text (*.txt)")
            if not path:
                return 0
        try:
            words = CD.read_dic(path)
        except OSError:
            self.tell("That file could not be read.")
            return 0
        name = os.path.basename(path)
        if not self.lst.pick:                              # none yet: the file's own name starts one
            self.new_dict(os.path.splitext(name)[0] or "Imported")
        ok, n = self.do(f"Words of {name} added", lambda: self.lst.fill(words))
        if ok:
            diag.activity("dict_imported", n=n)
            self.read_again()
            self.host.toast(f"{n} new word{_pl(n)} from {name} ({len(words)} in the file)")
        return n or 0

    def add_effort(self):
        import customdict as CD
        if self.host.ws is None:
            return 0
        eff = self.host.record_page.effort_list()
        words = CD.from_effort(eff) if eff is not None else []
        ok, n = self.do(f"{self.host.effort_name}'s acronyms added", lambda: self.lst.fill(words))
        if ok:
            diag.activity("dict_from_effort", n=n)
            self.read_again()
            self.host.toast(f"{n} new word{_pl(n)} from {self.host.effort_name}'s approved acronyms" if words else
                            f"{self.host.effort_name} has no approved acronyms yet")
        return n or 0

    def export(self, path=None):
        """Export for Word...: the .dic where he says; a dated copy is kept in the data folder."""
        import app_gui
        import customdict as CD
        x, st = self.lst, CD.Store(self.host.config_dir)
        if path is None:
            effort = self.host.effort_name if self.with_effort is not None and self.with_effort.isChecked() and self.host.ws is not None else ""
            start = os.path.join(os.path.expanduser("~"), "Documents", st.export_name(x.pick, effort))
            path, _ = QFileDialog.getSaveFileName(self, "Export for Word", start, "Word dictionary (*.dic)")
            if not path:
                return ""
        try:
            n = self.hist.aside(x, lambda: st.export(x.pick, path, app_gui.DATA_DIR))
        except OSError:
            self.tell(f"{os.path.basename(path)} could not be written: it is open in another program, or the folder cannot be written to.")
            return ""
        diag.activity("dict_exported", n=n)
        self.after(x)
        self.host.toast(f"{self.pick_box.currentText()}: {n} word{_pl(n)} in {os.path.basename(path)}")
        return path
