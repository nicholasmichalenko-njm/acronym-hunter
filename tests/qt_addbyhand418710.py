"""4.187.10: a term added by hand goes in the effort list (his words, 2026-12-14 15:36 MT: "When adding a term manually,
it appears to not be added to the effort list. I have to find it then say put back in list ... Both ways should work").
Add a term (Decide and List) and the page's right-click Add selected as a term both put the term In the list, also one
called Not a term or taken out before. Invented terms, fictional file."""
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
import skqt.acrfast as _AF; _AF.AT_ONCE = True     # the checks read the list file straight after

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


import effort as EF
SOW = make("Kestrel_Add_SOW.docx", [("1. SCOPE", "The QRXT unit and the KDLA link and the ZWPB bus are tested.")])
scan([SOW])
s = ap.session
w.go("acrlist"); app.processEvents(); lp = w.acrlist_page
import skqt.acrlistbar as LB
LB.add_term(lp, term="PLVQ", definition="Port Level Valve Queue", to=["results", "list"]); app.processEvents()
row = s.effort.rows.get("PLVQ") or {}
check("a new term from List's Add a term is in the list", row.get("Status") == EF.IN, row.get("Status"))
lp.fill(); app.processEvents()
check("... and shows on the List tab", "PLVQ" in lp.terms, lp.terms[:10])
s.add(["QRXT"], "Quick Relay Transfer Tool"); s.list_status(["QRXT"], EF.NOT)
LB.add_term(lp, term="QRXT", definition="Quick Relay Transfer Tool", to=["results", "list"]); app.processEvents()
check("a term called Not a term before, added by hand, is back in the list", s.effort.rows["QRXT"]["Status"] == EF.IN,
      s.effort.rows["QRXT"]["Status"])
s.add(["KDLA"], "Key Data Link Adapter"); s.list_remove(["KDLA"])
w.go("acronyms"); app.processEvents()
import skqt.acrextras as AX
AX.add_term(ap, term="KDLA", definition="Key Data Link Adapter", to=["results", "list"]); app.processEvents()
row = s.effort.rows.get("KDLA") or {}
check("a term taken out before, added from Decide, is in the list", row.get("Status") == EF.IN, row.get("Status"))
s.add(["ZWPB"], "Zone Wide Power Bus"); s.list_status(["ZWPB"], EF.NOT)
import skqt.acrselbar as SB
key = next(iter((s.results.get("ZWPB") or {}).get("locations") or []), "")
op.key = op.key or key
SB.add_words(op, "ZWPB", dfn="Zone Wide Power Bus", read="", area=None); app.processEvents()
check("right-click Add selected as a term on the page: in the list", s.effort.rows["ZWPB"]["Status"] == EF.IN, s.effort.rows["ZWPB"]["Status"])
SB.add_words(op, "MNKR", dfn="", read="", area=None); app.processEvents()
row = s.effort.rows.get("MNKR") or {}
check("a new term from the page, no meaning yet, is in the list", row.get("Status") == EF.IN, row.get("Status"))
w.go("acrlist"); app.processEvents(); lp.fill(); app.processEvents()
check("all four show on the List tab", all(t in lp.terms for t in ("QRXT", "KDLA", "ZWPB", "MNKR")), [t for t in ("QRXT", "KDLA", "ZWPB", "MNKR") if t not in lp.terms])
L2 = EF.EffortList(LIST).load()
check("... saved in the workbook as In the list", all((L2.rows.get(t) or {}).get("Status") == EF.IN for t in ("PLVQ", "QRXT", "KDLA", "ZWPB", "MNKR")))
# ---- "GB (Gb)": the term and another way of writing it (his words, 2026-12-14 15:51 MT)
import acrmore as AM
check("written: GB (Gb) is GB, also written Gb; a meaning in brackets is not", AM.written("GB (Gb)") == ("GB", "Gb")
      and AM.written("SOW (Statement of Work)")[1] == "" and AM.written("GB")[1] == "")
LB.add_term(lp, term="KB (Kb)", definition="Kilobyte", to=["results", "list"]); app.processEvents()
check("Add a term KB (Kb): one row KB, Kb its other writing, no row KB (Kb)", "KB" in s.effort.rows and "KB (Kb)" not in s.effort.rows
      and s.effort.alts("KB") == ["Kb"] and s.effort.rows["KB"]["Status"] == EF.IN, (list(s.effort.rows), s.effort.alts("KB")))
check("... and KB (Kb) is not left to decide", "KB (Kb)" not in s.results, [t for t in s.results if "(" in t])
AM.add_manual(s, "Mb", definition="Megabit", to=("results", "list")); lp.fill(); app.processEvents()
right, alt = AM.written("MB (Mb)")                    # 4.372.0: List's Fix the term went in 4.213.0; the pieces Decide uses
said = AM.make_alt(s, "Mb", right); lp.fill()
check("Mb written MB (Mb): one row MB with Mb its other writing", "MB" in s.effort.rows and "Mb" not in s.effort.rows
      and "MB (Mb)" not in s.effort.rows and s.effort.alts("MB") == ["Mb"], (said, list(s.effort.rows)))
from PySide6.QtWidgets import QLineEdit
from skqt import acrdecide as DCX
s2 = make("Kestrel_Tb_SOW.docx", [("1. SCOPE", "The disk holds 8 Tb of data.")])
scan([SOW, s2]); s = ap.session
class _F: pass
f = _F(); f.terms = ["Tb"]; f.cand = QLineEdit("TB (Tb)"); f.typed = QLineEdit("Terabyte"); f.pick = 0; f.sugs = []
w.go("acronyms"); app.processEvents()
line = DCX.press(op, f, "add")
check("the card: the find Tb with TB (Tb) typed adds TB, Tb its other writing, Tb not fixed as a misread",
      "TB" in s.effort.rows and s.effort.alts("TB") == ["Tb"] and (s.results.get("Tb") or {}).get("alt_of") == "TB"
      and "TB (Tb)" not in s.effort.rows, (line, list(s.effort.rows), s.effort.alts("TB")))
print(f"QT ADDBYHAND 418710 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
