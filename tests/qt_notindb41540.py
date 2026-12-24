"""4.154.0 (DB1), offscreen: The list's Show has Not in the Acronym Database: every term in the list the database does not hold
at all (his words, 2026-12-07 10:44 MT: "we do often run into items that are not in our list and I need to be able to add
them to database if I want and to choose not to if not"). Add to the Acronym Database shows with it, takes only the selected
rows, and carries each term's Type. Nothing goes to the database by itself. Fictional content only."""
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
A.DB_FILE = os.path.join(tmp, "db.csv")
with open(A.DB_FILE, "w", encoding="utf-8") as f:
    f.write("Term,Category,Definition,Action\nKPO,Acronym,Kestrel Program Office,Include\n")
DB_BEFORE = open(A.DB_FILE, encoding="utf-8").read()
import effort as E, office_pdf as OP, acrmore as AM
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import effortlistpage as ELP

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
AM.add_manual(s, "KQM", "Acronym", "Kestrel Quality Manual", "", ("results", "list"))
AM.add_manual(s, "dBW", "Unit", "decibel watts", "", ("results", "list"))
w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
items = [lp.f_status.itemText(i) for i in range(lp.f_status.count())]
check("Show has Not in the Acronym Database", ELP.NOTINDB in items, items)
lp.f_status.setCurrentText(ELP.NOTINDB); lp.fill(); app.processEvents()
check("it lists the terms the database does not hold at all", sorted(lp.terms) == ["KQM", "dBW"], lp.terms)
check("Add to the Acronym Database shows with it", lp.b_adddb.isVisibleTo(lp))
check("nothing went to the database by itself", open(A.DB_FILE, encoding="utf-8").read() == DB_BEFORE)
lp.table.selectRow(lp.terms.index("dBW")); app.processEvents()
got = lp.add_to_db()
rows = {r[0]: r for r in A.read_db_rows()}
check("Add to the Acronym Database takes only the selected row, with its Type", "dBW" in rows and rows["dBW"][1] == "Unit"
      and "KQM" not in rows, rows)
lp.fill(); app.processEvents()
check("... and it leaves the Show", lp.terms == ["KQM"], lp.terms)
w.close()
n = sum(checks)
print(f"QT NOT IN DB 41540 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
