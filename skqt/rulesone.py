"""The Rules page's own view (RU2 of claude/stationkeeper-rules-direction.md, his card of 2026-12-18 20:30 MT: "One Rules
page, two tabs"). Writing and Look, for the Global Standards or this effort; one row per rule (its sentence, its value or
a lock or a switch, where the value came from); a side panel on the selected rule: the value to change, an example,
the sources in order, what a change reaches and how the rule is kept. Fixed rules have no switch; an effort sets one
aside only as the customer asks, saying where (RQ2). The values live in ruleset (and, for look values, where Formatting
and Effort Formatting keep them). Rules only; nothing leaves the PC.

RF1 (open item 213, his card of 2026-12-20 16:35 MT, "Yes, macros flag on every run"): Show menus above the list, From
(Chicago or Ours: what a rule belongs to), Category (a heading) and Affects (the tools a rule reaches), and an Affects
column. A value changed for an effort is confirmed first and marks the row Set for effort; the Set for effort filter is
there only while at least one rule is set for the effort, and goes when every one is back to the standard."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QFrame, QHBoxLayout, QHeaderView, QInputDialog,
                               QLabel, QMessageBox, QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

import diag
import ruleset as RS
from . import design as D

LOCK = "Fixed"
ALL_FROM, ALL_CATS, ALL_AFFECTS = "From: all", "Category: all", "Affects: all"
FROM_CHOICES = ("Chicago", RS.OURS)


def value_cell(r):
    """What the Value column shows: the value, On or Off, or Fixed."""
    if r["kind"] == RS.FIXED:
        return LOCK if r["on"] else "Set aside (customer)"
    if r["kind"] == RS.SWITCH:
        return "On" if r["on"] else "Off"
    return RS._show(r["value"]) or "not set"


class RulesView(QWidget):
    def __init__(self, host):
        super().__init__()
        self.host = host
        self.tab = RS.WRITING
        self.scope = "standards"                                  # "standards" | "effort"
        self.rows = []
        self.current = None
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        bar = QHBoxLayout(); bar.setSpacing(D.SPACE["s"])
        self.b_writing = QPushButton("Writing"); self.b_look = QPushButton("Look")
        for b, t in ((self.b_writing, RS.WRITING), (self.b_look, RS.LOOK)):
            b.setCheckable(True); b.setAutoExclusive(True); b.clicked.connect(lambda _c=False, t=t: self.show_tab(t))
            bar.addWidget(b)
        bar.addStretch(1)
        bar.addWidget(D.label("Rules for", "label", wrap=False))
        self.scope_box = QComboBox(); self.scope_box.currentIndexChanged.connect(lambda _i: self.set_scope(self.scope_box.currentData()))
        bar.addWidget(self.scope_box)
        self.b_make = D.button("Make template", "primary", lambda: self.make_template(),
                               "A Word template (.dotx) built from the rules in use")     # RU4 (4.246.0): Rules' main button
        bar.addWidget(self.b_make)
        v.addLayout(bar)
        v.addLayout(self._build_show())
        split = QSplitter(Qt.Horizontal); v.addWidget(split, 1)
        self.t = QTableWidget(0, 4)
        self.t.setHorizontalHeaderLabels(["Rule", "Value", "From", "Affects"])
        self.t.verticalHeader().setVisible(False); self.t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows); self.t.setSelectionMode(QAbstractItemView.SingleSelection)
        self.t.setWordWrap(True)
        h = self.t.horizontalHeader(); h.setSectionResizeMode(0, QHeaderView.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeToContents); h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.t.currentCellChanged.connect(lambda r, _c, _pr, _pc: self.pick_row(r))
        split.addWidget(self.t)
        split.addWidget(self._build_panel())
        split.setSizes([640, 380])
        self.b_writing.setChecked(True)

    # ------------------------------------------------------------ RF1: the Show menus
    def _build_show(self):
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"])
        row.addWidget(D.label("Show", "label", wrap=False))
        self.f_from = QComboBox(); self.f_from.addItem(ALL_FROM, "")
        for x in FROM_CHOICES:
            self.f_from.addItem(x, x)
        self.f_from.setToolTip("What a rule belongs to: Chicago or Ours")
        self.f_cat = QComboBox(); self.f_cat.addItem(ALL_CATS, "")
        self.f_cat.setToolTip("One heading of the list")
        self.f_aff = QComboBox(); self.f_aff.addItem(ALL_AFFECTS, "")
        for x in RS.AFFECTS:
            self.f_aff.addItem(x, x)
        self.f_aff.setToolTip("The tools and outputs a rule reaches")
        for b in (self.f_from, self.f_cat, self.f_aff):
            b.currentIndexChanged.connect(lambda _i: self.fill())
            row.addWidget(b)
        self.f_set = QCheckBox(RS.SET_FOR_EFFORT)
        self.f_set.setToolTip("Only the rules whose value is set for this effort")
        self.f_set.toggled.connect(lambda _on: self.fill())
        self.f_set.setVisible(False)
        row.addWidget(self.f_set)
        row.addStretch(1)
        return row

    def _cats(self, rows):
        """Category: the headings of this tab, in list order; the one chosen stays while it is there."""
        keep = self.f_cat.currentData() or ""
        names = []
        for r in rows:
            if r["group"] not in names:
                names.append(r["group"])
        if [self.f_cat.itemData(i) for i in range(1, self.f_cat.count())] != names:
            self.f_cat.blockSignals(True)
            self.f_cat.clear(); self.f_cat.addItem(ALL_CATS, "")
            for n in names:
                self.f_cat.addItem(n, n)
            self.f_cat.setCurrentIndex(max(0, self.f_cat.findData(keep)))
            self.f_cat.blockSignals(False)

    def _set_count(self):
        """The Set for effort filter shows only while at least one rule is set for this effort (his words of
        2026-12-20 16:34 MT: "If the vlue is reset, the effort filter goes away")."""
        n = 0
        if self.scope == "effort":
            try:
                n = len(RS.set_for_effort(self.host.config_dir, self.host.ws))
            except Exception:  # noqa: BLE001
                diag.swallowed()
        self.f_set.blockSignals(True)
        if n == 0:
            self.f_set.setChecked(False)
        self.f_set.setText(f"{RS.SET_FOR_EFFORT} ({n})")
        self.f_set.setVisible(n > 0)
        self.f_set.blockSignals(False)
        return n

    def shown(self, r):
        """True when a rule passes the Show menus."""
        frm, cat, aff = self.f_from.currentData() or "", self.f_cat.currentData() or "", self.f_aff.currentData() or ""
        if frm and not (r.get("shown") or "").startswith(frm):
            return False
        if cat and r["group"] != cat:
            return False
        if aff and aff not in (r.get("affects") or ()):
            return False
        if self.f_set.isChecked() and not r.get("set"):
            return False
        return True

    # ------------------------------------------------------------ the side panel
    def _build_panel(self):
        self.panel = QFrame(); self.panel.setProperty("card", True)
        p = QVBoxLayout(self.panel); p.setContentsMargins(D.SPACE["l"], D.SPACE["l"], D.SPACE["l"], D.SPACE["l"])
        p.setSpacing(D.SPACE["s"])
        self.p_text = D.label("Select a rule to see its value, where it came from and how it is kept.", "title")
        p.addWidget(self.p_text)
        self.p_kind = D.label("", "muted"); p.addWidget(self.p_kind)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"])
        self.p_value = QComboBox(); self.p_value.setEditable(True); self.p_value.setMinimumWidth(160)
        self.b_set = D.button("Use this value", None, lambda: self.use_value())
        self.b_reset = D.button("Back to the Global Standards", "ghost", lambda: self.reset_value())
        row.addWidget(self.p_value, 1); row.addWidget(self.b_set); p.addLayout(row)
        p.addWidget(self.b_reset)
        self.p_on = QCheckBox("On"); self.p_on.toggled.connect(lambda on: self.switch(on)); p.addWidget(self.p_on)
        self.b_except = D.button("Set aside as the customer asks...", "ghost", lambda: self.ask_exception(),
                                 "A fixed rule has no switch; this effort sets it aside only where the customer asks")
        p.addWidget(self.b_except)
        self.b_where = D.button("Change it", "ghost", lambda: self.open_where())
        p.addWidget(self.b_where)
        self.p_limit = D.label("", None); self.p_limit.setStyleSheet(f"color:{D.color('crit').name()}")
        p.addWidget(self.p_limit)
        self.b_fit = D.button("Fit to", None, lambda: self.fit())
        p.addWidget(self.b_fit)
        self.p_info = QLabel(""); self.p_info.setTextFormat(Qt.RichText); self.p_info.setWordWrap(True)
        self.p_info.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        p.addWidget(self.p_info, 1)
        return self.panel

    # ------------------------------------------------------------ filling
    def refresh(self):
        ws = self.host.ws
        self.scope_box.blockSignals(True)
        self.scope_box.clear()
        self.scope_box.addItem("Global Standards", "standards")
        if ws is not None:
            self.scope_box.addItem(self.host.effort_name or "This effort", "effort")
        if self.scope == "effort" and ws is None:
            self.scope = "standards"
        self.scope_box.setCurrentIndex(max(0, self.scope_box.findData(self.scope)))
        self.scope_box.blockSignals(False)
        self.sync()
        self.fill()

    def sync(self):
        """RU3: what the customer requires and page-limited, from Shred's submission requirements, kept on the effort."""
        return RS.refresh_effort(self.host.ws)

    def _ws(self):
        return self.host.ws if self.scope == "effort" else None

    def fill(self):
        keep = self.current["id"] if self.current else None
        try:
            self.rows = [r for r in RS.rules(self.host.config_dir, self._ws()) if r["tab"] == self.tab]
        except Exception:  # noqa: BLE001
            diag.swallowed()
            self.rows = []
        self._cats(self.rows)
        self._set_count()
        self.t.blockSignals(True)
        self.t.clearSpans()
        self.t.setRowCount(0)
        last, pick = None, -1
        for r in self.rows:
            if not self.shown(r):
                continue
            if r["group"] != last:
                last = r["group"]
                i = self.t.rowCount(); self.t.insertRow(i)
                g = QTableWidgetItem(last); f = g.font(); f.setBold(True); g.setFont(f); g.setFlags(Qt.ItemIsEnabled)
                self.t.setItem(i, 0, g); self.t.setSpan(i, 0, 1, 4)
            i = self.t.rowCount(); self.t.insertRow(i)
            a = QTableWidgetItem(r["text"]); a.setData(Qt.UserRole, r["id"])
            a.setToolTip((r["label"] + ": " if r.get("label") and r["id"].startswith("R") else "") + r["text"])
            self.t.setItem(i, 0, a)
            vc = QTableWidgetItem(value_cell(r) + (f"  ({RS.SET_FOR_EFFORT.lower()})" if r.get("set") else ""))
            if r.get("set"):                                     # RF1: the mark, and the standard it departs from
                f = vc.font(); f.setBold(True); vc.setFont(f)
                vc.setToolTip(f"Set for this effort. The standard: {RS.standard_text(r)}.")
            if r.get("breaks"):                                  # RU3 (his card RQ3): red, one click to fit
                vc.setForeground(D.color("crit")); vc.setToolTip(f"The customer requires {r.get('limit_said') or r.get('limit')}")
            self.t.setItem(i, 1, vc)
            self.t.setItem(i, 2, QTableWidgetItem(r.get("shown") or r["source"]))     # TE5: what it belongs to, "Chicago 9.20" or "Ours"
            self.t.setItem(i, 3, QTableWidgetItem(", ".join(r.get("affects") or ())))   # RF1
            if r["id"] == keep:
                pick = i
        if self.t.rowCount() == 0 and self.rows:
            self.t.insertRow(0)
            e = QTableWidgetItem("No rules match what Show is set to."); e.setFlags(Qt.ItemIsEnabled)
            self.t.setItem(0, 0, e); self.t.setSpan(0, 0, 1, 4)
        self.t.resizeRowsToContents()
        self.t.blockSignals(False)
        if pick >= 0:
            self.t.setCurrentCell(pick, 0)
            self.pick_row(pick)
        else:
            self.current = None
            self.show_rule(None)

    def show_tab(self, tab):
        self.tab = tab
        (self.b_writing if tab == RS.WRITING else self.b_look).setChecked(True)
        self.current = None
        self.fill()

    def set_scope(self, scope):
        self.scope = scope or "standards"
        self.fill()

    def row_of(self, rid):
        for i in range(self.t.rowCount()):
            it = self.t.item(i, 0)
            if it is not None and it.data(Qt.UserRole) == rid:
                return i
        return -1

    def select(self, rid):
        """Show a rule (a Copy Review finding opens its rule here)."""
        r = RS.get(self.host.config_dir, rid, self._ws())
        if r is None:
            return None
        if r["tab"] != self.tab:
            self.show_tab(r["tab"])
        i = self.row_of(rid)
        if i < 0:                                                # RF1: a rule Show hides is shown with every rule
            self.clear_show()
            i = self.row_of(rid)
        if i >= 0:
            self.t.setCurrentCell(i, 0)
            self.pick_row(i)
        return self.current

    def clear_show(self):
        for b in (self.f_from, self.f_cat, self.f_aff):
            b.blockSignals(True); b.setCurrentIndex(0); b.blockSignals(False)
        self.f_set.blockSignals(True); self.f_set.setChecked(False); self.f_set.blockSignals(False)
        self.fill()

    def pick_row(self, i):
        it = self.t.item(i, 0) if i >= 0 else None
        rid = it.data(Qt.UserRole) if it is not None else None
        self.current = next((r for r in self.rows if r["id"] == rid), None)
        self.show_rule(self.current)

    def show_rule(self, r):
        eff = self.scope == "effort"
        for w in (self.p_value, self.b_set, self.b_reset, self.p_on, self.b_except, self.b_where, self.p_limit, self.b_fit):
            w.setVisible(False)
        if r is None:
            self.p_text.setText("Select a rule to see its value, where it came from and how it is kept.")
            self.p_kind.setText(""); self.p_info.setText("")
            return
        self.p_text.setText(r["text"] + (f"\n{RS.SET_FOR_EFFORT}: {RS.effort_text(r)}. The standard: {RS.standard_text(r)}."
                                         if r.get("set") else ""))
        kinds = {RS.FIXED: "Fixed: no switch, for anyone. " + ("An effort sets it aside only where the customer asks." if not eff else ""),
                 RS.CHOICE: "Our choice: one value, changed here.", RS.SWITCH: "On or off."}
        self.p_kind.setText(kinds[r["kind"]])
        if r["kind"] == RS.CHOICE:
            self.p_value.blockSignals(True); self.p_value.clear()
            opts = [RS._show(c) for c in (r.get("choices") or r.get("options") or ())]
            self.p_value.addItems(opts)
            self.p_value.setCurrentText(RS._show(r["value"]))
            self.p_value.blockSignals(False)
            self.p_value.setVisible(True); self.b_set.setVisible(True)
            self.b_reset.setVisible(eff and r["source"] == "This effort")
        elif r["kind"] == RS.SWITCH:
            self.p_on.blockSignals(True); self.p_on.setChecked(r["on"]); self.p_on.blockSignals(False)
            self.p_on.setText("On for this effort" if eff else "On for every effort")
            self.p_on.setVisible(True)
        elif eff:
            self.b_except.setText("Follow the rule again" if r["source"] == "Customer" else "Set aside as the customer asks...")
            self.b_except.setVisible(True)
        if r.get("breaks") and eff:
            self.p_limit.setText(f"Breaks the customer's limit: {r.get('limit_said') or r.get('limit')}"
                                 + (f" ({r['limit_where']})" if r.get("limit_where") else "") + ".")
            self.b_fit.setText(f"Fit to {RS._show(r.get('fit'))}")
            self.p_limit.setVisible(True); self.b_fit.setVisible(True)
        if (r.get("where_key") or ("",))[0]:
            from .rulespage import _where_text
            self.b_where.setText("Change it: " + _where_text(r["where_key"]))
            self.b_where.setVisible(True)
        self.p_info.setText(self.info_html(r))

    def open_where(self):
        r = self.current
        rp = getattr(self.host, "rules_page", None)
        if r is None or not (r.get("where_key") or ("",))[0] or rp is None:
            return None
        return rp.open_where(r["where_key"])

    def info_html(self, r):
        e = html.escape
        parts = []
        if r.get("example"):
            parts.append(f"<p><b>Example</b><br>{e(r['example'])}</p>")
        src = []
        for s in RS.SOURCES:
            mark = "&#9654; " if s == r["source"] else ""
            name = RS.SET_FOR_EFFORT if s == "This effort" else s          # RF1: the effort's own value is Set for effort
            if s == "Chicago":
                say = ("CMOS " + r["chicago"]) if r["chicago"] else "says nothing here"
            elif s == "Customer" and r.get("limit") is not None:
                say = "requires " + e(str(r.get("limit_said") or r["limit"])) + (f" ({e(r['limit_where'])})" if r.get("limit_where") else "")
            elif s == r["source"]:
                say = "in use" + (f": {e(r['customer'])}" if s == "Customer" and r.get("customer") else "")
            else:
                say = ""
            src.append(f"{mark}{e(name)}{(': ' + say) if say else ''}")
        parts.append("<p><b>Where the value comes from, in order</b><br>" + "<br>".join(src) + "</p>")
        reach = r.get("reach") or ("Copy Review and the Technical Edit macros in Word, which read this one list"
                                   if r["tab"] == RS.WRITING else "Audit, Fix a Copy and the template")
        parts.append(f"<p><b>A change reaches</b><br>{e(reach)}</p>")
        parts.append(f"<p><b>How it is kept</b><br>{e(r['kept'] or '')}</p>")
        if r["tab"] == RS.LOOK and r.get("where"):
            parts.append(f"<p><b>Kept in</b><br>{e(r['where'])}</p>")
        return "".join(parts)

    # ------------------------------------------------------------ changes
    def _done(self, what):
        diag.activity("rule_changed")
        self.fill()
        rp = getattr(self.host, "rules_page", None)
        if rp is not None and getattr(rp, "view", None) is self:
            rp.fill_summary()
        try:
            self.host.status("Saved. " + ("This effort only." if self.scope == "effort" else "Every effort reads it now."))
        except Exception:  # noqa: BLE001
            pass

    def confirm_set(self, r, new):
        """RF1 (his words of 2026-12-20 16:34 MT: "If the value is changed for the effort, the app needs to cnfirm
        this"): a value that departs from the standard for this effort is asked first. True to go ahead."""
        name = self.host.effort_name or "this effort"
        msg = (f"{r['text']}\n\nThe standard ({r.get('shown') or RS.OURS}): {RS.standard_text(r)}\nFor {name}: {new}\n\n"
               f"Only {name} changes; every other effort keeps the standard. The rule shows {RS.SET_FOR_EFFORT} until "
               "you put it back, and the Word macros name it on every run.")
        b = QMessageBox.question(self, f"{RS.SET_FOR_EFFORT}?", msg, QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel)
        return b == QMessageBox.Yes

    def _departs(self, r, v):
        """The value typed, as kept, when it differs from the standard for an effort (asked first); None otherwise."""
        if self.scope != "effort" or r.get("preset"):
            return None
        got = RS.typed_look(r["field"], v) if r["tab"] == RS.LOOK else RS.readable(r["id"], v)
        if got is None or got == r.get("std_value"):
            return None
        return got

    def use_value(self, text=None):
        r = self.current
        if r is None or r["kind"] != RS.CHOICE:
            return None
        v = self.p_value.currentText() if text is None else text
        new = self._departs(r, v)
        if new is not None and RS._show(new) != RS._show(r.get("value")) and not self.confirm_set(r, RS._show(new)):
            return None
        if r.get("preset"):
            got = RS.set_preset(self.host.config_dir, r["preset"], v)
        elif r["tab"] == RS.LOOK:
            got = RS.set_look(self.host.config_dir, r["field"], v, self._ws())
        else:
            got = RS.set_value(self.host.config_dir, r["id"], v, self._ws())
        self._done("value")
        return got

    def fit(self):
        """Fit to: this effort's value set to the nearest that meets the customer's limit (nothing else changes)."""
        r = self.current
        if r is None or not r.get("breaks") or self.scope != "effort":
            return None
        if r.get("fit") != r.get("std_value") and not self.confirm_set(r, RS._show(r.get("fit"))):
            return None
        got = RS.fit(self.host.config_dir, r["id"], self.host.ws)
        self._done("fit")
        return got

    def make_template(self, folder=None, name=None, word=None):
        """Make template: from the rules in use (the Global Standards, or this effort with its presets and own values)."""
        import os, sys
        rp = getattr(self.host, "prodstd_page", None)
        if rp is not None and hasattr(rp, "template_ready") and not rp.template_ready():
            return None
        ws = self._ws()
        if name is None:
            name = (self.host.effort_name if ws is not None else "Global Standards") or "Template"
        if folder is None:
            folder = rp.template_folder() if rp is not None and hasattr(rp, "template_folder") else os.path.expanduser("~")
        if word is None and sys.platform.startswith("win"):
            import prodword
            word = prodword.update_fields
        self.host.status("Making the template...")
        try:
            job = RS.make_template(self.host.config_dir, ws, folder, name, word=word)
        except Exception as e:  # noqa: BLE001
            diag.swallowed()
            self.host.status(f"The template was not made ({type(e).__name__}).")
            return None
        if ws is not None:
            try:
                import templatereg as TR
                TR.note_on_effort(ws, job.template_name, TR.latest(self.host.config_dir, job.template_name))
            except Exception:  # noqa: BLE001
                diag.swallowed()
        diag.activity("rules_template_made")
        self.host.status(f"Template made from the rules in use: {os.path.basename(job.copy)} in {os.path.dirname(job.copy)}.")
        return job

    def reset_value(self):
        r = self.current
        if r is None or self.scope != "effort":
            return None
        if r["tab"] == RS.LOOK:
            got = RS.set_look(self.host.config_dir, r["field"], None, self._ws())
        else:
            got = RS.set_value(self.host.config_dir, r["id"], None, self._ws())
        self._done("reset")
        return got

    def switch(self, on):
        r = self.current
        if r is None or r["kind"] != RS.SWITCH:
            return None
        if self.scope == "effort" and on != r.get("std_on", r["on"]) and not self.confirm_set(r, "On" if on else "Off"):
            self.p_on.blockSignals(True); self.p_on.setChecked(r["on"]); self.p_on.blockSignals(False)
            return None
        got = RS.set_on(self.host.config_dir, r["id"], on, self._ws())
        self._done("switch")
        return got

    def ask_exception(self, where=None):
        r = self.current
        if r is None or r["kind"] != RS.FIXED or self.scope != "effort":
            return False
        if r["source"] == "Customer":
            where = ""
        elif where is None:
            name = self.host.effort_name or "this effort"
            where, ok = QInputDialog.getText(self, f"{RS.SET_FOR_EFFORT}: set aside as the customer asks",
                                             f"{r['text']}\nThe standard: followed. For {name}: set aside, and every "
                                             "other effort keeps it.\n\nWhere does the customer ask for this? "
                                             "(document, section, page)")
            if not ok or not where.strip():
                return False
        RS.set_exception(self.host.ws, r["id"], where)
        self._done("exception")
        return True
