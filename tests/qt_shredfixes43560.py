"""4.356.0, offscreen: small faults of Shred from the pressure test. A double click on Take the suggestion takes one piece
(E13); How to Submit is counted under "Marked in this document" and a Key Date shows in the margin (E25); the undo and the
status say the button's own words (D58 8); the goes-with question closes once taken (D58 1) and fits the panel (E30). Fictional."""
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


import suggestrules as SG
import excerpts as EX
CP = __import__("skqt.comppass", fromlist=["x"])
w.go("assign"); settle()


def give(it, text, **k):
    it["text"] = text
    it.update(dict(dict(type="Instruction", actor="Offeror", strength="Mandatory", modal="shall", suggest="Keep"), **k))
    pg.sg = dict(pg.sg or {}); pg.sg[it["id"]] = dict(SG.suggest(pg.R.M, it), state="shown")


pool = [it for it in rows() if not it.get("decision") and not CM.kinds_of(it)]
one, two, three = pool[:3]
for x, t in ((one, "The Offeror shall describe its approach to the Kestrel relay."), (two, "The Offeror shall describe its test plan."),
             (three, "The Offeror shall describe its staffing.")):
    give(x, t)
pg.select(one["id"]); settle(); f = bar()
f.take.click(); app.processEvents()
f2 = pg.sel_bar
if getattr(f2, "take", None) is not None:
    f2.take.click()
settle()
check("a double click takes one piece", bool(CM.kinds_of(item(one["id"]))) and not CM.kinds_of(item(two["id"])), (CM.kinds_of(item(one["id"])), CM.kinds_of(item(two["id"]))))
t = pg.R.undo_label() if hasattr(pg.R, "undo_label") else ""
time.sleep(app.doubleClickInterval() / 1000 + 0.1)
pg.select(two["id"]); settle(); f = bar(); f.take.click(); settle()
check("a press after that takes the next", bool(CM.kinds_of(item(two["id"]))), CM.kinds_of(item(two["id"])))

# D58 (8): the button's words
time.sleep(0.6)
pg.select(three["id"]); settle(); bar()
said = []
old = pg.host.status
pg.host.status = lambda s, *a, **k: (said.append(s), old(s, *a, **k))
SM.pick(pg, "instruction"); settle()
lab = pg.R.undo_label() or ""
check("the undo says Response Instruction, as the button does", "Response Instruction" in lab and "Content Instruction" not in lab, lab)
check("... and so does the line under the page", not any("Content Instruction" in s for s in said), said)

# E25: counted, and shown in the margin
sub = [it for it in rows() if not it.get("decision") and not CM.kinds_of(it)][0]
give(sub, "No single file shall exceed 25 MB."); pg.select(sub["id"]); settle(); time.sleep(0.6); bar(); CP.enter(pg); settle()
n = SM.counts(pg)
check("How to Submit is counted", n.get("submit") == 1 and "How to Submit" in SM.count_line(n), (n, SM.count_line(n)))
due = [it for it in rows() if not it.get("decision") and not CM.kinds_of(it) and not pg.marks.get(it["id"])][0]
KM.setup(pg.R.M).setdefault(KM.DATES, {})[due["id"]] = {"kind": "Orals", "name": "Orals", "date": "2027-03-01"}
pg.restyle() if hasattr(pg, "restyle") else pg.refresh_styles(); settle()
labels = [l.text() for l in pg.labels if hasattr(l, "text")]
check("a Key Date shows in the margin", any("DATE" in x for x in labels), labels[:12])
check("... and in the captures' color", pg.view.boxes[due["id"]].mark is True)

# the goes-with question
crit = [it for it in rows() if not it.get("decision") and not CM.kinds_of(it) and it["id"] not in (due["id"], sub["id"])][-1]
crit["text"] = "The Government will evaluate the approach."
pg.select(crit["id"]); settle(); bar(); SM.pick(pg, "evaluation"); settle()
f = pg.sel_bar
check("an M is offered the instruction above", getattr(f, "goes_take", None) is not None)
if getattr(f, "goes_take", None) is not None:
    wide = max([f.goes_take.minimumSizeHint().width()] + [b.minimumSizeHint().width() for b in f.goes_other])
    check("the question fits the menu's width", f.minimumSizeHint().width() <= SM.WIDTH, (f.minimumSizeHint().width(), wide))
    f.goes_take.click(); settle()
    check("taken, the question closes", getattr(pg.sel_bar, "goes_take", None) is None and not getattr(pg, "_goes_ask", None), getattr(pg, "_goes_ask", None))

print("qt_shredfixes43560:", "OK" if all(checks) else "FAILED", f"({sum(checks)}/{len(checks)})")
from hangguard import end
end(0 if all(checks) else 1)
