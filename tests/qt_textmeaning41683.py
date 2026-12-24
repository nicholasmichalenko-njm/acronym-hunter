"""4.168.3 offscreen (TX1; Nicholas 2026-12-09 12:01 MT: "I am defining a lot of acronyms that are defined in the
document somewhere, oftentimes near the acronym itself"). In the define pass a meaning the text spells out is offered
with its place in sight: first when nothing ranks above it, first of the database's when the database has it too (in
the database's wording, still correctable there). Fill the ones with one meaning takes it; a term the text and the
database define differently is left to choose. Fictional content (the Kestrel program)."""
import csv, os, sys, tempfile, time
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
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrdefineui as DU, effortlistpage as ELP
import acrdefine as DF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    for t, dn in (("KTV", "Kestrel Television"), ("KTV", "Kestrel Test Vehicle"), ("KOC", "Kestrel Orbit Control")):
        wr.writerow([t, dn, "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_text.docx")
d = Document()
d.add_heading("1. Ground Segment", 1)
for ln in ("The Kestrel Ground Station (KGS) is staffed by the kestrel test vehicle (KTV) crew.",
           "The Kestrel Operations Center (KOC) and the KQZ panel are checked by the KGS team with the KTV crew."):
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
ALL = ["KGS", "KOC", "KQZ", "KTV"]
check("the scan found the terms", set(ALL) <= set(s.results), sorted(s.results))
check("... and kept what the text spells out", [x["definition"] for x in s.results["KGS"].get("text_defs", [])] == ["Kestrel Ground Station"],
      s.results["KGS"].get("text_defs"))
s.add(ALL)
for t in ALL:
    s.effort.add_or_update(t, change_note="test", Definition="")
s._save_effort_list(); s.apply_effort()
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
rows = lambda: E.EffortList(LIST).load().rows
lp.f_status.setCurrentText("No definition yet"); app.processEvents()
picks = lambda v: [b for b in v.findChildren(QPushButton) if b.text() != "Edit"]
lp.select(["KGS"]); app.processEvents()
b = picks(lp.others_view)[0]
check("KGS: the meaning from the text is offered, with its place in sight",
      b.text() == "Kestrel Ground Station  (from the text, under 1. Ground Segment)", b.text())
check("... the hover says the whole place", "Kestrel_text.docx" in b.toolTip() and b.toolTip().startswith("From the text"), b.toolTip())
check("... a meaning that is only in the text has no Edit (it is not in the Acronym Database)",
      not [x for x in lp.others_view.findChildren(QPushButton) if x.text() == "Edit"])
lp.select(["KTV"]); app.processEvents()
labs = [x.text() for x in picks(lp.others_view)]
check("KTV: of the database's two, the one the text spells out is first, in the database's wording",
      labs[:2] == ["Kestrel Test Vehicle  (also in the text, under 1. Ground Segment)", "Kestrel Television"], labs)
check("... both can still be corrected in the Acronym Database", len([x for x in lp.others_view.findChildren(QPushButton) if x.text() == "Edit"]) == 2)
lp.select(["KOC"]); app.processEvents()
labs = [x.text() for x in picks(lp.others_view)]
check("KOC: the text and the database differ: both are offered, the text's first",
      labs[:2] == ["Kestrel Operations Center  (from the text, under 1. Ground Segment)", "Kestrel Orbit Control"], labs)
one = DF.single(s)
check("Fill takes KGS (only the text has it) and KTV (the text picks one of the database's two); KOC is a choice",
      one == {"KGS": "Kestrel Ground Station", "KTV": "Kestrel Test Vehicle"}, one)
check("the line counts them", lp.define_text.text() == "4 have no definition. 2 have one known meaning.", lp.define_text.text())
lp.select(["KGS"]); app.processEvents()
DU.take(lp, 1); app.processEvents()
check("1 writes the text's meaning", rows()["KGS"]["Definition"] == "Kestrel Ground Station", rows()["KGS"])
lp.f_status.setCurrentText("All statuses"); app.processEvents()
lp.select(["KOC"]); app.processEvents()
import acrmeanings as MN
tip = MN.tip(MN.others(s, "KOC", ""))
check("outside the pass, the suggestions beside the list say From the text with the place too",
      "Kestrel Operations Center (From the text, under 1. Ground Segment)" in tip, tip)
n = sum(checks)
print(f"QT TEXTMEANING 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
