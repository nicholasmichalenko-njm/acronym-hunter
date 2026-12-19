"""4.187.10: one term, several meanings (his words, 2026-12-14 15:11 MT: "Why can't I add to my list the same acronym with
different definitions"; his card 15:11 MT: "One row, each meaning kept"). Add another meaning keeps each meaning on the
term's row; the exported list prints the term once with each meaning on its own line. Invented terms, fictional file."""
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


import acrsay as SAY
check("meanings: one, lines, and Keep all's bars", SAY.meanings("Alpha") == ["Alpha"] and SAY.meanings("Alpha\nBeta") == ["Alpha", "Beta"]
      and SAY.meanings("MULTIPLE: Alpha | Beta") == ["Alpha", "Beta"] and SAY.meanings("") == [])
check("exported: each meaning on its own line", SAY.exported("Alpha\nBeta") == "Alpha\nBeta"
      and SAY.exported("MULTIPLE: Alpha | Beta") == "Alpha\nBeta", repr(SAY.exported("Alpha\nBeta")))
check("shown on screen: one line, a semicolon between", SAY.definition("Alpha\nBeta") == "Alpha; Beta")
SOW = make("Kestrel_Mean_SOW.docx", [("1. SCOPE", "The ZQPM unit and the KTVX link are tested.")])
scan([SOW])
s = ap.session
s.add(["ZQPM"], "Zone Quiet Power Module"); ap.fill(); app.processEvents()
ap.tabs.setCurrentIndex(1); app.processEvents()
ap.f_status.setCurrentText("In the list"); ap.fill(); app.processEvents()
ap.select("ZQPM"); app.processEvents()
b = getattr(ap, "b_addmeaning", None)
check("the card offers Add another meaning for a term with a definition", b is not None and b.isVisible(), b)
ap.typed.setText("Zero Quantity Purchase Memo"); b.click(); app.processEvents()
row = s.effort.rows["ZQPM"]
check("both meanings kept on the one row", SAY.meanings(row["Definition"]) == ["Zone Quiet Power Module", "Zero Quantity Purchase Memo"]
      and list(s.effort.rows).count("ZQPM") == 1, repr(row["Definition"]))
ap.select("ZQPM"); app.processEvents()
ap.typed.setText("Zone Quiet Power Module"); ap.b_addmeaning.click(); app.processEvents()
check("a meaning already kept is not added twice", len(SAY.meanings(s.effort.rows["ZQPM"]["Definition"])) == 2, repr(s.effort.rows["ZQPM"]["Definition"]))
ap.typed.setText(""); before = s.effort.rows["ZQPM"]["Definition"]; ap.b_addmeaning.click(); app.processEvents()
check("an empty box adds nothing", s.effort.rows["ZQPM"]["Definition"] == before)
L2 = E.EffortList(LIST).load()
check("... saved in the workbook", SAY.meanings(L2.rows["ZQPM"]["Definition"]) == ["Zone Quiet Power Module", "Zero Quantity Purchase Memo"])
import acrtypelists as TL
out = os.path.join(tmp, "out"); os.makedirs(out)
made = TL.export(s, out, "whole")
import zipfile
docs = [p for p in made if p.endswith(".docx")]
xml = zipfile.ZipFile(docs[0]).read("word/document.xml").decode("utf-8") if docs else ""
i = xml.find("Zone Quiet Power Module")
check("the Word list: the term once, each meaning on its own line", xml.count(">ZQPM<") == 1 and i > 0
      and "<w:br/>" in xml[i:xml.find("Zero Quantity Purchase Memo")], (xml.count(">ZQPM<"), i))
from openpyxl import load_workbook
wb = load_workbook([p for p in made if p.endswith(".xlsx")][0]); sh = wb.active
cell = next(r[1] for r in sh.iter_rows(min_row=2) if r[0].value == "ZQPM")
check("the Excel list: one row, the meanings on lines, wrapped", cell.value == "Zone Quiet Power Module\nZero Quantity Purchase Memo"
      and cell.alignment.wrap_text, (cell.value, cell.alignment.wrap_text))
w.go("acrlist"); app.processEvents(); lp = w.acrlist_page; lp.fill(); app.processEvents()
it = lp.table.item(lp.terms.index("ZQPM"), 1)
check("the List tab shows both, a semicolon between", it.text() == "Zone Quiet Power Module; Zero Quantity Purchase Memo", it.text())
print(f"QT MEANINGS 418710 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
