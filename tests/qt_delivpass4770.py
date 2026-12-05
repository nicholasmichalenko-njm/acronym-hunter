"""4.76.0, 4.77.0: the Deliverables pass on the screen. Shred's second tab: Document We Write, Form We Fill In, File We Submit,
Redline We Return on 1 to 4, each a row of the Deliverables list at once (4.82.0: Key date moved to its own pass); Customer
heading, Send to Outline, More, Not needed, Ask a question, For the setup as on Compliance. Fictional (Kestrel).
4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": one Deliverable
mark in the one menu, its kind set on the Deliverables page (his answer 5); the name, the near match and Its file are
asked under the option; no number keys, no X, no D, no tab counts, no state line."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import compliance as C, effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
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
import compmark as CM, delivmark as DM, deliverables as DL, effortrec as RR, effortcal as EC, custstruct as CS
from skqt import comppass as CP, shredselbar as SSB
pg = w.assign_page


def bar():
    SSB.refresh(pg); app.processEvents()
    return pg.sel_bar


def fresh():
    global M, rows
    M = pg.R.M
    rows = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


def rec():
    return RR.Record(w.ws.root)


SM = __import__("skqt.shredmenu", fromlist=["x"])
w.go("delivpass"); app.processEvents()
check("the old tab's key opens the one Shred, titled Shred", w.stack.currentWidget() is pg and SM.active(pg) and w.page_title.text() == "Shred")
fresh()
a = rows[6]
pg.select(a["id"]); app.processEvents(); f = bar()
check("a piece selected: one Deliverable option, no kinds", f.options["deliverable"].text() == "Deliverable"
      and not any(k in f.options for k in ("write", "form", "file", "redline")))
SM.pick(pg, "deliverable"); app.processEvents(); f = bar()
check("Deliverable asks the name under the option, suggested from the words; nothing is on the list yet", f.name_edit is not None
      and f.name_edit.text() == DM.suggest_name(a["text"]) and f.name_ok.text() == "Add to Deliverables  Enter" and DL.items(rec()) == [],
      f.name_edit and f.name_edit.text())
f.name_edit.setText("Cost Volume Form")
QTest.keyClick(f.name_edit, Qt.Key_Return); app.processEvents(); fresh()
f = bar()
check("4.81.0: a new row, then Its file is asked; nothing in Documents matches, so Enter is None yet", f.file_none is not None
      and f.file_none.text() == "None yet  Enter" and f.file_sugg is None)
QTest.keyClick(pg.view, Qt.Key_Return); app.processEvents(); fresh()
a = next(x for x in rows if x["id"] == a["id"])
d = DL.of_piece(rec(), a["id"])
check("Enter takes the name as changed", d is not None and d["name"] == "Cost Volume Form", d)
check("a row of the Deliverables list at once, holding the customer's words, marked in the shred with no kind said",
      d is not None and d["shred_kind"] == DM.ANY and [p["sid"] for p in d["pieces"]] == [a["id"]] and d["pieces"][0]["doc"] == pg.file, d)
check("... the piece is not made a requirement by it", not a.get("decision") and CM.kinds_of(a) == [])
check("... the count above the page follows at once", "1 Deliverable" in pg.mark_count.text(), pg.mark_count.text())
f = bar()
check("... the option is pressed", f.options["deliverable"].isChecked())
w.deliverables_page.open_deliverable(d["id"]) if w.go("deliverables") is not False else None; app.processEvents()
check("the deliverable's row on the Deliverables page, where its kind is set", w.stack.currentWidget() is w.deliverables_page
      and w.deliverables_page.one.did == d["id"], getattr(w.deliverables_page.one, "did", None))
check("... its Due shows the date format with no proposal due date", w.deliverables_page.one.e_due.placeholderText() == "YYYY-MM-DD")
_r = rec(); _r.set_due("2027-04-02T17:00"); w.deliverables_page.ctx.rec.data["due"] = _r.data["due"]
w.deliverables_page.open_deliverable(d["id"]); app.processEvents()
check("... the proposal's due date", w.deliverables_page.one.e_due.placeholderText().startswith("2027-04-02 (the proposal's due date") and w.deliverables_page.one.e_due.text() == "",
      w.deliverables_page.one.e_due.placeholderText())
import custstruct as CSX
c_ = rows[9]; e_ = rows[10]; g_ = rows[11]
w.go("delivpass"); app.processEvents(); fresh()
CSX.mark(pg.R.M, rows[7], "L.9", "Hand-ins", 1)
pg.select(c_["id"]); app.processEvents(); bar()
SM.pick(pg, "deliverable"); app.processEvents(); f = bar()
f.name_edit.setText("cost volume form.")
QTest.keyClick(f.name_edit, Qt.Key_Return); app.processEvents()
dd = DL.get(rec(), d["id"])
check("a name already on the list attaches: no second row; the customer's reference goes with the words", len(DL.items(rec())) == 1 and [p["sid"] for p in dd["pieces"]] == [a["id"], c_["id"]]
      and dd["pieces"][1]["loc"] == "L.9", dd["pieces"])
pg.select(e_["id"]); app.processEvents(); bar()
SM.pick(pg, "deliverable"); app.processEvents(); f = bar()
f.name_edit.setText("The Cost Volume Form File")
QTest.keyClick(f.name_edit, Qt.Key_Return); app.processEvents(); f = bar()
check("a near name asks once, under the option: Attach to it (Enter) or Add as new", f.attach is not None and f.add_new is not None and f.name_edit is None and len(DL.items(rec())) == 1)
f.add_new.click(); app.processEvents()
check("Add as new makes its own row", len(DL.items(rec())) == 2 and DL.of_piece(rec(), e_["id"])["name"] == "The Cost Volume Form File")
pg._deliv_file = None
pg.select(e_["id"]); app.processEvents(); bar()
SM.pick(pg, "deliverable"); app.processEvents()
check("Deliverable again on it takes it off (nothing done to it)", len(DL.items(rec())) == 1 and DL.of_piece(rec(), e_["id"]) is None)
import skqt.delivpass as DPX
DPX.DM.mark_many(rec(), [e_, g_], "write", "Staffing Plan"); app.processEvents()
check("pieces marked together are one deliverable", [p["sid"] for p in DL.of_piece(rec(), g_["id"])["pieces"]] == [e_["id"], g_["id"]])
pg.select(g_["id"]); app.processEvents(); bar()
check("taking a mark off a deliverable with work on it: keep leaves the deliverable", DPX.mark(pg, "write", remove=False) == "off" and DL.of_piece(rec(), g_["id"]) is None and len(DL.items(rec())) == 2)
for k in (Qt.Key_1, Qt.Key_2, Qt.Key_X, Qt.Key_D):
    QTest.keyClick(pg.view, k); app.processEvents()
check("1, 2, X and D mark nothing (answer 1)", DL.of_piece(rec(), g_["id"]) is None and CM.state(M, g_, "deliv_marks") == "")
import shredtypes as STX
o_ = rows[12]
__import__("skqt.shredbar", fromlist=["x"]).capture_types(pg, "deliverable", [o_["id"]]); app.processEvents(); fresh()
pg.select(o_["id"]); app.processEvents(); f = bar()
check("an older Deliverable mark is not given a kind by the app", not f.options["deliverable"].isChecked(), STX.types_of(next(x for x in rows if x["id"] == o_["id"])))
print(f"{sum(checks)}/{len(checks)}")
if not all(checks):
    sys.exit(1)
print("ok qt_delivpass4770")
