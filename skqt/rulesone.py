"""The Rules page's own view (RU2 of claude/stationkeeper-rules-direction.md, his card of 2026-12-18 20:30 MT; rebuilt as
the central place for standards and guardrails, RC-A to RC-C, open item 215, his cards RC1 to RC5 of 2026-12-20 18:36 to
20:08 MT and his words of 18:33 MT: "remove the "make template" option ... it needs to feel connected").

- Header: a two-part switch, Global Standards | the effort open. Under it, view tabs with counts: All rules, Set for the
  effort, Breaks a customer limit, Page-limited (the Global Standards: All rules and Page-limited).
- Left: the sections Writing, Look, Graphics and Submission, the open one showing its categories, each with a count that
  follows the view, the search and the filters (rulefacets).
- Above the list: one search box and one Filter button (From, Applies, Affects, Required), the filters in use as
  removable chips, Clear all and "N of M rules" (skqt/rulesfilter.py).
- The list: Rule, Value, Slides (4.367.0: a check box, whether a writing rule is read on PowerPoint slides too), From, Applies, Required (a check box, ticked on the Global Standards by a PC that keeps them). A value the page-limited preset tightens is written under its rule; a rule
  that does not apply to the effort reads Not in force (skqt/rulecells.py draws the rows).
- The side panel: the rule, its value changed by its choice buttons (an effort's change is confirmed and marked Set for
  effort, RF1), the page-limited value (Global Standards), when it applies, whether it is Required (ticked in the list on the
  Global Standards), what it affects, how it is kept and where its value comes from.
Make template left Rules for Templates (Claude's call 1, his to change). Rules only; nothing leaves the PC."""
import html

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFrame, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QMessageBox, QPushButton, QScrollArea, QSplitter, QTabBar, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

import diag
import rulefacets as F
import rulenew as RN
import ruleguard as RG
import ruleset as RS
import slideset as SL
from . import design as D
from . import rulesnew as NW
from .rulecells import COL_APPLIES, COL_FROM, COL_MUST, COL_SLIDES, EDITABLE, GROUP, SUB, SUB_TONE, TONE, RuleCells
from .rulesfit import Fit
from .rulesfilter import FilterBar, FilterPanel, SectionNav

LOCK = "Followed"
SLIDES_OFF = "The rule is off, so slides are not read for it either."
COLS = ["Rule", "Value", "Slides", "From", "Applies", "Required"]   # his words 2026-12-20 20:36 MT: "Must column should be Required"


def value_cell(r):
    """What the Value column shows: the value, On or Off, Followed, a value read from elsewhere, or Not in force."""
    if r.get("lacking"):
        return "Not in this effort"
    if not r.get("in_force", True):
        return RG.NOT_IN_FORCE
    if r["kind"] == RS.FIXED:
        return LOCK if r["on"] else ("Set aside (customer)" if r.get("source") == "Customer" else "Off")
    if r.get("tab") == RS.WRITING and not r["on"]:              # 4.271.0: every writing rule is on or off
        return "Off"
    if r["kind"] == RS.SWITCH:
        return "On" if r["on"] else "Off"
    if r["kind"] == RG.READ:
        return r.get("shown_value") or ""
    return r.get("shown_value") or RS._show(r["value"]) or "not set"


from subreq import NOT_CONFIRMED                            # 4.303.0 (SF-1; his card of 2026-12-22, "Show it, but hold nothing")
READ_TIP = "Nobody has confirmed what the app read. Until then it is shown here and holds nothing: not Submit, the template or the macros."


def yes_no(on):
    return "Yes" if on else "No"


def standard_said(r):
    """The standard an effort's rule departs from: its value, its Slides (4.367.0), or both."""
    slides = f"Slides {yes_no(r.get('std_slides'))}"
    if not r.get("slides_set"):
        return RS.standard_text(r)
    same = r.get("value") == r.get("std_value", r.get("value")) and r.get("on") == r.get("std_on", r.get("on")) and r.get("source") != "Customer"
    return slides if same else f"{RS.standard_text(r)}, {slides}"


def pl_line(r, effort_name):
    """The smaller line under a rule the page-limited preset tightens (RC2): its value when page-limited, or, in a
    page-limited effort that uses it, the standard it tightens."""
    if not r.get("pl_key"):
        return ""
    v = RS._show(r.get("pl_value"))
    if r.get("pl_now"):
        return f"Page-limited value. Standard: {RS._show(r.get('std_value'))}"
    return f"When page-limited: {v}"


class RulesView(QWidget):
    def __init__(self, host):
        super().__init__()
        self.host = host
        self.scope = "standards"                                  # "standards" | "effort"
        self.st = F.new_state()
        self.every, self.rows, self.shred = [], [], None
        self.current = None
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(D.SPACE["s"])
        # header: the switch is the standards bar's (Global Standards | the effort, skqt/stdbar.py); the view tabs here
        head = QHBoxLayout(); head.setSpacing(0)
        self.views = QTabBar(); self.views.setDrawBase(False); self.views.setExpanding(False)
        self.views.setObjectName("rulesViews")
        D.themed(self.views, lambda t: f"QTabBar#rulesViews::tab{{border:0;border-bottom:2px solid transparent;padding:7px 12px 8px;"
                 f"margin-right:4px;background:transparent;color:{t['muted']};}}"
                 f"QTabBar#rulesViews::tab:selected{{border-bottom:2px solid {t['accent']};color:{t['text']};font-weight:600;}}"
                 f"QTabBar#rulesViews::tab:hover{{color:{t['text']};}}")
        self.views.currentChanged.connect(self._view_picked)
        head.addWidget(self.views, 1, Qt.AlignBottom)
        v.addLayout(head)
        line = QFrame(); line.setFrameShape(QFrame.HLine); line.setObjectName("rulesRule")
        D.themed(line, lambda t: f"QFrame#rulesRule{{color:{t['border']};background:{t['border']};max-height:1px;border:0;}}")
        v.addWidget(line)
        # body: sections | list | panel
        split = QSplitter(Qt.Horizontal); v.addWidget(split, 1)
        self.nav = SectionNav(); self.nav.picked.connect(self.set_nav)
        split.addWidget(self.nav)
        mid = QWidget(); mv = QVBoxLayout(mid); mv.setContentsMargins(0, 0, 0, 0); mv.setSpacing(D.SPACE["s"])
        self.bar = FilterBar()
        self.bar.search_changed.connect(self.set_search)
        self.bar.open_filter.connect(self.open_filter)
        self.bar.remove_chip.connect(self.remove_chip)
        self.bar.clear_all.connect(self.clear_show)
        mv.addWidget(self.bar)
        self.filter_panel = FilterPanel(self)
        self.filter_panel.changed.connect(self.toggle)
        self.t = QTableWidget(0, len(COLS))
        self.t.setHorizontalHeaderLabels(COLS)
        self.t.verticalHeader().setVisible(False); self.t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows); self.t.setSelectionMode(QAbstractItemView.SingleSelection)
        self.t.setShowGrid(False); self.t.setWordWrap(True)
        self.t.setItemDelegate(RuleCells(self.t))
        h = self.t.horizontalHeader(); h.setSectionResizeMode(0, QHeaderView.Stretch)
        h.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        h.sectionResized.connect(lambda *_a: self.t.resizeRowsToContents())
        self.t.currentCellChanged.connect(lambda r, _c, _pr, _pc: self.pick_row(r))
        self.t.cellClicked.connect(self._clicked)
        mv.addWidget(self.t, 1)
        self.empty = QWidget(); ev = QHBoxLayout(self.empty); ev.setContentsMargins(0, D.SPACE["l"], 0, 0)
        ev.addWidget(D.label("No rule matches.", "muted", wrap=False))
        ev.addWidget(D.button("Clear all", "ghost", lambda: self.clear_show())); ev.addStretch(1)
        self.empty.setVisible(False)
        mv.addWidget(self.empty)
        self.fit_ = Fit(self, split, mid, self._build_panel())            # 4.371.0 (D92)

    # ------------------------------------------------------------ the side panel
    def _build_panel(self):
        self.panel = QFrame(); self.panel.setProperty("card", True)
        outer = QVBoxLayout(self.panel); outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll)
        body = QWidget(); scroll.setWidget(body)
        p = QVBoxLayout(body); p.setContentsMargins(D.SPACE["l"], D.SPACE["l"], D.SPACE["l"], D.SPACE["l"])
        p.setSpacing(D.SPACE["s"])
        self.p_where = D.label("", "muted"); p.addWidget(self.p_where)
        self.p_text = D.label("Select a rule to see and change its value.", "title"); p.addWidget(self.p_text)
        self.p_kind = D.label("", "muted"); p.addWidget(self.p_kind)
        self.p_val_label = D.label("", "label"); p.addWidget(self.p_val_label)
        self.p_opts = QHBoxLayout(); self.p_opts.setSpacing(D.SPACE["xs"]); p.addLayout(self.p_opts)
        self.p_on_label = D.label("", "label"); p.addWidget(self.p_on_label)        # 4.271.0: On/Off, every writing rule
        self.p_on = QHBoxLayout(); self.p_on.setSpacing(D.SPACE["xs"]); p.addLayout(self.p_on)
        row = QHBoxLayout(); row.setSpacing(D.SPACE["s"])
        self.p_value = QComboBox(); self.p_value.setEditable(True); self.p_value.setMinimumWidth(140)
        self.b_set = D.button("Use this value", None, lambda: self.use_value())
        row.addWidget(self.p_value, 1); row.addWidget(self.b_set); p.addLayout(row)
        self.p_read = D.label("", None); p.addWidget(self.p_read)
        self.p_set = D.label("", None); self.p_set.setStyleSheet(f"color:{D.color('warn').name()}"); p.addWidget(self.p_set)
        self.b_reset = D.button("Back to the standard", "ghost", lambda: self.reset_value())
        p.addWidget(self.b_reset)
        NW.build(self, p)
        self.b_except = D.button("Set aside as the customer asks...", "ghost", lambda: self.ask_exception(),
                                 "A fixed rule has no switch; this effort sets it aside only where the customer asks")
        p.addWidget(self.b_except)
        self.p_limit = D.label("", None); self.p_limit.setStyleSheet(f"color:{D.color('crit').name()}")
        p.addWidget(self.p_limit)
        self.b_fit = D.button("Fit to", None, lambda: self.fit())
        p.addWidget(self.b_fit)
        self.p_pl_label = D.label("When an effort is page-limited", "label"); p.addWidget(self.p_pl_label)
        self.p_pl = QHBoxLayout(); self.p_pl.setSpacing(D.SPACE["xs"]); p.addLayout(self.p_pl)
        self.b_where = D.button("Change it", "ghost", lambda: self.open_where())
        p.addWidget(self.b_where)
        self.p_info = QLabel(""); self.p_info.setTextFormat(Qt.RichText); self.p_info.setWordWrap(True)
        self.p_info.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        p.addWidget(self.p_info)
        p.addStretch(1)
        self.opt_buttons, self.pl_buttons, self.on_buttons = [], [], []
        return self.panel

    def _choices(self, lay, have, values, now, on_pick):
        """A row of choice buttons, the one in force pressed (the mockup's way to change a value)."""
        while lay.count():
            it = lay.takeAt(0)
            if it.widget() is not None:
                it.widget().hide(); it.widget().setParent(None); it.widget().deleteLater()
        have.clear()
        for x in values:
            b = QPushButton(RS._show(x)); b.setCheckable(True); b.setProperty("sk_switch", True)
            f = b.font(); f.setBold(True)                    # the pressed one is bold: room for it, so no text is cut
            b.setMinimumWidth(QFontMetrics(f).horizontalAdvance(b.text()) + 28)
            b.setChecked(RS._show(x).casefold() == RS._show(now).casefold())
            b.clicked.connect(lambda _c=False, val=x: on_pick(val))
            lay.addWidget(b); have.append(b)
        if values:
            lay.addStretch(1)
        return have

    # ------------------------------------------------------------ filling
    def _bar_side(self):
        bar = getattr(self.host, "std_bar", None)
        try:
            return bar.side() if bar is not None and self.host.ws is not None else "shared"
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return "shared"

    def refresh(self):
        ws = self.host.ws
        self.scope = "effort" if ws is not None and self._bar_side() == "effort" else "standards"
        self.sync()
        self.shred = RG.shred_rows(ws) if ws is not None else []
        self.fill()

    def sync(self):
        """RU3: what the customer requires and page-limited, from Shred's submission requirements, kept on the effort."""
        return RS.refresh_effort(self.host.ws)

    def _ws(self):
        return self.host.ws if self.scope == "effort" else None

    def _views(self):
        names = dict(F.VIEWS)
        counts = F.view_counts(self.every)
        keys = [k for k, _n in F.VIEWS if (self.scope == "effort" or k in F.STD_VIEWS)
                and (k not in (F.SET, F.NEWER) or counts[k])]    # his words 2026-12-20: Set for effort only while one is set
        self.views.blockSignals(True)
        while self.views.count():
            self.views.removeTab(0)
        for k in keys:
            i = self.views.addTab(f"{names[k].format(effort=self.host.effort_name or 'this effort')}  {counts[k]}")
            self.views.setTabData(i, k)
        if self.st["view"] not in keys:
            self.st["view"] = F.ALL
        self.views.setCurrentIndex(keys.index(self.st["view"]))
        self.views.blockSignals(False)

    def fill(self):
        keep = self.current["id"] if self.current else None
        try:
            self.every = RG.every(self.host.config_dir, self._ws(), self.shred if self._ws() is not None else [])
        except Exception:  # noqa: BLE001
            diag.swallowed()
            self.every = []
        NW.mark(self)
        self._views()
        self.nav.show_rows(F.nav_rows(self.every, self.st), self.st["nav"])
        self.rows = F.shown(self.every, self.st)
        self.bar.show_state(self.st, len(self.rows), len(self.every))
        if self.filter_panel.isVisible():
            self.filter_panel.show_counts(self.st, F.facet_counts(self.every, self.st))
        eff = self.host.effort_name or "this effort"
        tick = self.can_tick()
        self.t.blockSignals(True)
        self.t.clearSpans()
        at = self.t.verticalScrollBar().value()
        self.t.setRowCount(0)
        last, pick = None, -1
        for r in self.rows:
            key = (r["section"], r["group"])
            if key != last:
                last = key
                i = self.t.rowCount(); self.t.insertRow(i)
                head = r["group"] if self.st["nav"].startswith("c:") else (
                    f"{r['section']}  \u00b7  {r['group']}" if self.st["nav"] == F.NAV_ALL else r["group"])
                g = QTableWidgetItem("" if self.st["nav"].startswith("c:") else head); g.setData(GROUP, True)
                g.setFlags(Qt.ItemIsEnabled)
                self.t.setItem(i, 0, g); self.t.setSpan(i, 0, 1, len(COLS))
            i = self.t.rowCount(); self.t.insertRow(i)
            a = QTableWidgetItem(r["text"]); a.setData(Qt.UserRole, r["id"])
            a.setData(SUB, pl_line(r, eff))
            a.setToolTip((r["label"] + ": " if r.get("label") and r["id"][:1] in "RG" else "") + r["text"])
            self.t.setItem(i, 0, a)
            vc = QTableWidgetItem(value_cell(r))
            if not r.get("in_force", True):
                vc.setData(TONE, "faint")
            elif r.get("breaks"):                                # RU3 (his card RQ3): red, one click to fit
                vc.setData(TONE, "crit"); vc.setData(SUB, f"Customer: {r.get('limit_said') or r.get('limit')}")
                vc.setData(SUB_TONE, "crit")
                vc.setToolTip(f"The customer requires {r.get('limit_said') or r.get('limit')}")
            elif r.get("read_said"):                             # 4.303.0 (SF-1): shown, and it holds nothing
                vc.setData(TONE, "warn"); vc.setData(SUB, f"{r['read_said']}. {NOT_CONFIRMED}"); vc.setData(SUB_TONE, "warn")
                vc.setToolTip(READ_TIP)
            elif r.get("set"):                                   # RF1: the mark, and the standard it departs from
                vc.setData(TONE, "warn"); vc.setData(SUB, f"Set for {eff}"); vc.setData(SUB_TONE, "warn")
                vc.setToolTip(f"Set for this effort. The standard: {standard_said(r)}.")
            elif r.get("newer"):                                 # 4.371.0 (D90): changed for every effort since, not taken here
                vc.setData(SUB, r["newer"] if r.get("lacking") else f"Global: {r['newer']}"); vc.setData(SUB_TONE, "warn")
                vc.setToolTip("The Global Standards changed this rule. This effort keeps its own until you take it.")
            self.t.setItem(i, 1, vc)
            self.t.setItem(i, COL_SLIDES, self._slides_cell(r))
            self.t.setItem(i, COL_FROM, QTableWidgetItem(r.get("shown") or RS.OURS))
            tag = F.applies_tag(r)
            ap = QTableWidgetItem("" if tag == RG.ALWAYS else tag)
            ap.setData(TONE, "faint" if not r.get("in_force", True) else "head")
            self.t.setItem(i, COL_APPLIES, ap)
            mu = QTableWidgetItem("")                            # a check box: ticked when Required
            mu.setData(Qt.UserRole, r.get("strength") == RG.MUST)
            mu.setData(EDITABLE, tick)
            mu.setToolTip(RG.STRENGTH_TEXT.get(r.get("strength"), "") + ("" if tick else " " + self.why_locked()))
            self.t.setItem(i, COL_MUST, mu)
            if r["id"] == keep:
                pick = i
        self.empty.setVisible(not self.rows)
        self.t.setVisible(bool(self.rows))
        self.t.resizeRowsToContents()
        self.t.blockSignals(False)
        if pick >= 0:
            self.t.doItemsLayout()                               # 4.372.0 (D96): the list stays where it was
            self.t.verticalScrollBar().setValue(at)
            self.t.setCurrentCell(pick, 0)
            self.pick_row(pick)
        else:
            self.current = None
            self.show_rule(None)

    def _slides_cell(self, r):
        """4.367.0 (his card 2026-12-28 08:23 MT): whether a writing rule is read on a PowerPoint slide too."""
        c = QTableWidgetItem("")
        if r.get("slides") is None:
            if r["tab"] == RS.WRITING:
                c.setToolTip("Does not apply to a PowerPoint deck.")
            return c
        c.setData(Qt.UserRole, bool(r["on"] and r["slides"]))
        c.setData(EDITABLE, bool(r["on"]))
        c.setToolTip(SLIDES_OFF if not r["on"] else "Copy Review reads this rule on PowerPoint slides." if r["slides"] else
                     "Not read on PowerPoint slides. It still holds in documents.")
        return c

    # ------------------------------------------------------------ narrowing
    def _view_picked(self, i):
        k = self.views.tabData(i)
        if k:
            self.st["view"] = k
            if k != F.ALL:
                self.st["nav"] = F.NAV_ALL                    # a view shows its rules in every section
            self.fill()

    def set_nav(self, nav):
        if nav and nav != self.st["nav"]:
            self.st["nav"] = nav
            self.fill()

    def set_search(self, text):
        self.st["q"] = text or ""
        self.fill()

    def toggle(self, key, value):
        F.toggle(self.st, key, value)
        self.fill()

    def remove_chip(self, key):
        self.st["f"][key] = []
        self.fill()

    def open_filter(self):
        self.filter_panel.show_counts(self.st, F.facet_counts(self.every, self.st))
        b = self.bar.b_filter
        self.filter_panel.adjustSize()
        self.filter_panel.move(b.mapToGlobal(b.rect().bottomLeft()))
        self.filter_panel.show()
        return self.filter_panel

    def clear_show(self):
        F.clear(self.st)
        self.fill()

    @property
    def tab(self):
        """The open section ("" while every section shows)."""
        nav = self.st["nav"]
        return nav[2:] if nav.startswith("s:") else nav[2:].split("/")[0] if nav.startswith("c:") else ""

    def value_shown(self):
        """The value the panel shows for the rule: its pressed choice, or the typed value; None when it has none."""
        got = [b.text() for b in self.opt_buttons if b.isChecked()]
        if got:
            return got[0]
        return self.p_value.currentText() if self.p_value.isVisibleTo(self) else None

    def show_tab(self, tab):
        """Open one section (Technical Editing, Style and Voice, Formatting, Graphics or Submission; Writing and Look,
        the names before, open Technical Editing and Formatting)."""
        tab = RG.OLD_SECTION.get(tab, tab)
        self.st["nav"] = "s:" + tab
        self.current = None
        self.fill()

    def set_scope(self, scope):
        """Global Standards ("standards") or the effort ("effort"): the standards bar's switch, which the page follows."""
        bar = getattr(self.host, "std_bar", None)
        want = "effort" if scope == "effort" and self.host.ws is not None else "standards"
        if bar is not None and getattr(bar, "page", None) is not None:
            bar.pick("effort" if want == "effort" else "shared")     # refreshes the page when the side changes
        self.scope = want
        self.fill()

    def row_of(self, rid):
        for i in range(self.t.rowCount()):
            it = self.t.item(i, 0)
            if it is not None and it.data(Qt.UserRole) == rid:
                return i
        return -1

    def select(self, rid):
        """Show a rule (a Copy Review finding opens its rule here); a rule the filters hide is shown with every rule."""
        i = self.row_of(rid)
        if i < 0:
            F.clear(self.st)
            self.st["nav"] = F.NAV_ALL
            self.fill()
            i = self.row_of(rid)
        if i >= 0:
            self.t.setCurrentCell(i, 0)
            self.t.scrollToItem(self.t.item(i, 0), QAbstractItemView.PositionAtCenter)
            self.pick_row(i)
        return self.current

    def pick_row(self, i):
        it = self.t.item(i, 0) if i >= 0 else None
        rid = it.data(Qt.UserRole) if it is not None else None
        self.current = next((r for r in self.rows if r["id"] == rid), None)
        self.show_rule(self.current)

    # ------------------------------------------------------------ the panel, for one rule
    def show_rule(self, r):
        eff = self.scope == "effort"
        name = self.host.effort_name or "this effort"
        for w in (self.p_value, self.b_set, self.b_reset, self.b_except, self.b_where, self.p_limit, self.b_fit,
                  self.p_read, self.p_set, self.p_val_label, self.p_pl_label, self.p_on_label):
            w.setVisible(False)
        self._choices(self.p_opts, self.opt_buttons, (), None, None)
        self._choices(self.p_on, self.on_buttons, (), None, None)
        self._choices(self.p_pl, self.pl_buttons, (), None, None)
        NW.show(self, r)
        if r is None:
            self.p_where.setText(""); self.p_text.setText("Select a rule to see and change its value.")
            self.p_kind.setText(""); self.p_info.setText("")
            return
        self.p_where.setText(f"{r['section']}  \u00b7  {r['group']}")
        self.p_text.setText(r["text"])
        off = not r.get("in_force", True)
        if r.get("lacking"):                                     # nothing to change until it is taken
            self.p_kind.setText(""); self.p_info.setText("")
            return
        if off:
            self.p_kind.setText(f"{RG.NOT_IN_FORCE} for {name}: it applies " + {RG.PL: "only when an effort is page-limited.",
                                RG.CUI: "only when an effort is CUI."}.get(r["applies"], "elsewhere."))
        elif r["kind"] == RS.FIXED:
            self.p_kind.setText("Followed while it is On." + ("" if not eff else " An effort sets it aside only where the customer asks."))
        elif r["kind"] == RG.READ:
            self.p_kind.setText("")
        else:
            self.p_kind.setText("")
        if not off and r["kind"] in (RS.CHOICE, RS.SWITCH):
            self.p_val_label.setText(f"Value for {name}" if eff else "Value on the Global Standards")
            self.p_val_label.setVisible(True)
            if r["kind"] == RS.SWITCH:
                self._choices(self.p_opts, self.opt_buttons, ("On", "Off"), "On" if r["on"] else "Off",
                              lambda v: self.switch(v == "On"))
            else:
                opts = list(r.get("choices") or r.get("options") or ())
                if r.get("own") and r.get("value") not in opts:              # 4.349.0: a word of his own, among the choices
                    opts.append(r["value"])
                if opts:
                    self._choices(self.p_opts, self.opt_buttons, opts, r.get("value"), lambda v: self.use_value(RS._show(v)))
                if r.get("own") or not opts:                     # a value typed (a font name, a header's words, a joining word)
                    self.p_value.blockSignals(True); self.p_value.clear()
                    self.p_value.lineEdit().setPlaceholderText("Or your own word or mark" if r.get("own") else "")
                    self.p_value.setCurrentText("" if r.get("own") else RS._show(r["value"])); self.p_value.blockSignals(False)
                    self.p_value.setVisible(True); self.b_set.setVisible(True)
        if self.has_onoff(r):
            self.p_on_label.setText(f"On or off for {name}" if eff else "On or off on the Global Standards")
            self.p_on_label.setVisible(True)
            self._choices(self.p_on, self.on_buttons, ("On", "Off"), "On" if r["on"] else "Off", lambda v: self.switch(v == "On"))
        if r["kind"] == RG.READ:
            self.p_read.setText(f"<b>{html.escape(value_cell(r) if eff else r.get('shown_value') or '')}</b><br>"
                                f"Read from {html.escape(r.get('read_from') or 'elsewhere')}. Change it there.")
            self.p_read.setVisible(True)
        if r.get("set") and eff:
            self.p_set.setText(f"Set for {name}. The standard is {standard_said(r)}.")
            self.p_set.setVisible(True)
            self.b_reset.setVisible(r["kind"] != RS.FIXED or bool(r.get("slides_set")))
        if eff and r["kind"] == RS.FIXED and r["tab"] == RS.WRITING:
            self.b_except.setText("Follow the rule again" if r["source"] == "Customer" else "Set aside as the customer asks...")
            self.b_except.setVisible(True)
        if r.get("breaks") and eff:
            self.p_limit.setText(f"The customer asks for {r.get('limit_said') or r.get('limit')}"
                                 + (f" ({r['limit_where']})" if r.get("limit_where") else "") + ".")
            self.b_fit.setText(f"Fit to {RS._show(r.get('fit'))}")
            self.p_limit.setVisible(True); self.b_fit.setVisible(True)
        elif r.get("confirm") and eff:                           # 4.303.0 (SF-1)
            self.p_limit.setText((f"The app read {r['read_said']}" + (f" ({r['read_where']})" if r.get("read_where") else "") + ". "
                                  if r.get("read_said") else "") + READ_TIP)
            self.b_fit.setText("Confirm What Was Read")
            self.p_limit.setVisible(True); self.b_fit.setVisible(True)
        if r.get("pl_key") and not eff:                          # RC2/RC5: the page-limited value, for every effort
            self.p_pl_label.setVisible(True)
            self._choices(self.p_pl, self.pl_buttons, r.get("pl_options") or (), r.get("pl_value"),
                          lambda v: self.use_preset(r["pl_key"], v))
        where = self._where(r)
        if where:
            self.b_where.setText("Change it: " + where[0])
            self.b_where.setVisible(True)
        self.p_info.setText(self.info_html(r))

    def _where(self, r):
        """(words, page key or where_key) for Change it: a look rule's own place, or the page a read value comes from."""
        if (r.get("where_key") or ("",))[0]:
            from .rulespage import _where_text
            return _where_text(r["where_key"]), r["where_key"]
        if r["kind"] == RG.READ:
            page = {"Shred": ("Shred", ("subpass", "")), "Submission Check": ("Submission Check", ("finalcheck", "")),
                    "Formatting (the fonts allowed for text in graphics)": ("Formatting", ("prodstd", "fonts"))}
            return page.get(r.get("read_from"))
        return None

    def open_where(self):
        r = self.current
        rp = getattr(self.host, "rules_page", None)
        where = self._where(r) if r is not None else None
        if where is None or rp is None:
            return None
        return rp.open_where(where[1])

    def info_html(self, r):
        e = html.escape
        name = self.host.effort_name or "this effort"
        eff = self.scope == "effort"
        a = r.get("applies", RG.ALWAYS)
        if a == RG.PL:
            when = "Only when an effort is page-limited." + ((" " + name + (" is." if RG.page_limited(self.host.ws) else " is not.")) if eff else "")
        elif a == RG.CUI:
            when = "Only when an effort is CUI." + ((" " + name + (" is." if RG.is_cui(self.host.ws) else " is not.")) if eff else "")
        elif a == RG.TYPE:
            when = "By effort type: the effort's type can change it."
        elif r.get("pl_key"):
            when = f"Always. When an effort is page-limited: {RS._show(r.get('pl_value'))}."
        else:
            when = "Always."
        shown = r.get("shown") or RS.OURS
        guide = RS.GUIDES.get(shown.split(" ")[0] if not shown.startswith(RS.PLAIN) else RS.PLAIN)
        rows = [("From", shown + (f": {guide}" if guide else "") + ("" if shown != RS.OURS or r["tab"] != RS.WRITING else
                 ": no guide holds it" + ("; it starts Off" if r["id"] in RS.START_OFF else ""))), ("Applies", when),
                ("Required", RG.STRENGTH_TEXT.get(r.get("strength"), "")),
                ("Slides", "" if r.get("slides") is None else SLIDES_OFF if not r["on"] else
                 "Read on PowerPoint slides too." if r["slides"] else "Not read on PowerPoint slides."),
                ("Affects", ", ".join(r.get("affects") or ()) or "Nothing checks it yet"), ("Kept by", r.get("kept") or "")]
        parts = [f"<p><b>{e(k)}</b><br>{e(v)}</p>" for k, v in rows if v]
        if r.get("example"):
            parts.append(f"<p><b>Example</b><br>{e(r['example'])}</p>")
        if r["tab"] in (RS.WRITING, RS.LOOK) and r["id"][:2] != "C-":
            src = []
            for s in RS.SOURCES:
                mark = "&#9654; " if s == r["source"] else ""
                nm = RS.SET_FOR_EFFORT if s == "This effort" else s
                if s == "Chicago":
                    say = ("CMOS " + r["chicago"]) if r.get("chicago") else "says nothing here"
                elif s == "Customer" and r.get("limit") is not None:
                    say = "requires " + e(str(r.get("limit_said") or r["limit"])) + (f" ({e(r['limit_where'])})" if r.get("limit_where") else "")
                elif s == r["source"]:
                    say = "in use" + (f": {e(r['customer'])}" if s == "Customer" and r.get("customer") else "")
                else:
                    say = ""
                src.append(f"{mark}{e(nm)}{(': ' + say) if say else ''}")
            parts.append("<p><b>Where the value comes from, in order</b><br>" + "<br>".join(src) + "</p>")
        if r.get("basis"):                                        # 4.267.0: what an Ours rule rests on
            parts.append(f"<p><b>What it belongs to</b><br>{e(r['basis'])}</p>")
        reach = r.get("reach") or ("Copy Review and the Technical Edit macros in Word, which read this one list"
                                   if r["tab"] == RS.WRITING else "Check a Draft and the template")
        parts.append(f"<p><b>A change reaches</b><br>{e(reach)}</p>")
        if r["tab"] == RS.LOOK and r.get("where"):
            parts.append(f"<p><b>Kept in</b><br>{e(r['where'])}</p>")
        return "".join(parts)

    # ------------------------------------------------------------ changes
    def _done(self, what, saved=None):
        diag.activity("rule_changed")
        f = QApplication.focusWidget()
        if isinstance(f, QPushButton) and self.isAncestorOf(f):  # 4.371.0: a button that goes away gave the keys to the field below
            self.t.setFocus()                                    # it, and the page scrolled there, the list out of sight
        self.fill()
        rp = getattr(self.host, "rules_page", None)
        if rp is not None and getattr(rp, "view", None) is self:
            rp.fill_summary()
        try:
            self.host.status(saved or ("Saved. This effort only." if self.scope == "effort" else RN.saved_words(self.current)))
        except Exception:  # noqa: BLE001
            pass

    def confirm_set(self, r, new, standard=None):
        """RF1 (his words of 2026-12-20 16:34 MT: "If the value is changed for the effort, the app needs to cnfirm
        this"): a value that departs from the standard for this effort is asked first. True to go ahead."""
        name = self.host.effort_name or "this effort"
        msg = (f"{r['text']}\n\nStandard ({r.get('shown') or RS.OURS}): {standard or RS.standard_text(r)}\nFor {name}: {new}\n\n"
               f"Other efforts keep the standard. The rule shows Set for {name} until you put it back"
               + (". Documents are read as before." if standard else ", and the Word macros name it on every run."))
        b = QMessageBox.question(self, f"Set this for {name} only?", msg, QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel)
        return b == QMessageBox.Yes

    def _departs(self, r, v):
        """The value typed, as kept, when it differs from the standard for an effort (asked first); None otherwise."""
        if self.scope != "effort" or r.get("preset"):
            return None
        if r["tab"] == RG.GRAPHICS:
            got = RG.g_typed(r["gkey"], v)
        else:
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
            self.show_rule(r)
            return None
        if r["tab"] == RG.GRAPHICS:
            got = RG.set_graphics(self.host.config_dir, r["gkey"], v, self._ws())
        elif r.get("preset"):
            got = RS.set_preset(self.host.config_dir, r["preset"], v)
        elif r["tab"] == RS.LOOK:
            got = RS.set_look(self.host.config_dir, r["field"], v, self._ws())
        else:
            got = RS.set_value(self.host.config_dir, r["id"], v, self._ws())
        if got is None and r.get("own"):                         # 4.349.0
            self.host.status("Not used. Type a word such as up to, or one mark such as -. Numbers, commas, and and or are read as a list.")
            return None
        self._done("value")
        return got

    def use_preset(self, key, v):
        """RC5: the page-limited value of a rule, for every effort (Global Standards)."""
        got = RS.set_preset(self.host.config_dir, key, RS._show(v))
        self._done("preset", "Saved for new page-limited efforts. An effort already started keeps its own until you take the change on its Rules page.")
        return got

    def can_tick(self):
        """The Required box is ticked on the Global Standards only, on a PC that keeps them (ruleguard.can_keep)."""
        return self.scope == "standards" and RG.can_keep()

    def why_locked(self):
        if self.scope != "standards":
            return "Required is set on the Global Standards, for every effort."
        return "Only a PC that can update the shared Global Standards folder changes it."

    def _clicked(self, row, col):
        if col not in (COL_MUST, COL_SLIDES):
            return None
        it = self.t.item(row, col)
        rid = self.t.item(row, 0).data(Qt.UserRole) if self.t.item(row, 0) is not None else None
        if it is None or not rid:
            return None
        if col == COL_SLIDES and it.data(Qt.UserRole) is None:
            return None
        if not it.data(EDITABLE):
            self.host.status(self.why_locked() if col == COL_MUST else SLIDES_OFF)
            return None
        self.t.setCurrentCell(row, 0)                            # 4.372.0 (D96): select() would move the list under the box
        self.pick_row(row)
        if col == COL_SLIDES:
            return self.set_slides(not it.data(Qt.UserRole))
        return self.set_strength(RG.SHOULD if it.data(Qt.UserRole) else RG.MUST)

    def set_slides(self, on):
        """4.367.0 (LD-2): read on slides or not, for every effort or this one; an effort's own is asked first, like a value."""
        r = self.current
        if r is None or r.get("slides") is None:
            return None
        if self.scope == "effort" and on != r["std_slides"] and \
                not self.confirm_set(r, f"Slides {yes_no(on)}", f"Slides {yes_no(r['std_slides'])}"):
            return None
        got = SL.set_slides(self.host.config_dir, r["id"], on, self._ws())
        self._done("slides")
        return got

    def set_strength(self, strength):
        """RC4: Required or not, for every effort; only where can_tick()."""
        r = self.current
        if r is None or not self.can_tick():
            return None
        got = RG.set_strength(self.host.config_dir, r["id"], strength, r.get("strength_std"))
        self._done("strength", f"{strength}. " + RN.saved_words(None))
        return got

    def fit(self):
        """Fit to: this effort's value set to the nearest that meets the customer's limit (nothing else changes)."""
        r = self.current
        if r is not None and not r.get("breaks") and r.get("confirm") and self.scope == "effort":     # 4.303.0 (SF-1)
            import rulelimits as RL
            n = RL.confirm(self.host.ws, r["confirm"])
            self.refresh()
            self._done("confirm", "Confirmed. It counts as the customer's rule now." if n else "")
            return n
        if r is None or not r.get("breaks") or self.scope != "effort":
            return None
        if r.get("fit") != r.get("std_value") and not self.confirm_set(r, RS._show(r.get("fit"))):
            return None
        got = RS.fit(self.host.config_dir, r["id"], self.host.ws)
        self._done("fit")
        return got

    def reset_value(self):
        r = self.current
        if r is None or self.scope != "effort":
            return None
        if r.get("slides_set"):
            SL.set_slides(self.host.config_dir, r["id"], r["std_slides"], self._ws())
        if r["kind"] == RS.FIXED:                                # set aside for the customer is its own button
            self._done("reset", "Back to the standard.")
            return None
        if r["tab"] == RG.GRAPHICS:
            got = RG.set_graphics(self.host.config_dir, r["gkey"], None, self._ws()) if r["kind"] != RS.SWITCH else \
                RG.set_graphics(self.host.config_dir, r["gkey"], r.get("std_on"), self._ws())
        elif r["kind"] == RS.SWITCH:
            got = RG.set_switch(self.host.config_dir, r["id"], r.get("std_on", True), self._ws())
        elif r["tab"] == RS.LOOK:
            got = RS.set_look(self.host.config_dir, r["field"], None, self._ws())
        else:
            got = RS.set_value(self.host.config_dir, r["id"], None, self._ws())
            if r["tab"] == RS.WRITING and r["on"] != r.get("std_on", r["on"]):     # 4.271.0: and its On/Off
                RS.set_on(self.host.config_dir, r["id"], r["std_on"], self._ws())
        self._done("reset", "Back to the standard.")
        return got

    def has_onoff(self, r):
        """4.271.0 (his card 2026-12-20 22:37 MT): a writing rule with a value, or a fixed one on the Global side, has its
        own On/Off (a switch's value is already On or Off; an effort sets a fixed rule aside only as the customer asks)."""
        return (r is not None and r.get("tab") == RS.WRITING and r["kind"] in (RS.CHOICE, RS.FIXED)
                and not (self.scope == "effort" and r["kind"] == RS.FIXED) and r.get("source") != "Customer")

    def switch(self, on):
        r = self.current
        if r is None or (r["kind"] != RS.SWITCH and not self.has_onoff(r)):
            return None
        if self.scope == "effort" and on != r.get("std_on", r["on"]) and \
                not self.confirm_set(dict(r, kind=RS.SWITCH), "On" if on else "Off"):
            self.show_rule(r)
            return None
        got = RG.set_switch(self.host.config_dir, r["id"], on, self._ws())
        self._done("switch")
        return got

    def ask_exception(self, where=None):
        r = self.current
        if r is None or r["kind"] != RS.FIXED or self.scope != "effort" or r["tab"] != RS.WRITING:
            return False
        if r["source"] == "Customer":
            where = ""
        elif where is None:
            name = self.host.effort_name or "this effort"
            where, ok = QInputDialog.getText(self, f"Set aside for {name}, as the customer asks",
                                             f"{r['text']}\nThe standard: followed. For {name}: set aside, and every "
                                             "other effort keeps it.\n\nWhere does the customer ask for this? "
                                             "(document, section, page)")
            if not ok or not where.strip():
                return False
        RS.set_exception(self.host.ws, r["id"], where)
        self._done("exception")
        return True
