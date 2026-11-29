"""4.88.0 (S5): the Customer Doc Structure tree on the screen. In the three Shred passes a Customer Doc Structure button
on the row above the page opens the tree beside the page (closed each time Shred opens); each heading shows how many
pieces under it were captured from, and a click goes to it; rename, Level, Merge with the heading above and Take it off
are one Undo step each and say how many references changed. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import compliance as C, effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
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
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
from PySide6.QtCore import Qt
import compmark as CM, custstruct as CS
from skqt import custtree as CT
pg = w.assign_page
SHOT = os.environ.get("SK_SHOT_DIR")


def status():
    return w.statusBar().currentMessage()


def rows_tree():
    out = []

    def walk(item, depth):
        out.append((item.text(0), item.text(1), depth))
        for i in range(item.childCount()):
            walk(item.child(i), depth + 1)
    for i in range(pg.cds_tree.topLevelItemCount()):
        walk(pg.cds_tree.topLevelItem(i), 0)
    return out


def item_of(label):
    from PySide6.QtWidgets import QTreeWidgetItemIterator
    itr = QTreeWidgetItemIterator(pg.cds_tree)
    while itr.value():
        if itr.value().text(0) == label:
            return itr.value()
        itr += 1
    return None


w.go("comppass"); app.processEvents()
check("in a pass: the Customer Doc Structure button on the row above the page; the tree is closed", pg.cds_btn.isVisibleTo(pg)
      and pg.cds_btn.text() == "Customer Doc Structure" and not pg.cds_panel.isVisibleTo(pg) and not pg.cds_btn.isChecked())
pg.cds_btn.click(); app.processEvents()
check("the button opens the tree beside the page", pg.cds_panel.isVisibleTo(pg) and pg.cds_btn.isChecked() and pg.page_split.sizes()[-1] > 200
      or pg.cds_panel.width() > 200, pg.page_split.sizes())
check("... with no heading marked it says how to mark one", "press H" in pg.cds_state.text() and pg.cds_tree.topLevelItemCount() == 0, pg.cds_state.text())
M = pg.R.M
rows = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]
h1, a, h2, b, c, h3, d = rows[2], rows[3], rows[4], rows[5], rows[6], rows[7], rows[8]
CS.mark(M, h1, "L.3", "Proposal Content", 1); CS.mark(M, h2, "L.3.2", "Technical Approach", 2); CS.mark(M, h3, "L.3.3", "Management", 2)
pg.select(b["id"]); app.processEvents()
from PySide6.QtTest import QTest
QTest.keyClick(pg.view, Qt.Key_2); app.processEvents()            # b: a Response Instruction (L), captured
pg.select(c["id"]); app.processEvents(); QTest.keyClick(pg.view, Qt.Key_2); app.processEvents()
pg.select(d["id"]); app.processEvents(); QTest.keyClick(pg.view, Qt.Key_2); app.processEvents()
check("marked headings show nested by level, each with the pieces captured under it", rows_tree() ==
      [("L.3 Proposal Content", "0", 0), ("L.3.2 Technical Approach", "2", 1), ("L.3.3 Management", "1", 1)], rows_tree())
check("... the line above says how many", pg.cds_state.text().startswith("This document: 3 headings marked"), pg.cds_state.text())   # 4.90.0: and how many more are suggested
if SHOT:
    pg.select(h2["id"]); app.processEvents(); pg.cds_tree.setCurrentItem(item_of("L.3.2 Technical Approach")); app.processEvents()
    w.grab().save(os.path.join(SHOT, "s5_tree.png"))
pg.select(a["id"]); app.processEvents()
pg.cds_tree.itemClicked.emit(item_of("L.3.3 Management"), 0); app.processEvents()
check("a click on a heading goes to it on the page", [x["id"] for x in pg.selected()] == [h3["id"]])

it = item_of("L.3.2 Technical Approach")
it.setText(0, "L.3.4: Technical Approach"); app.processEvents()
check("a rename in place: the heading and the references under it follow", CS.heads(M)[h2["id"]]["num"] == "L.3.4" and CS.ref_of(M, b) == "L.3.4"
      and item_of("L.3.4 Technical Approach") is not None)
check("... the status line says how many references changed, and that Ctrl+Z undoes it", "References changed: 3 items" in status() and "Ctrl+Z" in status(), status())
pg.do_undo(); app.processEvents()
check("Undo puts it back, tree and references alike", CS.heads(M)[h2["id"]]["num"] == "L.3.2" and CS.ref_of(M, b) == "L.3.2"
      and item_of("L.3.2 Technical Approach") is not None, (CS.heads(M).get(h2["id"]), rows_tree()))

m = CT.menu(pg, item_of("L.3.3 Management"), run=False)
it = None
check("right-click a heading: Level, Rename, Merge with the heading above, Take it off", [x.text() for x in m.actions()] ==
      ["Level", "Rename", "Merge with the heading above", "Take it off"], [x.text() for x in m.actions()])
check("... Level has the three, the heading's own ticked", [(x.text(), x.isChecked()) for x in m.actions()[0].menu().actions()] ==
      [("Section", False), ("Heading", True), ("Subhead", False)])
m0 = CT.menu(pg, item_of("L.3 Proposal Content"), run=False)
check("... the first heading cannot be merged up", not m0.actions()[2].isEnabled())
m.actions()[0].menu().actions()[2].trigger(); app.processEvents()
check("Level > Subhead: it sits under the heading above it in the tree", rows_tree() ==
      [("L.3 Proposal Content", "0", 0), ("L.3.2 Technical Approach", "2", 1), ("L.3.3 Management", "1", 2)], rows_tree())
check("... a level changes no reference, and says so", "No reference changed" in status(), status())
CT.dropped(pg, h3["id"], h1["id"], "after"); app.processEvents()
check("a drag below the Section: it takes the Section's level, in the same place", CS.heads(M)[h3["id"]]["level"] == 1 and rows_tree()[-1] == ("L.3.3 Management", "1", 0), rows_tree())
CT.dropped(pg, h3["id"], h1["id"], "into"); app.processEvents()
check("... dragged onto it: one level under it", CS.heads(M)[h3["id"]]["level"] == 2)

nd = sum(1 for x in M.items if x.get("file") == pg.file and CS.above(M, x) is CS.heads(M)[h3["id"]])
CT.merge_up(pg, h3["id"]); app.processEvents()
check("Merge with the heading above: its pieces now sit under the one above", not CS.is_head(M, h3) and CS.ref_of(M, d) == "L.3.2"
      and rows_tree() == [("L.3 Proposal Content", "0", 0), ("L.3.2 Technical Approach", "3", 1)], rows_tree())
check("... References changed: every piece that was under it", nd > 1 and f"References changed: {nd} items" in status(), (nd, status()))
CT.take_off(pg, h2["id"]); app.processEvents()
check("Take it off: its pieces fall under the Section", not CS.is_head(M, h2) and CS.ref_of(M, b) == "L.3" and rows_tree() == [("L.3 Proposal Content", "3", 0)], rows_tree())
pg.do_undo(); app.processEvents(); pg.do_undo(); app.processEvents()
check("two Undos bring both back", CS.is_head(M, h2) and CS.is_head(M, h3) and len(rows_tree()) == 3, rows_tree())

w.go("delivpass"); app.processEvents()
check("moving to another pass, the tree stays open", pg.cds_panel.isVisibleTo(pg) and pg.cds_btn.isVisibleTo(pg))
pg.cds_btn.click(); app.processEvents()
check("the button closes it", not pg.cds_panel.isVisibleTo(pg))
pg.cds_btn.click(); app.processEvents()
w.go("assign"); app.processEvents()
check("out of the passes: no button and no tree; Requirements as it was", not pg.cds_btn.isVisibleTo(pg) and not pg.cds_panel.isVisibleTo(pg)
      and pg.page_side.isVisibleTo(pg))
w.go("comppass"); app.processEvents()
check("back in Shred: closed again, as each time Shred opens", not pg.cds_panel.isVisibleTo(pg) and pg.cds_btn.isVisibleTo(pg))
check("our outline never changed", all(CS.label(h) not in [C.outline_label(o) for o in M.outline] for h in CS.heads(M).values()))
w.close()
print(f"QT CUSTTREE 4880 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
