"""Coverage > New Version (4.370.0, open item 302, MO-2): the matrix as it will be, every row as it was and the ones added
marked New where they belong, and one button that makes the file: a copy in the effort's Matrix Versions folder. The
matrix it came from is never written. overnew holds the rules."""
import html
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QTableView, QVBoxLayout, QWidget

import diag
import overnew as ON
from counted import s as _pl
from . import design as D, offthread
from .overpage import RowLines


class NewView(QWidget):
    def __init__(self, over):
        super().__init__()
        self.o, self._made = over, {}
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        h = QHBoxLayout(); v.addLayout(h)
        self.line = QLabel(); self.line.setWordWrap(True); self.line.setTextFormat(Qt.RichText)
        self.line.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.line.linkActivated.connect(lambda _h: self.open())
        h.addWidget(self.line, 1)
        self.b_make = D.button("Make the New Version", "primary", lambda: self.make(), "A copy with the new rows, in the effort's Matrix Versions folder. The original stays as it is")
        h.addWidget(self.b_make)
        self.lines = NewLines(self)
        self.grid = QTableView(); self.grid.setModel(self.lines); self.grid.setAccessibleName("The matrix as it will be")
        self.grid.setSelectionBehavior(QAbstractItemView.SelectRows); self.grid.setWordWrap(True); self.grid.verticalHeader().setVisible(False)
        self.grid.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.grid.verticalHeader().setDefaultSectionSize(self.grid.fontMetrics().lineSpacing() * 3 + 6)
        self.grid.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        for c, n in ((0, 70), (1, 110), (3, 130), (4, 70)):
            self.grid.setColumnWidth(c, n)
        v.addWidget(self.grid, 1)

    def _which(self):
        src = self.o.src
        return getattr(self.o.host, "effort_path", ""), src["kind"], src.get("path", "")

    @property
    def made(self):
        """The file made last from the matrix shown (4.372.0, D96: another matrix picked still named the one before)."""
        return self._made.get(self._which(), "")

    def fill(self):
        over = self.o.over
        rows = ON.order(over)
        out = []
        for k, x in rows:
            out.append({"n": "", "new": True, "cells": ("", x["section"], x["full"], "", ON.MARK)} if k == "new" else
                       {"n": x["n"], "new": False, "cells": (str(x["n"]), x.get("ref", ""), x["text"], x.get("owner", ""), "")})
        self.lines.fill(out)
        n = sum(x["new"] for x in out)
        self.b_make.setEnabled(bool(n))
        said = f"The {len(over.rows):,} row{_pl(len(over.rows))} as {_pl(len(over.rows), 'they were', 'it was')}, and {n:,} new." if n else \
            "Nothing added yet. On the Solicitation, pick a requirement that is Not Found, then Add to the New Version."
        if self.made and os.path.isfile(self.made):
            said += f" Made: {html.escape(os.path.basename(self.made))}. <a href='open'>Open It</a>"
        self.line.setText(said)
        first = next((i for i, x in enumerate(out) if x["new"]), None)
        if first is not None:
            self.grid.scrollTo(self.lines.index(first, 0), QAbstractItemView.PositionAtCenter)
        return n

    def make(self, folder=None):
        """The file. Returns its path."""
        import effortfolders as EF
        import filecheck
        import matrixdesign as MD
        o, host = self.o, self.o.host
        own = o.src["kind"] == "own"
        folder = folder or os.path.join(EF.root(host.effort_path), "Matrix Versions")
        try:
            os.makedirs(folder, exist_ok=True)
            out = ON.name_for(f"{MD.safe_name(host.effort_name)} Matrix.xlsx" if own else o.src["path"], folder)
            if own:
                n = offthread.run(host, "Making the new version", os.path.basename(out), lambda: ON.write_own(o.over, host.review.M, out, host.effort_name))
            else:
                n = offthread.run(host, "Making the new version", os.path.basename(out),
                                  lambda: ON.write(o.over, o.src["book"], o.src["sheet"], o.src["roles"], out))
        except Exception as e:  # noqa: BLE001  open in Excel, a full disk, or a file it cannot copy: said, and nothing is left behind
            diag.swallowed()
            why = "the folder cannot be written to right now" if isinstance(e, PermissionError) else filecheck.unread(o.src.get("path", ""), e)
            host.status(f"The new version was not made: {why}")
            return None
        self._made[self._which()] = out
        diag.activity("matrix_over_new_version", n=n)
        host.toast(f"{os.path.basename(out)} made, with {n} new row{_pl(n)}")
        self.fill()
        return out

    def open(self):
        from .dochub import open_path
        return open_path(self, self.made)

class NewLines(RowLines):
    HEADS = ("Row", "Reference", "Requirement", "Owner", "New")

    def columnCount(self, parent=None):
        return 5

    def data(self, i, role=Qt.DisplayRole):
        x = self.lines[i.row()]
        if role in (Qt.DisplayRole, Qt.ToolTipRole):
            return x["cells"][i.column()]
        if role == Qt.BackgroundRole and x["new"]:
            return D.color("ok_soft")
        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignLeft | Qt.AlignTop)
        return None
