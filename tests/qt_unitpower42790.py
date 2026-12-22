"""UP-A (4.279.0, open item 221) offscreen: his card 2026-12-21 16:44 MT "Yes, the unit with its power". A draft writes
40 in^3 and 40 in³ and 5 ft^2: the scan lists in³ and ft² as units, in^3 is tied to in³ as its wrong form with no Wall of
Truth row (never a row of its own, never to decide), Lists' Flagged says where and why in our drafts, and the Excel export's
Places to fix has the row; ft^2 alone makes the ft² row from its wrong form. Fictional (Kestrel) text and file.
"""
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

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
A.DB_FILE = os.path.join(tmp, "db.csv")
open(A.DB_FILE, "w", encoding="utf-8").write("Term,Category,Definition,Action\nKSE,Acronym,Kestrel Space Element,Include\n")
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


DOC = make("Kestrel_Draft.docx", [
    ("1. TANK", "The KSE tank holds 40 in^3 of fuel. The spare holds 40 in\u00b3. The bay is 5 ft^2.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([DOC])
import acrpages as AG, acrwrong as WR, acrsuggest as AS
res = s.results
check("in³ is a unit to decide, with cubic inch offered", "in\u00b3" in res and AG.state_of(res["in\u00b3"]) == "decide"
      and [x["definition"] for x in AS.suggestions(res["in\u00b3"])][:1] == ["cubic inch"], sorted(res))
d = res.get("in^3") or {}
check("in^3 is tied to in³ as its wrong form: never a row, never to decide", d.get("wrong_of") == "in\u00b3"
      and d.get("form_of") == "in\u00b3" and AG.state_of(d) != "decide", (d.get("status"), d.get("wrong_of")))
check("5 ft^2 is not ft; ft² stands from its wrong form", "ft" not in res and (res.get("ft^2") or {}).get("wrong_of") == "ft\u00b2"
      and "ft\u00b2" in res and [x["definition"] for x in AS.suggestions(res["ft\u00b2"])][:1] == ["square foot"], sorted(res))
kinds = s.doc_kinds
s.doc_kinds = lambda: {"kestrel_draft.docx": "ours"}
val, tip = WR.cell(s, "in\u00b3")
check("our draft: Flagged on in³'s row says in^3, where and why", val == "in^3: 1 place, power written with ^", (val, tip))
rows = WR.places_to_fix(s)
r = [x for x in rows if x[0] == "in^3"]
check("the Excel export's Places to fix has the row: in^3, write it as in³, the reason", r and r[0][1] == "in\u00b3"
      and r[0][2] == WR.POWER, rows)
s.doc_kinds = lambda: {"kestrel_draft.docx": "theirs"}
val, tip = WR.cell(s, "in\u00b3")
check("the customer's document: only noted", val == "The customer writes in^3", val)
s.doc_kinds = kinds
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
