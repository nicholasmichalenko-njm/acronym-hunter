"""4.256.0 (SR3 of claude/stationkeeper-scif-ready-direction.md, open item 118) offscreen: Stationkeeper runs as the SCIF
build does, without the modules it leaves out (scifbuild.LEFT_OUT made impossible to import here). The window opens, an
effort opens, Help and support shows no Note this, Walk notes and Send training data say SCIF-ready, Acronyms' Skipped
and corrected terms opens without the trainer's line, and the self test's report says all are left out. Fictional data only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import scifbuild as SB
for m in SB.LEFT_OUT:                         # as if the package did not hold them
    sys.modules[m] = None
import app_gui as A
import effort as E, secure
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QDialog.exec = lambda self: 0
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


check("none of them can be found", SB.report() == f"left out: all {len(SB.LEFT_OUT)}", SB.report())
secure.ACTIVE = True
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
said = []
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
real_status = w.status
w.status = lambda t, *a, **k: (said.append(t), real_status(t, *a, **k))
check("the window opens", "Stationkeeper" in w.windowTitle(), w.windowTitle())
w.open_effort("Kestrel"); app.processEvents()
check("an effort opens", w.effort_name == "Kestrel")
from skqt import helpcenter as HC
card = HC.support_card(w)
check("Help and support: no Note this", card.note_on.isHidden() or not card.note_on.isVisibleTo(card))
check("Walk notes says SCIF-ready and opens nothing", w.open_notes(run=False) is None and any("SCIF-ready" in t for t in said), said)
said.clear()
w.go("settings"); app.processEvents()
check("Send training data says SCIF-ready", w.settings_page.send_training() is None and any("SCIF-ready" in t for t in said), said)
w.go("acronyms"); app.processEvents()
from skqt import findrules as FR
dlg = FR.window(w.acronym_page, run=False)
check("Skipped and corrected terms opens, with no trainer line", dlg is not None and dlg.teach_cmd is None)
for m in SB.LEFT_OUT:
    check(f"(still not loaded: {m})", sys.modules.get(m) is None)
secure.ACTIVE = False
print(f"QT SCIFLEFTOUT 42560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
