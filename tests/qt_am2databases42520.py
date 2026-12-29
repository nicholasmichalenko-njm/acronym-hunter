"""4.252.0 (AM2; his C7, C8, C11 and C36 of 2026-12-16): the line across the top of the Acronyms tabs says
"Customer's lists: N of M in use" and "Databases: N of M in use", each a dropdown with a tick per list or database; the
scan reads only the ticked ones. Databases are added and removed in Settings (Acronym databases); no Add a file on the
line. Customer's lists are ticked per effort. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DB_FILE = os.path.join(tmp, "acronym_database.csv")      # this test's own The Acronym Database: tests running beside it share the sandbox's
open(A.DB_FILE, "w", encoding="utf-8").write("Term,Category,Definition,Action\n")
import acrdbs as DB
DB.PATH = os.path.join(tmp, "acronym_databases.json")
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, acrtopline as TL
from skqt.mainwin import MainWindow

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


def pump(n=5):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


w.open_effort("Kestrel"); pump()
w.go("acronyms"); pump(3)
line = w.acr_topline
check("the line: Customer's lists: 0 of 0 in use, Databases: 1 of 1 in use", line.cust.text().startswith("Customer's lists: 0 of 0 in use")
      and line.db.text().startswith("Databases: 1 of 1 in use"), (line.cust.text(), line.db.text()))
check("no Add a file on the line (C8, C36)", not hasattr(line, "cust_add") and not hasattr(line, "db_add")
      and "Add a file" not in [b.text() for b in line.findChildren(__import__("PySide6.QtWidgets", fromlist=["x"]).QPushButton)])

team = os.path.join(tmp, "Kestrel team database.csv")
open(team, "w", encoding="utf-8").write("Term,Category,Definition,Action\nKZQX,Acronym,Kestrel Zone Quartz Exchange,Include\n")
sp = w.settings_page
sp.add_databases([team]); pump()
check("Settings, Acronym databases: Acronym Database and the one added, each ticked",
      [(sp.dbs.item(i).text(), sp.dbs.item(i).checkState() == __import__("PySide6.QtCore", fromlist=["x"]).Qt.Checked)
       for i in range(sp.dbs.count())] == [("Acronym Database", True), ("Kestrel team database", True)],
      [sp.dbs.item(i).text() for i in range(sp.dbs.count())])
TL.refresh(w); pump()
check("the line says 2 of 2 in use", line.db.text().startswith("Databases: 2 of 2 in use"), line.db.text())
menu = TL.db_menu(w)
acts = [(a.text(), a.isChecked()) for a in menu.actions() if a.isCheckable()]
check("the Databases dropdown has a tick per database", acts == [("Acronym Database", True), ("Kestrel team database", True)], acts)
next(a for a in menu.actions() if a.text() == "Kestrel team database").trigger(); pump()
check("a tick taken off in the dropdown: the scan no longer reads it, the line says 1 of 2",
      "KZQX" not in A.load_database()[0] and line.db.text().startswith("Databases: 1 of 2 in use"), line.db.text())
check("... and Settings shows it unticked", sp.dbs.item(1).checkState() != __import__("PySide6.QtCore", fromlist=["x"]).Qt.Checked)
check("the dropdown also offers Add or remove databases in Settings",
      any(a.text() == "Add or remove databases in Settings..." for a in TL.db_menu(w).actions()))
sp.dbs.setCurrentRow(1); sp.remove_database(); pump()
check("Remove in Settings takes it off", [e[0] for e in DB.entries()] == [DB.MINE], DB.entries())
sp.dbs.setCurrentRow(0)
check("Acronym Database cannot be removed", sp.remove_database() is None and len(DB.entries()) == 1)

cl = os.path.join(tmp, "Kestrel_customer_list.csv")
open(cl, "w", encoding="utf-8").write("Acronym,Definition\nKTS,Kestrel Test Stand\n")
w.acronym_page.client_lists(add_paths=[cl]); TL.refresh(w); pump()
check("a customer's list: 1 of 1 in use", line.cust.text().startswith("Customer's lists: 1 of 1 in use"), line.cust.text())
check("its meanings are used", "KTS" in A.CLIENT_DB)
menu = TL.cust_menu(w)
ticks = [a for a in menu.actions() if a.isCheckable()]
check("the Customer's lists dropdown has a tick per list", len(ticks) == 1 and ticks[0].isChecked(), [a.text() for a in ticks])
ticks[0].trigger(); pump()
check("ticked off: its meanings are not used, kept with the effort, 0 of 1", "KTS" not in A.CLIENT_DB
      and line.cust.text().startswith("Customer's lists: 0 of 1 in use") and w.ws.get("client_lists_off"), line.cust.text())
TL.cust_menu(w).actions()[0].trigger(); pump()
check("ticked on again", "KTS" in A.CLIENT_DB and line.cust.text().startswith("Customer's lists: 1 of 1 in use"), line.cust.text())
w.close()
n = sum(checks)
print(f"QT AM2 DATABASES 42520 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
