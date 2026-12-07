"""4.144.0 (TP3 of claude/stationkeeper-acronyms-direction.md), offscreen: Acronyms > More > Finding rules... is one window
for what keeps a candidate from coming back: the Skipped always list with its Part of a word marks (Take off brings a term
back to decide), Letters joined by a hyphen are one term, Meaning from context and Fixes for misread text. Head start's More
no longer lists those three on their own. Fictional content only."""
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
A.DATA_DIR = os.path.join(tmp, "Stationkeeper Data"); os.makedirs(A.DATA_DIR)
import effort as E, acrskip as SK, acrpage as P
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import findrules as FR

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
w.open_effort("Kestrel"); w.go("acronyms"); app.processEvents()
ap = w.acronym_page
s = ap.session
check("the effort's acronym session", s is not None)
more = [a.text() for a in ap.bar.more_menu.actions() if a.text()]
check("Head start's More has Finding rules..., not the three rules on their own", "Finding rules..." in more and not any(x in more for x in
      ("Letters joined by a hyphen are one term", "Meaning from context", "Fixes for misread text...")), more)
SK.add("KDR"); SK.add("ss", "addressed")
s.results["KDR"] = {"category": "Acronym", "count": 1, "locations": [], "definitions": [""], "status": "NEW CANDIDATE"}
SK.apply(s.results)
check("a Skipped always term is out of To decide", s.results["KDR"].get("skipped_always"))
dlg = FR.window(ap, run=False)
got = [(dlg.table.item(i, 0).text(), dlg.table.item(i, 1).text()) for i in range(dlg.table.rowCount())]
check("the window lists each Skipped always row and each Part of a word mark with its word", got == [("KDR", "(wherever it is)"), ("ss", "addressed")], got)
n = dlg.take_off([0])
check("Take off: the term comes back to decide, its row gone", n == 1 and not s.results["KDR"].get("skipped_always")
      and "KDR" not in SK.terms() and dlg.table.rowCount() == 1)
was = P.hyphen_whole(s)
dlg.hyphen.setChecked(not was); app.processEvents()
check("Letters joined by a hyphen are one term is a tick in the window, and it sets the rule", P.hyphen_whole(s) == (not was))
labels = [b.text() for b in dlg.findChildren(type(ap.b_again))]
check("Meaning from context and Fixes for misread text... are in the window", "Meaning from context" in labels and "Fixes for misread text..." in labels, labels)
w.close()
n = sum(checks)
print(f"QT FINDRULES 41440 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
