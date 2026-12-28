"""4.367.0 (LD-2, open item 300; his card of 2026-12-28 08:23 MT): the Slides column on the Rules page, offscreen: a check
box for each writing rule, for every effort and for one; an effort's change asks first; back to the standard; no box where
a rule has no meaning on a slide; greyed while the rule is off. Fictional (Kestrel)."""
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
import slideset as SL
from skqt.rulecells import COL_SLIDES, EDITABLE, SUB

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


def cell(rid):
    return v.t.item(v.row_of(rid), COL_SLIDES)


def box(rid):
    return cell(rid).data(Qt.UserRole)


def click(rid):
    v._clicked(v.row_of(rid), COL_SLIDES); app.processEvents()


v.set_scope("standards"); app.processEvents()
check("a rule is read on slides at the start, a spelled-out number is not", (box("doubled"), box("numbers_small")) == (True, False))
check("no box where it has no meaning on a slide, or for a look rule", box("keep_together") is None and box("L-body_size") is None
      and "PowerPoint" in cell("keep_together").toolTip())
click("keep_together")
check("... and a click there does nothing", box("keep_together") is None)
click("doubled")
check("for every effort: a click turns it off, unasked", box("doubled") is False and SL.standard(cfg, "doubled") is False and not ASKED)
check("... it still holds in documents", RS.get(cfg, "doubled")["on"] and "Not read on PowerPoint slides" in v.p_info.text(), v.p_info.text())
click("doubled")
check("... and on again", box("doubled") is True)

v.set_scope("effort"); app.processEvents()
click("doubled")
check("for the effort it asks first, naming both", len(ASKED) == 1 and "Slides Yes" in ASKED[0][1] and "For Kestrel: Slides No" in ASKED[0][1], ASKED)
check("... Cancel changes nothing", box("doubled") is True and SL.of(cfg, "doubled", w.ws) is True)
ANSWER[0] = QMessageBox.Yes
click("doubled")
check("... Yes: this effort only", box("doubled") is False and SL.standard(cfg, "doubled") is True and SL.of(cfg, "doubled", w.ws) is False)
i = v.row_of("doubled")
check("... marked, with the standard it departs from", "Set for" in (v.t.item(i, 1).data(SUB) or "") and "Slides Yes" in v.t.item(i, 1).toolTip()
      and v.p_set.isVisibleTo(v) and v.p_set.text() == "Set for Kestrel. The standard is Slides Yes.", v.p_set.text())
check("... and can go back, a fixed rule too", v.b_reset.isVisibleTo(v))
v.reset_value(); app.processEvents()
check("... back to the standard", box("doubled") is True and RS.set_for_effort(cfg, w.ws) == [])
v.select("long_sentence"); v.use_value("35"); app.processEvents(); click("long_sentence")
check("a value and its slides, both said", v.p_set.text().endswith(", Slides No.") and "25" in v.p_set.text(), v.p_set.text())
v.reset_value(); app.processEvents()
check("... both go back at once", RS.set_for_effort(cfg, w.ws) == [] and box("long_sentence") is False)
v.select("passive")
if RS.get(cfg, "passive", w.ws)["on"]:
    v.switch(False); app.processEvents()
was = SL.of(cfg, "passive", w.ws)
check("a rule that is off: the box is greyed and says why", cell("passive").data(EDITABLE) is False and box("passive") is False and "off" in cell("passive").toolTip())
click("passive")
check("... and a click changes nothing", SL.of(cfg, "passive", w.ws) == was)

w.close()
print(f"QT SLIDES {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
