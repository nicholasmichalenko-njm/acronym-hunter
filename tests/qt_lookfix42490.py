"""4.249.0 offscreen (WT3 and TF-B): the card offers Wrong letter case of PoP? and Misspelling of KQDR? (the window opens filled in) when PoP and KQDR are on the list; POP read from a picture says May read as POP: check the picture; the exported Excel list gets a Places to fix tab with each wrong form in our drafts (TF-B). Built from the 4.248.0: WT2 and TF-A with the team Style Sheet (his card 2026-12-20 09:31 MT: "A team-level Style Sheet").
A draft writes PoP and POP: Wrong form of... on POP's card ties POP to PoP (never a row, never to decide), puts the rule on
the effort's Wall of Truth and the team Style Sheet, and Lists' Flagged says where and why. A team row found in a later
scan goes on the wall by itself. Correct the term... on Lists renames LEOPs to LEOps in the list and in his database.
The Style Sheet page's Team side lists the team's rows. Invented terms, fictional file."""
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
open(A.DB_FILE, "w", encoding="utf-8").write("Term,Category,Definition,Action\nLEOPs,Acronym,Launch and Early Orbit Phases,Include\n")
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


DOC = make("Kestrel_Schedule.docx", [
    ("1. SCHEDULE", "The PoP is five years. The POP starts at award and the POP ends in 2031. LEOPs follow launch."),
    ("2. DATA", "Each KQDR is due monthly; the KDQR index lists them.")])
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


s = scan([DOC])
import acrpages as AG, acrwrong as WR, teamsheet as TSH, acrtypelists as ATL
from skqt import wrongform as WF
for t, m in (("PoP", "Period of Performance"), ("KQDR", "Kestrel Quarterly Data Report")):
    s.results[t]["selected_definition"] = m
    s.set_status([t], "In the list"); s.effort.rows[t]["Definition"] = m
s.apply_effort()


class Op:                                   # the card's handle, as acrpageview gives it
    def __init__(self):
        self.session, self.page, self.lines = s, ap, []

    def decided(self, msg="", undo=None, move=True, line=None):
        self.lines.append(line); return line


o = Op()
q = WF.quick(o, "POP")
check("POP's card offers Wrong letter case of PoP?", [x[0] for x in q] == ["Wrong letter case of PoP?"], q)
q2 = WF.quick(o, "KDQR")
check("KDQR's card offers Misspelling of KQDR?", [x[0] for x in q2] == ["Misspelling of KQDR?"], q2)
check("a term already on the list is offered nothing", WF.quick(o, "PoP") == [])
seen = []
_exec = WF.QDialog.exec
WF.QDialog.exec = lambda self: (seen.append((self.right.text(), self.team.isChecked())), WF.QDialog.Accepted)[1]
said = q[0][1]()
check("the press opens Wrong form of... with PoP filled in (code review: a guess is looked at before Save)",
      seen and seen[0][0] == "PoP", seen)
check("Save: tied to PoP, on the wall and the team sheet", s.results["POP"].get("wrong_of") == "PoP"
      and TSH.find("PoP") is not None and "Wall of Truth" in (o.lines[-1] or ""), o.lines)
q2[0][1]()
WF.QDialog.exec = _exec
check("... and KDQR tied to KQDR as a misspelling", s.results["KDQR"].get("wrong_of") == "KQDR")
# a picture's reading of POP
loc = "Kestrel_Schedule.docx (section '1. SCHEDULE', image 2)"
s.results["POP"]["locations"].append(loc)
s.doc_kinds = lambda: {"kestrel_schedule.docx": "ours"}
reasons = {p["place"]: p["reason"] for p in WR.places(s, "PoP")}
check("POP read from a picture: May read as POP, check the picture", reasons.get(loc) == "May read as POP: check the picture", reasons)
check("... in typed text it is incorrect letter case", any(v == WR.CASE for k, v in reasons.items() if k != loc), reasons)
val, _tip = WR.cell(s, "PoP")
check("Flagged says both", "POP: 1 place, incorrect letter case" in val and "POP: 1 place, may read as POP: check the picture" in val, val)
# TF-B: the Places to fix tab
s.last_scan = {"paths": [DOC]}
rows = WR.places_to_fix(s)
check("Places to fix: a row per wrong form in our drafts", len(rows) == 3 and {r[0] for r in rows} == {"POP", "KDQR"}, rows)
r0 = next(r for r in rows if r[0] == "KDQR")
check("... with its right form, reason, section, words and document", r0[1] == "KQDR" and r0[2] == WR.SPELL
      and r0[4] == "2. DATA" and "KDQR" in r0[6] and r0[7] == "Kestrel_Schedule.docx", r0)
out = os.path.join(tmp, "out"); os.makedirs(out)
made = ATL.export(s, out)
xl = next(p for p in made if p.endswith(".xlsx"))
import openpyxl
wb = openpyxl.load_workbook(xl)
check("the exported workbook has Places to fix", "Places to fix" in wb.sheetnames, wb.sheetnames)
pf = wb["Places to fix"]
check("... with its columns and three rows", [c.value for c in pf[1]] == list(WR.PLACES_COLS) and pf.max_row == 4)
lst = [c.value for c in wb["Acronym list"]["A"]]
check("the list itself is clean: no POP or KDQR row", "POP" not in lst and "KDQR" not in lst and "PoP" in lst, lst)
s.doc_kinds = lambda: {"kestrel_schedule.docx": "customer"}
check("a customer's document: no Places to fix rows", WR.places_to_fix(s) == [])
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
