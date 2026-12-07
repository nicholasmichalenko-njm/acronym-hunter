"""Lists... (4.152.0, LT1): the effort's lists by type, on The list's More and in Export the list.... A starting choice
(one list, two, four, as last set), then each list's name and the types it holds, ticked. Saved only when every type is
in a list (acrtypelists.problem says what is missing). Plain Qt; no AI."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

import acrtypelists as AL
import diag
from . import design as D


def summary(ws):
    """One line: the lists the effort sends out."""
    xs = AL.lists(ws)
    return "Sent out as " + ("one list: " if len(xs) == 1 else f"{len(xs)} lists: ") + "; ".join(
        f"{x['name']} ({', '.join(x['types'])})" if len(xs) > 1 else x["name"] for x in xs) + "."


def window(page, run=True):
    """Returns the dialog (tests drive it: dlg.use(key), dlg.table, dlg.save())."""
    ws = page.host.ws if getattr(page, "host", None) is not None else None
    dlg = QDialog(page); dlg.setWindowTitle("Lists"); dlg.resize(620, 360)
    v = QVBoxLayout(dlg)
    v.addWidget(D.label("How this effort's terms are sent out. Each list is exported on its own, A to Z. A term's Type "
                        "decides its list; changing the lists changes no term.", "muted"))
    top = QHBoxLayout(); v.addLayout(top)
    top.addWidget(D.label("Start from", "label", wrap=False))
    dlg.start = QComboBox()
    for k, text in AL.presets():
        dlg.start.addItem(text, k)
    top.addWidget(dlg.start); top.addStretch(1)
    dlg.table = QTableWidget(0, 1 + len(AL.TYPES))
    dlg.table.setHorizontalHeaderLabels(["List"] + list(AL.TYPES))
    dlg.table.verticalHeader().setVisible(False)
    dlg.table.horizontalHeader().setStretchLastSection(False)
    dlg.table.setColumnWidth(0, 260)
    v.addWidget(dlg.table, 1)
    row = QHBoxLayout(); v.addLayout(row)
    dlg.why = D.label("", "muted"); row.addWidget(dlg.why, 1)

    def fill(xs):
        t = dlg.table
        t.setRowCount(len(xs))
        for i, x in enumerate(xs):
            t.setItem(i, 0, QTableWidgetItem(x["name"]))
            for c, ty in enumerate(AL.TYPES, 1):
                it = QTableWidgetItem("")
                it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                it.setCheckState(Qt.Checked if ty in x["types"] else Qt.Unchecked)
                t.setItem(i, c, it)
        dlg.why.setText(AL.problem(xs))

    def read():
        t = dlg.table
        return [{"name": (t.item(i, 0).text() if t.item(i, 0) else ""),
                 "types": [ty for c, ty in enumerate(AL.TYPES, 1) if t.item(i, c) and t.item(i, c).checkState() == Qt.Checked]}
                for i in range(t.rowCount())]

    def use(key):
        fill(AL.preset(key))
    dlg.use = use
    dlg.read = read
    dlg.start.activated.connect(lambda _i: use(dlg.start.currentData()))
    dlg.table.itemChanged.connect(lambda _it: dlg.why.setText(AL.problem(read())))

    def add():
        xs = read() + [{"name": f"List {dlg.table.rowCount() + 1}", "types": []}]
        fill(xs)

    def remove():
        r = dlg.table.currentRow()
        xs = read()
        if 0 <= r < len(xs) and len(xs) > 1:
            del xs[r]
            fill(xs)
    row.addWidget(D.button("Add a list", "ghost", add))
    row.addWidget(D.button("Remove the list", "ghost", remove))

    def save():
        ok, why = AL.set_lists(ws, read())
        if not ok:
            dlg.why.setText(why)
            return False
        diag.activity("acronym_lists_set", n=len(read()))
        dlg.accept()
        if hasattr(page, "host"):
            page.host.toast(summary(ws))
        return True
    dlg.save = save
    bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
    bb.accepted.connect(save); bb.rejected.connect(dlg.reject)
    v.addWidget(bb)
    fill(AL.lists(ws))
    if run:
        dlg.exec()
    return dlg
