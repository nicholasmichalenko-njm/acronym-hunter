"""4.248.0 offscreen: WT2 and TF-A with the team Style Sheet (his card 2026-12-20 09:31 MT: "A team-level Style Sheet").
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
import acrpages as AG, acrwrong as WR, teamsheet as TSH, walloftruth as WT, effortrec as R
from skqt import wrongform as WF, decidecard as DD
check("PoP and POP are two finds to decide", "PoP" in s.results and "POP" in s.results
      and AG.state_of(s.results["POP"]) == "decide", sorted(s.results))
check("the card's Change the term row has Wrong form of...", WF.WRONG in [t for t in ("Edit the find...", "A form of...", WF.WRONG)]
      and "WF.WRONG," in open(DD.__file__.replace("decidecard", "cardrows"), encoding="utf-8").read()
      and "lambda: WF.on_card(op, t)" in open(DD.__file__.replace("decidecard", "cardrows"), encoding="utf-8").read())   # 4.282.0: a tile
s.results["PoP"]["selected_definition"] = "Period of Performance"
s.set_status(["PoP"], "In the list"); s.effort.rows["PoP"]["Definition"] = "Period of Performance"; s.apply_effort()
check("... with PoP on the list, it suggests PoP", WF.suggest(s, "POP") == "PoP", WF.suggest(s, "POP"))
dlg = WF.dialog(ap, "POP")
check("the window: PoP, the reason worked out, the team line ticked, no database line (POP is not in it)",
      dlg.right.text() == "PoP" and "Incorrect letter case" in dlg.why.text() and dlg.team.isChecked()
      and not dlg.db.isVisibleTo(dlg), (dlg.right.text(), dlg.why.text()))
dlg.right.setText("POP")
check("... Save waits for a right form that differs", not dlg.ok.isEnabled())
dlg.deleteLater()
line, undo = WF.ask(ap, "POP", WF.WRONG, right="PoP", team=True, db=False)
check("Save says where the rule went", "Wall of Truth" in line and "Global Wall of Truth" in line, line)
rec = R.Record(w.ws.root)
check("the rule is on the effort's wall", ("PoP", ["POP"]) in WR.rules(rec), WR.rules(rec))
check("... and on the team Style Sheet", TSH.find("PoP") is not None and TSH.find("PoP")["wrong"] == ["POP"], TSH.rows())
d = s.results["POP"]
check("POP is tied to PoP: never a row, never to decide", d.get("wrong_of") == "PoP" and d.get("form_of") == "PoP"
      and AG.state_of(d) != "decide" and "POP" not in s.effort.rows, (d.get("status"), AG.state_of(d)))
val, tip = WR.cell(s, "PoP")
check("a customer's document: Flagged only notes it", val == "The customer writes POP" and "POP" not in WR.flagged(s).get("PoP", []), (val, tip))
kinds = s.doc_kinds
s.doc_kinds = lambda: {"kestrel_schedule.docx": "ours"}
val, tip = WR.cell(s, "PoP")
check("our draft: Flagged on PoP's row says POP, where and why", val == "POP: 1 place, incorrect letter case"
      and len(WR.flagged(s)["PoP"]) == 1, (val, tip))
check("... the place in its tooltip", "POP (incorrect letter case): Kestrel_Schedule.docx" in tip, tip)
from skqt.effortlistpage import COLS
check("Lists has a Flagged column", "Flagged" in COLS)
s.doc_kinds = kinds
w.go("acronyms"); ap.fill(); app.processEvents()
undo()
check("Undo takes the wall's rule back (the team row stays)", WR.rules(R.Record(w.ws.root)) == [] and s.results["POP"].get("wrong_of") is None
      and TSH.find("PoP") is not None)
s = scan([DOC])
check("a later scan: the team row is found, so it goes on the wall by itself and POP is tied again",
      ("PoP", ["POP"]) in WR.rules(R.Record(w.ws.root)) and s.results["POP"].get("wrong_of") == "PoP",
      (WR.rules(R.Record(w.ws.root)), s.results["POP"].get("status")))
t = next(x for x in WT.items(R.Record(w.ws.root)) if x["value"] == "PoP")
check("... marked as from the team Style Sheet", t["source"] == "Global Wall of Truth", t)
# a misspelling, this effort only
s.results["KQDR"]["selected_definition"] = "Kestrel Quarterly Data Report"
s.set_status(["KQDR"], "In the list"); s.apply_effort()
line, _u = WF.ask(ap, "KDQR", WF.WRONG, right="KQDR", team=False, db=False)
check("a misspelling on this effort's wall only", "misspelling" in line and "team" not in line and TSH.find("KQDR") is None, line)
check("... and tied", s.results["KDQR"].get("wrong_of") == "KQDR")
# Correct the term... on Lists: LEOPs to LEOps
s.results["LEOPs"]["selected_definition"] = "Launch and Early Orbit Phases"
s.set_status(["LEOPs"], "In the list"); s.apply_effort()
from skqt import acrlistbar as LB
check("Lists' row has Correct the term...", "Correct the term..." in LB.ROW)
dlg = WF.dialog(ap, "LEOPs", WF.CORRECT)
check("the database line shows when his database has LEOPs, ticked", dlg.db.isVisibleTo(dlg) and dlg.db.isChecked()
      and "LEOPs becomes" in dlg.db.text())
dlg.deleteLater()
line, undo = WF.ask(ap, "LEOPs", WF.CORRECT, right="LEOps", team=True, db=True)
check("corrected: the list row is LEOps, his database too", "LEOps" in s.effort.rows and "LEOPs" not in s.effort.rows
      and any(r[0] == "LEOps" for r in A.read_db_rows()) and not any(r[0] == "LEOPs" for r in A.read_db_rows()), line)
check("... the list row keeps its meaning", s.effort.rows["LEOps"].get("Definition", "") in ("", "Launch and Early Orbit Phases"))
check("... the old letters are a wrong form now", s.results["LEOPs"].get("wrong_of") == "LEOps")
undo()
check("Undo puts the row and the database back", "LEOPs" in s.effort.rows and any(r[0] == "LEOPs" for r in A.read_db_rows()))
# 4.249.0 (code review): Undo puts back exactly what was there, when the right form already had rows of its own
s.effort.add_or_update("GSe", Definition="Ground Sup. Equip.", Status=E.IN)
s.effort.add_or_update("GSE", Definition="Ground Support Equipment", Status=E.IN); s.effort.save()
open(A.DB_FILE, "a", encoding="utf-8").write("GSe,Acronym,Ground Support Equipment,Include\nGSE,Acronym,Ground Support Equipment,Include\n")
order0, db0 = list(s.effort.order), sorted(tuple(r[:4]) for r in A.read_db_rows())
line, undo = WF.ask(ap, "GSe", WF.CORRECT, right="GSE", team=False, db=True)
check("a right form already listed: the old row goes, the database rows merge", "GSe" not in s.effort.rows
      and [r[0] for r in A.read_db_rows()].count("GSE") == 1 and not any(r[0] == "GSe" for r in A.read_db_rows()), line)
undo()
check("Undo: both list rows back as they were, in their order", s.effort.order == order0 and s.effort.rows["GSe"]["Definition"] == "Ground Sup. Equip."
      and s.effort.rows["GSE"]["Definition"] == "Ground Support Equipment", (s.effort.order, order0))
gse = next(r for r in A.read_db_rows() if r[0] == "GSE")
check("Undo: both database rows back, the right one with no Term corrected from", sorted(tuple(r[:4]) for r in A.read_db_rows()) == db0
      and not (gse[4] if len(gse) > 4 and isinstance(gse[4], dict) else {}).get("Term corrected from"), A.read_db_rows())
# the effort list open in Excel: nothing changes
_save = s.effort.save
def _locked():
    raise E.ListLocked(LIST)
s.effort.save = _locked
walls = len(WT.items(R.Record(w.ws.root)))
got = WF.ask(ap, "GSe", WF.CORRECT, right="GSE", team=False, db=True)
s.effort.save = _save
check("the list open in Excel: nothing changes, it says so", got is None and "GSe" in s.effort.rows and s.effort.order == order0
      and len(WT.items(R.Record(w.ws.root))) == walls and any(r[0] == "GSe" for r in A.read_db_rows()))
# the ties are kept with the session
s.save_now()
st = w.ws.load_session() or {}
check("the wrong-form ties are saved with the session", (st.get("wrong_auto") or {}).get("POP") == "PoP", st.get("wrong_auto"))
s.wrong_auto = {}
s.restore()
check("... and read back when it is opened again", s.wrong_auto.get("POP") == "PoP", s.wrong_auto)
# a document of unknown kind is never flagged as ours
s.doc_kinds = lambda: {}
check("a document the effort does not know is not flagged as ours (code review)", WR.flagged(s) == {}, WR.flagged(s))
s.doc_kinds = kinds
# the Style Sheet page's Team side
w.go("truth"); app.processEvents()
from skqt.wallpage import WallPage
sp = next(x for x in w.findChildren(WallPage))
from skqt import teamsheetview as TV
TV.pick(sp, TV.TEAM); app.processEvents()
check("the Wall of Truth page: Global shows the Global Wall of Truth's rows; the effort's cards hide (his card 10:56 MT)", sp.team.isVisibleTo(sp) and not sp.body.isVisibleTo(sp)
      and sp.team_table.rowCount() == len(TSH.rows()) >= 2, sp.team_table.rowCount())
TV.add(sp, "SoW", ["SOW"], "Acronym")
check("Add... puts a row on the team sheet", TSH.find("SoW") is not None and sp.team_table.rowCount() == len(TSH.rows()))
TV.pick(sp, TV.EFFORT); app.processEvents()
check("This effort is the page as it was", sp.body.isVisibleTo(sp) and not sp.team.isVisibleTo(sp))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
