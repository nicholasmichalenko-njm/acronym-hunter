"""4.168.3 offscreen (ME1; Nicholas 2026-12-09 11:58 MT: "modify meaning options from the app and have it update the
database. I'm seeing some inconsistent capitalization and I want to resolve these as I go"). On the list, a meaning
from the Acronym Database has Edit beside it, in the define pass and among the suggestions; the correction is written to
the database at once, the meaning shown changes, and where this effort's list uses the old wording it is corrected
too. A customer's meaning has no Edit (it is the customer's). Fictional content (Kestrel)."""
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
from skqt import acrdefineui as DU, acrmeanedit as ME
import acrdefine as DF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def db(term):
    return sorted(r[2] for r in A.read_db_rows() if r[0] == term)


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    for t, dn in (("KGS", "kestrel ground station"), ("KTV", "Kestrel test vehicle"), ("KTV", "Kestrel Television"), ("KSE", "Kestrel Support Equipment")):
        wr.writerow([t, dn, "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_edit.docx")
d = Document(); d.add_paragraph("The KGS team, the KTV crew and the KSE store meet each week."); d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.client_lists(paste=("RFP acronym list", "KSE - Kestrel Space Element"))
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
s.add(["KGS", "KTV", "KSE"])
s.effort.add_or_update("KGS", change_note="test", Definition="kestrel ground station")
for t in ("KTV", "KSE"):
    s.effort.add_or_update(t, change_note="test", Definition="")
s._save_effort_list(); s.apply_effort()
rows = lambda: E.EffortList(LIST).load().rows
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
lp.f_status.setCurrentText("No definition yet"); app.processEvents()
lp.select(["KTV"]); app.processEvents()
edits = [b for b in lp.others_view.findChildren(QPushButton) if b.text() == "Edit"]
check("in the define pass each database meaning has Edit beside it", len(edits) == 2 and all("Acronym Database" in b.toolTip() for b in edits), [b.text() for b in lp.others_view.findChildren(QPushButton)])
got = ME.correct(lp, "KTV", "Kestrel test vehicle", "Kestrel Test Vehicle"); app.processEvents()
check("a correction is written to the database at once", got == "changed" and db("KTV") == ["Kestrel Television", "Kestrel Test Vehicle"], (got, db("KTV")))
labs = [b.text() for b in lp.others_view.findChildren(QPushButton)]
check("... and the meaning offered changes at once, the term still selected", "Kestrel Test Vehicle" in labs and lp.selected() == ["KTV"], labs)
check("... it did not define the term", not rows()["KTV"].get("Definition"))
lp.select(["KSE"]); app.processEvents()
btns = lp.others_view.findChildren(QPushButton)
check("the customer's meaning has no Edit; the database's has", [b.text() for b in btns][:3] == ["Kestrel Space Element", "Kestrel Support Equipment", "Edit"], [b.text() for b in btns])
lp.f_status.setCurrentText("All statuses"); app.processEvents()
got = ME.correct(lp, "KGS", "kestrel ground station", "Kestrel Ground Station"); app.processEvents()
check("where this effort's list uses the old wording it is corrected too", got == "changed" and rows()["KGS"]["Definition"] == "Kestrel Ground Station"
      and db("KGS") == ["Kestrel Ground Station"], rows()["KGS"])
s.effort.add_or_update("KTV", change_note="test", Definition="Kestrel Television; Kestrel Test Vehicle"); s._save_effort_list(); s.apply_effort()
ME.correct(lp, "KTV", "Kestrel Television", "Kestrel television"); app.processEvents()
check("... one of two meanings kept in a row is corrected and the other left", rows()["KTV"]["Definition"] == "Kestrel television; Kestrel Test Vehicle", rows()["KTV"])
s.effort.add_or_update("KSE", change_note="test", Definition="Kestrel Space Element"); s._save_effort_list(); s.apply_effort()
ME.correct(lp, "KSE", "Kestrel Support Equipment", "Kestrel support equipment"); app.processEvents()
check("a list row that uses another meaning is not touched", rows()["KSE"]["Definition"] == "Kestrel Space Element" and db("KSE") == ["Kestrel support equipment"])
check("nothing typed, or no such meaning: nothing changes and it says so", ME.correct(lp, "KGS", "Kestrel Ground Station", " ") == "missing"
      and ME.correct(lp, "KGS", "no such meaning", "x") == "missing" and db("KGS") == ["Kestrel Ground Station"])
lp.select(["KTV"]); app.processEvents()
s.effort.add_or_update("KTV", change_note="test", Definition="Kestrel Test Vehicle"); s._save_effort_list(); s.apply_effort(); lp.fill()
lp.select(["KTV"]); app.processEvents()
check("among the suggestions beside a row, a database meaning has Edit", lp.others_view is not None and "href='edit0'>Edit</a>" in lp.others_view.text(),
      lp.others_view.text() if lp.others_view is not None else None)
n = sum(checks)
print(f"QT MEANINGEDIT 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
