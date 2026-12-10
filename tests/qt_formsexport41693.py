"""4.169.3 offscreen. Nicholas, 2026-12-10 13:05 MT: "When I set something as a version of another, I want that version
to appear alongside the item it is a version of in the exported word and excel in parentheses and if there are
multiple, separated by commas". Found on 4.169.2: A form of... kept the other writing with its term (Alt forms), but
Export the list... wrote the term alone in Word and in Excel; 4.168.3's check read the joining rule, never a file.
Each exported list now writes the term with its forms in the Term cell: KGS (KgS, Kgs). Both kinds of A form of...
count (the same term written differently; the term plus a number or code: FY (FY27)). Fictional content (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtWidgets import QApplication, QMessageBox, QRadioButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrpart as APT, acrformof as FO
import acrskip as SK, alt_forms as AF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_forms.docx")
d = Document()
for ln in ("The Kestrel Ground Station (KGS) and the KgS spares are funded in FY and again in FY27. The Kgs depot is new.",
           "Kestrel Works INC and Kestrel Works CORP share the KTV link. The KGS team owns the KTV plan."):
    d.add_paragraph(ln)
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
check("the scan found the terms", {"KGS", "KgS", "FY", "FY27", "INC", "CORP", "KTV"} <= set(s.results), sorted(s.results))


for alt in ("KgS", "Kgs"):
    FO.ask(ap, alt, FO.SAME, "KGS")
FO.ask(ap, "FY27", FO.PLUS, "FY")
s.add(["KGS"], "Kestrel Ground Station"); s.add(["FY"], "Fiscal Year"); s.add(["KTV"], "Kestrel Test Vehicle")
ap.fill(); app.processEvents()
import acrtypelists as TL
import openpyxl, docx as DX
out = os.path.join(tmp, "out"); os.makedirs(out)
made = w.acrlist_page.export(folder=out, scope="whole") or []
word = [[c.text for c in r.cells] for p in made if p.endswith(".docx") for t in DX.Document(p).tables for r in t.rows]
xl = [list(r) for p in made if p.endswith(".xlsx") for r in openpyxl.load_workbook(p)["Acronym list"].iter_rows(values_only=True)]
check("Word: the term with its other writings in parentheses, commas between", ["KGS (KgS, Kgs)", "Kestrel Ground Station"] in word, word)
check("... a term plus a number or code is beside its term too", ["FY (FY27)", "Fiscal Year"] in word, word)
check("... a term with no form is written alone", ["KTV", "Kestrel Test Vehicle"] in word, word)
check("Excel: the same Term cells", [r[0] for r in xl] == ["Term", "FY (FY27)", "KGS (KgS, Kgs)", "KTV"], [r[0] for r in xl])
check("... the lists stay A to Z by the term itself", [r[0] for r in word[1:]] == ["FY (FY27)", "KGS (KgS, Kgs)", "KTV"], word)
px = os.path.join(out, "picked.xlsx")
from skqt import effortlistextras as LX
LX.export_picker(w.acrlist_page, path=px, columns=["Term", "Definition"])
pk = [r[0] for r in openpyxl.load_workbook(px).active.iter_rows(values_only=True)]
check("Choose columns and volumes...: the same Term cells", "KGS (KgS, Kgs)" in pk and "FY (FY27)" in pk, pk)
check("the rule alone: forms after other writings, no repeats, none for a term without any",
      TL.shown_term(s, {"Term": "KGS", "Alt forms": "KgS | Kgs"}) == "KGS (KgS, Kgs)" and TL.shown_term(s, {"Term": "KTV", "Alt forms": ""}) == "KTV"
      and TL.shown_term(None, {"Term": "KGS", "Alt forms": "KgS"}) == "KGS (KgS)"
      and TL.shown_term(s, {"Term": "FY", "Alt forms": "FY27"}) == "FY (FY27)")
s.clear_form("FY27"); made = w.acrlist_page.export(folder=out, scope="whole") or []
word = [[c.text for c in r.cells] for p in made if p.endswith(".docx") for t in DX.Document(p).tables for r in t.rows]
check("a form taken back is gone from the next export", ["FY", "Fiscal Year"] in word, word)
w.close()
n = sum(checks)
print(f"QT FORMS EXPORT 41693 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
