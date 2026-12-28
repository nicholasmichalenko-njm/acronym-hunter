"""Graphics Review's small windows: asks with their own button words (Keep Markups / Remove Markups, Delete / Cancel),
the text style of a Text mark, people and roles, the effort tick list for Review Packs, and Help."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QFontComboBox, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox,
                               QTextBrowser, QVBoxLayout, QWidget)

import grmodel as M


BACK = ("Cancel", "Go Back")


def ask(parent, title, text, buttons, danger=None):
    """A question with its own button words; returns the word pressed, or None for Cancel, Go Back or Esc."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setIcon(QMessageBox.Question)
    made = {}
    for word in buttons:
        role = QMessageBox.RejectRole if word in BACK else QMessageBox.AcceptRole
        b = box.addButton(word, role)
        made[b] = word
        if word == danger:
            b.setStyleSheet("QPushButton { background: #e03131; color: #ffffff; padding: 4px 14px; border-radius: 4px; }")
    cancel = next((b for b, w in made.items() if w in BACK), None)
    if cancel:
        box.setEscapeButton(cancel)
        box.setDefaultButton(cancel)
    box.exec()
    word = made.get(box.clickedButton())
    return None if word is None or word in BACK else word


def tell(parent, title, text):
    QMessageBox.information(parent, title, text)


def ask_text(parent, title, label, text="", ok="Save"):
    d = QDialog(parent); d.setWindowTitle(title)
    lay = QVBoxLayout(d)
    lay.addWidget(QLabel(label))
    e = QLineEdit(text); e.selectAll(); lay.addWidget(e)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText(ok)
    bb.accepted.connect(d.accept); bb.rejected.connect(d.reject)
    lay.addWidget(bb)
    d.resize(380, 10)
    return e.text().strip() if d.exec() == QDialog.Accepted else None


class WhatToChange(QDialog):
    """Not Approved, Changes Required with nothing said yet (4.360.0, GR-Q3, his card 2026-12-27 "Ask once what needs to
    change"): the words are posted as the person's comment, or skipped."""

    def __init__(self, parent, name):
        super().__init__(parent)
        self.setWindowTitle("What needs to change?")
        lay = QVBoxLayout(self)
        t = QLabel("Tell the designer what to change in %s. It is posted as your comment." % name)
        t.setTextFormat(Qt.PlainText); t.setWordWrap(True); lay.addWidget(t)
        self.words = QPlainTextEdit(); self.words.setAccessibleName("What needs to change"); self.words.setTabChangesFocus(True)
        lay.addWidget(self.words)
        row = QHBoxLayout()
        self.back, self.skip, self.post = QPushButton("Go Back"), QPushButton("Decide Without a Comment"), QPushButton("Post and Decide")
        row.addWidget(self.back); row.addStretch(1); row.addWidget(self.skip); row.addWidget(self.post)
        lay.addLayout(row)
        self.post.setDefault(True); self.post.setEnabled(False)
        self.said = None
        self.words.textChanged.connect(lambda: self.post.setEnabled(bool(self.words.toPlainText().strip())))
        self.back.clicked.connect(self.reject)
        self.skip.clicked.connect(lambda: self._say(""))
        self.post.clicked.connect(lambda: self._say(self.words.toPlainText().strip()))
        self.resize(460, 210)

    def _say(self, words):
        self.said = words
        self.accept()


def ask_change(parent, name):
    """What the person wrote, "" to decide without a comment, None to go back."""
    d = WhatToChange(parent, name)
    d.words.setFocus()
    d.exec()
    return d.said


class TextStyle(QDialog):
    """Font, size, bold, italic, underline, color, shadow, outline, highlight and the box behind the words."""

    def __init__(self, parent, words, style, color):
        super().__init__(parent)
        self.setWindowTitle("Text style")
        st = dict(style)
        lay = QVBoxLayout(self)
        self.words = QLineEdit(words); self.words.setPlaceholderText("Words on the picture")
        lay.addWidget(self.words)
        row = QHBoxLayout()
        self.font = QFontComboBox(); self.font.setCurrentFont(st.get("font") or "Segoe UI")
        self.size = QSpinBox(); self.size.setRange(*M.STYLE_LIMITS["size"]); self.size.setValue(int(st.get("size") or 24))
        self.size.setSuffix(" px")
        row.addWidget(self.font, 1); row.addWidget(self.size)
        lay.addLayout(row)
        row = QHBoxLayout()
        self.checks = {}
        for key, word, default in (("bold", "Bold", True), ("italic", "Italic", False), ("underline", "Underline", False),
                                   ("shadow", "Shadow", False), ("outline", "Outline", False),
                                   ("highlight", "Highlight", False), ("box", "Box behind", True)):
            c = QCheckBox(word); c.setChecked(bool(st.get(key, default)))
            self.checks[key] = c
            row.addWidget(c)
            if key == "underline":
                lay.addLayout(row); row = QHBoxLayout()
        lay.addLayout(row)
        self.color = st.get("color") or color
        self.color_btn = QPushButton("Color..."); self.color_btn.clicked.connect(self._pick)
        self._show_color()
        lay.addWidget(self.color_btn)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Apply")
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _show_color(self):
        self.color_btn.setStyleSheet("QPushButton { border-left: 14px solid %s; padding: 4px 10px; }" % self.color)

    def _pick(self):
        c = QColorDialog.getColor(QColor(self.color), self, "Text color")
        if c.isValid():
            self.color = c.name()
            self._show_color()

    def result_style(self):
        out = {"font": self.font.currentFont().family(), "size": self.size.value(), "color": self.color}
        out.update({k: c.isChecked() for k, c in self.checks.items()})
        return out


class PeopleRoles(QDialog):
    """People and roles: each person's dot color and role; roles made here can be removed (holders become Authors)."""

    def __init__(self, parent, st, roles):
        super().__init__(parent)
        self.setWindowTitle("People and roles")
        self.st, self.roles = st, list(roles)
        self.removed = []
        lay = QVBoxLayout(self)
        self.rows = QVBoxLayout(); lay.addLayout(self.rows)
        self._fill()
        add = QHBoxLayout()
        self.new_name = QLineEdit(); self.new_name.setPlaceholderText("Add a person")
        b = QPushButton("Add"); b.clicked.connect(self._add)
        add.addWidget(self.new_name, 1); add.addWidget(b)
        lay.addLayout(add)
        lay.addWidget(QLabel("Roles"))
        self.role_list = QListWidget(); lay.addWidget(self.role_list)
        rrow = QHBoxLayout()
        self.new_role = QLineEdit(); self.new_role.setPlaceholderText("New role")
        rb = QPushButton("Add role"); rb.clicked.connect(self._add_role)
        xb = QPushButton("Remove role"); xb.clicked.connect(self._remove_role)
        rrow.addWidget(self.new_role, 1); rrow.addWidget(rb); rrow.addWidget(xb)
        lay.addLayout(rrow)
        self._fill_roles()
        bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(self.accept); bb.accepted.connect(self.accept)
        lay.addWidget(bb)
        self.resize(460, 420)

    def _fill(self):
        while self.rows.count():
            w = self.rows.takeAt(0).widget()
            if w:
                w.deleteLater()
        for p in self.st["people"]:
            w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0)
            dot = QPushButton(); dot.setFixedSize(22, 22); dot.setToolTip("Change " + p["name"] + "'s color")
            dot.setStyleSheet("QPushButton { background: %s; border-radius: 11px; border: none; }" % p["color"])
            dot.clicked.connect(lambda _=False, n=p["name"]: self._color(n))
            role = QComboBox(); role.addItems(self.roles); role.setCurrentText(p["role"])
            role.currentTextChanged.connect(lambda r, n=p["name"]: M.set_role(self.st, n, r, self.roles))
            h.addWidget(dot); h.addWidget(QLabel(p["name"]), 1); h.addWidget(role)
            self.rows.addWidget(w)

    def _fill_roles(self):
        self.role_list.clear()
        for r in self.roles:
            it = QListWidgetItem(r + ("  (always kept)" if r in M.BASE_ROLES else ""))
            it.setData(Qt.UserRole, r)
            self.role_list.addItem(it)

    def _color(self, name):
        c = QColorDialog.getColor(QColor(M.color_of(self.st, name)), self, name + "'s color")
        if c.isValid():
            M.set_color(self.st, name, c.name())
            self._fill()

    def _add(self):
        if self.new_name.text().strip():
            M.add_person(self.st, self.new_name.text())
            self.new_name.clear()
            self._fill()

    def _add_role(self):
        try:
            self.roles = M.add_role(self.roles, self.new_role.text())
        except ValueError:
            return
        self.new_role.clear()
        self._fill_roles(); self._fill()

    def _remove_role(self):
        it = self.role_list.currentItem()
        if not it:
            return
        r = it.data(Qt.UserRole)
        try:
            self.roles = M.remove_role(self.roles, r, [self.st])
        except ValueError as e:
            tell(self, "Roles", str(e))
            return
        self.removed.append(r)
        self._fill_roles(); self._fill()


class PickEfforts(QDialog):
    """Export > Review Pack: tick one or several efforts; one pack per effort (his asks 22:19 and 23:41 MT)."""

    def __init__(self, parent, efforts, counts, current):
        super().__init__(parent)
        self.setWindowTitle("Export Review Packs")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Tick the efforts to export. Each effort is written as its own Review Pack."))
        self.list = QListWidget()
        for e in efforts:
            it = QListWidgetItem("%s  (%d file%s)" % (e["name"], counts.get(e["id"], 0),
                                                     "" if counts.get(e["id"], 0) == 1 else "s"))
            it.setData(Qt.UserRole, e["id"])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if e["id"] == current else Qt.Unchecked)
            self.list.addItem(it)
        lay.addWidget(self.list)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Export...")
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def picked(self):
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.Checked]


HELP = """<h3>How Graphics Review works</h3>
<ol>
<li><b>Pick the effort</b> at the top left, or make one: File &gt; New effort. Each effort keeps its own files.</li>
<li><b>Say who you are</b>: Reviewing as, at the top. A Designer resolves threads; an Author marks up and decides.</li>
<li><b>Upload pictures</b> with the plus beside FILES, or drop them on the window.</li>
<li><b>Mark up</b>: pick a tool above the picture and draw. Drag a mark's edge to move it; hover for its trash can.</li>
<li><b>Talk it through</b>: every mark has a thread in Comments. Post replies; press the thumbs-up to say you saw one.</li>
<li><b>Resolve</b>: the Designer resolves a thread from its menu at the card's top right.</li>
<li><b>Decide</b> with the three buttons above the picture. After that you can still reply to comments. To mark it up
again, use Undo Decision in the file's three-dot menu.</li>
<li><b>New versions</b>: Upload new version on the file's card. Earlier versions are locked; pick them in the version
dropdown to look back.</li>
<li><b>Check the last round</b>: comments still open on an earlier version show on the newest one. Whoever opened a
comment, or a Designer, presses Fixed or Not Fixed.</li>
<li><b>See what changed</b>: above the picture, the version before, Slide, and What Changed. The outlines are a guide only.</li>
<li><b>Send it</b>: Send Review, at the top right, saves this effort's Review Pack in a folder you pick once, such as one
you share. Its arrow changes the folder. The other side opens it with File &gt; Open a Review Pack.</li>
</ol>"""

KEYS = """<h3>Keyboard shortcuts</h3>
<table cellpadding="4">
<tr><td><b>Ctrl+S</b></td><td>Save</td></tr>
<tr><td><b>Ctrl+Z</b></td><td>Undo</td></tr>
<tr><td><b>Delete</b></td><td>Delete the selected mark (your own)</td></tr>
<tr><td><b>Ctrl+O</b></td><td>Upload pictures</td></tr>
<tr><td><b>Ctrl+0</b></td><td>Fit the picture</td></tr>
<tr><td><b>Ctrl++ / Ctrl+-</b></td><td>Zoom in / out</td></tr>
<tr><td><b>Mouse wheel</b></td><td>Zoom; drag an empty place to move around</td></tr>
</table>"""


def show_help(parent, html, title):
    d = QDialog(parent); d.setWindowTitle(title)
    lay = QVBoxLayout(d)
    t = QTextBrowser(); t.setHtml(html); t.setOpenLinks(False)
    lay.addWidget(t)
    bb = QDialogButtonBox(QDialogButtonBox.Close); bb.rejected.connect(d.accept)
    lay.addWidget(bb)
    d.resize(560, 460)
    d.exec()

