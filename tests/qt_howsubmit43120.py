"""4.312.0 (UF-1, G6), offscreen: in Shred a sentence on how or when the proposal is handed in is suggested as How to
Submit or Key Date, never Response Instruction. Taking it files the customer's rule or date with the piece as its source
and goes on; none of it is a row of the matrix or a section. Fictional (Kestrel)."""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox, QAbstractButton, QLabel
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
import compmark as CM, custinfo as CI, custqa as Q, authorq as AQ, delivmark as DM, delivnext as DN, effortrec as RR
import custfocus as F, keydatemark as KM
from skqt import shredmenu as SM
pg = w.assign_page


def settle():
    for _ in range(10):
        app.processEvents(); time.sleep(0.03)


def rows():
    return [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


def item(iid):
    return pg.R.item(iid)


def bar():
    SM.refresh(pg); settle()
    return pg.sel_bar


import howsubmit as HS, duedate as DD, subreq as SR, suggestrules as SG
from skqt.custdocs import Ctx

w.go("assign"); settle()


def reg():
    return {(r["kind"], r["subject"]): r for r in Ctx(w).reg.rows() if r["manual"]}


def give(it, text):
    """The piece's words, as another customer would have written them."""
    it["text"] = text
    it.update(type="Requirement", actor="Offeror", strength="Mandatory", modal="shall", suggest="Keep")
    pg.sg = dict(pg.sg or {}); pg.sg[it["id"]] = dict(SG.suggest(pg.R.M, it), state="shown")
    pg.select(it["id"]); settle()
    return bar()


pool = [it for it in rows() if not it.get("decision") and not CM.kinds_of(it)]
size, files, names, due, vol, kept = pool[:6]
f = give(size, "No single file shall exceed 25 MB.")
check("the menu suggests How to Submit, with what it sets", f.suggested is not None and "How to Submit" in f.suggested.text() and "25 MB" in f.suggested.text(),
      f.suggested and f.suggested.text())
check("... and says where it goes, with no section to pick", f.goes_to is not None and f.goes_to.text() == "Goes to: Submission Check" and f.sec is None, f.goes_to and f.goes_to.text())
f.take.click(); settle()
got = reg()
check("taken: the rule is filed with the piece as its source", got.get(("File", "File size"), {}).get("value") == "25 MB"
      and "25 MB" in got[("File", "File size")]["sentence"], list(got))
check("... it is no row of the matrix", not CM.kinds_of(item(size["id"])) and not item(size["id"]).get("decision"))
check("... and the next piece opens", pg.selected() and pg.selected()[0]["id"] != size["id"])
pg.select(size["id"]); settle(); f = bar()
check("... the piece says How to Submit and is not suggested again", "submit" in (pg.marks.get(size["id"]) or []) and f.suggested is None)
import notmarked as NM
check("... and it is not counted as not marked", NM.marked(pg.R.M, item(size["id"]), None, pg.marks))

give(files, "Files shall not be password protected, encrypted or contain macros."); CP = __import__("skqt.comppass", fromlist=["x"]); CP.enter(pg); settle()
check("Enter takes it: a rule with no value of its own keeps the customer's words", any("password protected" in r["value"] for r in reg().values()), list(reg()))
give(names, "Volume I shall be submitted as a searchable PDF file."); CP.enter(pg); settle()
give(vol, "Volume IV shall additionally be submitted as the completed Microsoft Excel file with all formulas intact."); CP.enter(pg); settle()
got = reg()
check("two volumes' file kinds are both kept", {r["value"] for k, r in got.items() if k[0] == "File" and k[1].startswith("File format")} >= {"Searchable PDF", "Excel"},
      {k: r["value"] for k, r in got.items()})

f = give(due, "Proposals shall be received by the Contracting Officer no later than January 15, 2027, 2:00 p.m. Eastern Time.")
check("the due date is suggested as a Key Date, with the date", f.suggested is not None and "Key Date" in f.suggested.text() and "January 15, 2027" in f.suggested.text(),
      f.suggested and f.suggested.text())
f.take.click(); settle()
d = DD.of(RR.Record(w.ws.root))
check("taken: it is the effort's due date", d is not None and (d.iso or "").startswith("2027-01-15"), d)
check("... and the piece is a key date", KM.of_piece(pg.R.M, item(due["id"])) is not None)

f = give(kept, "The offeror shall submit a Management Plan in PDF format.")
check("a sentence that asks for something to write is still a Response Instruction", f.suggested is not None and "Response Instruction" in f.suggested.text(), f.suggested and f.suggested.text())
names2 = [it for it in pool[6:9]]
give(names2[0], "No single file shall exceed 30 MB."); give(names2[1], "Questions shall be submitted no later than December 4, 2026, 2:00 p.m. Eastern Time.")
n = pg.accept_suggestions(rows=[item(x["id"]) for x in names2[:2]])
check("accepting several files the rules and leaves the date to a look", n == 1 and pg.sg[names2[1]["id"]]["state"] == "shown", n)

print(f"QT HOW TO SUBMIT {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
