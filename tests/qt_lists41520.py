"""4.152.0 (LT1), offscreen: The list's More has Lists...; the Lists window starts from one list of all four, offers two
and four lists, refuses a type in no list and saves the effort's lists; Export the list... names the lists and writes
one Word file per list. Fictional content only."""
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
import effort as E, workspace as W, office_pdf as OP, acrmore as AM, acrtypelists as AL
OP.available = lambda: False
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrlistsview as LV, acrlistbar as LB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
s = w.acronym_page.session
if s is None:
    w.acronym_page.load(); app.processEvents(); s = w.acronym_page.session
AM.add_manual(s, "KPO", "Acronym", "Kestrel Program Office", "", ("results", "list"))
AM.add_manual(s, "dBW", "Unit", "decibel watts", "", ("results", "list"))
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
app.processEvents()
from PySide6.QtWidgets import QPushButton as _QPB
more = [b.text() for b in __import__("skqt.acrlistbar", fromlist=["x"]).export_window(lp, run=False).findChildren(_QPB)]
check("4.169.0 (NT5a): Lists... is inside Export the list... (List has no More)", "Lists..." in more and not lp.bar.more_menu.actions(), more)
dlg = LV.window(lp, run=False)
check("the window starts from one list of all four", dlg.read() == [{"name": AL.ALL_FOUR, "types": list(AL.TYPES)}], dlg.read())
dlg.use("two"); app.processEvents()
check("two lists: two rows, each with its types ticked", [x["types"] for x in dlg.read()] == [["Acronym", "Abbreviation"], ["Unit", "Symbol"]])
dlg.table.item(1, 4).setCheckState(Qt.Unchecked); app.processEvents()
check("a type in no list is said, and not saved", "Symbol is in no list" in dlg.why.text() and dlg.save() is False
      and w.ws.get(AL.KEY) is None, dlg.why.text())
dlg.table.item(1, 4).setCheckState(Qt.Checked)
check("saved with the effort", dlg.save() and [x["name"] for x in AL.lists(w.ws)] == ["Acronyms and Abbreviations", "Units and Symbols"])
ex = LB.export_window(lp, run=False)
check("Export the list... names the lists", "2 lists" in ex.lists.text() and "Units and Symbols" in ex.lists.text(), ex.lists.text())
out = os.path.join(tmp, "out")
made = ex.go(folder=out) or []
check("one Word file per list", len([m for m in made if m.endswith(".docx")]) == 2, made)
w.close()
n = sum(checks)
print(f"QT LISTS 41520 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
