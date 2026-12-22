"""4.220.0 offscreen: Not a term for this document (his words 2026-12-17 15:26 MT: "Also need to be able to assign a candidate
as not a term for this document as well as for the whole effort"). Not a term... lists This page only, This document, This
effort under Not a term here. This document takes the term out of every place in the document, keeps it out after a new
scan of that document, leaves it found in the effort's other documents, and Undo puts it back. Invented terms, fictional
files."""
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


SOW = make("Kestrel_Doc_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the ZQPM unit beside the rack."),
    ("2. DELIVERY", "The ZQPM unit ships with one cable.")])
PWS = make("Kestrel_Doc_PWS.docx", [
    ("1. TASKS", "The ZQPM unit is tested each month.")])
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


s = scan([SOW, PWS])
from skqt import decidecard as DD, acrmargin as MG, acrdecide as DC
import acrplace as AP
from PySide6.QtWidgets import QAbstractButton


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[:1]); app.processEvents()
    return op.bar


def docs(term):
    return sorted({AP.doc_of(l) for l in (s.results.get(term) or {}).get("locations", [])})


check("both documents find ZQPM", docs("ZQPM") == ["Kestrel_Doc_PWS.docx", "Kestrel_Doc_SOW.docx"], docs("ZQPM"))
check("doc_of names the document of a place", AP.doc_of("Kestrel_Doc_SOW.docx (para 2)") == "Kestrel_Doc_SOW.docx"
      and AP.doc_of("Kestrel_Doc_SOW.docx" + AP.WHOLE) == "Kestrel_Doc_SOW.docx")
key = show("Kestrel_Doc_SOW")
check("the page in view is in the SOW", DC.doc_name(op) == "Kestrel_Doc_SOW.docx", DC.doc_name(op))
MG.set_free(None); MG.set_size(None)
b = pick("ZQPM"); MG.place(op); app.processEvents()
words = [b.why[k].text() for k in b.why if b.why[k].isEnabled()]   # 4.233.0 (NC1): This effort first; 4.282.0: greyed ones stay
check("the choices: This effort, This document, This page only, Part of a word..., Ordinary word, Exclusion list",
      words == ["This effort", "This document", "This page only", "Part of a word...", "Ordinary word", "Exclusion list: every effort"], words)
check("... Exclusion list: only as a meaning waits, greyed, for a meaning chosen (4.280.0, OM1)", b.b_only is not None
      and b.b_only.isVisibleTo(b) and not b.b_only.isEnabled() and b.b_only.text() == "Exclusion list: only as a meaning")
check("This document says what it does", "other documents" in b.why["doc"].toolTip(), b.why["doc"].toolTip())
b.why["doc"].click(); app.processEvents()
check("This document: ZQPM is gone from every place in the SOW, still found in the PWS",
      docs("ZQPM") == ["Kestrel_Doc_PWS.docx"], docs("ZQPM"))
check("... and not Not a term for the effort", s.results["ZQPM"].get("effort") != "Not a term" and not s.results["ZQPM"].get("excluded"),
      (s.results["ZQPM"].get("effort"), s.results["ZQPM"].get("excluded")))
check("... the whole document is kept with the effort's places left out",
      "Kestrel_Doc_SOW.docx" + AP.WHOLE in s.ws.instance_excludes().get("ZQPM", []), s.ws.instance_excludes())
op.undo_last(); app.processEvents()
check("Undo: ZQPM is back in both documents, the mark gone",
      docs("ZQPM") == ["Kestrel_Doc_PWS.docx", "Kestrel_Doc_SOW.docx"] and not s.ws.instance_excludes().get("ZQPM"),
      (docs("ZQPM"), s.ws.instance_excludes()))
check("Undo adds no mark as a place", not any(AP.is_whole(l) for l in s.results["ZQPM"].get("locations", [])))
was = AP.not_in_doc(s, ["ZQPM"], "Kestrel_Doc_SOW.docx")
check("again, by the rule", docs("ZQPM") == ["Kestrel_Doc_PWS.docx"], docs("ZQPM"))
s = scan([SOW, PWS])
check("a new scan of both: still left out of the SOW only", docs("ZQPM") == ["Kestrel_Doc_PWS.docx"], docs("ZQPM"))
s = scan([SOW])
check("a scan of the SOW alone: ZQPM is left out everywhere it was found, and not a find to decide",
      not (s.results.get("ZQPM") or {}).get("locations"), (s.results.get("ZQPM") or {}).get("locations"))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
