"""Settings > Keyboard shortcuts (4.133.0; steps H1 and H2 of claude/stationkeeper-hotkeys-direction.md). One list of
the keys: what each does, where, its key. Select a row and press Set key... (then the key), or Clear key; Back to the
starting keys. A key already used where this one acts is named first: Use it here instead, or Cancel. Kept on this PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout, QKeySequenceEdit, QLineEdit,
                               QMessageBox, QTableWidget, QTableWidgetItem, QVBoxLayout)
import diag
import keys as K
from . import design as D

NAME_ROLE = Qt.UserRole


class KeysCard(D.Card):
    def __init__(self, host):
        super().__init__("Keyboard shortcuts", "Give a key to what you use most. Kept on this PC only. Nothing has a letter "
                         "until you give it one.",
                         actions=[D.button("Set key...", "primary", lambda: self.set_key()),
                                  D.button("Clear key", None, lambda: self.clear_key()),
                                  D.button("Back to the starting keys", None, lambda: self.reset())])
        self.host = host
        self.find = QLineEdit(); self.find.setPlaceholderText("Find"); self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(lambda _t: self.fill())
        self.add(self.find)
        self.t = QTableWidget(0, 3); self.t.setHorizontalHeaderLabels(["What it does", "Where", "Key"])
        self.t.verticalHeader().setVisible(False); self.t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows); self.t.setSelectionMode(QAbstractItemView.SingleSelection)
        self.t.setMinimumHeight(320); self.t.horizontalHeader().setStretchLastSection(False)
        self.t.setColumnWidth(0, 460); self.t.setColumnWidth(1, 120); self.t.setColumnWidth(2, 140)
        self.t.doubleClicked.connect(lambda _i: self.set_key())
        self.add(self.t)
        self.note = self.add(D.label("Greyed rows stay as Windows has them and cannot be set.", "muted"))
        self.fill()

    def fill(self):
        want = self.find.text().strip().casefold()
        rows = [(n, w, t, k or "(none)", True) for n, w, t, k, _c in K.rows()] + \
               [(None, w, t, k, False) for w, k, t in K.FIXED]
        rows = [r for r in rows if not want or want in " ".join(str(x) for x in r[1:4]).casefold()]
        self.t.setRowCount(len(rows))
        for i, (n, w, t, k, can) in enumerate(rows):
            for c, val in enumerate((t, w, k)):
                it = QTableWidgetItem(val)
                it.setData(NAME_ROLE, n)
                if not can:
                    it.setFlags(it.flags() & ~Qt.ItemIsSelectable & ~Qt.ItemIsEnabled)
                self.t.setItem(i, c, it)
        return len(rows)

    def picked(self):
        r = self.t.currentRow()
        it = self.t.item(r, 0) if r >= 0 else None
        return it.data(NAME_ROLE) if it is not None else None

    def select(self, name):
        for r in range(self.t.rowCount()):
            if self.t.item(r, 0).data(NAME_ROLE) == name:
                self.t.selectRow(r); self.t.setCurrentCell(r, 0)
                return r
        return -1

    def set_key(self, seq=None, move=None):
        """seq, move (tests): the key, and the answer to a clash (True: use it here instead; False: cancel)."""
        name = self.picked()
        if not name:
            self.host.status("Select a row first. Greyed rows cannot be set.")
            return None
        if seq is None:
            d = QDialog(self); d.setWindowTitle("Set key")
            v = QVBoxLayout(d)
            v.addWidget(D.label(f"Press the key for: {K.KEYS[name][1]}", None))
            ed = QKeySequenceEdit(); ed.setMaximumSequenceLength(1) if hasattr(ed, "setMaximumSequenceLength") else None
            v.addWidget(ed)
            bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.accepted.connect(d.accept); bb.rejected.connect(d.reject)
            v.addWidget(bb)
            if d.exec() != QDialog.Accepted:
                return None
            seq = ed.keySequence().toString()
        st, other = K.set_key(name, seq)
        if st == "clash":
            where = K.KEYS[other][0]
            q = f"{seq} is {K.KEYS[other][1]}" + ("" if where == K.EVERYWHERE else f" on {where}") + "."
            if move is None:
                b = QMessageBox.question(self, "That key is taken", q + "\n\nUse it here instead? The other is left with no key.",
                                         QMessageBox.Yes | QMessageBox.Cancel)
                move = b == QMessageBox.Yes
            if not move:
                self.host.status(q + " Nothing changed.")
                return "kept"
            st, other = K.set_key(name, seq, move=True)
        if st == "no":
            self.host.status(other)
            return "no"
        diag.activity("key_set")
        self.fill(); self.select(name)
        self.host.toast(f"{seq}: {K.KEYS[name][1]}")
        return st

    def clear_key(self):
        name = self.picked()
        if not name:
            self.host.status("Select a row first. Greyed rows cannot be set.")
            return False
        K.clear(name)
        self.fill(); self.select(name)
        return True

    def reset(self):
        K.reset()
        self.fill()
        self.host.status("Every key is back to the one it started with.")
        return True


def card(host):
    K.load(host.config_dir)
    return KeysCard(host)


def open_section(host):
    """The Help card's Keyboard shortcuts: this section of Settings."""
    host.go("settings")
    sp = host.settings_page
    return sp.section("Keyboard shortcuts")
