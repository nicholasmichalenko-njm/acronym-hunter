"""Matrix's Coverage view (2.60.0; 4.363.0, LU-4: once beside Shred's page): that every line of every RFP file was read and decided. Coverage per file (requirements,
context, the customer's, not used, assigned without a section) and the text check (every word of each file is in the
review), with any missing line added to the review in its place.
4.370.0 (open item 302): that is By File, the last of four views. The other three lay a matrix, ours or one made outside,
over the solicitation (skqt/overpage): On the Solicitation, Matrix Rows and New Version."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QHBoxLayout, QHeaderView, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
import diag
import compliance_read as CR
from . import design as D
from counted import s as _pl

COLS = [("file", "File"), ("total", "Pieces"), ("Keep", "Requirements"), ("Context", "Context"), ("Customer", "Customer's"),
        ("unused", "Ignored"), ("needs_home", "No section yet")]


VIEWS = (("doc", "On the Solicitation"), ("rows", "Matrix Rows"), ("new", "New Version"), ("file", "By File"))


class ProvePage(QWidget):
    turned = Signal()                                 # another view is shown (Matrix: which button is the orange one)

    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.results = []
        self.view = "file"
        out = QVBoxLayout(self)
        out.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        out.setSpacing(D.SPACE["s"])
        from .overpage import OverPage
        from .viewswitch import switch
        row = QHBoxLayout(); out.addLayout(row)
        self.views, seg = switch(self, VIEWS, self.view, self.show_view)
        row.addWidget(seg); row.addStretch(1)
        self.stack = QStackedWidget(); out.addWidget(self.stack, 1)
        self.over = OverPage(host); self.over.opened.connect(self._followed)
        by_file = QWidget(); self.stack.addWidget(by_file); self.stack.addWidget(self.over)
        v = QVBoxLayout(by_file); v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(D.SPACE["m"])
        top = QHBoxLayout(); top.setSpacing(D.SPACE["m"]); v.addLayout(top)
        self.pills = {}
        for key, text, tone in (("Keep", "requirements", "req"), ("Context", "context", "ctx"), ("unused", "not used", "head"),
                                ("needs_home", "without a section", "warn"), ("missing", "words not in the shred", "crit")):
            p = D.Pill(f"0 {text}", tone); p.base = text
            self.pills[key] = p
            top.addWidget(p)
        top.addStretch(1)
        cov = D.Card("Coverage", "Every piece of every file, by decision.")
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels([h for _k, h in COLS])
        D.head_like(self.table, range(1, len(COLS)), Qt.AlignCenter)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.cellDoubleClicked.connect(lambda r, _c: self.open_file(r))
        self.table.setToolTip("Double-click a file to open it in Shred")
        cov.add(self.table)
        v.addWidget(cov, 1)
        self.check_btn = D.button("Run the text check", None, self.run_check, "Compare each file word for word with the shred")
        self.add_btn = D.button("Add the missing lines", None, self.add_missing, "Each goes into the shred where it is in the document")
        self.add_btn.setEnabled(False)
        tc = D.Card("Text check", "Every word of each RFP file, read straight from the file, compared with the shred.",
                    actions=(self.add_btn, self.check_btn))
        self.check_line = D.label("Not run yet.", "muted")
        tc.add(self.check_line)
        self.missing = QTableWidget(0, 3)
        self.missing.setHorizontalHeaderLabels(["File", "Where", "Text not in the shred"])
        self.missing.verticalHeader().setVisible(False)
        self.missing.setEditTriggers(QTableWidget.NoEditTriggers)
        self.missing.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.missing.setMaximumHeight(220)
        tc.add(self.missing)
        v.addWidget(tc)

    # ------------------------------------------------------------ 4.370.0: the four views
    def show_view(self, key):
        self.view = key
        self.stack.setCurrentIndex(0 if key == "file" else 1)
        if key != "file":
            self.over.view = key
        self.refresh()
        self._followed()
        return key

    def _followed(self):
        """The view the page went to by itself (a row picked shows its places on the solicitation)."""
        if self.view != "file":
            self.view = self.over.view
        for k, b in self.views.items():
            b.setChecked(k == self.view)
        self.turned.emit()

    def lay_file(self, book, sheet, roles):
        """A matrix made outside, laid over the solicitation (Bring In a Matrix, and its end)."""
        self.view = self.over.view = "doc"
        self.stack.setCurrentIndex(1)
        got = self.over.lay_file(book, sheet, roles)
        self._followed()
        return got

    def main(self):
        """The orange button of the view shown (None: Matrix's own)."""
        return self.over.main() if self.view != "file" else None

    def refresh(self):
        if self.view != "file":
            self.over.refresh()
            return
        R = self.host.review
        self.stack.widget(0).setEnabled(R is not None)
        if R is None:
            self.table.setRowCount(0)
            return
        rows = R.M.coverage()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            row = dict(row, unused=row.get("", 0) + row.get("Drop", 0))
            for c, (k, _h) in enumerate(COLS):
                val = row.get(k, "")
                item = QTableWidgetItem(str(val) if (val or k == "file") else "")
                if c:
                    item.setTextAlignment(Qt.AlignCenter)
                if row["file"] == "Total":
                    f = item.font(); f.setBold(True); item.setFont(f)
                self.table.setItem(r, c, item)
        tot = dict(rows[-1]) if rows else {}
        tot["unused"] = tot.get("", 0) + tot.get("Drop", 0)
        for key, p in self.pills.items():
            n = sum(r["missing"] for r in self.results) if key == "missing" else tot.get(key, 0)
            base = p.base[:-1] if (n == 1 and p.base.endswith("requirements")) else p.base
            p.setText(f"{n} {base}")
            if key == "needs_home":
                p.set_tone("warn" if n else "ok")
            if key == "missing":
                p.set_tone("crit" if n else "ok")

    def open_file(self, r):
        """A file's row: that file in Shred."""
        f = self.table.item(r, 0).text() if self.table.item(r, 0) is not None else ""
        if f and f != "Total" and self.host.go("assign") is not False:
            self.host.assign_page.files.setCurrentText(f)
        return f

    def run_check(self):
        R = self.host.review
        if R is None:
            return []
        self.results = CR.text_check(R.M)
        diag.activity("compliance_text_check", files=len(self.results), n=sum(r["missing"] for r in self.results))
        self.check_line.setText(CR.text_check_line(self.results) + ("" if not any(r.get("gone") for r in self.results)
                                                                    else " Some files are no longer on this PC."))
        lines = [(r["file"], w, t) for r in self.results for w, t, kind in r.get("lines", []) if kind == "missing"]
        self.missing.setRowCount(len(lines))
        for i, (f, w, t) in enumerate(lines):
            for c, val in enumerate((f, w, " ".join(t.split()))):
                self.missing.setItem(i, c, QTableWidgetItem(val))
        self.add_btn.setEnabled(bool(lines))
        self.refresh()
        return self.results

    def add_missing(self):
        R = self.host.review
        if R is None or not self.results:
            return []
        R.snap()
        added = CR.add_missing(R.M, self.results)
        diag.activity("compliance_text_added", n=len(added))
        self.host.changed()
        self.host.assign_page.load()
        self.host.toast(f"{len(added)} line{_pl(len(added))} added to the shred in their place")
        self.run_check()
        return added
