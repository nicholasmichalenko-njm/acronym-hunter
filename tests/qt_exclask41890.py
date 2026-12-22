"""4.189.0 offscreen (EL2, open item 160): Add to exclusion list on the acronym decision card, under Not a term... (his
card EX5, 2026-12-14 18:02 MT: "One button, effort or every effort"; his words 20:58 MT: "Remove Leave out always. I
think this is going to be replaced by my updated approach that includes the exclusion list"). It asks This effort (first)
or Every effort; This effort writes the Exclusion List tab of the effort's workbook, Every effort the shared workbook with
the effort's name and the meaning picked (LO3); either takes the term off To decide at once; Undo takes it off the list.
Invented terms, fictional file."""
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
from skqt import acrselbar as SB, acrkeepbar as KB, acrmove as MV
import acrpages as AG
import acrfix as F
import hangguard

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


SOW = make("Kestrel_Card_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the ZQPM unit beside the rack and test the KTVX-8 link under the HZ27 plan."),
    ("2. DELIVERY", "The ZQPM unit ships with one KTVX-8 cable.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW])
from skqt import decidecard as DD, acrmargin as MG
from skqt import acrdecide


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton) if b.isVisibleTo(bar) and b.text() != "Pin to the right"] if bar is not None else []


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar

import openpyxl
import acrskip as SK, exclusionlists as XL, effortbookfile as EBF
from skqt import exclask as XA
from PySide6.QtWidgets import QAbstractButton

BOOK = EBF.book_path(LIST, "Kestrel")
wb = openpyxl.Workbook(); wb.active.title = "Read me"; wb.save(BOOK)
show("SCOPE")


def open_ask(term):
    MG.set_free(None); MG.set_size(None)
    b = pick(term); MG.place(op); app.processEvents()
    return b                                        # 4.233.0 (NC1): the choices are on the card, no step to open


s.results["ZQPM"].update(in_db=True, definitions=["Kestrel Quick Power Module"])
b = open_ask("ZQPM")
check("NC1 (4.233.0): the card has Exclusion list: this effort and every effort, one click each (Leave out always is gone)",
      b.excl["effort"].text() == "Exclusion list: this effort" and b.excl["every"].text() == "Exclusion list: every effort"
      and b.excl["effort"].isVisibleTo(b) and not any(x.text() in ("Leave out always", "An ordinary word", "Add to exclusion list")
                                                      for x in b.findChildren(QAbstractButton)))
check("... this effort comes before every effort (his words: almost always this effort)",
      list(b.excl) == ["effort", "every"] and list(b.why).index("excl_effort") < list(b.why).index("excl_every"))
check("... each says what it does on hover", all(b.excl[k].toolTip() for k in ("effort", "every")))
b.excl["effort"].click(); app.processEvents()
got = XL.read(XL.effort_book(s))
check("This effort: on the Exclusion List tab of the effort's workbook, not the shared one",
      [r["term"] for r in got[XL.ACRONYMS]] == ["ZQPM"] and "ZQPM" not in SK.terms()
      and XL.EffortBook.SHEET in openpyxl.load_workbook(BOOK).sheetnames, got)
check("... off To decide at once, in this effort", s.results["ZQPM"].get("excluded_here") and s.results["ZQPM"].get("known"),
      s.results["ZQPM"])
op.undo_last(); app.processEvents()
check("Undo: off the effort's list, to decide again", XL.read(XL.effort_book(s))[XL.ACRONYMS] == []
      and not s.results["ZQPM"].get("excluded_here"), s.results["ZQPM"])

b = open_ask("ZQPM")
DD.choose(b, "Kestrel Quick Power Module")              # 4.277.0: chosen on the card
b.excl["every"].click(); app.processEvents()
row = next((r for r in XL.read(None)[XL.ACRONYMS] if r["term"] == "ZQPM"), None)
check("Every effort: on the shared workbook, Added from the effort, with its meaning (LO3)",
      row is not None and row["added_from"] == "Kestrel" and row["meaning"] == "Kestrel Quick Power Module", row)
check("... off To decide at once", s.results["ZQPM"].get("skipped_always"), s.results["ZQPM"])
op.undo_last(); app.processEvents()
check("Undo: off the shared workbook", "ZQPM" not in SK.terms() and not s.results["ZQPM"].get("skipped_always"))

s.results.setdefault("HEREBY", {"status": "NEW CANDIDATE", "locations": []})
class _F: terms, picked = ["HEREBY"], []
acrdecide.exclude(op, _F, "every"); app.processEvents()
check("4.233.0 (OW1): the exclusion list takes what is put there as written, even an ordinary word (no Terminology guess)",
      any(r["term"] == "HEREBY" for r in XL.read(None)[XL.ACRONYMS]) and not XL.on_tab(XL.TERMINOLOGY, "HEREBY"))
op.undo_last(); app.processEvents()
acrdecide.exclude(op, _F, "ordinary"); app.processEvents()
check("Ordinary word: the shared Ordinary Words.xlsx, in any capitals, not the Exclusion Lists",
      XL.on_tab(XL.TERMINOLOGY, "hereby") and not any(r["term"] == "HEREBY" for r in XL.read(None)[XL.ACRONYMS])
      and os.path.isfile(XL.path(None, XL.TERMINOLOGY)) and s.results["HEREBY"].get("skipped_always") is not None)
op.undo_last(); app.processEvents()
check("... Undo takes it off Ordinary Words", not XL.on_tab(XL.TERMINOLOGY, "HEREBY"))
os.remove(BOOK)
b = open_ask("ZQPM")
offered = [k for k in b.excl if b.excl[k].isEnabled()]           # 4.282.0 (CS-A): the rest greyed in place
check("an effort with no workbook: only Exclusion list: every effort is offered", offered == ["every"], offered)
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
