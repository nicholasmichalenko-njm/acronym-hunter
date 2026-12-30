"""Template Sets (4.333.0, TS-2; claude/stationkeeper-template-sets-direction.md, his cards of 2026-12-22): every Global
template set as a card, with who uses it; New Set and Duplicate; and the set each effort and program has of its own. A
set is the recipe for a Word template, and what the app and the macros check a document against.

Rules only (No AI); nothing leaves the PC."""
import html
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QMessageBox, QScrollArea,
                               QVBoxLayout, QWidget)

import diag
import effortformat as EFM
import effortset as ES
import globalsets as GSS
import prodrules as PRL
import setvalues as SV
from . import design as D, setplace as SP
from .adaptive import FlowLayout

CARD_W = 330
WORD = "word"                                              # Start with: a Word template of yours (4.335.0)


def used_words(names):
    if not names:
        return "Not used yet."
    return f"Used by {names[0]}" + (f" and {len(names) - 1} more." if len(names) > 1 else ".")


def pt(v):
    try:
        return f"{float(v):g} pt"
    except (TypeError, ValueError):
        return "not set"


def glance(std):
    """(the line a card says its sizes in, the heading's font and color)."""
    get = lambda k: EFM.value(std, k)
    h1 = (std.get("style_defs") or {}).get("Heading 1") or {}
    return (f"Body {pt(get('body_size'))}, tables {pt(get('table_size'))}, captions {pt(get('caption_size'))}",
            h1.get("font") or get("body_font") or "", h1.get("color") or "")


class SetsPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host, self.cards, self.effort_cards, self.source = host, {}, {}, None
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame); outer.addWidget(sc)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget(); sc.setWidget(body)
        v = QVBoxLayout(body); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        top = QHBoxLayout(); top.setSpacing(D.SPACE["m"]); v.addLayout(top)
        self.line = D.label("Each effort or program starts from one of these sets.", "muted"); top.addWidget(self.line, 1)
        top.addWidget(D.button("Other Templates", None, lambda: host.go("templates"),       # 4.363.0 (B2)
                               "The templates you built from picks, and the ones Effort Profiles make"))
        self.b_new = D.button("New Set", "primary", lambda: self.ask("New Set")); top.addWidget(self.b_new)
        v.addWidget(self._form())
        v.addWidget(D.label("Global Sets", "title", wrap=False))
        self.box = QWidget(); self.flow = FlowLayout(self.box, D.SPACE["m"]); v.addWidget(self.box)
        self.own_head = D.label("Effort and Program Sets", "title", wrap=False); v.addWidget(self.own_head)
        self.own_box = QWidget(); self.own_flow = FlowLayout(self.own_box, D.SPACE["m"]); v.addWidget(self.own_box)
        v.addStretch(1)

    # ------------------------------------------------------------------ the form
    def _form(self):
        self.form = D.Card("New Set")
        g = QGridLayout(); g.setHorizontalSpacing(D.SPACE["m"]); g.setVerticalSpacing(D.SPACE["s"]); self.form.body.addLayout(g)
        self.f_name = QLineEdit(); self.f_name.setMaxLength(GSS.NAME_MOST); self.f_name.setAccessibleName("Name")
        self.f_name.returnPressed.connect(lambda: self.create())
        self.f_for = QComboBox(); self.f_for.setAccessibleName("For")
        for k, t in GSS.FOR:
            self.f_for.addItem(t, k)
        self.f_from = QComboBox(); self.f_from.setAccessibleName("Start with the values from")
        for i, (t, w) in enumerate((("Name", self.f_name), ("For", self.f_for), ("Start with the values from", self.f_from))):
            w.setFixedWidth(320); g.addWidget(D.label(t, "label", wrap=False), i, 0); g.addWidget(w, i, 1, Qt.AlignLeft)
        self.f_from.activated.connect(lambda _i: self.pick_word() if self.f_from.currentData() == WORD else None)
        self.f_from_label = g.itemAtPosition(2, 0).widget()
        g.setColumnStretch(1, 1)
        self.f_leave = QCheckBox("Leave out what only this customer required"); self.form.add(self.f_leave)
        self.f_why = self.form.add(D.label("", None)); self.f_why.setVisible(False)
        D.themed(self.f_why, lambda t: f"color:{t['crit']}")
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); self.form.body.addLayout(row)
        self.f_make = D.button("Create Set", "primary", lambda: self.create())
        row.addWidget(self.f_make); row.addWidget(D.button("Cancel", None, lambda: self.close_form())); row.addStretch(1)
        self.form.setVisible(False)
        return self.form

    def ask(self, title, src=GSS.FIRST, name="", for_="efforts", effort=""):
        """The form, for a new set or a copy of one; effort: a set from what that effort holds (4.334.0)."""
        self.form.title.setText(title)
        self.source = effort or None
        self.f_from.setVisible(not effort); self.f_from_label.setVisible(not effort)
        self.f_leave.setVisible(bool(effort)); self.f_leave.setChecked(True)
        self.f_from.clear()
        for s in GSS.sets(self.host.config_dir):
            self.f_from.addItem(s["name"], s["id"])
        if not effort:
            self.f_from.addItem("A Word Template...", WORD)
        self.word, self._from = "", max(0, self.f_from.findData(src))
        self.f_from.setCurrentIndex(max(0, self.f_from.findData(src)))
        self.f_for.setCurrentIndex(max(0, self.f_for.findData(for_)))
        self.f_name.setText(name); self.f_why.setVisible(False)
        self.form.setVisible(True); self.b_new.setVisible(False)
        self.f_name.setFocus(); self.f_name.selectAll()

    def pick_word(self, path=None):
        """The Word template a new set starts from; it is only read. Returns its path, "" when none was picked."""
        if path is None:
            from PySide6.QtWidgets import QFileDialog
            path, _f = QFileDialog.getOpenFileName(self, "Start from a Word Template", "", "Word templates and documents (*.dotx *.docx *.dotm *.docm)")
        i = self.f_from.findData(WORD)
        if path:
            self.word = path
            self.f_from.setItemText(i, os.path.basename(path)); self.f_from.setCurrentIndex(i)
            if not self.f_name.text().strip():
                self.f_name.setText(os.path.splitext(os.path.basename(path))[0][:GSS.NAME_MOST])
        elif not self.word:
            self.f_from.setCurrentIndex(self._from)
        return self.word

    def _new(self):
        """(the set the form asks for, what to say about it)"""
        cfg, name, for_ = self.host.config_dir, self.f_name.text(), self.f_for.currentData()
        said = "A value you change here changes only this set."
        if self.source:
            return self.from_effort(self.source), said
        if self.f_from.currentData() != WORD:
            return GSS.new(cfg, name, for_, self.f_from.currentData()), said
        import settemplate as ST
        s, n = ST.from_word(cfg, name, for_, self.word)
        many = lambda k, w: f"{k} {w}{'s' if k != 1 else ''}"
        return s, f"Its formatting, {many(n['styles'], 'style')} and {many(n['parts'], 'Quick Part')} came from {os.path.basename(self.word)}."

    def close_form(self):
        self.form.setVisible(False); self.b_new.setVisible(True)

    def create(self):
        """Makes the set and opens it. Returns it, or None with the reason under the form."""
        try:
            s, said = self._new()
        except ValueError as e:
            self.f_why.setText(str(e)); self.f_why.setVisible(True); self.f_name.setFocus()
            return None
        diag.activity("template_set_made")
        self.close_form()
        self.share()
        SP.open_set(self.host, s["id"])
        self.host.status(f"{s['name']} is made. {said}")
        return s

    def _ws(self, name):
        """An effort's own files, whether it is the one open or not."""
        if self.host.effort_name == name and self.host.ws is not None:
            return self.host.ws
        import workspace as W
        path = (self.host.efforts.get(name) or {}).get("path")
        return W.Workspace(W.data_dir_for(path), name) if path else None

    def _asked(self, ws):
        import custreq as CR
        try:
            return CR.asked(self.host.config_dir, ws)
        except Exception:  # noqa: BLE001  the set is made with every value
            diag.swallowed()
            return {}

    def from_effort(self, name):
        """A Global set from an effort's own (4.334.0, TS-3)."""
        ws = self._ws(name)
        if ws is None:
            raise ValueError(f"{name} cannot be reached now.")
        return GSS.from_effort(self.host.config_dir, ws, self.f_name.text(), self.f_for.currentData(),
                               self._asked(ws) if self.f_leave.isChecked() else {})

    def share(self):
        __import__("skqt.globalview", fromlist=["x"]).share_now(self.host)

    # ------------------------------------------------------------------ the cards
    def refresh(self):
        cfg = self.host.config_dir
        GSS.ensure(cfg)
        used = GSS.used_by(cfg, self.host.efforts)
        for flow in (self.flow, self.own_flow):
            while flow.count():
                w = flow.takeAt(0).widget()
                w.hide(); w.setParent(None); w.deleteLater()
        self.cards, self.effort_cards = {}, {}
        for s in GSS.sets(cfg):
            c = self.cards[s["id"]] = self.set_card(s, used.get(s["id"]) or [])
            self.flow.addWidget(c)
        self.others = SV._others(SV.Place(cfg, ws=True), SV.FMT)       # every Global set's values, read once
        for sid, names in used.items():
            for n in names:
                self.effort_cards[n] = self.effort_card(n, sid)
        for n in sorted(self.effort_cards, key=str.casefold):
            self.own_flow.addWidget(self.effort_cards[n])
        self.own_head.setVisible(bool(self.effort_cards)); self.own_box.setVisible(bool(self.effort_cards))

    def _card(self, title):
        c = D.Card(title); c.setFixedWidth(CARD_W)
        return c

    def set_card(self, s, names):
        c = self._card(s["name"])
        c.used = c.add(D.label(f"For {s['for']}. {used_words(names)}", "muted"))
        c.used.setToolTip("\n".join(names[:40]))
        try:
            with ES.as_set(s["id"]):
                words, font, color = glance(PRL.load(self.host.config_dir)["company"])
        except Exception:  # noqa: BLE001  the card still opens the set
            diag.swallowed(); words, font, color = "", "", ""
        c.sample = QLabel("1.1 Technical Approach"); c.add(c.sample)
        ink = f"color:{color if str(color).startswith('#') else '#' + str(color)};" if color and not D.is_dark() else ""
        c.sample.setStyleSheet(f"font-family:'{html.escape(str(font))}';font-size:17px;font-weight:600;{ink}background:transparent")
        c.sizes = c.add(D.label(words, None))
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); c.body.addLayout(row)
        c.b_open = D.button("Open", None, lambda: SP.open_set(self.host, s["id"])); row.addWidget(c.b_open)
        c.b_dup = D.button("Duplicate", None, lambda: self.ask(f"Duplicate {s['name']}", s["id"], f"{s['name']} Copy", s["for"])); row.addWidget(c.b_dup)
        c.b_more = D.button("More", None, None); m = QMenu(c.b_more); c.b_more.setMenu(m); row.addWidget(c.b_more); row.addStretch(1)
        m.addAction("Rename...").triggered.connect(lambda: self.rename(s["id"]))
        if s["id"] != GSS.FIRST:
            m.addAction("Remove...").triggered.connect(lambda: self.remove(s["id"]))
        return c

    def effort_card(self, name, sid):
        c = self._card(name)
        c.line = c.add(D.label(f"Made from {GSS.name_of(self.host.config_dir, sid)}. Only {name} uses it.", "muted"))
        c.own = c.add(D.label(self.own_words(name), None))
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"]); c.body.addLayout(row)
        c.b_open = D.button("Open", None, lambda: self.open_effort(name)); row.addWidget(c.b_open)
        kind = "programs" if sid == GSS.PROGRAMS else "efforts"
        c.b_make = D.button("Make a Global Set from This", None, lambda: self.ask(f"Make a Global Set from {name}", name=f"{name} Set", for_=kind, effort=name))
        row.addWidget(c.b_make); row.addStretch(1)
        return c

    def own_words(self, name):
        """How far an effort's set is from the one it started from."""
        try:
            ws = self._ws(name)
            own, cust = SV.counts(SV.of_effort(self.host.config_dir, ws, name), {k: v for (k, t), v in self._asked(ws).items() if not t}, self.others)
        except Exception:  # noqa: BLE001  the card still opens the set
            diag.swallowed()
            return ""
        if not own + cust:
            return "Every value comes from a Global set."
        said = [f"{own} value{'s' if own != 1 else ''} of its own"] if own else []
        return ", ".join(said + ([f"{cust} the customer requires"] if cust else [])) + "."

    def open_effort(self, name):
        """An effort's own set: the effort opens when another one is open, on its Formatting."""
        if (self.host.ws is None or self.host.effort_name != name) and not self.host.open_with_progress(name):
            return False
        return self.host.rail_go("prodstd")

    # ------------------------------------------------------------------ rename and remove
    def rename(self, sid, name=None):
        """Returns "" when renamed, else why not (None when nothing was typed)."""
        cfg = self.host.config_dir
        if name is None:
            from PySide6.QtWidgets import QInputDialog
            name, ok = QInputDialog.getText(self, "Rename the Set", "Name", text=GSS.name_of(cfg, sid))
            if not ok:
                return None
        why = GSS.rename(cfg, sid, name)
        if why:
            self.host.status(why)
            return why
        diag.activity("template_set_renamed")
        self.tell(GSS.used_by(cfg, self.host.efforts).get(sid or GSS.FIRST) or [])
        self.share(); self.refresh()
        return ""

    def tell(self, names):
        """The workbooks of the efforts that start from a renamed set say its new name: the macros find the set by it.
        One that cannot be reached now is written when it next opens."""
        import teamlib as T
        for n in names:
            ws, path = self._ws(n), (self.host.efforts.get(n) or {}).get("path")
            if ws is not None and path and os.path.isfile(path):
                with ES.as_effort(ws.root):
                    T.effort_tick(ws, path, n)

    def remove(self, sid, sure=None):
        """Takes a Global set out after a question that says who started from it. Their own sets stay."""
        cfg = self.host.config_dir
        name, names = GSS.name_of(cfg, sid), GSS.used_by(cfg, self.host.efforts).get(sid) or []
        said = f"Remove {name}?"
        if names:
            more = f" and {len(names) - 3} more" if len(names) > 3 else ""
            said += f" {', '.join(names[:3])}{more} started from it and keep{'s' if len(names) == 1 else ''} every value."
        if sure is None:
            sure = QMessageBox.question(self, "Remove a Set", said + " This cannot be undone.") == QMessageBox.Yes
        if not sure or not GSS.remove(cfg, sid):
            return False
        diag.activity("template_set_removed")
        self.share(); self.refresh()
        self.host.status(f"{name} is removed.")
        return True
