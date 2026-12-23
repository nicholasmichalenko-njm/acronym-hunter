"""4.304.0 (SF-2), offscreen: every piece on Shred says where it goes. A section picked in the menu with Everything under
L.4.1 ticked matches the customer heading once, and what is marked under it later goes there by itself; one piece can be
changed alone; a heading with no section is added to the outline from here; a formatting piece says Formatting; Show in
Matrix opens its row. Fictional (Kestrel)."""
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


w.go("assign"); settle()
import compliance as C, custstruct as CS, goesto as GT, outline_ops as O
M = pg.R.M
M.outline[:] = C.parse_outline("Volume I Technical\n1.1 Orbit Planning\n1.2 Risk")
VOL, ORB, RISK = O.labels(M)
rs = [x for x in rows() if not x.get("decision")]
h1, a, b, c, h2, d, e = rs[2:9]
CS.mark(M, h1, "L.8", "Ground Handling", 2); CS.mark(M, h2, "L.9", "Crew Staffing", 2)
ids = {k: x["id"] for k, x in dict(a=a, b=b, c=c, d=d, e=e).items()}


def at(k):
    pg.select(ids[k]); settle()
    return bar()


def it(k):
    return pg.R.item(ids[k])


def pick(f, data):
    f.sec.setCurrentIndex(f.sec.findData(data)); f.sec.activated.emit(f.sec.currentIndex()); settle()
    return bar()


f = at("a"); SM.pick(pg, "instruction"); settle(); f = bar()
check("a marked piece says Goes to; its heading has no section yet, and the list says so", f.sec is not None and f.sec.currentText() == "No section matches L.8 Ground Handling", f.sec and f.sec.currentText())
check("Everything under L.8 (3) is ticked", f.every.isChecked() and f.every.text() == "Everything under L.8 (3)", f.every.text())
check("adding it as a new section is offered, with the customer's title", f.goes_add is not None and f.goes_add.text() == "Add Ground Handling as a New Section")
check("the label beside the page says it has no section yet", any("no section yet" in x.text() and ids["a"] in x.text() for x in pg.labels), [x.text() for x in pg.labels][:6])
n0 = len(M.outline)
f = pick(f, ORB)
check("a section picked: the piece goes there and the heading is matched; the outline is as it was", it("a")["map"] == ORB and GT.matched(pg.R.M, it("b")) == ORB and len(pg.R.M.outline) == n0)
check("... the label beside the page says where", any("to 1.1" in x.text() and ids["a"] in x.text() for x in pg.labels))
f = at("b"); SM.pick(pg, "requirement"); settle(); f = bar()
check("the next one marked under it goes there by itself", it("b")["map"] == ORB and f.sec.currentData() == ORB, it("b")["map"])
check("... and the box is no longer ticked: a pick now changes this piece only", not f.every.isChecked())
f = pick(f, RISK)
check("one piece changed: the rest and the match stay", it("b")["map"] == RISK and it("a")["map"] == ORB and GT.matched(pg.R.M, it("c")) == ORB)
pg.do_undo(); settle()
check("Undo puts the one piece back", it("b")["map"] == ORB, it("b")["map"])
f = at("b"); f.every.setChecked(True); settle(); f = pick(bar(), RISK)
check("ticked again: the heading and what followed it move", it("a")["map"] == RISK and it("b")["map"] == RISK and GT.matched(pg.R.M, it("c")) == RISK)
f = at("d"); SM.pick(pg, "instruction"); settle(); f = bar()
f.goes_add.click(); settle(); f = bar()
new = it("d")["map"]
check("Add as a New Section: one more section, in the volume, with the piece in it", new.endswith("Crew Staffing") and len(pg.R.M.outline) == n0 + 1 and f.sec.currentData() == new, new)
from skqt import comppass as CP
sg = [x for x in rows() if CP._suggested_kind(pg, x) and not x.get("decision") and x["id"] not in ids.values()]
check("the app suggests a kind for some piece here", bool(sg))
ids["s"] = sg[0]["id"]; f = at("s")
match0 = dict(GT._map(pg.R.M))
check("a piece only suggested shows where it would go", f.sec is not None and f.take is not None and f.suggested is not None)
f = pick(f, RISK)
check("... a pick there marks nothing yet", it("s")["map"] == "" and not it("s").get("decision") and f.sec.currentData() == RISK)
f.every.setChecked(False); settle(); f = bar()
check("... the box unticked stays so, with the pick", not f.every.isChecked() and f.sec.currentData() == RISK)
f.take.click(); settle()
check("... and Take the suggestion uses the pick, for this piece only", it("s")["map"] == RISK and GT._map(pg.R.M) == match0, it("s")["map"])
f = at("a"); f.show.click(); settle()
mp = w.matrix_page
check("Show in Matrix opens the matrix on its row", w.stack.currentWidget() is mp and (mp.table.selectionModel().hasSelection() or mp.grid.table.selectionModel().hasSelection()))
w.go("assign"); settle()
fm = it("c"); fm["text"] = "The font shall be no smaller than 12 point Times New Roman."
pg.sg.pop(fm["id"], None)
pg.select(fm["id"]); settle(); CP.take_format(pg, fm); CP.done(pg); settle(); f = bar()
check("a formatting piece says Marked and Goes to: Formatting", "Formatting Requirement" in f.marked.text() and f.goes_to.text() == "Goes to: Formatting", f.marked.text())
check("... it is not a row of the matrix, and the pass is done with it", not fm.get("decision") and fm["id"] not in [x["id"] for x in CM.open_rows(pg.R.M, pg.file)])
f.show.click(); settle()
check("Show in Formatting opens the effort's formatting", w.stack.currentWidget() is w.effortfmt_page)
w.go("assign"); settle(); w.resize(1180, 760); settle(); f = at("a")
check("the list fits the menu's width", f.sec.width() <= SM.WIDTH and f.sec.mapTo(pg.menu_scroll, f.sec.rect().topRight()).x() <= pg.menu_scroll.width(), f.sec.width())
if os.environ.get("SHOT"):
    w.resize(1500, 950); settle(); at("a"); w.grab().save(os.environ["SHOT"])
w.close()
print(f"QT GOESTO 43040 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
