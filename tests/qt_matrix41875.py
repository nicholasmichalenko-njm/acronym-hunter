"""4.187.5 (Matrix walk 1, items 1, 4, 10 and 12; MX3, MX5, MX6) offscreen. MX3: Show all is on the count line only
when a filter is on (the matrix opened By section showed it with nothing filtered). MX5: what is done on Matrix's grid
(a Section cell, Also in this section, Take out, Take the suggestions, a mark, a section's Lead) is one Undo step each, and
Undo puts it back. MX6: switching By requirement and back to By section keeps the matrix's own design (its columns, their
headings); the other layout still starts from its own columns the first time. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import assignlinks as AL, effort as E, workspace as W, setupdoc as SD, matrixdesign as MD
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow
from skqt.matrixpage import BY_REQ

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk\n1.3 Schedule")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
mp = w.matrix_page; g = mp.grid
kept = [it for it in M.items if it.get("suggest") != "Drop"][:10]
for it in kept:
    it["decision"] = "Keep"
labs = SD.labels(M)
w.step_btns["matrix"].click(); app.processEvents()
mp.show_counts()
check("MX3 opened By section with no filter: no Show all", mp.layout_btns["outline"].isChecked() and "Show all" not in mp.counts.text(), mp.counts.text())
mp.filter("unplaced"); app.processEvents()
check("MX3 a filter on: Show all", "Show all" in mp.counts.text())
mp.filter("all"); app.processEvents()
check("MX3 Show all clicked: it goes", "Show all" not in mp.counts.text(), mp.counts.text())

# MX5: Undo on the grid
mp.switch(BY_REQ); app.processEvents()
first = g.data[0]["id"]
by = lambda: SD.by_id(M)
n0 = len(w.review.undo)
g.set_section(0, labs[1]); app.processEvents()
check("MX5 a Section cell set is a step Undo names", len(w.review.undo) == n0 + 1 and w.refresh_undo(), (len(w.review.undo), n0))
w.undo_here(); app.processEvents()
check("MX5 ... and Undo puts it back: not assigned again", by()[first].get("map", "") == "", by()[first].get("map"))
row = next(i for i, d in enumerate(g.data) if d["id"] == first)
g.set_section(row, labs[1]); app.processEvents()
row = next(i for i, d in enumerate(g.data) if d["id"] == first)
g.table.selectRow(row); app.processEvents()
g.take_out(); app.processEvents()
check("MX5 Take out taken out", SD.item_sections(M, by()[first]) == [])
w.undo_here(); app.processEvents()
check("MX5 Undo puts the section back", SD.item_sections(M, by()[first]) == [labs[1]], SD.item_sections(M, by()[first]))
n1 = len(w.review.undo)
check("MX5 nothing changed: no step", g.set_section(next(i for i, d in enumerate(g.data) if d["id"] == first), labs[1]) == 0 and len(w.review.undo) == n1,
      (len(w.review.undo), n1))
g.set_lead(labs[1], "Pat Lane"); app.processEvents()
w.undo_here(); app.processEvents()
from skqt import leadcell as LC
check("MX5 a section's Lead set: Undo takes it off", LC.lead_of(M, labs[1]) == "", LC.lead_of(M, labs[1]))

# MX6: the design kept over the switch
mp.switch("outline"); app.processEvents()
mp.cols.setCurrentRow(0); app.processEvents()
mp.heading.setText("Proposal section (ours)"); mp.rename(); app.processEvents()
heads = lambda: [c["heading"] for c in mp.d["columns"]]
check("MX6 the heading renamed", "Proposal section (ours)" in heads(), heads())
mp.switch(BY_REQ); app.processEvents()
check("MX6 By requirement the first time starts from its own columns", mp.d.get("layout") == BY_REQ and "Proposal section (ours)" not in heads())
mp.switch("outline"); app.processEvents()
check("MX6 back to By section: the matrix's own design, as it was", mp.d.get("layout") == "outline" and "Proposal section (ours)" in heads(), heads())
check("MX6 ... and it is the matrix's design (the export's)", "Proposal section (ours)" in [c["heading"] for c in MD.design_for(M)["columns"]])
w.close()
print(f"QT MATRIX 41875 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
