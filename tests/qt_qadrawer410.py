"""4.1.0 offscreen: the Q&A log as a drawer (claude/stationkeeper-shred-plan-4.1.md, step 6). 4.112.0 (SM1): the Q&A
button is gone from every page and the log is a tab of Documents again, Customer Q&A. A question for the customer asked
in Shred's menu is kept there with its citation, and Shred stays open; go("custqa") opens the tab. Fictional (an Osprey
Section L)."""
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": his mark of
# 2026-12-04 09:38 MT, "Remove from this and other pages", took the Q&A button away.
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import compliance as C
import effort as E, workspace as W, pdfmini
import shredtypes as ST
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Osprey"); os.makedirs(EDIR)
LINES = ["L.2 PROPOSAL SUBMISSION",
         "Proposals shall be submitted electronically no later than 2:00 p.m. Eastern Time on December 15, 2026.",
         "The Offeror shall describe its Integrated Master Schedule (IMS) approach.",
         "Text shall be no smaller than 12-point Times New Roman with 1-inch margins.",
         "The contractor shall deliver a monthly status report.",
         "The Government will evaluate the realism of the schedule.",
         "The Government intends to award a single contract."]
PDF = os.path.join(tmp, "Section_L.pdf"); pdfmini.write(PDF, [LINES], size=9)
LIST = os.path.join(EDIR, "Osprey_Effort_List.xlsx")
L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Osprey").set("outline_text", "Volume I Technical\n1.1 Technical Approach")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Osprey")
OUT = os.path.join(EDIR, "Osprey_Compliance_Matrix.xlsx")
w.read_page.read([PDF], OUT)
check("extracted", wait(lambda: w.review is not None and not w.read_page.running()))
from skqt.mainwin import TABS
import custqa as Q, effortrec as RR
from skqt import shredmenu as SM, qadrawer as QAD
check("Customer Q&A is a tab of the Overview (4.170.0, DH1)", "custqa" in [k for k, _t in TABS["home"]] and "library" not in TABS)
w.go("assign"); app.processEvents()
check("Shred has no Q&A button", getattr(w, "qa_btn", None) is None and getattr(w, "qa_drawer", None) is None)
M = w.review.M
pg = w.assign_page
it = next(x for x in M.items if "(IMS)" in x["text"])
pg.select(it["id"]); app.processEvents()
SM.pick(pg, "ask"); app.processEvents()
qid = SM.ask_take(pg, "customer", "Is a resource-loaded IMS required?"); app.processEvents()
q = Q.get(RR.Record(w.ws.root), qid)
check("a question for the customer asked in the menu is kept with its citation", q and q["sid"] == it["id"] and q["quote"] == it["text"], q)
check("... Shred stays open, and the status line says where it went", w.stack.currentWidget() is pg
      and "Overview > Customer Q&A" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
w.go("custqa"); app.processEvents()
check("go('custqa') opens Overview > Customer Q&A", w.stack.currentWidget() is w.custqa_page and w.custqa_page.table.rowCount() == 1)
w.go("home"); app.processEvents()
check("the older door opens the tab on the question", QAD.open_(w, qid) and w.stack.currentWidget() is w.custqa_page
      and [x["id"] for x in w.custqa_page.selected()] == [qid])
w.close()
print(f"QT QA DRAWER 410 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
