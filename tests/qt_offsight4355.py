"""4.355.0 (LU-5 and LU-6, open item 278), offscreen: Keywords, Themes, Accuracy and Apply in Word are out of sight: no
tab, button, More row, pin, Guide topic, Ctrl+K entry or Export All box, even with the pages set aside shown; their code
stays and their pages still open from code."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt_off4355"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import menufocus as MF
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, guide as G, loosetools as LT, modes, toolshome as TH
from skqt.helpcenter import Finder
from skqt.mainwin import MainWindow

checks = []
FOUR = {"keywords", "sort", "shredacc", "applyword"}


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Osprey"); f.saved.choose(tmp); f.create(); app.processEvents()

for shown in (False, True):
    modes.save(**{MF.SETTING: shown})
    say = " (with the pages set aside shown)" if shown else ""
    check("the four are off the menu" + say, FOUR <= MF.hidden(modes.settings()))
    w.go("audit"); app.processEvents()
    check("Check a Draft is a tab of Drafts (4.363.0)" + say, w._tab_keys[:2] == ["drafts", "audit"] and not {"fixcopy", "applyword"} & set(w._tab_keys), w._tab_keys)
    w.go("finalcheck"); app.processEvents()
    check("Submission Check has no Keywords button" + say, "Keywords..." not in [b.text() for b in w.finalcheck_page.findChildren(QPushButton)])
    w.go("assign"); app.processEvents()
    LT.fill_shred(w.assign_page)
    check("Shred's More has neither Themes nor Shred Accuracy, nor a line left over" + say,
          not any(a.isVisible() for a in w.assign_page.tool_acts.values()) and not w.assign_page.tool_line.isVisible())
    keys = {e[3][1] for e in Finder(w).entries if e[0] == "Page"}
    check("Ctrl+K does not list them, nor Storyboards" + say, not keys & (FOUR | {"storyboards"}) and "finalcheck" in keys, keys & FOUR)
    w.go("exportall"); app.processEvents()
    ep = w.pages["exportall"]
    check("Export All does not offer the keyword list" + say, "keywords" not in ep.boxes and "keywords" not in ep.available())

TH.save_pins(cfg, ["sort", "keywords", "shredacc", "applyword", "assign"])
check("a pin saved before does not show", not set(TH.load_pins(cfg)) & FOUR and "assign" in TH.load_pins(cfg))
g = G.GuideWindow(w, "start")
check("the Guide has no topic for them", not set(g.shown()) & FOUR)
seen = []
for _i in range(len(G.TOPICS)):
    seen.append(g.key); g._step(1)
check("... and Next does not step into one", not set(seen) & (FOUR | set(MF.OFF)) and len(set(seen)) == len(g.shown()), set(seen) & set(MF.OFF))
g.show_topic("sort")
check("... nor does a link or F1", g.key == "start", g.key)
import workspace as W
W.write_json(w.ws.p("qt_view.json"), {"page": "sort"})
w.go("library"); app.processEvents(); w.safety.restore_view(); app.processEvents()
check("an effort last left on one opens where it would with none kept", w.stack.currentWidget() is w.pages["library"])
for k in sorted(FOUR):
    w.go(k); app.processEvents()
    check(f"the code stays: {k} still opens from code", w.stack.currentWidget() is w.pages[k])
w.close()
n = sum(checks)
print(f"QT OFF SIGHT {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
