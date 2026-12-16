"""4.201.0 offscreen (XS-B, open item 169; acronyms direction page "A wrong use or a scan mistake, and excluding
highlighted text in the app or in Word", design 4). Word's Not a term here... (Stationkeeper Macros, M-XS) writes its
answers to not_here_word.json in the effort's Stationkeeper Data; the app never writes that file and reads it when the
acronym page opens and after a scan: This effort is Not a term in this effort; This place only is matched by its sentence
in the document named; a sentence that is gone is left and listed once. Each answer is taken once. Invented terms,
fictional file."""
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


import json
import acrplace as AP, effortdata as ED, notherewd as NH
import exclusionlists as XL

key = show("SCOPE")
p = NH.path(LIST)
check("the file lives in the effort's Stationkeeper Data", os.path.dirname(p) == ED.folder(LIST) and p.endswith("not_here_word.json"), p)


def write(answers):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"format": 1, "answers": answers}, fh)


def take():
    return NH.take(s, LIST, ap.path_of)


check("no file: nothing taken, nothing said", take() == {"done": [], "left": []})
write([{"term": "KTVX-8", "where": "place", "document": "Kestrel_Card_SOW.docx", "at": "2026-12-16 08:00:00",
        "sentence": "The contractor shall install the ZQPM unit beside the rack and test the KTVX-8 link under the HZ27 plan."}])
n_before = AP.places(s, "KTVX-8")
got = take()
check("This place only from Word: that place is off, the term stays a find elsewhere", got["done"] == ["KTVX-8"]
      and AP.places(s, "KTVX-8") == n_before - 1 and AP.places(s, "KTVX-8") >= 1, (got, n_before, AP.places(s, "KTVX-8")))
check("... never an exclusion list", "KTVX-8" not in __import__("acrskip").terms() and not any(XL.read(XL.effort_book(s)).values()))
check("... taken once: read again, nothing more", take() == {"done": [], "left": []} and AP.places(s, "KTVX-8") == n_before - 1)

write(json.load(open(p))["answers"] + [{"term": "ZQPM", "where": "effort", "document": "Kestrel_Card_SOW.docx",
                                         "at": "2026-12-16 08:01:00", "sentence": "The ZQPM unit ships with one KTVX-8 cable."}])
got = take()
check("This effort from Word: Not a term in this effort", got["done"] == ["ZQPM"]
      and (s.results["ZQPM"].get("effort") == "Not a term" or s.results["ZQPM"].get("excluded")), (got, s.results["ZQPM"]))

write(json.load(open(p))["answers"] + [{"term": "HZ27", "where": "place", "document": "Kestrel_Card_SOW.docx",
                                         "at": "2026-12-16 08:02:00", "sentence": "A sentence that is no longer in the document."}])
got = take()
check("a sentence that is gone: left, and listed", got == {"done": [], "left": ["HZ27"]} and AP.places(s, "HZ27") >= 1, got)
check("... listed once", take() == {"done": [], "left": []})

write(json.load(open(p))["answers"] + [{"term": "QWERTY9", "where": "effort", "at": "2026-12-16 08:03:00", "sentence": "x"},
                                       {"bad": 1}, "not a dict"])
check("a term not found yet waits (not taken, not listed); bad rows are passed over", take() == {"done": [], "left": []})
with open(p, "w") as fh:
    fh.write("{ not json")
check("a broken file: nothing taken, no error", take() == {"done": [], "left": []})
write([{"term": "QWERTY9", "where": "effort", "at": "2026-12-16 08:03:00", "sentence": "x"},
       {"term": "HZ27", "where": "effort", "at": "2026-12-16 08:04:00", "sentence": "y"}])
mt = os.path.getmtime(p)
said = []
ap.host.status = lambda t, *a, **k: said.append(t)
ap.load(); app.processEvents()
d = ap.session.results.get("HZ27") or {}
check("opening the acronym page takes Word's answers in", d.get("effort") == "Not a term" or d.get("excluded"), d)
check("... and says so", any("Word" in x for x in said), said)
check("the app never writes Word's file", os.path.getmtime(p) == mt)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
