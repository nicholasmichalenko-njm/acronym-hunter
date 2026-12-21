"""4.271.0 (open item 216, his cards 2026-12-20 22:37 MT "Name the guide, every rule On/Off" and 22:53 MT "Yes, they
stay On as Ours"): the Rules page offscreen. From names the guide with its full name in the panel; a rule with a value
and a fixed rule have their own On/Off on the Global Standards; an effort's On/Off asks first; a fixed rule on an
effort keeps only the customer exception. Fictional (Kestrel)."""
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
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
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
pg = w.rules_page; v = pg.view


def onoff():
    return [b.text() for b in v.on_buttons if b.isVisibleTo(v)]


v.set_scope("standards"); v.clear_show(); app.processEvents()
r = v.select("unit_space"); app.processEvents()
check("From names the guide", r is not None and r["shown"] == "NIST 7.2")
check("... and the panel gives its full name", "NIST Guide to the SI" in v.p_info.text(), v.p_info.text()[:200])
r = v.select("long_sentence"); app.processEvents()
check("a rule with a value has its own On/Off on the Global Standards", onoff() == ["On", "Off"] and v.p_on_label.isVisibleTo(v), onoff())
v.switch(False); app.processEvents()
check("Off for every effort: the list shows Off", RS.get(cfg, "long_sentence", None)["on"] is False
      and v.t.item(v.t.currentRow(), 1).text() == "Off", v.t.item(v.t.currentRow(), 1).text())
v.switch(True); app.processEvents()
r = v.select("short_last"); app.processEvents()
check("a rule no guide holds starts Off and says so", r["on"] is False and "no guide holds it; it starts Off" in v.p_info.text())
r = v.select("spaces"); app.processEvents()
check("a fixed rule has On/Off on the Global Standards", onoff() == ["On", "Off"])
v.set_scope("effort"); app.processEvents()
r = v.select("spaces"); app.processEvents()
check("... but not on an effort (the customer exception instead)", onoff() == [] and v.b_except.isVisibleTo(v), onoff())
ASKED = []
QMessageBox.question = staticmethod(lambda *a, **k: (ASKED.append(a[1]), QMessageBox.Yes)[1])
r = v.select("long_sentence"); app.processEvents()
v.switch(False); app.processEvents()
r = RS.get(cfg, "long_sentence", w.ws)
check("an effort's Off asks first and is Set for effort", ASKED and not r["on"] and r["set"], ASKED)
v.reset_value(); app.processEvents()
check("Back to the standard turns it On again", RS.get(cfg, "long_sentence", w.ws)["on"] and not RS.get(cfg, "long_sentence", w.ws)["set"])

w.close()
print(f"QT RULE GUIDES {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if all(checks) else 1)
