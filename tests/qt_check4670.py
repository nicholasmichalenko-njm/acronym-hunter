"""4.67.0 (4.115.0: the Matrix page's count line): Matrix > Check. What Assign has left as three lists (requirements not assigned, evaluation criteria not
assigned, sections that hold nothing); a row opens in Assign already picked; Coverage under More. Fictional (Kestrel)."""
# 4.115.0 (M1): checks rewritten at Nicholas's card answer of 2026-12-05, "Rewrite them (Recommended)": Check is the count
# line above the matrix; each count is a filter; Mark Addressed is on the row; Coverage is off the page.
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import assignlinks as AL, compliance as C, effort as E, workspace as W, setupdoc as SD
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# the lists themselves
def item(i, text, **kw):
    it = {"id": i, "text": text, "decision": "Keep", "suggest": "Keep", "file": "Kestrel_Section_L.pdf", "section": "L.4",
          "type": "Requirement", "map": "", "lead": "", "context_for": "", "where": "", "page": 1}
    it.update(kw)
    return it


d = tempfile.mkdtemp()
M0 = C.Matrix(os.path.join(d, "Kestrel_Matrix.xlsx"), "Kestrel")
M0.outline = C.parse_outline("Volume I Technical\n1 Approach\n1.1 Thermal Design\n1.2 Risk\n2 Management\n2.1 Team")
M0.items = [item("K-1", "The Offeror shall describe the thermal design."), item("K-2", "The Offeror shall name the risk owner."),
            item("K-3", "The Government will evaluate the approach.", type="Evaluation")]
g = AL.gaps(M0)
check("nothing assigned: every piece is left, and every section but the volume's own heading holds nothing",
      [r["id"] for r in g["requirements"]] == ["K-1", "K-2"] and [r["id"] for r in g["criteria"]] == ["K-3"]
      and g["empty"] == ["1 Approach", "1.1 Thermal Design", "1.2 Risk", "2 Management", "2.1 Team"] and AL.gap_count(M0) == 8, g["empty"])
AL.assign(M0, ["K-1"], "1.1 Thermal Design")
g = AL.gaps(M0)
check("a section holding something under it is not empty; its empty neighbor is", g["empty"] == ["1.2 Risk", "2 Management", "2.1 Team"]
      and [r["id"] for r in g["requirements"]] == ["K-2"], g["empty"])
AL.assign(M0, ["K-2"], "1.2 Risk"); AL.assign(M0, ["K-3"], "2 Management")
g = AL.gaps(M0)
check("a section with a piece of its own is not empty though the one under it is", g["empty"] == ["2.1 Team"] and not g["requirements"] and not g["criteria"], g)
AL.also(M0, ["K-3"], "2.1 Team")
check("4.68.0: all assigned, none Addressed: the three are still open", AL.gap_count(M0) == 3 and [r["id"] for r in AL.gaps(M0)["open"]] == ["K-1", "K-2", "K-3"])
check("Drafted is not Addressed", AL.set_mark(M0, ["K-1"], "Drafted") == 1 and len(AL.gaps(M0)["open"]) == 3 and AL.rows(M0, "all")[0]["mark"] == "Drafted")
check("Addressed leaves the list; setting it twice changes nothing", AL.set_mark(M0, ["K-1", "K-2", "K-3"], "Addressed") == 3 and AL.set_mark(M0, ["K-1"], "Addressed") == 0)
check("the mark is the piece's Compliance status", M0.items[0]["status"] == "Addressed")
check("nothing left", AL.gap_count(M0) == 0)
check("back to Not started", AL.set_mark(M0, ["K-2"], "") == 1 and M0.items[1]["status"] == "" and [r["id"] for r in AL.gaps(M0)["open"]] == ["K-2"])
M0.items[2]["status"] = "Compliant"
check("a status typed before that is not one of the three shows as it is and is not Addressed", AL.rows(M0, "all")[2]["mark"] == "Compliant" and len(AL.gaps(M0)["open"]) == 2)

# on the screen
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
check("Matrix has no tabs; Check is not a page (4.115.0)", "matrix" not in MW.TABS and "linkcheck" not in w.pages)
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
mp, ap = w.matrix_page, w.assignto_page
w.go("linkcheck"); app.processEvents()
check("with nothing kept: no count line", w.stack.currentWidget() is mp and w.step_btns["assign"].isChecked() and not mp.counts.isVisibleTo(w))
kept = [it for it in M.items if it.get("suggest") != "Drop"][:8]
for it in kept:
    it["decision"] = "Keep"
kept[3]["type"] = "Evaluation"
labs = SD.labels(M)
AL.assign(M, [kept[0]["id"]], labs[1])
w.go("matrix"); app.processEvents()
n = mp.show_counts()
check("the counts: not assigned (requirements and criteria), sections with nothing, not yet addressed",
      n == {"unplaced": 7, "empty": 1, "open": 1} and "7 not assigned" in mp.counts.text() and "1 section with nothing" in mp.counts.text(), n)
mp.filter("empty"); app.processEvents()
check("sections with nothing: that section's row, By section", mp.only == {labs[2]} and mp.grids.currentIndex() == 0)
mp.filter("unplaced"); app.processEvents()
check("not assigned: those rows, By requirement", mp.grids.currentWidget() is ap and ap.show_box.currentData() == "unplaced" and ap.table.rowCount() == 7)
check("... an evaluation criterion among them", kept[3]["id"] in [d["id"] for d in ap.data])
AL.assign(M, [it["id"] for it in kept], labs[1]); AL.also(M, [kept[0]["id"]], labs[2])
mp.show_counts(); mp.filter("open"); app.processEvents()
# 4.116.0 (M2): the Lead column after Section moves Status to the sixth column (rewritten at Nicholas's card answer of 2026-12-05).
check("4.68.0: all assigned: not yet addressed holds them, with the mark and the section", ap.table.rowCount() == 8
      and ap.table.horizontalHeaderItem(5).text() == "Status" and ap.table.item(0, 5).text() == "Not started", ap.table.rowCount())
ap.table.selectRow(0); app.processEvents()
first = ap.data[0]["id"]
check("Mark Addressed on the row; it leaves the list", ap.mark(AL.DONE) == 1 and ap.table.rowCount() == 7 and SD.by_id(M)[first]["status"] == "Addressed"
      and M.pending and "7 not yet addressed" in mp.counts.text(), mp.counts.text())
ap.table.selectRow(0); app.processEvents()
check("the marks: More and the right-click", ap.mark("Drafted") == 1 and [a.text() for a in ap.row_menu().actions() if a.text()][-3:] ==
      ["Mark Not started", "Mark Drafted", "Mark Addressed"] and ap.bar.action("Mark Addressed") is not None)
AL.set_mark(M, [it["id"] for it in kept], "Addressed")
n = mp.show_counts()
check("nothing left: every count is 0, none a link", n == {"unplaced": 0, "empty": 0, "open": 0} and "<a " not in mp.counts.text().replace('<a href="all">Show all</a>', ""))
check("Coverage is off the page (4.115.0)", mp.bar.action("How much of the customer's files was shredded...") is None)
w.go("prove"); app.processEvents()
check("... go('prove') opens Matrix on Coverage (4.363.0)", w.stack.currentWidget() is w.matrix_page and w.matrix_page.grids.currentWidget() is w.matrix_page.cov)
w.close()
print(f"QT CHECK 4670 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
