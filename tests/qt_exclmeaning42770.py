"""4.277.0 offscreen (his card 2026-12-21 16:20 MT: "Yes, and nothing pre-picked", to "Keep a typed meaning when you
send a find to an exclusion list?"). The card's Exclusion list buttons save the meaning chosen on the card: a meaning
clicked, + Also, or typed in the box; the first known meaning the card opens with is not saved unless it was clicked.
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
from PySide6.QtTest import QTest


def open_card(term):
    MG.set_free(None); MG.set_size(None)
    b = pick(term); MG.place(op); app.processEvents()
    return b


def row_of(term):
    return next((r for r in XL.read(XL.effort_book(s))[XL.ACRONYMS] if r["term"] == term), None)


s.results["ZQPM"].update(in_db=True, definitions=["Kestrel Quick Power Module", "Zone Quiet Pump Mount"])
b = open_card("ZQPM")
check("the card opens with the first known meaning marked", b.picked == ["Kestrel Quick Power Module"], b.picked)
b.excl["effort"].click(); app.processEvents()
r = row_of("ZQPM")
check("nothing chosen: excluded with no meaning (the first known one is not saved)", r is not None and r["meaning"] == "", r)
op.undo_last(); app.processEvents()

b = open_card("ZQPM")
DD.choose(b, "Zone Quiet Pump Mount"); app.processEvents()
b.excl["effort"].click(); app.processEvents()
r = row_of("ZQPM")
check("a meaning clicked goes with the term", r is not None and r["meaning"] == "Zone Quiet Pump Mount", r)
op.undo_last(); app.processEvents()

b = open_card("ZQPM")
DD.choose(b, "Kestrel Quick Power Module"); app.processEvents()
check("clicking the meaning already marked counts as chosen", b.picked == ["Kestrel Quick Power Module"])
b.excl["every"].click(); app.processEvents()
row = next((x for x in XL.read(None)[XL.ACRONYMS] if x["term"] == "ZQPM"), None)
check("... on the shared list with it", row is not None and row["meaning"] == "Kestrel Quick Power Module", row)
op.undo_last(); app.processEvents()

b = open_card("ZQPM")
b.typed.setFocus(); QTest.keyClicks(b.typed, "Zero Quota Power Meter"); app.processEvents()
b.excl["effort"].click(); app.processEvents()
r = row_of("ZQPM")
check("a meaning typed goes with the term (his ask)", r is not None and r["meaning"] == "Zero Quota Power Meter", r)
op.undo_last(); app.processEvents()

b = open_card("ZQPM")
DD.choose(b, "Kestrel Quick Power Module"); DD.also(b, "Zone Quiet Pump Mount")
b.typed.setFocus(); QTest.keyClicks(b.typed, "Zero Quota Power Meter"); app.processEvents()
check("typing after picks keeps the card's own rule (typing alone)", b.picked == [], b.picked)
DD.choose(b, "Kestrel Quick Power Module"); DD.also(b, "Zone Quiet Pump Mount"); app.processEvents()
b.excl["effort"].click(); app.processEvents()
r = row_of("ZQPM")
check("+ Also: both meanings go, as Add writes them", r is not None
      and r["meaning"] == "Kestrel Quick Power Module; Zone Quiet Pump Mount", r)
op.undo_last(); app.processEvents()

b = open_card("ZQPM")
DD.choose(b, "Zone Quiet Pump Mount"); DD.none(b); app.processEvents()
b.excl["effort"].click(); app.processEvents()
r = row_of("ZQPM")
check("No meaning yet chosen: no meaning", r is not None and r["meaning"] == "", r)
op.undo_last(); app.processEvents()
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
