"""Editing an effort's stages (2.92.0; 2.93.0 date pickers and times; 3.82.0 one row at a time): the stage table (name,
when it starts, when it ends, gate, color) with the selected stage's panel beside it, Up, Down, + Stage and Remove, shared by Effort Record and Effort Home's Edit stages... 4.80.0 (E3): four columns, drag to reorder the stages still ahead, remove that asks, and the lock for anyone but the proposal manager. A stage's start
and end are picked from a calendar, with an optional time (a stage without a time starts at the start of its day and
ends at the end of it). The gate choices are the team's (Settings > Stages, gates and roles). The current stage cannot
be removed. The rules are the effort record's. Nothing leaves the PC."""
import datetime
import re

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QCalendarWidget, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView,
                               QMenu, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QWidgetAction)
import diag
import effortrec as R
from . import design as D
from counted import s as _pl

ANY = "Any time"


def clear_table(t):
    """Empty a table whose cells hold widgets: the old widgets are hidden at once (Qt deletes them a moment later, and
    until then a hidden one could show again over the new rows)."""
    for i in range(t.rowCount()):
        for c in range(t.columnCount()):
            w = t.cellWidget(i, c)
            if w is not None:
                w.hide()
    t.setRowCount(0)


def set_cell_widget(t, i, c, w):
    old = t.cellWidget(i, c)
    if old is not None:
        old.hide()
    t.setCellWidget(i, c, w)


def times():
    """The times offered: every half hour (any other can be typed, like 8:15 AM)."""
    return [ANY] + [nice_hm(f"{h:02d}:{m:02d}") for h in range(24) for m in (0, 30)]


def nice_hm(hm):
    """'14:30' -> '2:30 PM' ('' -> 'Any time')."""
    if not hm:
        return ANY
    h, m = int(hm[:2]), int(hm[3:5])
    return f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


def parse_hm(text):
    """'2:30 PM', '2:30pm', '14:30', '2 pm', 'Any time' or '' -> 'HH:MM' or '' (None when not understood)."""
    t = " ".join(str(text or "").lower().replace(".", "").split())
    if not t or t == ANY.lower():
        return ""
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm|a|p)?", t)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "")[:1]
    if mi > 59 or h > 23 or (ap and not 1 <= h <= 12):
        return None
    if ap == "p" and h != 12:
        h += 12
    elif ap == "a" and h == 12:
        h = 0
    return f"{h:02d}:{mi:02d}"


class WhenCell(QWidget):
    """A date picked from a calendar ('Not set' until one is) and an optional time."""
    changed = Signal()

    def __init__(self, date_iso="", hm="", end=False):
        super().__init__()
        self.end = end
        h = QHBoxLayout(self); h.setContentsMargins(2, 1, 2, 1); h.setSpacing(4)
        self.btn = QPushButton(); self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setToolTip("Pick the date from a calendar")
        self.btn.clicked.connect(lambda: self.pick())               # 4.353.1: not the button's tick, which kept the calendar shut
        h.addWidget(self.btn, 3)
        self.time = QComboBox(); self.time.setEditable(True); self.time.addItems(times())
        self.time.setToolTip("Optional: when on that day the stage " + ("ends" if end else "starts") +
                             ". Without one it " + ("ends at the end of the day." if end else "starts at the start of the day."))
        self.time.currentTextChanged.connect(lambda _t: self.changed.emit())
        h.addWidget(self.time, 2)
        self._date = None
        self.set_value(date_iso, hm)

    def set_value(self, date_iso="", hm=""):
        self._date = R.parse_date(date_iso) if date_iso else None
        self.time.setCurrentText(nice_hm(hm) if hm else ANY)
        self._show()

    def set_date(self, d):
        self._date = d
        self._show()
        self.changed.emit()

    def _show(self):
        d = self._date
        self.btn.setText(f"{d.strftime('%b')} {d.day}, {d.year}" if d else "Not set")
        self.btn.setStyleSheet("" if d else f"color:{D.tokens()['muted']};font-style:italic;")
        self.time.setEnabled(d is not None)

    def pick(self, run=True):
        m = QMenu(self)
        cal = QCalendarWidget(); cal.setGridVisible(False)
        d = self._date or datetime.date.today()
        cal.setSelectedDate(QDate(d.year, d.month, d.day))
        wa = QWidgetAction(m); wa.setDefaultWidget(cal); m.addAction(wa)
        cal.clicked.connect(lambda q: (self.set_date(datetime.date(q.year(), q.month(), q.day())), m.close()))
        m.addSeparator()
        m.addAction("Clear the date", lambda: self.set_date(None))
        self.menu = m
        if run:
            m.exec(self.btn.mapToGlobal(self.btn.rect().bottomLeft()))
        return m

    def value(self):
        """(YYYY-MM-DD or '', HH:MM or ''); the time is None when it was typed and not understood."""
        if self._date is None:
            return "", ""
        return self._date.isoformat(), parse_hm(self.time.currentText())


def gate_box(gate=""):
    from .stagesplan import gate_short
    cb = QComboBox()
    for k, text in R.GATES.items():
        cb.addItem(gate_short(k), k)                               # 4.80.0: None, Soft, Hard, as the table says them
        about = R.GATE_ABOUT.get(k, "") or (text if text != gate_short(k) else "")
        if about:
            cb.setItemData(cb.count() - 1, about, Qt.ToolTipRole)
    cb.setCurrentIndex(max(0, cb.findData(gate)))
    return cb


def color_box(color=""):
    """3.12.0: a stage's color: Automatic (from its name and place) or one of the palette's."""
    import stagecolors as SC
    from PySide6.QtGui import QColor, QIcon, QPixmap
    cb = QComboBox()
    cb.addItem("Automatic", "")
    for name, hx in SC.PALETTE:
        pm = QPixmap(14, 14); pm.fill(QColor(hx))
        cb.addItem(QIcon(pm), name, name)
    cb.setCurrentIndex(max(0, cb.findData(color if color in SC.NAMED else "")))
    cb.setToolTip("The stage's color tints the header's top line, the stage pill and the current stage on the track")
    return cb


class StageTable(QTableWidget):
    """4.80.0 (E3): a row is dragged to a new place; moved(from, to) says where it was dropped and the editor decides
    whether it may go there (only stages still ahead move)."""
    moved = Signal(int, int)

    def dropEvent(self, e):
        src = self.currentRow()
        pos = e.position().toPoint()
        dst = self.rowAt(pos.y())
        if dst < 0:
            dst = self.rowCount() - 1
        elif pos.y() > self.visualRect(self.model().index(dst, 0)).center().y() and dst < src:
            dst += 1
        elif pos.y() < self.visualRect(self.model().index(dst, 0)).center().y() and dst > src:
            dst -= 1
        e.setDropAction(Qt.IgnoreAction); e.accept()                 # the table never moves cells by itself
        if src >= 0 and dst != src:
            self.moved.emit(src, dst)


def stage_table():
    """3.82.0 (form q05, house rule 8: one editor at a time): the stages as plain rows; the selected one is edited in the
    panel beside it (stage_panel). 4.80.0 (E3): Stage, Planned start, Planned end and Gate; the color is in the panel;
    a stage still ahead is dragged to move it."""
    t = StageTable(0, 4); t.setHorizontalHeaderLabels(["Stage", "Planned start", "Planned end", "Gate"])
    t.verticalHeader().setVisible(False); t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setDragEnabled(True); t.setAcceptDrops(True); t.viewport().setAcceptDrops(True)
    t.setDragDropMode(QAbstractItemView.InternalMove); t.setDropIndicatorShown(True)
    t.setDragDropOverwriteMode(False)
    hh = t.horizontalHeader()
    for i, w in enumerate((170, 170, 170, 200)):
        t.setColumnWidth(i, w)
        hh.setSectionResizeMode(i, QHeaderView.Interactive)
    hh.setSectionResizeMode(3, QHeaderView.Stretch)            # the gate takes what is left; the name stays readable
    t.verticalHeader().setDefaultSectionSize(30)
    t.setProperty("sk_rows_fixed", True)
    return t


def when_text(d, tm):
    """('2030-01-10', '8:00 AM') -> 'Jan 10, 2030, 8:00 AM'; no date: 'Not set'."""
    x = R.parse_date(d) if d else None
    if x is None:
        return "Not set"
    hm = parse_hm(tm)
    return f"{x.strftime('%b')} {x.day}, {x.year}" + (f", {nice_hm(hm)}" if hm else (f", {tm} (not understood)" if hm is None else ""))


class StagePanel(QWidget):
    """The selected stage's name, start, end, gate and color (3.82.0)."""

    def __init__(self):
        super().__init__()
        from PySide6.QtWidgets import QFormLayout, QLineEdit
        f = QFormLayout(self); f.setContentsMargins(D.SPACE["s"], 0, 0, 0); f.setSpacing(D.SPACE["s"])
        self.title = D.label("Pick a stage to change it", "muted"); f.addRow(self.title)
        self.name = QLineEdit(); f.addRow("Stage", self.name)
        self.start = WhenCell(); f.addRow("Starts", self.start)
        self.end = WhenCell(end=True); f.addRow("Ends", self.end)
        self.gate = gate_box(); f.addRow("Gate", self.gate)
        self.color = color_box(); f.addRow("Color", self.color)
        self.setMinimumWidth(320)


class StageTableMixin:
    """Needs self.stage_table, self.rec (an effort record), self.host and self.refresh(). stage_editor() makes the table
    and its panel; the rows keep their values in the Stage cell, so the table is the one copy until Save."""
    VALS = Qt.UserRole + 2

    def stage_editor(self):
        w = QWidget()
        h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(D.SPACE["m"])
        self.stage_table = stage_table()
        self.stage_panel = P = StagePanel()
        h.addWidget(self.stage_table, 3); h.addWidget(P, 2)
        self._panel_row = -1
        self._loading = False
        self.stage_table.currentCellChanged.connect(lambda r, _c, _pr, _pc: self._load_panel(r))
        self.stage_table.itemChanged.connect(self._item_changed)
        self.stage_table.moved.connect(self.move_row_to)              # 4.80.0: drag to reorder
        self._stages_locked = False
        P.name.textEdited.connect(lambda _t: self._panel_changed())
        P.start.changed.connect(self._panel_changed); P.end.changed.connect(self._panel_changed)
        P.gate.currentIndexChanged.connect(lambda _i: self._panel_changed())
        P.color.currentIndexChanged.connect(lambda _i: self._panel_changed())
        self._load_panel(-1)
        return w

    def fill_stages(self, r):
        t = self.stage_table
        cur = t.currentRow()
        self._loading = True
        clear_table(t)
        from .stagesplan import passed_at
        for s in r.stages:
            self._stage_row(s["id"], s["name"], (s.get("planned", ""), s.get("planned_time", "")),
                            (s.get("planned_end", ""), s.get("planned_end_time", "")), r.gate_id(s), s["id"] == r.data["stage"],
                            color=s.get("color", ""), passed=passed_at(r, s))
        self._loading = False
        if t.rowCount():
            t.setCurrentCell(min(max(cur, 0), t.rowCount() - 1), 0)
        self._load_panel(t.currentRow())

    def _stage_row(self, sid, name, start, end, gate, current=False, at=None, color="", passed=""):
        """start and end: (YYYY-MM-DD or '', HH:MM or '' or the time as typed)."""
        t = self.stage_table
        i = t.rowCount() if at is None else at
        was = self._loading
        self._loading = True
        t.insertRow(i)
        it = QTableWidgetItem(name); it.setData(Qt.UserRole, sid)
        it.setToolTip("Double-click to rename" + (". The current stage" if current else ". Drag to move it" if not passed else ""))
        it.setData(Qt.UserRole + 1, bool(current))
        tm = lambda x: nice_hm(x) if re.fullmatch(r"\d\d:\d\d", x or "") else (x or "")
        it.setData(self.VALS, {"start": (start[0] or "", tm(start[1] or "")), "end": (end[0] or "", tm(end[1] or "")),
                               "gate": gate or "", "color": color or "", "passed": passed or ""})
        if current:
            it.setForeground(D.color("accent"))
            f = it.font(); f.setBold(True); it.setFont(f)
        t.setItem(i, 0, it)
        for c in (1, 2, 3):
            x = QTableWidgetItem(""); x.setFlags(x.flags() & ~Qt.ItemIsEditable); t.setItem(i, c, x)
        self._show_row(i)
        self._loading = was
        return i

    def _vals(self, i):
        it = self.stage_table.item(i, 0)
        return dict(it.data(self.VALS) or {}) if it else {}

    def _show_row(self, i):
        t = self.stage_table
        v = self._vals(i)
        from .stagesplan import gate_short, passed_text
        gate = passed_text(v.get("passed", "")) if v.get("passed") and v.get("gate") else gate_short(v.get("gate", ""))
        texts = (when_text(*v.get("start", ("", ""))), when_text(*v.get("end", ("", ""))), gate)
        for c, x in zip((1, 2, 3), texts):
            t.item(i, c).setText(x)
        t.item(i, 3).setToolTip(R.GATES.get(v.get("gate", ""), "") + (f". {gate}" if v.get("passed") and v.get("gate") else ""))

    def _load_panel(self, i):
        P = self.stage_panel
        ok = 0 <= i < self.stage_table.rowCount()
        self._panel_row = i if ok else -1
        self._loading = True
        for w in (P.name, P.start, P.end, P.gate, P.color):
            w.setEnabled(ok and not self._stages_locked)
        if ok:
            v = self._vals(i)
            from .stagesplan import passed_text
            P.title.setText("The current stage" if self._is_current(i) else
                            (passed_text(self._vals(i).get("passed")) if self._vals(i).get("passed") else "The selected stage"))
            P.name.setText(self.stage_table.item(i, 0).text())
            P.start.set_value(*v["start"][:1]); P.start.time.setCurrentText(v["start"][1] or ANY)
            P.end.set_value(*v["end"][:1]); P.end.time.setCurrentText(v["end"][1] or ANY)
            P.gate.setCurrentIndex(max(0, P.gate.findData(v["gate"])))
            P.color.setCurrentIndex(max(0, P.color.findData(v["color"])))
        else:
            P.title.setText("Pick a stage to change it"); P.name.setText("")
        self._loading = False

    def _panel_changed(self):
        i = self._panel_row
        if self._loading or i < 0 or self._stages_locked:
            return
        P = self.stage_panel
        it = self.stage_table.item(i, 0)
        when = lambda w: (w.value()[0], w.time.currentText() if w.value()[0] and w.time.currentText() != ANY else "")
        self._loading = True
        if P.name.text().strip():
            it.setText(P.name.text().strip())
        it.setData(self.VALS, {**self._vals(i), "start": when(P.start), "end": when(P.end), "gate": P.gate.currentData() or "",
                               "color": P.color.currentData() or ""})
        self._show_row(i)
        self._loading = False
        self._stages_changed()

    def _stages_changed(self):
        """4.78.0: Effort Settings keeps a change a moment later; the Edit stages window keeps it on Save."""

    def _item_changed(self, it):
        if self._loading or it.column() != 0 or it.row() != self._panel_row or self._stages_locked:
            return
        self._loading = True
        self.stage_panel.name.setText(it.text())
        self._loading = False
        self._stages_changed()

    def _is_current(self, i):
        it = self.stage_table.item(i, 0)
        return bool(it and it.data(Qt.UserRole + 1))

    def _stage_values(self, i):
        """(id, name, (date, HH:MM or '' or None), (date, ...), gate); a time typed and not understood is None."""
        it = self.stage_table.item(i, 0)
        v = self._vals(i)
        p = lambda x: (x[0], parse_hm(x[1]) if x[0] else "")
        return (it.data(Qt.UserRole) if it else None, it.text() if it else "", p(v.get("start", ("", ""))),
                p(v.get("end", ("", ""))), v.get("gate", ""))

    def _stage_color(self, i):
        return self._vals(i).get("color", "")

    def set_stage(self, i, start=None, end=None, gate=None, color=None, name=None):
        """Select row i and set what is given through its panel (as a person would). start/end: (date, time text)."""
        self.stage_table.setCurrentCell(i, 0)
        P = self.stage_panel
        if name is not None:
            P.name.setText(name)
        for w, x in ((P.start, start), (P.end, end)):
            if x is not None:
                w.set_value(x[0]); w.time.setCurrentText(x[1] if len(x) > 1 and x[1] else ANY)
        if gate is not None:
            P.gate.setCurrentIndex(max(0, P.gate.findData(gate)))
        if color is not None:
            P.color.setCurrentIndex(max(0, P.color.findData(color)))
        self._panel_changed()
        return self._stage_values(i)

    def current_row(self):
        """The row of the current stage (-1 when none is marked)."""
        return next((i for i in range(self.stage_table.rowCount()) if self._is_current(i)), -1)

    def why_not_move(self, i, j):
        """4.80.0 (E3): '' when row i may go to row j, else why not. Passed stages and the current one keep their places:
        a stage's place says whether it is passed, current or ahead."""
        cur = self.current_row()
        t = self.stage_table
        if self._stages_locked:
            return "Only the proposal manager changes stages."
        if not (0 <= i < t.rowCount() and 0 <= j < t.rowCount()) or i == j:
            return "That is where it is."
        if i <= cur:
            return ("The current stage keeps its place; it moves on Overview." if i == cur else
                    "A stage already passed keeps its place.")
        if j <= cur:
            return "A stage still ahead goes after the current stage."
        return ""

    def move_row(self, d):
        return self.move_row_to(self.stage_table.currentRow(), self.stage_table.currentRow() + d)

    def move_row_to(self, i, j):
        """Move row i to row j (drag, or Earlier and Later), when why_not_move allows it."""
        t = self.stage_table
        why = self.why_not_move(i, j)
        if why:
            if why != "That is where it is.":
                self.host.status(why)
            return False
        it = t.item(i, 0)
        sid, name, cur, v = it.data(Qt.UserRole), it.text(), self._is_current(i), self._vals(i)
        self._loading = True
        t.removeRow(i)
        self._stage_row(sid, name, v["start"], v["end"], v["gate"], cur, at=j, color=v["color"], passed=v.get("passed", ""))
        self._loading = False
        t.setCurrentCell(j, 0)
        self._load_panel(j)
        self._stages_changed()
        return True

    def add_stage(self, name="New stage", at=None):
        """A new stage at the end, or at row at. Its gate is the team's default for that name (none unless set)."""
        if self._stages_locked:
            self.host.status("Only the proposal manager changes stages.")
            return -1
        i = self._stage_row(None, name, ("", ""), ("", ""), R.DEFAULT_STAGE_GATES.get(name, ""), at=at)
        self.stage_table.setCurrentCell(i, 0)
        self._load_panel(i)
        self._stages_changed()
        return i

    def add_stage_here(self, name, rename=False):
        """4.80.0 (E3) Add stage: after the selected stage, never before the current one (a new stage is still ahead)."""
        t = self.stage_table
        at = max(t.currentRow(), self.current_row()) + 1
        i = self.add_stage(name, at=at if 0 < at < t.rowCount() else None)
        if i >= 0 and rename:
            self.stage_panel.name.setFocus(); self.stage_panel.name.selectAll()
        return i

    def confirm_remove(self, name, why):
        """Asks before a stage with dates or a passed gate is removed (tests replace QMessageBox.question)."""
        from PySide6.QtWidgets import QMessageBox
        return QMessageBox.question(self, "Remove a stage", f"Remove {name}? It {why}. Its goals go with it.") == QMessageBox.Yes

    def remove_stage(self):
        t = self.stage_table
        i = t.currentRow()
        if i < 0:
            return False
        if self._stages_locked:
            self.host.status("Only the proposal manager changes stages.")
            return False
        if self._is_current(i):
            self.host.status("The current stage cannot be removed.")
            return False
        v = self._vals(i)
        dated = v.get("start", ("", ""))[0] or v.get("end", ("", ""))[0]
        why = ("has a passed gate" if v.get("passed") and v.get("gate") else "") or ("has planned dates" if dated else "")
        if why and not self.confirm_remove(t.item(i, 0).text(), why):
            return False
        t.removeRow(i)
        self._load_panel(t.currentRow())
        self._stages_changed()
        return True

    def set_stages_locked(self, locked):
        """4.80.0 (E3, decision 187): only the proposal manager changes the stages plan. Locked, the table and the panel
        look unavailable; the rows can still be picked and read."""
        self._stages_locked = bool(locked)
        t = self.stage_table
        t.setEditTriggers(QAbstractItemView.NoEditTriggers if locked else
                          (QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed))
        t.setDragEnabled(not locked)
        t.setStyleSheet(f"color:{D.tokens()['muted']};" if locked else "")
        self._load_panel(t.currentRow())

    def stage_problems(self):
        """Why the table cannot be saved ([] when it can): a time not understood, or a stage that ends before it starts."""
        out = []
        for i in range(self.stage_table.rowCount()):
            _sid, name, (ds, ts), (de, te), _g = self._stage_values(i)
            if ts is None or te is None:
                out.append(f"{name}: the time was not understood (write it like 8:00 AM)")
                continue
            if ds and de:
                a = datetime.datetime.fromisoformat(f"{ds}T{ts or '00:00'}")
                b = datetime.datetime.fromisoformat(f"{de}T{te or '23:59'}")
                if b < a:
                    out.append(f"{name} ends before it starts")
        return out

    def save_stages(self):
        r = self.rec
        if self._stages_locked:
            self.host.status("Only the proposal manager changes stages.")
            return False
        bad = self.stage_problems()
        if bad:
            self.host.status("Not saved: " + "; ".join(bad) + ".")
            return False
        rows, gates, colors = [], [], []
        for i in range(self.stage_table.rowCount()):
            sid, name, (ds, ts), (de, te), gate = self._stage_values(i)
            rows.append((sid, name, ds, de, ts if ds else "", te if de else ""))
            gates.append(gate); colors.append(self._stage_color(i))
        try:
            new = r.edit_stages(rows)
        except ValueError as e:
            self.host.status(str(e))
            return False
        for s, g, c in zip(new, gates, colors):
            r.set_gate(s["id"], g)
            r.set_stage_color(s["id"], c)                          # 3.12.0
        outside = R.Record(r.root).deadlines_outside() if hasattr(r, "root") else []
        diag.activity("qt_stages_saved")
        self.host.toast("Stages saved")
        if outside:
            self.host.status(f"{len(outside)} deadline{_pl(len(outside))} now {_pl(len(outside), 'fall', 'falls')} outside their stage's dates: "
                             + "; ".join(f"{x['stage']}: {x['text'][:40]}" for x in outside[:3]) + ".")
        self.refresh()
        return True


class StagesDialog(StageTableMixin, QDialog):
    """Effort Home > Edit stages...: rename, add, remove and reorder the effort's stages, with their dates, times and
    gates. Nothing changes until Save."""

    def __init__(self, page):
        super().__init__(page)
        self.page, self.host = page, page.host
        self.setWindowTitle(f"Stages of {self.host.effort_name}")
        self.resize(1150, 480)
        v = QVBoxLayout(self)
        v.addWidget(D.label("Pick a stage and change it beside the list. Click a date to pick it from a calendar; the time is "
                            "optional. The current stage cannot be removed. The gate choices are set in Settings > Stages, "
                            "gates and roles.", "muted"))
        v.addWidget(self.stage_editor(), 1)
        row = QHBoxLayout(); v.addLayout(row)
        for text, fn in (("Up", lambda: self.move_row(-1)), ("Down", lambda: self.move_row(1)), ("+ Stage", lambda: self.add_stage()),
                         ("Remove", lambda: self.remove_stage())):
            row.addWidget(D.button(text, None if text != "Remove" else "ghost", fn))
        row.addStretch(1)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.save); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.saved = False
        self.fill_stages(self.rec)

    @property
    def rec(self):
        return R.Record(self.host.ws.root)

    def refresh(self):
        pass

    def save(self):
        if self.save_stages():
            self.saved = True
            self.accept()
            return True
        return False


class DeadlineRow(QWidget):
    """2.93.0: a deadline for a gate goal or a task: 'Deadline' ticked, a date from a calendar, an optional time. The
    stage's dates show under it, and a deadline outside them is refused by the record with the reason."""
    changed = Signal()

    def __init__(self, due="", label="Deadline"):
        super().__init__()
        from PySide6.QtWidgets import QCheckBox, QDateEdit
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(6)
        self.has = QCheckBox(label); h.addWidget(self.has)
        self.date = QDateEdit(); self.date.setCalendarPopup(True); self.date.setDisplayFormat("MMM d, yyyy"); h.addWidget(self.date, 2)
        self.time = QComboBox(); self.time.setEditable(True); self.time.addItems(times()); h.addWidget(self.time, 1)
        self.time.setToolTip("Optional. Without a time the deadline is the end of that day.")
        w = R.parse_when(due) if due else None
        self.has.setChecked(w is not None)
        d = w.date() if w else (datetime.date.today() + datetime.timedelta(days=7))
        self.date.setDate(QDate(d.year, d.month, d.day))
        self.time.setCurrentText(nice_hm(due[11:16]) if w and "T" in due else ANY)
        for x in (self.date, self.time):
            x.setEnabled(w is not None)
        self.has.toggled.connect(lambda on: (self.date.setEnabled(on), self.time.setEnabled(on), self.changed.emit()))
        self.date.dateChanged.connect(lambda _d: (self.has.setChecked(True), self.changed.emit()))   # picking a date sets it
        self.time.currentTextChanged.connect(lambda _t: self.changed.emit())

    def set_value(self, due):
        w = R.parse_when(due) if due else None
        self.has.setChecked(w is not None)
        if w:
            self.date.setDate(QDate(w.year, w.month, w.day))
            self.time.setCurrentText(nice_hm(due[11:16]) if "T" in due else ANY)

    def value(self):
        """'' (none), 'YYYY-MM-DD', 'YYYY-MM-DDTHH:MM', or None when the time was not understood."""
        if not self.has.isChecked():
            return ""
        hm = parse_hm(self.time.currentText())
        if hm is None:
            return None
        d = self.date.date().toPython().isoformat()
        return f"{d}T{hm}" if hm else d


def window_hint(r, sid):
    """'Red team runs Nov 18, 8:00 a.m. to Nov 21, 5:00 p.m.' or a nudge to set the stage's dates."""
    s = r.stage(sid)
    if s is None:
        return ""
    w = r.window_text(s)
    return (f"{s['name']} runs {w}. A deadline has to fall inside it." if w else
            f"{s['name']} has no dates yet, so any deadline is accepted. Set them in Edit stages... to keep deadlines inside it.")
