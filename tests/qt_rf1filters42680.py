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
import rulefacets as F
from skqt.rulecells import COL_FROM, SUB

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
    return {v.t.item(i, COL_FROM).text() for i in range(v.t.rowCount()) if v.t.item(i, COL_FROM)}


def views():
    return [v.views.tabData(i) for i in range(v.views.count())]


def set_count():
    i = views().index("set") if "set" in views() else -1
    return int(v.views.tabText(i).split()[-1]) if i >= 0 else 0


# 4.270.0 (RC1, his card "Views, sections, search, chips"): RF1's Show menus are replaced; its From labels, confirm and
# Set for effort mark stay. The Affects column moved to the panel and the Filter.
check("six columns: Rule, Value, Slides, From, Applies, Required", [v.t.horizontalHeaderItem(i).text() for i in range(6)] == ["Rule", "Value", "Slides", "From", "Applies", "Required"])
check("Filter's From offers each guide and Ours (4.271.0, his card 2026-12-20 22:37 MT)", [x for k, _n, vals in F.FACETS if k == "from" for x in vals] == list(F.FROM))
check("Filter's Affects offers the five", [x for k, _n, vals in F.FACETS if k == "affects" for x in vals] == list(RS.AFFECTS))
v.set_scope("standards"); v.show_tab("Technical Editing"); app.processEvents()
check("From reads a guide or Ours on every row (4.271.0)", froms() and all(f == "Ours" or f.startswith(("Chicago ", "Plain Language", "STE ", "NIST ", "GPO ", "Shipley"))
      for f in froms()), froms())
everything = len(ids())
v.toggle("from", "Chicago"); app.processEvents()
check("From: Chicago shows only Chicago rules", ids() and all(f.startswith("Chicago ") for f in froms()) and len(ids()) < everything, froms())
v.remove_chip("from"); v.toggle("from", RS.OURS); app.processEvents()
check("From: Ours shows only our rules", ids() and froms() == {"Ours"}, froms())
v.remove_chip("from"); v.toggle("affects", RS.WORD_MACROS); app.processEvents()
check("Affects Word macros: only rules a macro keeps", ids() and all(RS.WORD_MACROS in RS.get(cfg, i)["affects"] for i in ids()))
v.clear_show(); app.processEvents()
r = v.select("serial_comma")
check("selecting a rule shows it", r is not None and v.row_of("serial_comma") >= 0)

check("Global Standards: no Set for effort view", "set" not in views())
v.set_scope("effort"); v.show_tab("Technical Editing"); app.processEvents()
check("this effort, nothing changed: no Set for effort view", "set" not in views(), views())
v.select("dash_break")
ANSWER[0] = QMessageBox.Cancel
v.use_value("Spaced en dash"); app.processEvents()
check("a change for the effort asks first, naming the standard and the new value", ASKED and "Closed em dash" in ASKED[-1][1]
      and "Spaced en dash" in ASKED[-1][1] and "Kestrel" in ASKED[-1][1], ASKED[-1:] if ASKED else None)
check("... Cancel changes nothing", RS.get(cfg, "dash_break", w.ws)["value"] == "Closed em dash" and "set" not in views())
ANSWER[0] = QMessageBox.Yes
v.use_value("Spaced en dash"); app.processEvents()
i = v.row_of("dash_break")
check("... confirmed: set for effort, From stays Chicago 6.91", RS.get(cfg, "dash_break", w.ws)["value"] == "Spaced en dash"
      and "Set for" in (v.t.item(i, 1).data(SUB) or "") and v.t.item(i, COL_FROM).text() == "Chicago 6.91")
check("... the Set for effort view appears with its count", set_count() == 1, views())
n = len(ASKED)
v.select("passive"); v.switch(not RS.get(cfg, "passive", w.ws)["on"]); app.processEvents()
check("a switch for the effort asks too", len(ASKED) == n + 1 and set_count() == 2)
v.views.setCurrentIndex(views().index("set")); app.processEvents()
check("Set for effort shows only those rules", sorted(ids()) == ["dash_break", "passive"], ids())
n = len(ASKED)
v.select("passive"); v.switch(not RS.get(cfg, "passive", w.ws)["on"]); app.processEvents()
check("switched back: no question, one left", len(ASKED) == n and set_count() == 1 and ids() == ["dash_break"], ids())
v.select("dash_break"); v.reset_value(); app.processEvents()
check("back to the standard: the view goes and every rule shows", "set" not in views() and v.st["view"] == F.ALL
      and len(ids()) > 2 and RS.set_for_effort(cfg, w.ws) == [])
n = len(ASKED)
v.select("long_sentence"); v.use_value(RS._show(RS.get(cfg, "long_sentence")["value"])); app.processEvents()
check("a value the same as the standard asks nothing", len(ASKED) == n)

w.close()
print(f"QT RF1 FILTERS {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
