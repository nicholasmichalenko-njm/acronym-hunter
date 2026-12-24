"""4.149.0 (QF5; Nicholas 2026-12-07 07:22 MT about "the number of meanings that are different from your database": "Unless
we're showing a way to add these to the database, I'm not sure it's particularly important"): Acronyms > The list's Show
has Meanings not in the Acronym Database, and while it shows, Add to the Acronym Database acts on the selected rows (never all at once).
The row's own command reads Add to the Acronym Database. Fictional content only."""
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
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrlistbar as LB
from skqt import effortlistextras as LX
from skqt import effortlistpage as LP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel")
L.add_or_update("KGS", Definition="Kestrel Ground Station", Status="In the list")
L.add_or_update("KTV", Definition="Kestrel Test Vehicle", Status="In the list")
L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
import acrsuggest as AS
AS.differs_from_database = lambda results: {"KTV": ("Kestrel Test Vehicle", ["Kestrel Thermal Vacuum"])}   # the database's say
check("the row's command reads Add to database, with Acronym Database in it (4.213.0, AM4 C21)", "Add to database" in LB.ROW and LB.DATABASES[0][1] == "Acronym Database")
check("Add to the Acronym Database is not shown before the Show choice", not lp.b_adddb.isVisible())
i = lp.f_status.findText(LP.DBDIFF)
check("Show has Meanings not in the Acronym Database", i >= 0)
lp.f_status.setCurrentIndex(i); app.processEvents()
check("picked: only the terms whose meaning the database does not hold, and Add to the Acronym Database shows", lp.terms == ["KTV"]
      and lp.b_adddb.isVisible(), lp.terms)
said = []
lp.host.status = lambda m: said.append(m)
check("with nothing selected it asks for a selection: never all at once", lp.add_to_db() is None and "Select" in said[-1])
got = []
LX.to_database = lambda page, terms=None, run=True: got.append(terms) or {"added": len(terms)}
lp.table.selectRow(0); app.processEvents()
lp.add_to_db()
check("... the selected rows go to the database", got == [["KTV"]], got)
lp.f_status.setCurrentIndex(0); app.processEvents()
check("another Show choice: the button goes", not lp.b_adddb.isVisible())
w.close()
n = sum(checks)
print(f"LIST DB 4.149.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
__import__("hangguard").end(0 if n == len(checks) else 1)
