"""4.187.9: Clear definition on a term card in As a list (his words, 2026-12-14 14:14 MT: "I also need to be able to clear a
definition when reviewing in the list"). Invented terms, fictional file."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
import hangguard
import skqt.acrfast as _AF; _AF.AT_ONCE = True     # the checks read the list file straight after

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()


SOW = make("Kestrel_Clear_SOW.docx", [("1. SCOPE", "The ZQPM unit and the KTVX link are tested.")])
scan([SOW])
s = ap.session
s.add(["ZQPM"], "Zone Quiet Power Module"); ap.fill(); app.processEvents()
check("the term is in the list with its definition", (s.results["ZQPM"].get("list_definition") or "") == "Zone Quiet Power Module"
      and s.effort.rows["ZQPM"]["Definition"] == "Zone Quiet Power Module", s.results["ZQPM"].get("list_definition"))
ap.tabs.setCurrentIndex(1); app.processEvents()
ap.f_status.setCurrentText("In the list"); ap.fill(); app.processEvents()
ap.select("ZQPM"); app.processEvents()
b = getattr(ap, "b_cleardef", None)
check("the card offers Clear definition for a term with one", b is not None and b.isVisible() and b.text() == "Clear definition",
      b and b.text())
b.click(); app.processEvents()
row = s.effort.rows["ZQPM"]
check("Clear definition empties it in the effort list", row["Definition"] == "" and not (s.results["ZQPM"].get("list_definition") or ""),
      (row["Definition"], s.results["ZQPM"].get("list_definition")))
check("... the term stays in the list", s.results["ZQPM"].get("effort") == "In the list" and "ZQPM" in s.effort.rows)
check("... the old one is kept under Other definitions, to pick again", "Zone Quiet Power Module" in row.get("Other definitions", ""),
      row.get("Other definitions"))
L2 = E.EffortList(LIST).load()
check("... the card no longer shows it", not (s.results["ZQPM"].get("selected_definition") or ""), s.results["ZQPM"].get("selected_definition"))
check("... and saved", L2.rows["ZQPM"]["Definition"] == "", L2.rows.get("ZQPM"))
ap.select("ZQPM"); app.processEvents()
b2 = getattr(ap, "b_cleardef", None)
check("with no definition, no Clear definition", b2 is None or not b2.isVisible())
print(f"QT CLEARDEF 41879 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
