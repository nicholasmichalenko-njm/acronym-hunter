"""4.218.0 offscreen (PW2, open item 157): Part of a word... under Not a term... on the decision card (his words
2026-12-17 15:04 MT: "When selecting not a term., I don't see a way to say that it's not a term because it's part of an
existing word. For example, it detects A in the word Adjudicate"). A split reading of the word (as a picture or a large
first letter gives) is typed here as "A djudicate". Invented terms, fictional file."""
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


os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nA,ampere,Unit,Include\n")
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


SOW = make("Kestrel_Word_SOW.docx", [
    ("1. SCOPE", "The board will A djudicate each claim for the ZQPM unit."),
    ("2. POWER", "The ZQPM unit draws 5 A at start.")])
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


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


from PySide6.QtWidgets import QAbstractButton
from skqt import notwhy as NW, acrmargin as MG
import acrskip as SK
s = scan([SOW])
check("the split reading gives A as a find on two pages (as his document did)", len(s.results.get("A", {}).get("locations", [])) == 2,
      s.results.get("A", {}).get("locations"))
scope = show("SCOPE")
MG.set_free(None); MG.set_size(None)
b = pick("A"); MG.place(op); app.processEvents()
btn = b.why.get("inword")                          # 4.229.0 (NC1): on the card, no step to open
check("the card offers Part of a word... under Not a term here", btn is not None and btn.isVisibleTo(b) and btn.text() == "Part of a word...")
check("... saying what it does", "Adjudicate" in NW.SAYS["inword"][1] and "every effort" in NW.SAYS["inword"][1])
asked = []
NW.ask_word = lambda o, t, said: (asked.append((t, said)), said)[1]
btn.click(); app.processEvents()
check("it shows the word as read, the split joined: Adjudicate", asked == [("A", "Adjudicate")], asked)
check("the rule is kept: A inside Adjudicate", any(r["term"] == "A" and r["word"] == "Adjudicate" for r in SK.load()), SK.load())
locs = s.results.get("A", {}).get("locations", [])
check("the find is off this page; A on its own on the other page is still a find", len(locs) == 1 and "POWER" in locs[0], locs)
check("the line says what was done, with Undo", "inside Adjudicate" in op.undo_lab.text() and "Undo" in op.undo_lab.text(), op.undo_lab.text())
MV.undo_last(op); app.processEvents()
check("Undo takes the rule and the find back", not any(r["term"] == "A" and r["word"] for r in SK.load())
      and len(s.results.get("A", {}).get("locations", [])) == 2, s.results.get("A", {}).get("locations"))
SK.add("A", "Adjudicate")
s = scan([SOW])
locs = s.results.get("A", {}).get("locations", [])
check("the next read: A is not found inside the split Adjudicate, still found standing alone", len(locs) == 1 and "POWER" in locs[0], locs)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
