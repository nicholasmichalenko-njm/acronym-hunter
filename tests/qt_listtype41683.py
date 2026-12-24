"""4.168.3 offscreen (TY1; Nicholas 2026-12-09 12:55 MT: "I also need to be able to modify the type in the list view.
Govt was listed as a unit but it is actually an abbreviation"). On List a term's type is changed on its row: Change
type... in the row's menu, or a double-click on its Type. The row, its tag, the find and the Acronym Database rows for
the term all take the new type (his pick for a corrected meaning, 12:00 MT: "Database and this effort's list"); the
definition and everything else stay. Fictional content (the Kestrel program)."""
import csv, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication, QCheckBox, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrtag as TG, acrdefineui as DU, acrlistbar as LB, effortlistpage as ELP
import acrreview as AR, acrflags as FL
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    wr.writerow(["Kgvt", "Kestrel Government", "Unit", "Include"])
    wr.writerow(["Kgvt", "Kestrel Govt Team", "Unit", "Include"])
    wr.writerow(["KGS", "Kestrel Ground Station", "Acronym", "Include"])
    wr.writerow(["Kgvt", "", "Unit", "Exclude"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_type.docx")
d = Document()
d.add_paragraph("The Kgvt office and the KGS team test the KQZ panel.")
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
ALL = ["KGS", "KQZ", "Kgvt"]
check("the scan found the terms", set(ALL) <= set(s.results), sorted(s.results))
s.add(ALL)
s.list_definition("Kgvt", "Kestrel Government")
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
rows = lambda: E.EffortList(LIST).load().rows
db = lambda: [(r[0], r[1], r[2], r[3]) for r in A.read_db_rows()]
cell = lambda t, c: lp.table.item(lp.terms.index(t), c)
check("Kgvt came in as a unit, as the database has it", rows()["Kgvt"]["Type"] == "Unit" and cell("Kgvt", 2).text() == "Unit", rows()["Kgvt"])
from skqt import acrtypeui as TU
import acrtype as TY
check("the row's menu has Change type...", "Change type..." in [x for x, _f in LB.row_actions(lp)], [x for x, _f in LB.row_actions(lp)])
lp.select(["Kgvt"]); app.processEvents()
m = TU.menu(lp)
check("... which offers the four types, the row's own ticked", [(a.text(), a.isChecked()) for a in m.actions()]
      == [("Acronym", False), ("Abbreviation", False), ("Unit", True), ("Symbol", False)], [(a.text(), a.isChecked()) for a in m.actions()])
check("a double-click on the Type opens the same choice", TU.on_double(lp, lp.terms.index("Kgvt"), 2, run=False) is not None
      and TU.on_double(lp, lp.terms.index("Kgvt"), 3, run=False) is None)
n = TU.change(lp, "Abbreviation"); app.processEvents()
check("Abbreviation: the row is an abbreviation", n == 1 and rows()["Kgvt"]["Type"] == "Abbreviation" and cell("Kgvt", 2).text() == "Abbreviation", rows()["Kgvt"])
check("... its tag is Abb", cell("Kgvt", 0).data(TG.TAG) == "Abb", cell("Kgvt", 0).data(TG.TAG))
check("... its definition and status are untouched", rows()["Kgvt"]["Definition"] == "Kestrel Government" and rows()["Kgvt"]["Status"] == E.IN, rows()["Kgvt"])
check("... the find is an abbreviation too (Decide shows the same)", A.base_type(s.results["Kgvt"]["category"]) == "Abbreviation", s.results["Kgvt"]["category"])
check("... the Acronym Database: every meaning of Kgvt is an abbreviation, nothing else changed",
      db() == [("Kgvt", "Abbreviation", "Kestrel Government", "Include"), ("Kgvt", "Abbreviation", "Kestrel Govt Team", "Include"),
               ("KGS", "Acronym", "Kestrel Ground Station", "Include"), ("Kgvt", "Unit", "", "Exclude")], db())
check("... and it says what it did", "Kgvt is an abbreviation" in TU.LAST and "database" in TU.LAST, TU.LAST)
check("the same type again does nothing", TU.change(lp, "Abbreviation") == 0)
lp.select(["KGS", "KQZ"]); app.processEvents()
n = TU.change(lp, "Symbol", ["KGS", "KQZ"]); app.processEvents()
check("several rows at once; a term not in the database changes on the list only",
      n == 2 and rows()["KQZ"]["Type"] == "Symbol" and rows()["KGS"]["Type"] == "Symbol" and ("KGS", "Symbol", "Kestrel Ground Station", "Include") in db()
      and not [r for r in db() if r[0] == "KQZ"], (n, lp.selected(), rows()["KGS"]["Type"], TU.LAST))
check("a type that is not one of the four is refused", TY.change(s, ["KGS"], "Designator") == {"list": 0, "database": 0})
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
check("reading the file again keeps the type", rows()["Kgvt"]["Type"] == "Abbreviation" and A.base_type(ap.session.results["Kgvt"]["category"]) == "Abbreviation",
      (rows()["Kgvt"], ap.session.results["Kgvt"]["category"]))
n = sum(checks)
print(f"QT LISTTYPE 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
