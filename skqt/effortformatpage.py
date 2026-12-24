"""The effort's side of Formatting (4.305.0, SF-3: titled with the effort's name, opens on What the Customer Requires,
skqt/custreqview.py). Effort Formatting (3.36.0): this effort's formatting on top of the Global Standards, on a page of its own under
Effort. The values efforts change most are up front, each a dropdown of what the Global sets hold, with where it comes
from (4.334.0, skqt/setvaluesview.py). Changes apply to every volume of the effort or to one. Every setting opens the full
Production Standards editor on this effort's layer. Rules only."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QListWidget, QListWidgetItem, QScrollArea,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
import diag
import effortformat as EFM
import prodrules as PRL
from . import design as D, setvaluesview as SVV


def _show(v):
    if v is None or v == "":
        return "not set"
    if isinstance(v, bool):
        return "On" if v else "Off"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


class EffortFormatPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host = host
        self._loading, self.rfp_map = False, {}
        outer = QVBoxLayout(self); outer.setContentsMargins(D.SPACE["xl"], D.SPACE["l"], D.SPACE["xl"], D.SPACE["l"])
        self.empty = D.EmptyState("Open an effort", "Formatting shows what the customer requires beside what one effort uses, on top of the Global "
                                  "Standards. Open an effort from Efforts and Programs.")
        outer.addWidget(self.empty)
        self.body = QWidget(); outer.addWidget(self.body, 1)
        bv = QVBoxLayout(self.body); bv.setContentsMargins(0, 0, 0, 0); bv.setSpacing(D.SPACE["m"])
        from .commandbar import CommandBar                   # 4.55.0 (UX decision 14): More > Reference text in the setup
        self.bar = CommandBar(); bv.addWidget(self.bar)
        self.bar.more("Reference text in the setup...", lambda: __import__("skqt.reftext", fromlist=["x"]).open_window(self, self.host),
                      "The style each kind of reference text takes in the setup, whether it is hidden, and whether it is in the file")
        sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame); bv.addWidget(sc, 1)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.scroll = sc
        inner = QWidget(); sc.setWidget(inner)
        iv = QVBoxLayout(inner); iv.setContentsMargins(0, 0, 0, 0); iv.setSpacing(D.SPACE["m"])
        __import__("skqt.custreqview", fromlist=["x"]).add_card(self, iv)     # 4.305.0 (SF-3): the customer's rules first
        top = D.Card("Everything Else", "Each value comes from a Global set or is this effort's own, for every volume or for one.",
                     actions=[D.button("Every setting...", None, lambda: self.every_setting(),
                                       "The full Formatting editor on this effort's formatting: every value, table and part")])
        self.band = QLabel(""); self.band.setTextFormat(Qt.RichText); self.band.setWordWrap(True); top.add(self.band)
        r1 = QHBoxLayout(); r1.setSpacing(D.SPACE["s"])
        # 4.79.0 (E2, UX decision 70): the effort's type and response type are set on Effort Settings. The two boxes are
        # kept off the page so the values read and set the same way as before; the line below the row still names the type.
        self.etype = QComboBox(self); self.etype.setVisible(False); self.etype.activated.connect(lambda _i: self.set_etype())
        r1.addWidget(D.label("Default volume", "label", wrap=False))
        self.dvol = QComboBox(); self.dvol.setMinimumWidth(200); self.dvol.activated.connect(lambda _i: self.set_dvol())
        r1.addWidget(self.dvol)
        self.resp = QComboBox(self); self.resp.setVisible(False); self.resp.activated.connect(lambda _i: self.set_resp())
        r1.addWidget(D.label("Changes apply to", "label", wrap=False))
        self.scope = QComboBox(); self.scope.setMinimumWidth(200); self.scope.activated.connect(lambda _i: self.fill())
        self.scope.setToolTip("Every volume of this effort, or one volume (the cost volume's tables, say)")
        r1.addWidget(self.scope); r1.addStretch(1)
        top.body.addLayout(r1)
        self.inherits = D.label("", "muted"); top.add(self.inherits)
        iv.addWidget(top)
        self.table = SVV.ValueTable(host, self.tid, lambda: self.rfp_map, self.after)      # 4.334.0 (TS-3): a dropdown a value
        self.rows = self.table.rows
        iv.addWidget(self.table)
        self.b_undo = D.button("Undo the Last Value Put in a Global Set", "ghost", lambda: self.undo_keep(), "That set gets back what it had")
        ch = D.Card("Changed for this effort", "Everything this effort sets at this scope, with the Global Standards value.",
                    actions=[D.button("Open this effort's workbook", None, lambda: self.open_book(),     # 4.7.0
                                      "This effort's changes as a workbook beside its list: edit it in Excel; a blank cell means the default"),
                             D.button("Reset all", "ghost", lambda: self.reset_all(), "Every value at this scope back to the Global Standards value"),
                             self.b_undo])
        self.changes = QLabel(""); self.changes.setTextFormat(Qt.RichText); self.changes.setWordWrap(True); ch.add(self.changes)
        iv.addWidget(ch)
        __import__("skqt.effortsetview", fromlist=["x"]).add_card(self, iv)   # 4.32.0: the effort's own set
        lp = D.Card("Library items this effort uses", "Covers, headers and footers, numbering, table looks: the Global Standards' "
                    "pinned version, a version this effort chose, or this effort's own copy (kept in the effort, never added "
                    "to the library unless you save it there).",
                    actions=[D.button("Choose versions or this effort's own...", None, lambda: self.every_setting(section="profile_parts"),
                                      "Every setting > Template profile > Parts and versions, on this effort")])
        self.parts = QTableWidget(0, 2); self.parts.setHorizontalHeaderLabels(["Part", "Comes from"])
        self.parts.verticalHeader().setVisible(False); self.parts.setEditTriggers(QTableWidget.NoEditTriggers)
        self.parts.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.parts.horizontalHeader().setStretchLastSection(True); self.parts.setMinimumHeight(220)
        lp.add(self.parts)
        iv.addWidget(lp)
        # 3.38.0: the one place an effort departs from a production rule
        rc = D.Card("Rules this effort follows", "The production rules (the Rules page). Untick a rule this effort "
                    "departs from: Audit and Fix a Copy stop reporting it, for this effort only. A rule turned off for every "
                    "effort shows greyed.")                         # 3.75.0: the menu opens the Rules page
        self.rules_list = QListWidget(); self.rules_list.setMinimumHeight(260)
        self.rules_list.itemChanged.connect(lambda it: self.rule_ticked(it))
        rc.add(self.rules_list)
        iv.addWidget(rc)
        iv.addStretch(1)

    def tid(self):
        return self.scope.currentData() or None

    # ------------------------------------------------------------ changes
    def edited(self, key, value):
        """This effort's value for a field, typed (None: back to what its set gives). Returns what is in force."""
        if self._loading or self.host.ws is None:
            return None
        if value is None:
            self.table.back(key)
        elif value != EFM.get(self.host.config_dir, self.host.ws, key, self.tid())["shown"]:
            self.table.put(key, value)
        return EFM.get(self.host.config_dir, self.host.ws, key, self.tid())["shown"]

    def use_rfp(self, key):
        rv = self.rfp_map.get(key)
        return self.edited(key, rv[0]) if rv else None

    def reset(self, key):
        return self.edited(key, None)

    def open_book(self):
        """4.7.0: this effort's formatting workbook (written now if it is not there yet)."""
        import teamlib as T
        h = self.host
        if h.ws is None or not getattr(h, "effort_path", ""):
            return None
        p = T.effort_book_path(h.effort_path, h.effort_name)
        if not __import__("os").path.isfile(p) or (h.ws.get("effort_book") or {}).get("dirty"):
            T.write_effort_book(h.ws, h.effort_path, h.effort_name)
        return __import__("skqt.teamlibview", fromlist=["x"])._open(p)

    def reset_all(self):
        if self.host.ws is None:
            return
        EFM.reset_all(self.host.ws, self.tid())
        diag.activity("effort_format_reset_all")
        self.after()

    def undo_keep(self):
        h = EFM.undo_last(self.host.config_dir, self.table.place())
        if h:
            self.host.toast(f"Put back: {h['what']} is {_show(h['was'])} in {h.get('set_name') or 'the standards'} again")
        else:
            self.host.status("No value was put in a Global set.")
        self.after()
        return h

    def after(self):
        self.fill()
        __import__("skqt.custreqview", fromlist=["x"]).show(self)
        try:
            self.host.changed()
        except Exception:  # noqa: BLE001
            diag.swallowed()

    def every_setting(self, section=None):
        if self.host.ws is None:
            return False
        ok = self.host.prodstd_page.edit_effort(self.tid())
        if ok and section:
            try:
                import skqt.prodstdpage as PS
                keys = [k for k, _t in PS.SECTIONS]
                self.host.prodstd_page.show_section(keys.index(section))
            except Exception:  # noqa: BLE001
                diag.swallowed()
        return ok

    # ------------------------------------------------------------ the effort's type and volumes
    def set_etype(self, eid=None):
        if self.host.ws is None:
            return
        from .settingsrows import set_type               # 4.79.0: one way to set it, from Effort Settings or here
        set_type(self.host, self.etype.currentData() or "" if eid is None else eid)
        self.after()

    def set_resp(self):
        if self.host.ws is None:
            return
        from .settingsrows import set_response
        set_response(self.host, self.resp.currentData() or "")
        self.after()

    def rule_ticked(self, it):
        if self._loading or self.host.ws is None:
            return
        import rulebook as RB
        RB.set_effort_on(self.host.ws, it.data(Qt.UserRole), it.checkState() == Qt.Checked)
        self.after()

    def fill_rules(self, data, eid):
        import rulebook as RB
        et = PRL.effort_type_of(data, eid)
        from_type = (et or {}).get("response_type") or PRL.STARTER_RESPONSE.get((et or {}).get("id"), "")
        eff = EFM.eff_of(self.host.ws)
        self.resp.clear()
        self.resp.addItem(f"From the effort type ({from_type})" if from_type else "Not set", "")
        for rt in RB.response_types():
            self.resp.addItem(rt, rt)
        self.resp.setCurrentIndex(max(0, self.resp.findData(eff.get("response_type") or "")))
        mine = set(RB.effort_off(self.host.ws))
        self.rules_list.clear()
        for r in RB.rules(self.host.config_dir):
            it = QListWidgetItem(f"{r['label']}  {r['text']}  ({RB.KEPT_NAME[r['kept']]})")
            it.setData(Qt.UserRole, r["id"])
            if not r["on"]:
                it.setFlags(it.flags() & ~Qt.ItemIsEnabled)
                it.setText(it.text() + "  Off for every effort")
                it.setCheckState(Qt.Unchecked)
            else:
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
                it.setCheckState(Qt.Unchecked if r["id"] in mine else Qt.Checked)
            self.rules_list.addItem(it)

    def set_dvol(self):
        if self.host.ws is None:
            return
        eff = EFM.eff_of(self.host.ws)
        eff["type"] = self.dvol.currentData()
        self.host.ws.set("prod_std", eff)
        self.after()

    # ------------------------------------------------------------ fill
    def refresh(self):
        on = self.host.ws is not None
        self.empty.setVisible(not on); self.body.setVisible(on)
        if not on:
            return
        try:
            from .custdocs import Ctx
            import subreq as SR
            rows = Ctx(self.host).reg.rows()
            self.rfp_map = EFM.rfp(SR.holding(rows))
            for k, (val, said) in EFM.rfp([r for r in rows if SR.unconfirmed(r)]).items():     # 4.303.0 (SF-1): shown, never red
                self.rfp_map.setdefault(k, (val, said, SR.NOT_CONFIRMED))
        except Exception:  # noqa: BLE001
            diag.swallowed()
            self.rfp_map = {}
        __import__("skqt.custreqview", fromlist=["x"]).show(self)
        self.fill(); __import__("skqt.effortsetview", fromlist=["x"]).show(self)

    def fill(self):
        if self.host.ws is None:
            return
        self._loading = True
        try:
            data, eid, default, vols = EFM.ids(self.host.config_dir, self.host.ws)
            t = D.tokens()
            self.band.setText(f"<div style='background:{t['warn_soft']};color:{t['text']};padding:6px 10px;border-radius:6px'>"
                              f"<b>Formatting for {self.host.effort_name} only.</b> Nothing here changes a Global set.</div>")
            self.etype.clear(); self.etype.addItem("None (volumes only)", "")
            for e in data.get("effort_types", []):
                self.etype.addItem(e["name"], e["id"])
            self.etype.setCurrentIndex(max(0, self.etype.findData(eid or "")))
            self.fill_rules(data, eid)
            self.dvol.clear()
            for pid in vols:
                self.dvol.addItem(PRL.type_of(data, pid)["name"], pid)
            self.dvol.setCurrentIndex(max(0, self.dvol.findData(default)))
            cur = self.scope.currentData()
            self.scope.clear(); self.scope.addItem("Every volume", "")
            for pid in vols:
                self.scope.addItem(PRL.type_of(data, pid)["name"], pid)
            self.scope.setCurrentIndex(max(0, self.scope.findData(cur or "")))
            et = PRL.effort_type_of(data, eid)
            prof = PRL.type_of(data, self.tid() or default)["name"]
            self.inherits.setText(f"Starts from {__import__('globalsets').starting(self.host.config_dir, self.host.ws.root).get('name') or 'Efforts'} > the " + prof + " profile"
                                  + (f" > the {et['name']} effort type" if et else "")
                                  + (" > this effort's values for every volume" if self.tid() else "") + ".")
            self.table.fill()
            self.b_undo.setVisible(any(not h.get("undone") for h in EFM.history(self.host.config_dir)))
            ch = EFM.changed(self.host.config_dir, self.host.ws, self.tid())
            if ch:
                self.changes.setText("".join(f"<div style='margin:2px 0'><b>{_esc(w)}</b>: Global Standards {_esc(_show(a))}, "
                                             f"this effort's <b>{_esc(_show(b))}</b></div>" for w, a, b in ch[:60])
                                     + (f"<div>and {len(ch) - 60} more</div>" if len(ch) > 60 else ""))
            else:
                self.changes.setText(f"<span style='color:{t['muted']}'>Nothing yet: every value is the Global Standards one.</span>")
            pr = EFM.parts(self.host.config_dir, self.host.ws, self.tid())
            self.parts.setRowCount(len(pr))
            for i, (_slot, what, src) in enumerate(pr):
                self.parts.setItem(i, 0, QTableWidgetItem(what))
                it = QTableWidgetItem(src)
                if src.startswith("This effort"):
                    f = it.font(); f.setBold(True); it.setFont(f)
                self.parts.setItem(i, 1, it)
        except Exception:  # noqa: BLE001
            diag.swallowed()
        finally:
            self._loading = False


def _esc(x):
    s = str(x)
    s = s if len(s) < 90 else s[:87] + "..."
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
