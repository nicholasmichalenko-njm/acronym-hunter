"""4.129.0 (SM4 of claude/stationkeeper-shred-one-menu-direction.md, section 3; decisions 173 and 174 of 2026-11-19): on
Shred a handle at the right of the selection drags to a requirement and connects them (Goes with), with a line that
follows the pointer; the line stays for the piece in hand; let go anywhere else and nothing changes. A click on the
handle picks the pieces up: a bar says what is held, the document can change, a click on a requirement places them,
and Back to where I was returns; Esc puts them down. The other end in another document is named in the menu with Go to
it. Fictional (Kestrel)."""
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
    for _ in range(4):
        app.processEvents(); time.sleep(0.03)


def rows():
    return [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


def item(iid):
    return pg.R.item(iid)


def bar():
    SM.refresh(pg); settle()
    return pg.sel_bar


import compliance as C, goeswith as GW
from PySide6.QtCore import QPointF, QEvent
from PySide6.QtGui import QMouseEvent
from skqt import shredlinks as CL
v = pg.view


def mouse(kind, scene_pt, buttons):
    vp = v.mapFromScene(scene_pt)
    ev = QMouseEvent(kind, QPointF(vp), QPointF(v.viewport().mapToGlobal(vp)), Qt.LeftButton, buttons, Qt.NoModifier)
    QApplication.sendEvent(v.viewport(), ev)


def drag(a, b):
    mouse(QEvent.MouseButtonPress, a, Qt.LeftButton); settle()
    mid = QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
    for p in (mid, b):
        mouse(QEvent.MouseMove, p, Qt.LeftButton); settle()
    mouse(QEvent.MouseButtonRelease, b, Qt.NoButton); settle(); settle()


def center(iid):
    ws = v.words.get(iid)
    return ws[0].center() if ws else v.boxes[iid].sceneBoundingRect().center()


w.go("assign"); settle()
rs = rows()
lead, s1, far = rs[20], rs[22], rs[2]
pg.select(lead["id"]); settle(); bar().options["instruction"].click(); settle()
pg.select(s1["id"]); settle(); bar()
h = getattr(pg, "_goes_handle", None)
check("a piece selected: a handle sits at its right", h is not None and h.scene() is v.scene()
      and h.sceneBoundingRect().left() >= v.boxes[s1["id"]].sceneBoundingRect().right(), h)
v.ensureVisible(v.boxes[lead["id"]], 40, 40); settle()
drag(h.c, QPointF(center(lead["id"]).x() + 400, center(lead["id"]).y() + 4000))
check("let go off any requirement: nothing changes", item(s1["id"]).get("decision", "") == "" and getattr(pg, "_goes_rubber", None) is None)
pg.select(s1["id"]); settle(); bar(); h = pg._goes_handle
v.ensureVisible(v.boxes[lead["id"]], 40, 40); settle()
drag(h.c, center(lead["id"]))
it = item(s1["id"])
check("dragged from the handle and let go on the requirement: it goes with it", it["decision"] == "Context"
      and C.cf_ids(it.get("context_for", "")) == [lead["id"]], (it["decision"], it.get("context_for")))
pg.select(s1["id"]); settle(); bar()
check("the piece in hand: a line joins it to its requirement", len(getattr(pg, "_goes_lines", [])) == 1)
pg.select(lead["id"]); settle(); bar()
check("the requirement selected: a line to what goes with it", len(pg._goes_lines) == 1)
pg.select(rs[25]["id"]); settle(); bar()
check("another piece in hand: no lines for the others", not pg._goes_lines)

# ------------------------------------------------------------------ pick up, then place, across documents
other = next(f for f in pg.R.files() if f != pg.file)
here = pg.file
pg.files.setCurrentText(other); settle()
olead = [x for x in pg.R.rows_of(other) if x.get("type") != "Heading"][5]
pg.select(olead["id"]); settle(); bar().options["requirement"].click(); settle()
pg.files.setCurrentText(here); settle()
pg.select(far["id"]); settle(); bar(); h = pg._goes_handle
mouse(QEvent.MouseButtonPress, h.c, Qt.LeftButton); mouse(QEvent.MouseButtonRelease, h.c, Qt.NoButton); settle()
check("a click on the handle picks the piece up: the bar says what is held", CL.holding(pg) is not None
      and pg.hold_lbl.isVisibleTo(pg) and pg.hold_lbl.text().startswith("Attaching:") and "Esc to cancel" in pg.hold_lbl.text(),
      pg.hold_lbl.text())
pg.files.setCurrentText(other); settle()
check("... the document changes and the piece is still held", pg.file == other and CL.holding(pg) is not None)
v.ensureVisible(v.boxes[olead["id"]], 40, 40); settle()
QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, v.mapFromScene(center(olead["id"])))
settle(); settle()
it = item(far["id"])
check("... a click on a requirement there places it: it goes with that one", C.cf_ids(it.get("context_for", "")) == [olead["id"]]
      and CL.holding(pg) is None and not pg.hold_lbl.isVisibleTo(pg), (it.get("decision"), it.get("context_for")))
check("... and Back to where I was is offered", pg.hold_back.isVisibleTo(pg))
pg.hold_back.click(); settle()
check("Back returns to the piece in its own document", pg.file == here and [x["id"] for x in pg.selected()] == [far["id"]])
f = bar()
check("the other end in another document: the menu names it, with Go to it", getattr(f, "goes_go", None) is not None
      and olead["id"] in f.goes_line.text())
f.goes_go.click(); settle()
check("... Go to it opens that document on the requirement", pg.file == other and [x["id"] for x in pg.selected()] == [olead["id"]])
pg.hold_back.click(); settle()

pg.select(rs[27]["id"]); settle(); bar()
CL.pick_up(pg); settle()
QTest.keyClick(v, Qt.Key_Escape); settle()
check("Esc puts held pieces down and changes nothing", CL.holding(pg) is None and not pg.hold_lbl.isVisibleTo(pg)
      and item(rs[27]["id"]).get("decision", "") == "")
pg.select(rs[27]["id"]); settle(); SM.pick(pg, "goes"); settle(); f = bar()
check("Goes with's question offers Pick up and place it", getattr(f, "goes_pick", None) is not None)
f.goes_pick.click(); settle()
check("... it picks the piece up", CL.holding(pg) is not None and CL.holding(pg)["ids"] == [rs[27]["id"]])
CL.cancel(pg)
w.go("structpass"); settle()
check("out of Shred's menu: no handle, no line, no bar", getattr(pg, "_goes_handle", None) is None and not pg._goes_lines
      and not pg.hold_lbl.isVisibleTo(pg))

print(f"\n{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
