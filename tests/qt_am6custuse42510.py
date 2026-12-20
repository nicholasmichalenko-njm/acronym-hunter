"""4.251.0 (AM6, his C39 of 2026-12-16 23:17 MT), offscreen: Acronyms > Lists, beside a term, says how the customer's
documents use and spell it out and whether ours matches; Show has Differs from the customer's documents. Fictional
content (the Kestrel program)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json")
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, office_pdf as OP, docxw
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import effortlistpage as LP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
DOC = os.path.join(tmp, "Kestrel Ops Plan.docx")
d = docxw.Doc(); d.heading("Operations", 1)
d.rich([("The Kestrel Mission Operations Center (KMOC) runs each pass. The KMOC logs it. The KQVX moves at dawn.", None)])
d.save(DOC)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.toast = lambda text: None
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page


def settle():
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    app.processEvents()


ap.scan([DOC]); settle()
s = ap.session
check("the terms are found", all(t in s.results for t in ("KMOC", "KQVX")), sorted(s.results))
s.add(["KMOC"], "Kestrel Mission Ops Cell")
s.add(["KQVX"], "Kestrel Quick Vehicle")
w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
lp.refresh()
i = lp.f_status.findText(LP.CUSTUSE)
check("Show has Differs from the customer's documents", i >= 0 and LP.CUSTUSE == "Differs from the customer's documents")
lp.f_status.setCurrentIndex(i); app.processEvents()
check("only KMOC shows (the document spells it out another way)", lp.terms == ["KMOC"], lp.terms)
lp.select(["KMOC"]); app.processEvents()
t = lp.cust_line.text()
check("beside it, the customer's meaning and ours: they differ", lp.cust_line.isVisibleTo(lp) and "Kestrel Mission Operations Center"
      in t and "Kestrel Mission Ops Cell" in t and "they differ" in t, t)
lp.f_status.setCurrentIndex(lp.f_status.findText("All statuses")); app.processEvents()
lp.select(["KQVX"]); app.processEvents()
t = lp.cust_line.text()
check("a term the customer uses but never spells out says so", "never spell it out" in t and "1 time " in t, t)
s.effort.rows["KMOC"]["Definition"] = "Kestrel Mission Operations Center"
lp.select(["KQVX", "KMOC"]); app.processEvents()
check("several selected: no line", not lp.cust_line.isVisibleTo(lp), lp.cust_line.text())
lp.select(["KMOC"]); app.processEvents()
check("ours the same: it matches", "Ours matches." in lp.cust_line.text(), lp.cust_line.text())
w.close()
n = sum(checks)
print(f"QT AM6 CUSTOMER USE 42510 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
