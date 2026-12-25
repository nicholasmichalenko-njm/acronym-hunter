"""4.350.0 offscreen (open item D48, seen when 4.348.0 was tried by hand): before a term is added, its card opens with the
meaning its own document spells out, not another document's; with one document chosen, a click on a term stays in it; the
line after an answer names the document; and Add never says it left out 0 numbers. Fictional content."""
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
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
import acrdoubt as DB
import acrreview as AR
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nPDR,Payload Data Recorder,Acronym,Include\n"
             "KQV,Kestrel Quality Vault,Acronym,Include\nKQV,Kestrel Quick Vehicle,Acronym,Include\nKQV,Kestrel Quiet Valve,Acronym,Include\n")
PRE, PAY = "Preliminary Design Review", "Payload Data Recorder"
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


ICD = make("Kestrel_B_ICD.docx", [("1. PARTS", f"The {PAY} (PDR) has two ports."), ("2. BOX", "The Kestrel Relay Mode (KRM) is on.")])
SOW = make("Kestrel_Z_SOW.docx", [("1. SCOPE", f"The {PRE} (PDR) is held first."), ("2. PLAN", "The PDR closes the phase.")])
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


s = scan([ICD, SOW])
from skqt import acrdecidetab as DT
key = lambda f, h: next(x for x in map(DB.AG.place_of, s.results["PDR"]["locations"]) if f in x and h in x)


def card(k):
    op.go(k)
    if op.state == "reading":
        op.wait()
    op.select([i for i, x in enumerate(op.items) if x.get("term") == "PDR"][:1]); app.processEvents()
    return op.bar


# ------------------------------------------------------------------ the meaning the card opens with
b = card(key("ICD", "PARTS"))
check("the file that says Payload Data Recorder opens with it", b.picked == [PAY], b.picked)
b = card(key("SOW", "SCOPE"))
check("the file that says Preliminary Design Review opens with that one, not the other file's", b.picked == [PRE], b.picked)
check("... first on the card, the other one still there", [x["definition"] for x in b.all_means][:2] == [PRE, PAY], [x["definition"] for x in b.all_means])
b = card(key("SOW", "PLAN"))
check("... on the pages after it too", b.picked == [PRE], b.picked)
rows = [{"definition": "Customer Meaning", "source": "Customer"}, {"definition": PAY, "source": "This PC"}, {"definition": PRE, "source": "Text"}]
check("the customer's meaning stays first", [x["definition"] for x in DB.here_first(s, "PDR", key("SOW", "PLAN"), rows)] == ["Customer Meaning", PRE, PAY])
check("a document that spells out none keeps the order", DB.here_first(s, "KRM", key("SOW", "PLAN"), rows) == rows)

# ------------------------------------------------------------------ Add
b.main.click(); app.processEvents()
check("Add adds the document's own meaning", DB._definition(s, "PDR") == PRE, DB._definition(s, "PDR"))
check("... and does not say it left out 0 numbers", "Left out 0" not in op.undo_lab.text() and "PDR numbers will be left out in every effort." in op.undo_lab.text(), op.undo_lab.text())

# ------------------------------------------------------------------ one document chosen
held = next(k for k, t in DB.holds(s) if t == "PDR")
check("the other file is held", "ICD" in held, held)
ap.f_status.setCurrentIndex(0)
ap.showing_box.setCurrentIndex(next(i for i in range(ap.showing_box.count()) if "SOW" in str(ap.showing_box.itemData(i)))); app.processEvents()
DT.go_term(ap, "PDR"); app.processEvents()
check("with one document chosen, a click on the term stays in it", "SOW" in op.key, op.key)
ap.showing_box.setCurrentIndex(0); app.processEvents()
DT.go_term(ap, "PDR"); app.processEvents()
check("with all of them, it goes to the held place", op.key == held and op.bar.held is not None, op.key)
b = op.bar
next(x for x in b.choices_held if x.meaning == PAY).take(); app.processEvents()
b.main.click(); app.processEvents()
check("the line names the document that was answered", f"PDR means {PAY} in Kestrel_B_ICD.docx." in op.undo_lab.text(), op.undo_lab.text())
check("both are on the list and none is held", PRE in DB._definition(s, "PDR") and PAY in DB._definition(s, "PDR") and not DB.terms(s).get("PDR"), DB._definition(s, "PDR"))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
