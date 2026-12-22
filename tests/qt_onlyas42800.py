"""4.280.0 offscreen (OM1). His words 2026-12-21 16:23 MT: "I can define something like IL for Illinois and add it with
that definition of Illinois to the Exclusion list. However, there may be another definition for IL I will want to keep
and have it come up as a candidate"; his cards: "Leave out where it reads as Illinois", "Its own button on the card",
"Spelled out, plus addresses". The card's Exclusion list: only as <meaning> puts the term on the Only as one meaning list
of the effort's workbook; the pages where every use reads as the meaning (written out in the sentence, or a state code in
an address) leave To decide at once and after a scan; the other pages stay; the meaning is no longer offered; Undo puts
all back. Fictional (the Kestrel set); invented addresses."""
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
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx, openpyxl
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrmargin as MG, decidecard as DD
import acronlyas as OA, exclusionlists as XL, effortbookfile as EBF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- the rule alone
check("written out in the sentence reads as the meaning", OA.reads_as("Illinois (IL) law applies here.", "IL", ["Illinois"]))
check("a state code in an address reads as the state", OA.reads_as("Ship to 12 Main Street, Springfield, IL 62701.", "IL",
                                                                   ["Illinois"]))
check("... ZIP+4 and a two-word place too", OA.reads_as("Mail it to Park Ridge, IL 60068-1234 by noon.", "IL", ["Illinois"]))
check("... a place after St. (St. Louis, MO 63101)", OA.reads_as("The depot is in St. Louis, MO 63101 now.", "MO",
                                                                 ["Missouri"]))
check("an address does not read as another meaning", not OA.reads_as("Springfield, IL 62701.", "IL", ["Integration Lab"]))
check("a page with one other use keeps the find", not OA.reads_as(
    "Illinois (IL) law applies. The IL runs the bench test.", "IL", ["Illinois"]))
check("no use at all: not left out", not OA.reads_as("Nothing here.", "IL", ["Illinois"]))

# ---- the card
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
wb = openpyxl.Workbook(); wb.active.title = "Read me"; wb.save(EBF.book_path(LIST, "Kestrel"))
d = docx.Document()
d.add_heading("1. OFFICE", 1)
d.add_paragraph("The Kestrel office is at 12 Main Street, Springfield, IL 62701 and opens at eight.")
d.add_heading("2. LAW", 1)
d.add_paragraph("Work in Illinois (IL) follows the state rules.")
d.add_heading("3. TEST", 1)
d.add_paragraph("The IL runs the bench test before delivery.")
SOW = os.path.join(tmp, "Kestrel_Office_SOW.docx"); d.save(SOW)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan():
    ap.scan([SOW])
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan()
n0 = len((s.results.get("IL") or {}).get("locations") or [])
check("the scan finds IL on three pages", n0 == 3, s.results.get("IL"))
s.results["IL"].update(in_db=True, definitions=["Illinois", "Integration Lab"])


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()


def open_il(part="OFFICE"):
    show(part)
    MG.set_free(None); MG.set_size(None)
    idx = [i for i, x in enumerate(op.items) if x.get("term") == "IL" and op.visible(i) and not x.get("behind")]
    op.select(idx[:1]); MG.place(op); app.processEvents()
    return op.bar


b = open_il()
check("the card's Exclusion list: only as waits, greyed in its place (CS-A), for a meaning chosen", b.b_only is not None
      and b.b_only.isVisibleTo(b) and not b.b_only.isEnabled() and "first" in b.b_only.toolTip(), b.b_only and b.b_only.toolTip())
check("... the first known meaning marked is not a choice", b.picked == ["Illinois"] and not b.b_only.isEnabled())
b.typed.setFocus(); QTest.keyClicks(b.typed, "Illinois"); app.processEvents()
check("typing the meaning shows it, named", b.b_only.isVisibleTo(b) and b.b_only.isEnabled() and b.b_only.text() == "Exclusion list: only as Illinois",
      b.b_only.text())
b.b_only.click(); app.processEvents()
rows = XL.read(XL.effort_book(s))[XL.ONLY]
check("on the effort's Exclusion List as Only as one meaning, with its meaning", [(r["term"], r["meaning"]) for r in rows]
      == [("IL", "Illinois")], rows)
check("... not on the whole-term lists", XL.where_left_out("IL", s) is None)
d = s.results["IL"]
left = [l for l in d.get("locations", [])]
check("the address page and the spelled-out page leave To decide; the test page stays",
      len(left) == 1 and "TEST" in left[0] and len(d.get("only_as_out") or []) == 2, (left, d.get("only_as_out")))
check("... Illinois no longer offered as its meaning; Integration Lab is",
      [m["definition"] for m in DD.meanings(s, "IL")] == ["Integration Lab"], DD.meanings(s, "IL"))
line = op.undo["line"] if op.undo else ""
check("the line says what happened", line.startswith("IL: left out only as Illinois") and "2 places" in line, line)
op.undo_last(); app.processEvents()
check("Undo: the row off and the three pages back", XL.read(XL.effort_book(s))[XL.ONLY] == []
      and len(s.results["IL"].get("locations", [])) == 3 and not s.results["IL"].get("only_as_out"), s.results["IL"])

b = open_il()
DD.choose(b, "Illinois"); app.processEvents()
check("clicking the meaning names it too", b.b_only.isEnabled() and b.b_only.text() == "Exclusion list: only as Illinois")
b.b_only.click(); app.processEvents()
s = scan()
s.results["IL"].update(in_db=True, definitions=["Illinois", "Integration Lab"])
check("a new scan leaves the same pages out", len(s.results["IL"].get("locations", [])) == 1
      and len(s.results["IL"].get("only_as_out") or []) == 2, s.results["IL"])
XL.remove_only("IL", "Illinois", XL.effort_book(s)); __import__("acrskip").reapply(s)
check("the row deleted (as in Excel): the pages come back", len(s.results["IL"].get("locations", [])) == 3
      and not s.results["IL"].get("only_as_out"), s.results["IL"])
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
