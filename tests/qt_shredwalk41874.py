"""4.187.4 (Shred walk 1, claude/stationkeeper-shred-one-menu-direction.md, "Walk 1"): SH1 Customer Objective in the
menu files the piece as an objective (it did nothing); SH2 the Goes with handle sits in the page's right margin, never
on a word of another piece; SH3 the page fits the window again when the window is made narrower or wider, unless he
zoomed. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox, QDialog
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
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
import excerpts as EX, effortrec as RR
from skqt import shredmenu as SM, comppass as CP, binsview as BV
pg = w.assign_page
v = pg.view


def settle():
    for _ in range(4):
        app.processEvents(); time.sleep(0.03)


def rows():
    return [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


w.go("assign"); settle()
rs = rows()

# ------------------------------------------------------------------ SH1: Customer Objective files the piece
pg.select(rs[4]["id"]); settle(); SM.refresh(pg); settle()
seen = []
real = BV.BinDialog.exec
BV.BinDialog.exec = lambda self: (seen.append(self.bin.currentData()), QDialog.Accepted)[1]
try:
    SM.pick(pg, "objective"); settle()
finally:
    BV.BinDialog.exec = real
objs = EX.excerpts(RR.Record(w.ws.root), "objective")
check("SH1: Customer Objective in the menu asks with the objective form", seen == ["objective"], seen)
check("SH1: ... and the piece is filed as an objective, with its words", len(objs) == 1
      and EX.text_of(objs[0]).strip()[:20] == rs[4]["text"].strip()[:20], objs)
check("SH1: the status says where it went", "objective" in w.statusBar().currentMessage().lower()
      or "Objective" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
pg.select(rs[5]["id"]); settle()
got = CP.capture(pg, "objective", {"bin": "objective", "value": "", "note": "", "sections": []}); settle()
check("SH1: the capture with an answer (no form) files it too", got and len(EX.excerpts(RR.Record(w.ws.root), "objective")) == 2, got)

# ------------------------------------------------------------------ SH2: the handle is never on another piece's words
bad = []
for it in rs:
    if it["id"] not in v.boxes:
        continue
    pg.select(it["id"]); app.processEvents(); SM.refresh(pg); app.processEvents()
    h = getattr(pg, "_goes_handle", None)
    if h is None:
        continue
    hr = h.sceneBoundingRect()
    for sid, ws in v.words.items():
        if sid != it["id"] and any(r.intersects(hr) for r in ws):
            bad.append((it["id"], sid)); break
check("SH2: the Goes with handle covers no word of another piece, for any piece", not bad, bad[:5])
pg.select(rs[3]["id"]); settle(); SM.refresh(pg); settle()
h = pg._goes_handle
br = v.boxes[rs[3]["id"]].sceneBoundingRect()
check("SH2: ... it sits on the line where the piece starts, right of the text", h.sceneBoundingRect().left() >= br.right()
      and br.top() - 2 <= h.c.y() <= br.top() + 14, (h.c, br))

# ------------------------------------------------------------------ SH3: the page fits the window again
def fits():
    r = v.scene().itemsBoundingRect()
    return v.mapFromScene(r.topRight()).x() <= v.viewport().width() + 1 and v.horizontalScrollBar().maximum() <= 1


v.fit(); settle()
check("SH3: at the start the page fits the window", fits())
w.resize(1100, 950); settle(); settle()
check("SH3: a narrower window shrinks the page: no part of it is cut off", fits(),
      (v.horizontalScrollBar().maximum(), v.viewport().width()))
w.resize(1500, 950); settle(); settle()
check("SH3: a wider window grows it again", fits() and v.mapFromScene(v.scene().itemsBoundingRect().topRight()).x()
      > v.viewport().width() - 60, v.zoom)
z = v.zoom
from PySide6.QtGui import QWheelEvent
from PySide6.QtCore import QPointF, QPoint, Qt
ev = QWheelEvent(QPointF(50, 50), QPointF(50, 50), QPoint(0, 0), QPoint(0, 120), Qt.NoButton, Qt.ControlModifier,
                 Qt.NoScrollPhase, False)
v.wheelEvent(ev); settle()
z2 = v.zoom
w.resize(1200, 950); settle(); settle()
check("SH3: once he zooms, a resize keeps his zoom", abs(v.zoom - z2) < 1e-6 and z2 != z, (z, z2, v.zoom))
v.fit(); settle()
w.resize(1300, 950); settle(); settle()
check("SH3: Fit width puts it back to fitting the window", fits())

print(f"\n{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
