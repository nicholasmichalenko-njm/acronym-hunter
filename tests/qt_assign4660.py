"""4.66.0 offscreen (4.115.0: the Matrix page, By requirement): Matrix opens on Assign. The pieces kept in Shred beside the outline; Assign to section, Also in
this section, Take out, Take the suggestions; Place on the customer's page under More. Fictional (Kestrel)."""
# 4.115.0 (M1): checks rewritten at Nicholas's card answer of 2026-12-05, "Rewrite them (Recommended)": Matrix has no tabs;
# Assign is the Matrix page's By requirement grid, a row's Section cell assigns it; Place is off the page.
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": Customer's acronyms is a Drafts tab.
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import assignlinks as AL, effort as E, workspace as W, setupdoc as SD
from PySide6.QtCore import QItemSelectionModel
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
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
check("Matrix has no tabs (4.115.0)", "matrix" not in MW.TABS)
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
pg = w.assignto_page
w.go("assignto"); app.processEvents()
check("Assign opens the matrix, By requirement", w.stack.currentWidget() is w.matrix_page and w.matrix_page.grids.currentWidget() is pg
      and w.step_btns["assign"].isChecked() and w.page_title.text() == "Matrix" and w.page_tabs.tabText(w.page_tabs.currentIndex()) == "Matrix", w._tab_keys)   # MP1: Shred's Matrix tab
check("with nothing kept in Shred: one sentence and Open Shred, no bar", pg.none.isVisibleTo(w) and not pg.bar.isVisibleTo(w) and not pg.body.isVisibleTo(w)
      and [b.text() for b in pg.none.findChildren(QPushButton) if b.isVisibleTo(w)] == ["Open Shred"])
kept = [it for it in M.items if it.get("suggest") != "Drop"][:10]
for it in kept:
    it["decision"] = "Keep"
labs = SD.labels(M)
w.go("linkcheck"); app.processEvents()
check("the kept pieces are listed, none assigned", pg.body.isVisibleTo(w) and pg.table.rowCount() == 10 and pg.said.text().startswith("10 of 10 not assigned."), pg.said.text())
check("the bar: four commands (no Assign to section: the Section cell assigns); nothing to take out until rows are picked",
      len(pg.bar.commands) == 4 and not pg.b_out.isEnabled())
pg.table.selectRow(0); pg.table.selectionModel().select(pg.table.model().index(1, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
app.processEvents()
ids = pg.picked()
check("two pieces picked", len(ids) == 2)
n = pg.assign(labs[1])
check("Assign links them; they leave Not assigned", n == 2 and all(SD.by_id(M)[i]["map"] == labs[1] for i in ids)
      and pg.table.rowCount() == 8 and pg.said.text().startswith("8 of 10 not assigned.") and M.pending, pg.said.text())
pg.show_only(labs[1]); app.processEvents()
check("a section's rows show the two", pg.table.rowCount() == 2 and {d["id"] for d in pg.data} == set(ids))
pg.show_only(labs[2]); app.processEvents()
check("... and another section's, none", pg.table.rowCount() == 0)
pg.show_only("all"); app.processEvents()
row = next(i for i, d in enumerate(pg.data) if d["id"] == ids[0])
pg.table.selectRow(row); app.processEvents()
check("Also in this section adds a second section", pg.also(labs[2]) == 1 and SD.item_sections(M, SD.by_id(M)[ids[0]]) == [labs[1], labs[2]]
      and pg.data[row]["sections"] == [labs[1], labs[2]], pg.data[row]["sections"])
pg.table.selectRow(row); app.processEvents()
check("Take out takes it out of every section", pg.take_out() == 2 and SD.item_sections(M, SD.by_id(M)[ids[0]]) == [])
pg.show_only("unplaced"); app.processEvents()
word = max(pg.data[-1]["text"].split(), key=len).lower().strip(".,;:()")
before = pg.table.rowCount()
pg.find.setText(word); app.processEvents()
check("Find narrows the list", 0 < pg.table.rowCount() <= before and all(word in d["text"].lower() for d in pg.data), (word, pg.table.rowCount()))
pg.find.setText(""); app.processEvents()
want = sum(1 for d in pg.data if d["suggested"])
got = pg.take_suggestions()
check("Take the suggestions places every piece that has one", got == want and (want == 0 or "placed in the section suggested" in w.statusBar().currentMessage()), (got, want))
check("Place on the customer's page is not on the page (4.115.0)", pg.bar.action("Place on the customer's page...") is None)
w.close()
print(f"QT ASSIGN 4660 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
