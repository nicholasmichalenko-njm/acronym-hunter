"""A value of a template set on its page: what it is, a dropdown, and which set it comes from (4.334.0, TS-3;
claude/stationkeeper-template-sets-direction.md, his words of 2026-12-22 20:07 MT: "values can be assigned by a dropdown
that populated the names of other sets and the option to create a new value"). When the set it came from changed since,
the row says what that set holds now and offers it; nothing changes by itself. The rules are setvalues.py's.

    ValueTable    the formatting settings, in three cards: Text, Tables and Captions, Page Layout
    ItemStrip     the same for the style or Quick Part selected in its list
    bring_others  the styles or Quick Parts other Global sets have and this set does not

Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QListWidget,
                               QListWidgetItem, QMenu, QVBoxLayout, QWidget)

import diag
import effortformat as EFM
import effortset as ES
import setvalues as SV
from . import design as D

FONTS = ("Arial", "Calibri", "Cambria", "Garamond", "Georgia", "Helvetica", "Segoe UI", "Times New Roman", "Verdana")
PAPERS = (("Letter", "Letter"), ("A4", "A4"), ("Legal", "Legal"), ("Tabloid", "Tabloid (11 x 17)"))
ONOFF = ((True, "On"), (False, "Off"))
PAIRS = {"spacing": EFM.SPACING, "position": EFM.POSITION, "paper": PAPERS, "onoff": ONOFF}
NEW, OTHERS = "New Value...", "Use the Value From"
KEEP, NEWV, SET = "keep", "new", "set"
NAME_W, PICK_W = 190, 260


def place(host):
    """Whose values are in view: the Global set's, or the open effort's."""
    if host.ws is not None and not ES.viewing_global():
        return SV.of_effort(host.config_dir, host.ws, host.effort_name)
    return SV.of_set(host.config_dir, ES.set_here())


def own_name(pl):
    return pl.name or (pl.entry().get("name") or "This Set")


def _head(box, text):
    """A line of the list that names a group and cannot be picked."""
    box.addItem(text)
    it = box.model().item(box.count() - 1)
    it.setFlags(Qt.NoItemFlags)
    f = it.font(); f.setBold(True); it.setFont(f)


def fill_pick(box, pl, r, new=NEW, blank="as it is"):
    """The dropdown of one value: its own first, then the other sets' by name."""
    box.blockSignals(True)
    box.clear()
    me = own_name(pl)
    at = next((c for c in r["choices"] if c["sid"] == r["set"] and c["here"]), None)
    _head(box, me)
    cur = 0
    if at is None:
        box.addItem(f"{r['words'] or blank} ({me})", (KEEP, "")); cur = box.count() - 1
    if new:
        box.addItem(new, (NEWV, ""))
    if r["choices"]:
        _head(box, OTHERS)
    for c in r["choices"]:
        box.addItem(f"{c['words'] or blank} ({c['name']})", (SET, c["sid"]))
        if c is at:
            cur = box.count() - 1
    box.setCurrentIndex(cur)
    box.setToolTip(box.itemText(cur))
    box.blockSignals(False)


def came_words(pl, r):
    """Beside the dropdown."""
    return f"{r['set_name']} is now {r['now'] or 'different'}" if r["state"] == SV.MOVED else r["from"]


# ------------------------------------------------------------------ typing a new value
def editor(kind, value):
    """(the widget a new value is typed or picked in, a function that reads it)."""
    if kind == "font":
        w = QComboBox(); w.setEditable(True); w.addItems(FONTS); w.setEditText(str(value or ""))
        return w, lambda: w.currentText().strip()
    if kind in ("size", "inches"):
        w = QDoubleSpinBox(); w.setRange(0, 400 if kind == "size" else 5); w.setDecimals(1 if kind == "size" else 2)
        w.setSingleStep(0.5 if kind == "size" else 0.25); w.setSuffix(" pt" if kind == "size" else " in")
        try:
            w.setValue(float(value or 0))
        except (TypeError, ValueError):
            pass
        return w, lambda: round(w.value(), 2)
    if kind in PAIRS:
        w = QComboBox()
        for v, t in PAIRS[kind]:
            w.addItem(t, v)
        w.setCurrentIndex(max(0, w.findData(value)))
        return w, lambda: w.currentData()
    w = QLineEdit(str(value or ""))
    return w, lambda: w.text().strip()


class _Row:
    """One setting: its name, the dropdown (or the box a new value is typed in), where it comes from, and Take."""

    def __init__(self, table, grid, at, key):
        self.table, self.key, self.kind, self.r, self.edit = table, key, EFM.FIELD[key][4], None, None
        self.name = D.label(SV.name_of(key), None, wrap=False); self.name.setFixedWidth(NAME_W); grid.addWidget(self.name, at, 0)
        self.cell = QWidget(); self.cell.setMinimumWidth(PICK_W + 60); self.box = QHBoxLayout(self.cell); self.box.setContentsMargins(0, 0, 0, 0); self.box.setSpacing(D.SPACE["xs"])
        self.pick = QComboBox(); self.pick.setFixedWidth(PICK_W); self.pick.setAccessibleName(SV.name_of(key))
        self.pick.activated.connect(lambda _i: self.picked())
        self.box.addWidget(self.pick); self.box.addStretch(1); grid.addWidget(self.cell, at, 1)
        self.came = D.label("", "muted"); self.came.setMinimumWidth(160); grid.addWidget(self.came, at, 2)
        self.take = D.button("Take", None, lambda: self.table.choose(self.key, self.r["set"])); grid.addWidget(self.take, at, 3)
        for w in (self.name, self.came):
            w.setContextMenuPolicy(Qt.CustomContextMenu)
            w.customContextMenuRequested.connect(lambda p, w=w: self.table.menu(self.key).exec(w.mapToGlobal(p)))

    def show(self, pl, r, broken=""):
        self.close()
        self.r = r
        fill_pick(self.pick, pl, r)
        self.came.setText(came_words(pl, r) + (f"\nThe customer requires {broken}" if broken else ""))
        self.bad = bool(broken)
        t = D.tokens()
        self.came.setStyleSheet(f"color:{t['crit'] if broken else t['warn'] if r['state'] == SV.MOVED else t['muted']};background:transparent")
        moved = r["state"] == SV.MOVED
        self.take.setVisible(moved)
        self.take.setText(f"Take {r['now']}" if moved else "Take")
        self.take.setToolTip(f"Use the value {r['set_name']} has now" if moved else "")

    def picked(self):
        what, sid = self.pick.currentData() or (KEEP, "")
        if what == NEWV:
            return self.open_new()
        if what == SET:
            return self.table.choose(self.key, sid)
        return None

    def open_new(self):
        """The dropdown gives way to a box for the new value, with Save and Cancel."""
        self.close()
        self.edit = QWidget(); h = QHBoxLayout(self.edit); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["xs"])
        self.input, self.read = editor(self.kind, self.r["value"])
        self.input.setFixedWidth(PICK_W if self.kind == "text" else 170); self.input.setAccessibleName(f"New value: {SV.name_of(self.key)}")
        h.addWidget(self.input)
        if self.kind == "text" and self.key != "marking":
            from .fieldpicker import FieldButton
            h.addWidget(FieldButton(self.table.std_now, [self.input], text="Field"))
        self.b_save = D.button("Save", None, lambda: self.save()); h.addWidget(self.b_save)
        h.addWidget(D.button("Cancel", "ghost", lambda: self.show(self.table.place(), self.r, self.table.broken(self.r))))
        line = self.input if isinstance(self.input, QLineEdit) else getattr(self.input, "lineEdit", lambda: None)()
        if isinstance(line, QLineEdit):
            line.returnPressed.connect(lambda: self.save())
        self.pick.setVisible(False); self.box.insertWidget(0, self.edit); self.input.setFocus()
        return self.input

    def save(self):
        v = self.read()
        if v in (None, "") and self.kind == "font":
            self.table.host.status("Type or pick a font.")
            return None
        return self.table.put(self.key, v)

    def close(self):
        if self.edit is not None:
            self.edit.hide(); self.edit.setParent(None); self.edit.deleteLater(); self.edit = None
        self.pick.setVisible(True)


class ValueTable(QWidget):
    """The formatting settings of the set in view. tid(): the volume in view, None for every volume. wants(): the
    customer's {field: (value, words)} of effortformat.rfp. after(): the page redraws."""

    def __init__(self, host, tid=lambda: None, wants=dict, after=None):
        super().__init__()
        self.host, self.tid, self.wants, self.after = host, tid, wants, after or (lambda: self.fill())
        self.rows, self.cards = {}, {}
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["m"])
        for group in (SV.TEXT, SV.TABLES, SV.LAYOUT):
            c = self.cards[group] = D.Card(group); g = QGridLayout(); g.setHorizontalSpacing(D.SPACE["m"]); g.setVerticalSpacing(D.SPACE["xs"])
            for i, t in enumerate(("Setting", "Value", "Comes From")):
                g.addWidget(D.label(t, "label", wrap=False), 0, i)
            for n, f in enumerate([f for f in EFM.FIELDS if SV.GROUP_OF[f[1]] == group], 1):
                self.rows[f[0]] = _Row(self, g, n, f[0])
            g.setColumnStretch(2, 1)
            c.body.addLayout(g); v.addWidget(c)

    def place(self):
        return place(self.host)

    def std_now(self):
        """The standard in view (the field menu lists its fill-ins)."""
        import prodrules as PRL
        try:
            pl = self.place()
            return EFM.effort_std(self.host.config_dir, pl.ws, self.tid()) if pl.ws is not None else PRL.load(self.host.config_dir)["company"]
        except Exception:  # noqa: BLE001  the menu still lists the built-in fields
            return {}

    def broken(self, r):
        """What the customer requires, in words, when the value in use breaks it (a rule only read so far is not held
        against it)."""
        w = self.wants()
        rv = w.get(r["field"])
        return SV.say(r["field"], rv[0]) if rv and not (len(rv) > 2 and rv[2]) and EFM.breaks(r["value"], r["field"], w) else ""

    def fill(self):
        pl = self.place()
        for r in SV.rows(pl, SV.FMT, self.tid(), {k: v[0] for k, v in self.wants().items()}):
            self.rows[r["field"]].show(pl, r, self.broken(r))

    # -------------------------------------------------------------- changing
    def choose(self, key, sid):
        ok = SV.choose(self.place(), f"{SV.FMT}:{key}", sid, self.tid())
        diag.activity("set_value_taken"); self.after()
        return ok

    def put(self, key, value):
        SV.put(self.place(), key, value, self.tid())
        diag.activity("set_value_typed"); self.after()
        return True

    def back(self, key):
        SV.back(self.place(), key, self.tid())
        diag.activity("set_value_back"); self.after()

    def give(self, key, sid):
        """An effort's value into a Global set, for the efforts that start from it later. Returns the history entry."""
        e = SV.give(self.place(), key, sid, self.tid())
        if e:
            self.host.toast(f"{e['what']} is {SV.say(key, e['now'])} in {e['set_name']} now.")
        diag.activity("effort_format_kept_for_team"); self.after()
        return e

    def menu(self, key):
        """A right click on a setting."""
        m, r, pl = QMenu(self), self.rows[key].r, self.place()
        if r and r["own"]:
            m.addAction("Back to What the Set Gives", lambda: self.back(key))
        if r and pl.ws is not None and r["state"] in (SV.OWN, SV.CUSTOMER):
            sub = m.addMenu("Put This Value in a Global Set")
            for c in r["choices"]:
                sub.addAction(c["name"], lambda s=c["sid"]: self.give(key, s))
        if m.isEmpty():
            m.addAction("Nothing to put back").setEnabled(False)
        return m


# ------------------------------------------------------------------ a style or a Quick Part
def read(host, kind, lib=None):
    """{key: its row} for the styles or Quick Parts of the set in view ({} when that cannot be read)."""
    try:
        return {r["key"]: r for r in SV.rows(place(host), kind, lib=lib)}
    except Exception:  # noqa: BLE001  the list itself still shows
        diag.swallowed()
        return {}


def key_of(page, pid):
    """The value key of a row on Styles (an item id) or Quick Parts ("d:..." or "q:...")."""
    import sectiondesigns as SDZ
    if not pid:
        return ""
    if pid.startswith("d:"):
        x = SDZ.get(page.host.config_dir, pid[2:])
        return f"{SV.PART}:d:{x['shelf']}:{SV._name_key(x['name'])}" if x else ""
    it = page.lib.get(pid[2:] if pid.startswith("q:") else pid)
    if it is None:
        return ""
    n = SV._name_key(page.lib.base_of(it))
    return f"{SV.PART}:q:{n}" if pid.startswith("q:") else f"{SV.STYLE}:{n}"


class ItemStrip(QFrame):
    """Over the list: the one selected, whose it is, and what the other sets have by that name."""

    def __init__(self, page, kind, change):
        super().__init__()
        self.page, self.kind, self.change, self.rows, self.key = page, kind, change, {}, ""
        self.setObjectName("setStrip")
        D.themed(self, lambda t: f"QFrame#setStrip{{background:{t['surface']};border:1px solid {t['border']};border-radius:6px}}")
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["m"], 6, D.SPACE["m"], 6); h.setSpacing(D.SPACE["s"])
        self.name = D.label("", None, wrap=False); h.addWidget(self.name)
        self.pick = QComboBox(); self.pick.setFixedWidth(PICK_W); self.pick.activated.connect(lambda _i: self.picked()); h.addWidget(self.pick)
        self.came = D.label("", "muted"); h.addWidget(self.came, 1)
        self.take = D.button("Take", None, lambda: self.choose(self.rows[self.key]["set"])); h.addWidget(self.take)
        self.hide()

    def reread(self):
        self.rows = read(self.page.host, self.kind, getattr(self.page, "lib", None))

    def words(self, pid):
        """For the item's own row in the list."""
        r = self.rows.get(key_of(self.page, pid))
        if r is None:
            return ""
        return f"{r['set_name']} has a newer one" if r["state"] == SV.MOVED else f"Comes from {r['from']}" if r["state"] == SV.FROM else r["from"]

    def show_item(self, pid):
        self.key = key_of(self.page, pid)
        r = self.rows.get(self.key)
        self.setVisible(r is not None)
        if r is None:
            return None
        pl = place(self.page.host)
        self.name.setText(r["name"]); self.pick.setAccessibleName(r["name"])
        fill_pick(self.pick, pl, r, "Change It Here...", "Word file")
        moved = r["state"] == SV.MOVED
        self.came.setText(f"{r['set_name']} changed since" if moved else r["from"])
        self.take.setVisible(moved)
        self.take.setText(f"Take It from {r['set_name']}" if moved else "Take")
        return r

    def picked(self):
        what, sid = self.pick.currentData() or (KEEP, "")
        if what == SET:
            return self.choose(sid)
        if what == NEWV:
            self.show_item(self.page.cur_item())                # the dropdown says again what is in use
            return self.change()
        return None

    def choose(self, sid):
        ok = SV.choose(place(self.page.host), self.key, sid)
        diag.activity("set_item_taken")
        keep = self.key
        self.page.refresh()
        self.page.select(next((i for i in self.page.row_ids if key_of(self.page, i) == keep), ""))
        return ok


def bring_others(page, kind, run=True, keys=None):
    """What other Global sets have and this one does not, ticked to come in. Returns how many came in (the dialog when
    run is off and no keys are named)."""
    pl = place(page.host)
    rows = SV.missing(pl, kind)
    what = "styles" if kind == SV.STYLE else "Quick Parts"
    if not rows:
        page.host.status(f"The Global sets have no other {what}.")
        return 0
    d = QDialog(page); d.setWindowTitle("Bring in from Another Set"); d.resize(460, 440)
    v = QVBoxLayout(d)
    v.addWidget(D.label(f"Tick the {what} {own_name(pl)} should have too. Each comes in as that set has it now.", None))
    lst = d.list = QListWidget(); v.addWidget(lst, 1)
    for r in rows:
        for c in r["choices"]:
            it = QListWidgetItem(f"{r['name']} ({c['name']})"); it.setData(Qt.UserRole, (r["key"], c["sid"])); it.setToolTip(c["words"])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable); it.setCheckState(Qt.Unchecked); lst.addItem(it)
    h = QHBoxLayout(); h.addStretch(1); h.addWidget(D.button("Cancel", None, d.reject)); h.addWidget(D.button("Bring In", "primary", d.accept)); v.addLayout(h)
    if keys is None:
        if not run:
            return d
        if d.exec() != QDialog.Accepted:
            return 0
        keys = [lst.item(i).data(Qt.UserRole) for i in range(lst.count()) if lst.item(i).checkState() == Qt.Checked]
    n = len({k for k, s in keys if SV.choose(pl, k, s)})        # the same name from two sets: the last one ticked
    if n:
        diag.activity("set_items_brought_in", n=n)
        page.refresh()
        page.host.toast(f"{n} came in.")
    return n
