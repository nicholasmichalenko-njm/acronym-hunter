"""What the RFP Asks For (4.369.0, RP-2, open item 301; call c of the resume check's design: the app proposes, a person confirms):
what the customer's documents ask a resume to hold and the least they accept, each beside the heading it goes with. Everything can
be changed: untick, reword, put under another heading, add by hand. The rules that find them can miss items and the window says so.
resumeasks.py finds and keeps the list (No AI); nothing is saved until Save."""
from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout

import diag
import resumeasks as RA
from . import design as D, offthread

SAYS = "Found by rules in the customer documents. The app can miss items, so read the instructions too. Only the ticked ones are kept over the columns."
NONE = "No heading"


class AsksDialog(QDialog):
    def __init__(self, host, heads, asks, found, docs, parent=None):
        """asks: his list as kept; found: what the documents ask for now; docs: how many documents were read."""
        super().__init__(parent or host)
        self.host, self.heads, self.asks = host, heads, RA.merge(asks, found)
        self.setWindowTitle("What the RFP Asks For"); self.resize(860, 560)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["s"])
        v.addWidget(D.label(SAYS, "muted"))
        t = self.table = QTableWidget(0, 3); t.setAccessibleName("What the RFP asks a resume for"); v.addWidget(t, 1)
        t.setHorizontalHeaderLabels(["Asked for", "Heading", "Where it says so"]); t.verticalHeader().setVisible(False)
        t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setSelectionMode(QAbstractItemView.SingleSelection); t.setTabKeyNavigation(False)
        t.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        hh = t.horizontalHeader(); hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(0, QHeaderView.Stretch); t.setColumnWidth(1, 180); t.setColumnWidth(2, 210)
        self.text = D.label("", None); self.text.setTextFormat(Qt.PlainText); self.text.setMinimumHeight(48); self.text.setAlignment(Qt.AlignLeft | Qt.AlignTop); v.addWidget(self.text)
        r = QHBoxLayout(); v.addLayout(r)
        self.lab = D.label("Goes with the heading", "muted", wrap=False); r.addWidget(self.lab)
        self.head = QComboBox(); self.head.addItem(NONE, "")
        for h in heads:
            self.head.addItem(h["name"], h["id"])
        self.lab.setBuddy(self.head); self.head.setAccessibleName("The heading this goes with"); self.head.setMinimumWidth(220); r.addWidget(self.head)
        self.b_add = D.button("Add an Item", None, lambda: self.add(), "Something the RFP asks for that is not listed"); self.b_add.setAutoDefault(False)
        r.addStretch(1); r.addWidget(self.b_add)
        bb = QDialogButtonBox(); self.b_save = bb.addButton("Save", QDialogButtonBox.AcceptRole); bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); v.addWidget(bb)
        self.none = ("No customer document is on Documents yet. Add the solicitation there, or add the items by hand." if not docs
                     else "Nothing about resumes was found in the customer documents. Add the items by hand.")
        for a in self.asks:
            self._row(a)
        t.itemChanged.connect(self._changed); t.currentCellChanged.connect(lambda *_a: self._show()); self.head.activated.connect(lambda _i: self._put())
        if self.asks:
            t.setCurrentCell(next((i for i, a in enumerate(self.asks) if a["new"]), 0), 0)
        self._show()

    def _name(self, hid):
        return next((h["name"] for h in self.heads if h["id"] == hid), NONE)

    def _row(self, a):
        t = self.table; r = t.rowCount(); t.insertRow(r)
        it = QTableWidgetItem(a["words"]); it.setCheckState(Qt.Checked if a["on"] else Qt.Unchecked)
        it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable | Qt.ItemIsEditable); t.setItem(r, 0, it)
        for c, x in ((1, self._name(a["head"])), (2, ("New: " if a["new"] else "") + a["from"])):
            q = QTableWidgetItem(x); q.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable); q.setToolTip(x); t.setItem(r, c, q)
        return r

    def _changed(self, it):
        if it.column() or it.row() >= len(self.asks):
            return
        a, words = self.asks[it.row()], " ".join(it.text().split())
        a["on"] = it.checkState() == Qt.Checked
        if words:
            a["words"] = words
        if it.text() != a["words"]:                          # emptied: untick it instead, so it is not found again as new
            with QSignalBlocker(self.table):
                it.setText(a["words"])

    def now(self):
        r = self.table.currentRow()
        return self.asks[r] if 0 <= r < len(self.asks) else None

    def _show(self):
        a = self.now()
        self.head.setEnabled(a is not None)
        self.text.setText(self.none if not self.asks else "" if a is None else f"\u201c{a['text']}\u201d" if a["text"] else "Added by hand.")
        self.head.setCurrentIndex(max(0, self.head.findData(a["head"])) if a else 0)

    def _put(self):
        a = self.now()
        if a is not None:
            a["head"] = self.head.currentData()
            self.table.item(self.table.currentRow(), 1).setText(self._name(a["head"]))

    def add(self, words=None, head=""):
        self.asks.append(RA.made(words or "New item", head))
        with QSignalBlocker(self.table):
            r = self._row(self.asks[-1])
        self.table.setCurrentCell(r, 0); self._show()
        if words is None:
            self.table.editItem(self.table.item(r, 0))

    def kept(self):
        """The list to keep: one typed by hand and unticked is dropped; one found stays, unticked, so it is not new again."""
        return [dict(a, new=False) for a in self.asks if a["on"] or a["text"]]


def open_asks(page, run=True):
    """Reads what Documents already holds of the customer's documents and shows the window. Returns it."""
    ws, heads = page.host.ws, list(page.heads)

    def work():
        docs = RA.docs(ws)
        return len(docs), RA.propose(docs, heads)
    try:
        n, found = offthread.run(page.host, "Looking for What the RFP Asks For", "The customer documents. Nothing in them is changed.", work)
    except Exception:  # noqa: BLE001  the list can still be made by hand
        diag.swallowed(); n, found = 0, []
    d = AsksDialog(page.host, heads, page.store.asks, found, n, page)
    diag.activity("resume_asks_found", n=len(found))
    if run and d.exec() == QDialog.Accepted:
        page.keep_asks(d.kept())
    return d
