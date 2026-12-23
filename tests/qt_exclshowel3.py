"""EL3 offscreen (open item 160; design 4 and his card EX5, 2026-12-14 18:02 MT: "Show: Excluded lists both, with Move
to every effort"; his words 18:01 MT: "I may want to move them to the global later"). Show: Excluded lists the finds
either list leaves out, in place; an excluded term's card says which list and tab, with Take off exclusion list and,
for the effort's own list, Move to every effort. Invented terms, fictional file."""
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
    ("1. SCOPE", "The contractor shall install the ZQPM unit beside the rack and test the KTVX-8 link under the HZQV plan."),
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
    b.b_not.click(); app.processEvents()
    b.why["word"].click(); app.processEvents()
    return b



from skqt import acrlayout as AL, exclask as XA, acrdecide as DCD
SK.exclude(s, ["ZQPM"], "effort")
SK.exclude(s, ["HZQV"], "every")
got = AL.show(ap, AL.LEFT); app.processEvents()
check("Show: Excluded lists both lists' finds", AL.LEFT == "Excluded" and set(got) == {"ZQPM", "HZQV"}, got)
check("... and the Show list names it Excluded", ap.show_box.findData("Excluded") >= 0)
check("4.317.0: an excluded find is off the page until Show Not a Term (his card 2026-12-23)", pick("ZQPM") is None)
op.set_show_not(True)
b = pick("ZQPM"); MG.place(op); app.processEvents()
words = [x.text() for x in b.findChildren(QAbstractButton) if x.isVisibleTo(b)]
lines = [x.text() for x in b.findChildren(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel) if x.isVisibleTo(b)]
check("its card says which list and tab", any("this effort's Exclusion List, Acronyms, Abbreviations, Units tab" in x for x in lines), lines)
check("... with Take off exclusion list and Move to every effort", XA.TAKE_OFF in words and XA.MOVE in words, words)
b.b_move.click(); app.processEvents()
check("Move to every effort: on the shared workbook, Added from the effort, off the effort's list",
      XL.where_left_out("ZQPM", s) == ("every", XL.ACRONYMS) and XL.read(XL.effort_book(s))[XL.ACRONYMS] == []
      and next(r for r in XL.read(None)[XL.ACRONYMS] if r["term"] == "ZQPM")["added_from"] == "Kestrel")
check("... still excluded, now for every effort", s.results["ZQPM"].get("skipped_always") and not s.results["ZQPM"].get("excluded_here"))
op.undo_last(); app.processEvents()
check("Undo: back on the effort's list only", XL.where_left_out("ZQPM", s) == ("effort", XL.ACRONYMS), XL.where_left_out("ZQPM", s))
AL.show(ap, AL.LEFT); app.processEvents()
b = pick("HZQV"); MG.place(op); app.processEvents()
words = [x.text() for x in b.findChildren(QAbstractButton) if x.isVisibleTo(b)]
check("a shared-list term's card has Take off but no Move", XA.TAKE_OFF in words and XA.MOVE not in words, words)
XL.add_form("HZQV", "HZ-QV")
b.b_excl_off.click(); app.processEvents()
check("Take off exclusion list: off the list, to decide again", XL.where_left_out("HZQV", s) is None
      and not SK.is_skipped(s.results["HZQV"]), s.results["HZQV"])
op.undo_last(); app.processEvents()
check("Undo: back on the shared list, its other forms kept (code review)", XL.where_left_out("HZQV", s) == ("every", XL.ACRONYMS)
      and next(r for r in XL.read(None)[XL.ACRONYMS] if r["term"] == "HZQV")["forms"] == ["HZ-QV"])
SK.exclude(s, ["HZQV"], "effort")
moves, locked = SK.move_every(s, ["HZQV"])
SK.move_back(s, moves)
check("Undo of a move the shared list already had leaves its shared row (code review)",
      XL.where_left_out("HZQV", s) == ("every", XL.ACRONYMS) and XL._hits("HZQV", XL.effort_book(s)) == XL.ACRONYMS)
import acrsay
check("the list's Status column says Excluded", acrsay.decided(s.results["HZQV"]) == "Excluded"
      and acrsay.decided(s.results["ZQPM"]) == "Excluded")
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
