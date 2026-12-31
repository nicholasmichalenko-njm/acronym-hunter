"""The Customer tab of the Overview: the customer as a profile (4.327.0, OS-2; his words 2026-12-23, "clearly disaplyed as
customer info the way I imagine it should be like a profile"; claude/stationkeeper-overview-direction.md, "Overview's
tabs, and the customer as a profile"). At the top, large, who they are; then People, The Buy, Dates and Delivery, Their
Other Offices and What They Stress. A value is changed by clicking it (factrow.py); under it, where it came from; a tag
names what uses it. What is not filled in is one line at the end that opens. The rules are custinfo's: what a person
types here is their own change, and only the proposal manager changes Proposal due."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

import custinfo as CI
import diag
import effortrec as R
from . import design as D
from .factrow import Click, FactRow
from .titlecase import keep


class ContactDialog(QDialog):
    def __init__(self, parent, contact=None):
        super().__init__(parent)
        self.setWindowTitle("A contact at the customer")
        c = contact or {}
        f = QFormLayout(self)
        self.role = QComboBox(); self.role.setEditable(True); self.role.addItems(["", *CI.ROLES]); self.role.setEditText(c.get("role", ""))
        self.name, self.title, self.org, self.email, self.phone = (QLineEdit(c.get(k, "")) for k in ("name", "title", "org", "email", "phone"))
        for lab, w in (("Role", self.role), ("Name", self.name), ("Title", self.title), ("Organization", self.org),
                       ("E-mail", self.email), ("Phone", self.phone)):
            f.addRow(lab, w)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.says = D.label("", "crit"); self.says.hide(); f.addRow(self.says)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        f.addRow(bb)

    def accept(self):
        """4.378.0 (D42 r): with no name the window stays open, with what was typed."""
        if not self.name.text().split():
            self.says.setText("A contact needs a name."); self.says.show(); self.name.setFocus()
            return
        super().accept()

    def values(self):
        return {"role": self.role.currentText(), "name": self.name.text(), "title": self.title.text(), "org": self.org.text(),
                "email": self.email.text(), "phone": self.phone.text()}


def _empty(lay):
    while lay.count():
        w = lay.takeAt(0).widget()
        if w is not None:
            w.hide(); w.deleteLater()


def _said(text, role=None, css=""):
    """The customer's words or a person's: shown as written, and selectable to copy."""
    x = keep(D.label(text, role)); x.setTextFormat(Qt.PlainText); x.setTextInteractionFlags(Qt.TextSelectableByMouse)
    if css:
        D.themed(x, lambda t: css)
    return x


class CustInfoPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self.rows, self.people, self.stress = {}, [], []      # label -> FactRow on the page; the people and the words shown
        self.show_missing = None                              # None: open by itself only while nothing is filled in
        self._root = self._shape = None
        v = QVBoxLayout(self); v.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"]); v.setSpacing(D.SPACE["m"])
        self.none = D.EmptyState("No effort is open", "The customer's profile belongs to an effort.", "Open or create an effort",
                                 lambda: self.host.go("efforts"))
        v.addWidget(self.none, 1)
        self.body = QWidget(); b = QVBoxLayout(self.body); b.setContentsMargins(0, 0, 0, 0); b.setSpacing(D.SPACE["m"])
        self.head = D.Card(); hw = QWidget(); hh = QHBoxLayout(hw); hh.setContentsMargins(0, 0, 0, 0); hh.setSpacing(D.SPACE["l"])
        who = QWidget(); self.who_v = QVBoxLayout(who); self.who_v.setContentsMargins(0, 0, 0, 0); self.who_v.setSpacing(0); hh.addWidget(who, 1)
        side = QWidget(); sv = QVBoxLayout(side); sv.setContentsMargins(0, D.SPACE["xs"], 0, 0); sv.setSpacing(1)
        self.number = _said("", css="font-size:13pt;font-weight:700"); self.about = _said("", "muted")
        for x in (self.number, self.about):
            x.setWordWrap(False); x.setAlignment(Qt.AlignRight); sv.addWidget(x)
        sv.addStretch(1); hh.addWidget(side, 0); self.head.add(hw); b.addWidget(self.head)
        cols = QHBoxLayout(); cols.setSpacing(D.SPACE["m"]); b.addLayout(cols)
        left = QVBoxLayout(); left.setSpacing(D.SPACE["m"]); cols.addLayout(left, 2)
        self.right = QVBoxLayout(); self.right.setSpacing(D.SPACE["m"]); cols.addLayout(self.right, 3)
        self.b_add = D.button("+ Contact", "primary", lambda: self.add_contact(), "A person at the customer, typed here. In Shred, Customer Contact Info takes one from the customer's words")
        self.people_card = D.Card("People", actions=[self.b_add]); left.addWidget(self.people_card)
        self.people_v = QVBoxLayout(); self.people_v.setSpacing(D.SPACE["m"]); self.people_card.body.addLayout(self.people_v)
        self.stress_card = D.Card("What they stress", "The hot buttons marked in Shred"); left.addWidget(self.stress_card)
        self.stress_v = QVBoxLayout(); self.stress_v.setSpacing(D.SPACE["s"]); self.stress_card.body.addLayout(self.stress_v)
        left.addStretch(1)
        self.sections_v = QVBoxLayout(); self.sections_v.setSpacing(D.SPACE["m"]); self.right.addLayout(self.sections_v)
        self.more = Click(self.toggle_missing, "accent", "font-weight:600;"); self.right.addWidget(self.more)
        self.missing_card = D.Card("Not filled in"); self.right.addWidget(self.missing_card)
        self.missing_v = QVBoxLayout(); self.missing_v.setSpacing(0); self.missing_card.body.addLayout(self.missing_v)
        self.right.addStretch(1)
        v.addWidget(self.body); v.addStretch(1)

    @property
    def rec(self):
        h = self.host
        return R.Record(h.ws.root) if getattr(h, "ws", None) is not None else None

    # ------------------------------------------------------------ showing it
    def refresh(self):
        rec = self.rec
        self.none.setVisible(rec is None); self.body.setVisible(rec is not None)
        if rec is None:
            self._shape = None
            return 0
        root = self.host.ws.root
        if root != self._root:
            self._root, self._shape, self.show_missing = root, None, None
        from . import sharedfacts as SF
        p = CI.profile(rec, SF.effort_list(self.host))        # 4.78.0: Customer and Solicitation number live in the effort list
        people, stress = CI.contacts(rec), CI.stressed(rec)
        shape = (tuple(x["label"] for x in p["head"]), tuple((t, tuple(x["label"] for x in rows)) for t, rows in p["sections"]),
                 tuple(x["label"] for x in p["missing"]))
        if shape != self._shape:
            if any(r.editing() for r in self.rows.values()) and self._shape is not None:
                return len(CI.LABELS)                         # he is typing: what changed elsewhere shows once he is done
            self._shape = shape
            self._lay_out(p)
        for x in p["head"] + [y for _t, rows in p["sections"] for y in rows] + p["missing"]:
            if x["label"] in self.rows:
                self.rows[x["label"]].put(dict(x, shared=x["label"] in CI.SHARED))
        self.number.setText(p["number"]); self.about.setText(p["about"])
        self.number.setVisible(bool(p["number"])); self.about.setVisible(bool(p["about"]))
        self._people(people); self._stress(stress); self._missing(p)
        return len(CI.LABELS)

    def _row(self, lay, label, big=False):
        r = self.rows[label] = FactRow(self.set_value, big)
        lay.addWidget(r)
        return r

    def _lay_out(self, p):
        for lay in (self.who_v, self.sections_v, self.missing_v):
            _empty(lay)
        self.rows = {}
        for x in p["head"]:
            self._row(self.who_v, x["label"], big=True)
        if not any(x["label"] == "Customer" for x in p["head"]):
            t = _said("Customer not set yet", css="font-size:20pt;font-weight:700"); self.who_v.insertWidget(0, t)
        self.who_v.addStretch(1)
        for title, rows in p["sections"]:
            card = D.Card(title)
            card.body.setSpacing(0)
            for x in rows:
                self._row(card.body, x["label"])
            self.sections_v.addWidget(card)
        for x in p["missing"]:
            self._row(self.missing_v, x["label"])

    def _people(self, people):
        if people == self.people and self.people_v.count():
            return
        self.people = people
        _empty(self.people_v)
        for c in people:
            box = QWidget(); g = QVBoxLayout(box); g.setContentsMargins(0, 0, 0, 0); g.setSpacing(1)
            if c["role"]:
                g.addWidget(_said(c["role"], "muted"))
            n = Click(lambda cid=c["id"]: self.change_contact(cid), css="font-weight:700;"); n.setText(c["name"] or "No name yet"); n.setToolTip("Click to change this contact")
            n.setAccessibleName(f"{c['name']}. Change this contact"); g.addWidget(n)
            for x in (", ".join(y for y in (c["title"], c["org"]) if y), "   ".join(y for y in (c["email"], c["phone"]) if y)):
                if x:
                    g.addWidget(_said(x))
            g.addWidget(_said(c["from"], "muted"))
            self.people_v.addWidget(box)
        if not people:
            self.people_v.addWidget(D.label("No one yet. Add a contact here, or take one from the customer's words in Shred.", "muted"))

    def _stress(self, stress):
        if stress == self.stress and self.stress_v.count():
            return
        self.stress = stress
        _empty(self.stress_v)
        for words, where in stress:
            box = QWidget(); g = QVBoxLayout(box); g.setContentsMargins(0, 0, 0, 0); g.setSpacing(1)
            g.addWidget(_said(words))
            if where:
                g.addWidget(_said(where, "muted"))
            self.stress_v.addWidget(box)
        if not stress:
            self.stress_v.addWidget(D.label("Nothing marked yet. In Shred, mark the customer's words as Hot button.", "muted"))

    def _missing(self, p):
        n = len(p["missing"])
        on = self.show_missing if self.show_missing is not None else n == len(CI.LABELS)
        said = f"{n} fact{'' if n == 1 else 's'} not filled in."
        self.more.setText(said + (" Hide them" if on else " Show them and where to look" if n > 1 else " Show it and where to look"))
        self.more.setVisible(n > 0); self.missing_card.setVisible(bool(n and on))

    def toggle_missing(self):
        self.show_missing = not self.missing_card.isVisibleTo(self)
        self.refresh()

    # ------------------------------------------------------------ changing it
    def shown(self, label):
        """The value the page shows for a fact; "" when it is one of those not filled in."""
        return self.rows[label].row["value"] if label in self.rows else ""

    def set_value(self, label, text):
        """A value typed on the page: the person's own change, kept at once with their name and the date."""
        if self.rec is None or self.host.ws.root != self._root:      # the effort was changed while he typed
            return False
        if text is None:                                      # left as it was: show what changed elsewhere meanwhile
            self.refresh()
            return False
        from . import sharedfacts as SF
        out = SF.set_fact(self.host, label, text, "typed", replace=True)
        if out in ("set", "cleared"):
            diag.activity("customer_fact_typed")
            self.host.status(f"{label}: {'kept' if out == 'set' else 'cleared'}.")
        self.refresh()
        return out in ("set", "cleared")

    def _ask(self, contact=None):
        d = ContactDialog(self, contact)
        return d.values() if d.exec() == QDialog.Accepted else None

    def add_contact(self, answer=None):
        from . import sharedfacts as SF
        rec = self.rec
        answer = answer or (self._ask() if rec is not None else None)
        if answer is None:
            return None
        cid = CI.add_contact(rec, who=SF.who(), **answer)
        if cid is None:
            self.host.status("A contact needs a name.")
            return None
        self.refresh()
        self.host.status(f"{answer.get('name', '')} added to the customer profile.")
        return cid

    def change_contact(self, cid, answer=None):
        from . import sharedfacts as SF
        rec = self.rec
        now = next((c for c in CI.contacts(rec) if c["id"] == cid), None) if rec is not None else None
        answer = answer or (self._ask(now) if now else None)
        if now is None or answer is None:
            return False
        if not " ".join(answer.get("name", "").split()):
            self.host.status("A contact needs a name.")
            return False
        done = CI.change_contact(self.rec, cid, who=SF.who(), **answer)
        self.refresh()
        if done:
            self.host.status(f"{answer['name']}: kept.")
        return done
