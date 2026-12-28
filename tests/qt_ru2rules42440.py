"""4.244.0 (RU2 of claude/stationkeeper-rules-direction.md, his cards of 2026-12-18 20:30 MT): the Rules page, offscreen.
Writing and Look tabs for the Global Standards or this effort; the side panel shows the value to change, the sources in
order, what a change reaches and how the rule is kept; a fixed rule has no switch and is set aside only as the customer
asks; a look value changed for the effort is this effort's (Effort Formatting's layer); Style Sheet sends rules on or off
to Rules, and Copy Review cannot skip a fixed rule. Fictional (Kestrel)."""
from PySide6.QtCore import Qt
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, prodrules as PRL, roleaccess as RA, rulebook as RB, suggestrules as SR
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)   # RF1 (4.268.0): a change for an effort is confirmed
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
import effortformat as EFM, ruleset as RS
from skqt.rulecells import COL_FROM, SUB

w.go("rules"); app.processEvents()
pg = w.rules_page; v = pg.view
v.set_scope("standards"); app.processEvents()      # 4.270.0: the page follows the standards bar's Global Standards | effort
r = v.select("serial_comma")
check("a fixed rule: the lock, its Chicago paragraph, no switch and no value", r["kind"] == "fixed" and "CMOS 6.19" in v.p_info.text()
      and not v.opt_buttons and v.value_shown() is None and not v.b_except.isVisibleTo(v)
      and v.t.item(v.row_of("serial_comma"), 1).text() == "Followed")
r = v.select("long_sentence")
check("our choice: the value and its choices, used for every effort (4.271.0: 25, STE 6.3)", v.value_shown() == "25")
v.use_value("30"); app.processEvents()
check("... changed: every effort reads 30", RS.get(cfg, "long_sentence")["value"] == 30 and RS.get(cfg, "long_sentence", w.ws)["value"] == 30
      and v.t.item(v.row_of("long_sentence"), 1).text() == "30")
check("... the panel says where the value comes from, in order, and what it reaches", "Where the value comes from" in v.p_info.text()
      and "Copy Review and the Technical Edit macros" in v.p_info.text())
v.set_scope("effort"); app.processEvents()
v.select("long_sentence"); v.use_value("35"); app.processEvents()
check("for this effort: 35, This effort as the source, set for effort, Back to the Global Standards offered", RS.get(cfg, "long_sentence", w.ws)["value"] == 35
      and RS.get(cfg, "long_sentence", w.ws)["source"] == "This effort" and v.t.item(v.row_of("long_sentence"), COL_FROM).text() == RS.get(cfg, "long_sentence", w.ws)["shown"]   # From: the standard's guide (4.271.0)
      and "Set for" in (v.t.item(v.row_of("long_sentence"), 1).data(SUB) or "") and v.b_reset.isVisibleTo(v)
      and RS.get(cfg, "long_sentence")["value"] != 35)     # 4.270.0: the effort's set stays as it was
v.reset_value(); app.processEvents()
check("... back to the standard", RS.get(cfg, "long_sentence", w.ws)["value"] == RS.get(cfg, "long_sentence")["value"] != 35)
v.select("range_dash")
check("a fixed rule for an effort offers Set aside as the customer asks", v.b_except.isVisibleTo(v) and "customer asks" in v.b_except.text())
v.ask_exception("RFP Section L.3, p. 4"); app.processEvents()
check("... set aside: Customer, and where it asks", RS.get(cfg, "range_dash", w.ws)["source"] == "Customer"
      and "RFP Section L.3" in v.p_info.text() and v.t.item(v.row_of("range_dash"), 1).text().startswith("Set aside (customer)"))
v.ask_exception(); app.processEvents()
check("... Follow the rule again", RS.get(cfg, "range_dash", w.ws)["on"])
v.show_tab("Look"); app.processEvents()
r = v.select("L-body_size")
check("Look: a formatting value, kept in Settings", r is not None and "Settings: body_size" in v.p_info.text() and v.value_shown() is not None)
v.use_value("12"); app.processEvents()
check("... changed for this effort: Effort Formatting's layer holds it", EFM.get(cfg, w.ws, "body_size")["effort"] == 12
      and v.t.item(v.row_of("L-body_size"), COL_FROM).text() == "Ours" and RS.get(cfg, "L-body_size", w.ws)["set"])
v.reset_value(); app.processEvents()
check("... and back", EFM.get(cfg, w.ws, "body_size")["effort"] is None)

# 4.245.0 (RU3): the customer's limit from Shred's submission requirements, red with Fit to
from skqt.custdocs import Ctx
Ctx(w).reg.add("Format", "Font", "12 point or larger")
EFM.set_value(cfg, w.ws, "body_size", 11)
v.refresh(); app.processEvents()
v.show_tab("Look"); r = v.select("L-body_size"); app.processEvents()
check("RU3: 11 pt breaks the customer's 12 pt: red, Fit to 12", r.get("breaks") and v.b_fit.isVisibleTo(v) and "12" in v.b_fit.text()
      and "customer" in v.p_limit.text(), (r.get("breaks"), v.b_fit.text()))
v.fit(); app.processEvents()
check("... Fit to sets this effort's value", EFM.get(cfg, w.ws, "body_size")["effort"] == 12 and not v.select("L-body_size").get("breaks"))

w.rail_go("stylesheet"); app.processEvents()
sp = w.stylesheet_page
rp = sp.open_rules(); app.processEvents()
check("Style Sheet: Open Rules goes to Writing for this effort", w.stack.currentWidget() is pg and v.tab == "Technical Editing" and v.scope == "effort")
te = w.techedit_page
te.found = [{"rule": "serial_comma", "key": "k1"}, {"rule": "passive", "key": "k2"}]
te.fill = lambda: None
off = te.rule_off(list(te.found))
check("Copy Review: Skip in this effort turns off an ordinary rule, never a fixed one", "passive" in off and "serial_comma" not in off, off)

w.close()
n = sum(checks)
print(f"QT RU2 RULES {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
