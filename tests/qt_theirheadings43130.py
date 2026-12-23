"""4.313.0 (UF-2, G5), offscreen: when no piece sets the structure it is decided on Outline: the customer's headings, all of
them or some, or our own. It was "Go to Shred", where nothing in the menu says how. Fictional (Kestrel)."""
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": Shred's row lost More, the shredded box and Fit width (his marks of 09:44 and 10:22).
import os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import compliance as C, effort as E, workspace as W, pdfmini, office_pdf as OP
import setupdoc as SD, setuptemplate as ST, shredtypes as ST2, structfrom as SF
OP.available = lambda: False
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QLineEdit, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
__import__("skqt.setuppreviewview", fromlist=["x"]).START = "sections"   # 4.64.0: this is a test of the sections view
from skqt import structdoors as SDR, reftext as RT
from skqt.matrixpage import MatrixPage
from skqt.setuppage import MakeDialog

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
SECL = os.path.join(tmp, "Section_L.pdf")
pdfmini.write(SECL, [["The Offeror shall describe its integrated master schedule.",
                      "Volume I holds the technical approach and Volume II holds the management approach.",
                      "The proposal shall be organized as follows: (1) Technical Approach; (2) Management Approach; (3) Past Performance."],
                     ["The Offeror shall describe its risk register.", "The Offeror shall describe its staffing plan."]], size=9)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=5):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
w.read_page.read([SECL], os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
check("extracted", wait(lambda: w.review is not None and not w.read_page.running() and w.review.M.items))
M = w.review.M
bp = w.setups_page.builder
for it in SF.pieces(M) + SF.suggested(M):
    ST2.set_types([it], []); it["decision"] = "Drop"
SD.setup_of(M)["outline_auto"] = True
M.headings = []
w.go("outline"); pump(); bp.refresh(); pump()
check("no headings of theirs: Go to Shred is the way, as before", bp.go_shred.isVisibleTo(w) and bp.go_shred.text() == "Go to Shred"
      and bp.go_shred.property("kind") == "primary" and not bp.use_heads.isVisibleTo(w))
M.headings = [{"num": n, "title": t, "file": "Section_L.pdf", "page": 1} for n, t in
              (("L.1", "Technical Approach"), ("L.2", "Management Approach"), ("L.3", "Past Performance"), ("L.4", "Site Visit"))]
bp.refresh(); pump()
check("their headings are offered here, the main button; Shred stays for a missed piece", bp.use_heads.isVisibleTo(w) and bp.use_heads.property("kind") == "primary"
      and bp.go_shred.isVisibleTo(w) and bp.go_shred.text() == "Mark a piece in Shred" and bp.go_shred.property("kind") == "ghost", bp.door1_say.text())
check("... beside building our own", bp.door2.isVisibleTo(w) and "build your own" in bp.door1_say.text())
dlg = SDR.their_headings(bp, run=False)
titles = [h["title"] for h in dlg.heads()]
check("every heading of theirs is listed and ticked", {"Technical Approach", "Management Approach", "Past Performance", "Site Visit"} <= set(titles), titles)
dlg.all_btn.click()
check("Untick all, to take a few", dlg.heads() == [] and dlg.all_btn.text() == "Tick all")
for r in range(dlg.t.rowCount()):
    if dlg.t.cellWidget(r, 1).text() in ("Technical Approach", "Past Performance"):
        dlg.t.item(r, dlg.USE).setCheckState(Qt.Checked)
ents = SDR.finish(bp, dlg.heads(), dlg.pieces); pump()
check("some of them: only the ticked are our structure", [o["title"] for o in M.outline] == ["Technical Approach", "Past Performance"], M.outline)
check("... required by the customer, and the question is answered", SD.setup_of(M).get("outline_from") == "prescribed"
      and [r["title"] for r in SD.setup_of(M)["required"]] == ["Technical Approach", "Past Performance"])
w.outline_page.refresh(); pump()
check("... the start card leaves", not bp.start_card.isVisibleTo(w) and not w.outline_page.started.isVisibleTo(w))

print(f"THEIR HEADINGS 43130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
