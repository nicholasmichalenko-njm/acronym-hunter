"""4.268.0 (RF1 of claude/stationkeeper-rules-direction.md, open item 213, his card of 2026-12-20 16:35 MT): the Rules page,
offscreen. Show menus From (Chicago, Ours), Category and Affects, an Affects column; a value changed for an effort asks
first, and Cancel changes nothing; a confirmed change marks the row Set for effort and the Set for effort filter appears;
it goes when the value is back to the standard. Fictional (Kestrel)."""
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
import effort as E
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
ASKED = []
ANSWER = [QMessageBox.Cancel]


def _ask(_parent, title, text, *a, **k):
    ASKED.append((title, text))
    return ANSWER[0]


QMessageBox.question = staticmethod(_ask)
from skqt import design as theme
from skqt.mainwin import MainWindow
import ruleset as RS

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
w.go("rules"); app.processEvents()
v = w.rules_page.view


def ids():
    return [v.t.item(i, 0).data(Qt.UserRole) for i in range(v.t.rowCount()) if v.t.item(i, 0) and v.t.item(i, 0).data(Qt.UserRole)]


def froms():
    return {v.t.item(i, 2).text() for i in range(v.t.rowCount()) if v.t.item(i, 2)}


check("four columns: Rule, Value, From, Affects", [v.t.horizontalHeaderItem(i).text() for i in range(4)] == ["Rule", "Value", "From", "Affects"])
check("From offers all, Chicago and Ours only", [v.f_from.itemText(i) for i in range(v.f_from.count())] == ["From: all", "Chicago", "Ours"])
check("Affects offers the five", [v.f_aff.itemData(i) for i in range(1, v.f_aff.count())] == list(RS.AFFECTS))
groups = [v.f_cat.itemData(i) for i in range(1, v.f_cat.count())]
check("Category offers this tab's headings", len(groups) >= 5 and all(g in {r["group"] for r in v.rows} for g in groups), groups)
check("From reads Chicago or Ours on every row", froms() and all(f == "Ours" or f.startswith("Chicago ") for f in froms()), froms())
everything = len(ids())
v.f_from.setCurrentIndex(v.f_from.findData("Chicago")); app.processEvents()
check("Show Chicago: only Chicago rules", ids() and all(f.startswith("Chicago ") for f in froms()) and len(ids()) < everything, froms())
v.f_from.setCurrentIndex(v.f_from.findData(RS.OURS)); app.processEvents()
check("Show Ours: only our rules", ids() and froms() == {"Ours"}, froms())
v.f_from.setCurrentIndex(0)
v.f_aff.setCurrentIndex(v.f_aff.findData(RS.WORD_MACROS)); app.processEvents()
check("Affects Word macros: only rules a macro keeps", ids() and all(RS.WORD_MACROS in RS.get(cfg, i)["affects"] for i in ids()))
v.f_cat.setCurrentIndex(v.f_cat.findData(groups[0])); app.processEvents()
check("Category with Affects: both apply", all(RS.get(cfg, i)["group"] == groups[0] for i in ids()))
v.show_tab("Look"); app.processEvents()
check("Look: its own headings; the chosen one not there goes back to all", v.f_cat.currentIndex() == 0 and v.f_cat.count() > 2)
v.f_aff.setCurrentIndex(0); v.show_tab("Writing"); app.processEvents()
r = v.select("serial_comma")
check("selecting a rule Show hides clears Show", r is not None and v.row_of("serial_comma") >= 0)

check("Global Standards: no Set for effort filter", not v.f_set.isVisibleTo(v))
v.scope_box.setCurrentIndex(v.scope_box.findData("effort")); app.processEvents()
check("this effort, nothing changed: no Set for effort filter", not v.f_set.isVisibleTo(v))
v.select("dash_break")
ANSWER[0] = QMessageBox.Cancel
v.use_value("Spaced en dash"); app.processEvents()
check("a change for the effort asks first, naming the standard and the new value", ASKED and "Closed em dash" in ASKED[-1][1]
      and "Spaced en dash" in ASKED[-1][1] and "Kestrel" in ASKED[-1][1], ASKED[-1:] if ASKED else None)
check("... Cancel changes nothing", RS.get(cfg, "dash_break", w.ws)["value"] == "Closed em dash" and not v.f_set.isVisibleTo(v))
ANSWER[0] = QMessageBox.Yes
v.use_value("Spaced en dash"); app.processEvents()
i = v.row_of("dash_break")
check("... confirmed: set for effort, From stays Chicago 6.91", RS.get(cfg, "dash_break", w.ws)["value"] == "Spaced en dash"
      and "set for effort" in v.t.item(i, 1).text() and v.t.item(i, 2).text() == "Chicago 6.91")
check("... the Set for effort filter appears with its count", v.f_set.isVisibleTo(v) and "(1)" in v.f_set.text())
n = len(ASKED)
v.select("passive"); v.p_on.setChecked(not v.p_on.isChecked()); app.processEvents()
check("a switch for the effort asks too", len(ASKED) == n + 1 and "(2)" in v.f_set.text())
v.f_set.setChecked(True); app.processEvents()
check("Set for effort shows only those rules", sorted(ids()) == ["dash_break", "passive"], ids())
n = len(ASKED)
v.select("passive"); v.p_on.setChecked(not v.p_on.isChecked()); app.processEvents()
check("switched back: no question, one left", len(ASKED) == n and "(1)" in v.f_set.text() and ids() == ["dash_break"], ids())
v.select("dash_break"); v.reset_value(); app.processEvents()
check("back to the standard: the filter goes and every rule shows", not v.f_set.isVisibleTo(v) and not v.f_set.isChecked()
      and len(ids()) > 2 and RS.set_for_effort(cfg, w.ws) == [])
n = len(ASKED)
v.select("long_sentence"); v.use_value("30"); app.processEvents()
check("a value the same as the standard asks nothing", len(ASKED) == n)

w.close()
print(f"QT RF1 FILTERS {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
