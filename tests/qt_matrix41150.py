"""4.115.0 offscreen (M1 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT):
Matrix is one page with no tabs. A switch over the grid (By section, By requirement, Crosswalk); a count line above it
whose counts are filters (not assigned, sections with nothing, not yet addressed); a row's Section cell assigns it;
Take the suggestions; Also in this section... and Take out on the row; Place and Coverage are off the page; the main
button is Export to Excel. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import assignlinks as AL, effort as E, workspace as W, setupdoc as SD
from PySide6.QtWidgets import QApplication, QMessageBox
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
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk\n1.3 Schedule")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
check("Matrix has no tabs", "matrix" not in MW.TABS and MW.members("matrix") == ["matrix"])
check("Assign and Check are not pages of their own", "assignto" not in w.pages and "linkcheck" not in w.pages)
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
mp = w.matrix_page
w.rail_go("matrix"); app.processEvents()
check("the Matrix tab opens the matrix itself, under Shred (MP1)", w.stack.currentWidget() is mp and w.page_title.text() == "Matrix"
      and w._tab_keys == ["assign", "matrix", "outline", "setups"] and w.page_tabs.currentIndex() == 1, w._tab_keys)
check("the switch: By Section, By Requirement, Crosswalk, Coverage", [b.text() for b in mp.layout_btns.values()] == ["By Section", "By Requirement", "Crosswalk", "Coverage"])
check("the main button is Export to Excel...", mp.bar.main is not None and mp.bar.main.text() == "Export to Excel...")
check("Place, Coverage and the crosswalk are not under More", all(mp.bar.action(t) is None for t in
      ("Place on the customer's page...", "How much of the customer's files was shredded...", "The L/M crosswalk...")))
kept = [it for it in M.items if it.get("suggest") != "Drop"][:10]
for it in kept:
    it["decision"] = "Keep"
labs = SD.labels(M)
w.go("matrix"); app.processEvents()
n = mp.show_counts()
check("the count line: not assigned, sections with nothing, not yet addressed", mp.counts.isVisibleTo(w) and n["unplaced"] == 10 and n["open"] == 0
      and n["empty"] >= 1 and "10 not assigned" in mp.counts.text() and "not yet addressed" in mp.counts.text(), (n, mp.counts.text()))
k = mp.filter("unplaced"); app.processEvents()
check("a count is a filter: the not assigned rows, By requirement", k == 10 and mp.layout_btns["sentences"].isChecked()
      and mp.grids.currentWidget() is mp.grid and mp.grid.table.rowCount() == 10 and "Show all" in mp.counts.text())
g = mp.grid
check("Assign is the grid: w.assignto_page is it", w.assignto_page is g)
check("the grid's bar: Take the suggestions, Also in this section..., Take out, Importance... (no Assign to section)",
      [b.text() for b in g.bar.visible_commands()][:4] == ["Take the suggestions", "Also in this section...", "Take out", "Importance..."],
      [b.text() for b in g.bar.visible_commands()])
check("no outline list beside the grid", not hasattr(g, "tree"))
from PySide6.QtCore import Qt
check("the Section cell, and only it, can be changed", bool(g.table.item(0, 2).flags() & Qt.ItemIsEditable) and not (g.table.item(0, 1).flags() & Qt.ItemIsEditable))
editor = g.table.itemDelegateForColumn(2).createEditor(g.table.viewport(), None, g.table.model().index(0, 2))
check("the Section cell lists (not assigned) and every section", [editor.itemText(i) for i in range(editor.count())] == ["(not assigned)"] + labs)
editor.deleteLater()
first = g.data[0]["id"]
r = g.set_section(0, labs[1]); app.processEvents()
check("a section picked in the cell assigns the row; it leaves Not assigned; the counts follow",
      r == 1 and SD.by_id(M)[first]["map"] == labs[1] and g.table.rowCount() == 9 and "9 not assigned" in mp.counts.text() and M.pending, mp.counts.text())
mp.filter("all"); app.processEvents()
row = next(i for i, d in enumerate(g.data) if d["id"] == first)
check("Show all: every row, the Section cell shows where it is", g.table.rowCount() == 10 and g.table.item(row, 2).text() == labs[1])
g.table.selectRow(row); app.processEvents()
check("Also in this section... adds a second section", g.also(labs[2]) == 1 and SD.item_sections(M, SD.by_id(M)[first]) == [labs[1], labs[2]])
row = next(i for i, d in enumerate(g.data) if d["id"] == first)
g.table.selectRow(row); app.processEvents()
check("Take out takes the row out of every section", g.take_out() == 2 and SD.item_sections(M, SD.by_id(M)[first]) == [])
row = next(i for i, d in enumerate(g.data) if d["id"] == first)
g.set_section(row, labs[1]); row = next(i for i, d in enumerate(g.data) if d["id"] == first)
check("(not assigned) in the cell takes it out", g.set_section(row, "") == 1 and SD.item_sections(M, SD.by_id(M)[first]) == [])
menu = [a.text() for a in g.row_menu().actions() if a.text()]
check("the row's right-click: Put in a Section, Also in This Section, Take Out, and the marks", menu[:3] == ["Put in a Section...", "Also in This Section...", "Take Out"]
      and "Mark Addressed" in menu, menu)
want = sum(1 for d in AL.rows(M, "unplaced") if d["suggested"])
check("Take the suggestions places every row that has one", g.take_suggestions() == want)
AL.assign(M, [kept[0]["id"]], labs[1])
mp.show_counts(); k = mp.filter("open"); app.processEvents()
check("not yet addressed: the assigned rows not marked Addressed", k == len([d for d in AL.rows(M, "all") if d["sections"] and d["mark"] != AL.DONE])
      and k >= 1 and all(d["sections"] for d in g.data))
g.table.selectRow(0); g.mark(AL.DONE); app.processEvents()
check("... a row marked Addressed leaves it", g.table.rowCount() == k - 1)
k = mp.filter("empty"); app.processEvents()
check("sections with nothing: By section, only those sections", mp.layout_btns["outline"].isChecked() and mp.grids.currentIndex() == 0
      and k == len(AL.gaps(M)["empty"]) and 0 < mp.model.rowCount() <= k + 1, (k, mp.model.rowCount()))
mp.switch("outline"); app.processEvents()
check("the switch puts the filter down", mp.only is None and "Show all" not in mp.counts.text())
mp.switch("lm"); app.processEvents()
check("Crosswalk: the crosswalk on the page, under the same switch", mp.grids.currentWidget() is mp.lm and mp.layout_btns["lm"].isChecked()
      and w.stack.currentWidget() is mp and mp.lm.table.rowCount() >= 0)
w.go("linkcheck"); app.processEvents()
check("an old way to Check opens Matrix, By requirement, on what is not assigned", w.stack.currentWidget() is mp and mp.grids.currentWidget() is g
      and g.show_box.currentData() == "unplaced")
w.go("evalcrit"); app.processEvents()
check("Evaluation Criteria (Shred) opens Matrix, By requirement", w.stack.currentWidget() is mp and mp.grids.currentWidget() is g)
w.rail_go("matrix"); app.processEvents()
check("the menu entry lights while on the matrix", w.step_btns["assign"].isChecked())
w.close()
print(f"QT MATRIX 41150 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
