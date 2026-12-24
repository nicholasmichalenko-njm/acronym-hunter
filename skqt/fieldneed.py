"""Rules > Field recipes > Field by What It Does... (4.347.0, RF-4 of open item 270): the one list of fields in plain words
(fieldneeds.py). Pick one, answer what it asks, see what it shows, and Add to Quick Parts keeps it on the open effort's
lists or the Global ones. The code is written for you; See the code shows it."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

import diag
import fieldneeds as FN
from . import design as D


class FieldNeed(QDialog):
    def __init__(self, host, parent=None):
        super().__init__(parent or host)
        self.host, self.boxes, self.made = host, {}, None
        import prodrules as PRL
        self.std = PRL.for_effort(host.config_dir, host.ws)
        self.setWindowTitle("Field by What It Does"); self.resize(860, 480)
        v = QVBoxLayout(self); v.setSpacing(D.SPACE["m"])
        row = QHBoxLayout(); v.addLayout(row, 1)
        self.list = QListWidget(); self.list.setWordWrap(True); self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); row.addWidget(self.list, 1)
        for r in FN.NEEDS:
            it = QListWidgetItem(r["name"] + (" (in Word)" if r["word_only"] else "")); it.setData(Qt.UserRole, r["id"]); self.list.addItem(it)
        side = QWidget(); s = QVBoxLayout(side); s.setContentsMargins(0, 0, 0, 0); s.setSpacing(D.SPACE["s"]); row.addWidget(side, 1)
        self.title = D.label("", "h2"); self.title.setWordWrap(True); s.addWidget(self.title)
        self.form = QFormLayout(); self.form.setRowWrapPolicy(QFormLayout.WrapAllRows); s.addLayout(self.form)
        self.shows = D.label("", None); self.shows.setWordWrap(True); s.addWidget(self.shows)
        self.note = D.label("", "muted"); self.note.setWordWrap(True); s.addWidget(self.note)
        self.b_code = D.button("See the code", "ghost", lambda: self.see_code()); s.addWidget(self.b_code, 0, Qt.AlignLeft)
        self.code = D.label("", "muted"); self.code.setWordWrap(True); self.code.setTextInteractionFlags(Qt.TextSelectableByMouse); s.addWidget(self.code); self.code.hide()
        s.addStretch(1)
        foot = QHBoxLayout(); v.addLayout(foot); foot.addStretch(1)
        foot.addWidget(D.button("Close", "ghost", self.reject))
        self.b_add = D.button("Add to Quick Parts", "primary", lambda: self.add()); foot.addWidget(self.b_add)
        self.list.currentRowChanged.connect(lambda _i: self.pick()); self.list.setCurrentRow(0)

    def need(self):
        it = self.list.currentItem()
        return next(r for r in FN.NEEDS if it is not None and r["id"] == it.data(Qt.UserRole)) if it is not None else FN.NEEDS[0]

    def pick(self, nid=None):
        if nid is not None:
            self.list.setCurrentRow([r["id"] for r in FN.NEEDS].index(nid))
            return
        while self.form.rowCount():
            self.form.removeRow(0)
        self.boxes = {}
        r = self.need()
        self.title.setText(r["name"])
        for a in r["asks"]:
            opts = FN.styles(self.std) if a["kind"] == "style" else a["options"]
            if opts:
                b = QComboBox(); b.addItems(opts); b.setEditable(a["kind"] != "level"); b.setCurrentText(a["value"]); b.currentTextChanged.connect(lambda _t: self.show_it())
            else:
                b = QLineEdit(a["value"]); b.textChanged.connect(lambda _t: self.show_it())
            self.boxes[a["key"]] = b; self.form.addRow(a["words"], b)
        self.show_it()

    def answers(self):
        return {k: (b.currentText() if isinstance(b, QComboBox) else b.text()) for k, b in self.boxes.items()}

    def show_it(self):
        r, got = self.need(), self.answers()
        why = FN.problem(r["id"], got)
        t = "" if why else FN.text(r["id"], got)
        self.shows.setText(("" if r["word_only"] else why) if why else f"It shows: {FN.sample(t)}")
        self.note.setText(r["note"] + (" Use Insert a Field in the Word macros." if r["word_only"] else ""))
        self.code.setText(t)
        self.b_code.setVisible(not r["word_only"]); self.code.setVisible(self.code.isVisible() and not r["word_only"])
        self.b_add.setEnabled(not why)

    def see_code(self):
        on = self.code.isHidden()
        self.code.setVisible(on); self.b_code.setText("Hide the code" if on else "See the code")

    def add(self):
        r = self.need()
        ps = getattr(self.host, "prodstd_page", None)
        if ps is not None and getattr(ps, "dirty", False):
            ps.save(quiet=True)                             # what the standards page was editing is kept first
        try:
            self.made = FN.make(self.host.config_dir, self.host.ws, r["id"], self.answers())
        except ValueError as e:
            self.shows.setText(str(e))
            return None
        except OSError as e:
            self.shows.setText(f"It could not be saved: {e}")
            return None
        diag.activity("field_need_made")
        self.note.setText(f"{self.made['name']} is on Quick Parts already." if self.made["had"] else
                          f"{self.made['name']} is on Quick Parts, in {FN.CATEGORY}. The next template made has it, and so does Word.")
        return self.made
