"""3.85.0 offscreen: Review and place. A line joins the selected sentence to its home in our structure (dotted while
suggested, solid once placed) and the structure scrolls to it; the home is suggested with the reason (a section with
the heading's title); Enter accepts what it is and where it goes; after a placement the offer sends the rest of the
customer heading (Map and place N, Map only, Just this one); Map this heading to the target on the sentence's menu;
what is left (not decided, not placed, headings answered) selects them; Lines for headings; the cross-reference table.
Fictional content (the Kestrel set)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SHRED_CLASSIC"] = "1"           # 4.5.0: tests the machinery under the focused Shred screen
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, workspace as W, homesuggest as HS
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws0 = W.Workspace(W.data_dir_for(LIST), "Kestrel")
ws0.set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Management Approach\n1.3 Past Performance")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf",)]
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
check("the matrix is read", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
mp, g = w.matrix_page, w.matrix_page.grid
M = w.review.M
for it in M.items:
    if it.get("type") != "Heading" and it.get("suggest") != "Drop":
        it["decision"] = "Keep"
w.go("place"); app.processEvents()                 # 4.363.0: placing is Matrix, By Requirement
at = lambda iid: next(i for i, x in enumerate(g.data) if x["id"] == iid)
acts = lambda: {a.text().replace("&", ""): a for a in g.row_menu().actions() if a.text()}
tech = next(it for it in M.items if it.get("section") == "L.3.1" and it.get("type") != "Heading" and "technical approach" in it["text"].lower())
row = g.data[at(tech["id"])]
check("the home is suggested with the reason", row["suggested"] == "1.1 Technical Approach" and "matches" in row["why"], row)
g.table.setFocus(); g.table.selectRow(at(tech["id"])); app.processEvents()
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
QTest.keyClick(g.table, Qt.Key_Return); app.processEvents()
check("Enter takes the suggested home", tech["map"] == "1.1 Technical Approach")
mp.filter("all"); app.processEvents()
g.table.selectRow(at(tech["id"])); app.processEvents()
rest = next((a for t, a in acts().items() if t.startswith("Send the Rest of L.3.1")), None)
ids = [x["id"] for x in M.items if x.get("section") == "L.3.1" and x.get("type") != "Heading" and x.get("decision") == "Keep" and not x.get("map")]
check("the offer: the rest of L.3.1 to the same section", rest is not None and ids, list(acts()))
rest.trigger(); app.processEvents()
check("... the heading is mapped and the rest placed", all(w.review.item(i)["map"] == "1.1 Technical Approach" for i in ids)
      and HS._S(M)["rfp_map"]["L.3.1"] == "1.1 Technical Approach")
g.table.selectRow(at(tech["id"])); app.processEvents()
check("the offer goes once taken", not any(t.startswith("Send the Rest of") for t in acts()))
out = mp.export_crossref(os.path.join(tmp, "xref.xlsx"))
from openpyxl import load_workbook
rows = [tuple(c.value for c in r) for r in load_workbook(out).active.iter_rows()]
check("the cross-reference table names where each heading is answered", rows[0] == ("Customer heading", "Title", "Where we answer it")
      and any(r[0] == "L.3.1" and "1.1 Technical Approach" in r[2] for r in rows), rows[:4])

print(f"QT PLACE 385 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
