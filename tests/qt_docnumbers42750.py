"""DN-A offscreen (4.275.0, open item 218; his card answers 2026-12-21 14:29-14:30 MT: "SF, then a number", "No, it's a
document number", "Both ways, no extra question"). On the Acronyms page: Exclusion list: every effort on KF-2201 writes
KF# on the shared Exclusion Lists, every KF number leaves To decide at once, KF stays to decide with its count from where
it is written alone, the line says how many, Undo puts all back; Add on HZQ's card writes HZQ# with no question. Made-up
Kestrel numbers, fictional file."""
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


SOW = make("Kestrel_Numbers_SOW.docx", [
    ("1. SCOPE", "Per KF-2201 and KF4345 and KF-0207/51190/316, the KF team installs the rack. HZQ owns HZQ-77."),
    ("2. DELIVERY", "The KF office ships KF-3310 with the rack.")])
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


import acrskip as SK, exclusionlists as XL, docnumbers as DN
from skqt import acrdecide as DC
s = scan([SOW])
check("the scan finds each KF number whole, once",
      all(s.results.get(t, {}).get("count") == 1 for t in ("KF-2201", "KF4345", "KF-0207/51190/316", "KF-3310")),
      {t: s.results.get(t, {}).get("count") for t in ("KF-2201", "KF4345", "KF-0207/51190/316", "KF-3310")})
kf_before = s.results["KF"]["count"]


class _F:
    terms, picked = ["KF-2201"], []


DC.exclude(op, _F, "every"); app.processEvents()
line = op.undo_lab.text()
check("Exclusion list: every effort on KF-2201 writes KF# on the shared list",
      [r["term"] for r in XL.read()[XL.ACRONYMS]] == ["KF#"], XL.read()[XL.ACRONYMS])
check("the line says how many KF numbers went, in every effort, with Undo",
      "Left out 4 KF numbers in every effort." in line and "Undo" in line, line)
check("every KF number left To decide at once",
      all(SK.is_skipped(s.results[t]) for t in ("KF-2201", "KF4345", "KF-0207/51190/316", "KF-3310")))
check("KF itself is still to decide", not SK.is_skipped(s.results["KF"]) and AG.state_of(s.results["KF"]) == "decide",
      s.results["KF"])
check("KF's count is now where it is written alone (2)", s.results["KF"]["count"] == 2 and kf_before == 5,
      (kf_before, s.results["KF"]["count"]))
op.undo_last(); app.processEvents()
check("Undo: the rule row off, the numbers back to decide, KF's count back",
      XL.read()[XL.ACRONYMS] == [] and not SK.is_skipped(s.results["KF-3310"]) and s.results["KF"]["count"] == kf_before)

s = scan([SOW])
check("a later scan with no rule finds KF inside numbers again", s.results["KF"]["count"] == kf_before)


class _A:
    terms, picked = ["HZQ"], []


import acrpages as AG2
from skqt import acrselbar as SB2
SB2.definition_of = lambda f: "Kestrel Head Zone Quarter"
SB2.chosen_type = lambda f: ""
DC.press(op, _A, "add"); app.processEvents()
line = op.undo_lab.text()
check("Add on HZQ writes HZQ# with no question", "HZQ#" in [r["term"] for r in XL.read()[XL.ACRONYMS]], XL.read()[XL.ACRONYMS])
check("... the line says HZQ was added and its numbers left out",
      "HZQ added to the effort list." in line and "Left out 1 HZQ number in every effort." in line, line)
check("... HZQ-77 left out, HZQ on the list", SK.is_skipped(s.results["HZQ-77"]) and s.results["HZQ"].get("effort"),
      (s.results.get("HZQ-77"), s.results.get("HZQ")))
s = scan([SOW])
check("the next scan: HZQ counts once, HZQ-77 found whole and Excluded",
      s.results["HZQ"]["count"] == 1 and SK.is_skipped(s.results["HZQ-77"]), (s.results.get("HZQ"), s.results.get("HZQ-77")))
op.undo_last(); app.processEvents()
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
