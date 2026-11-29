"""4.90.0 (S7) on the screen: the reader's heading lines are boxes of their own on the Shred page. In the three passes a
click on one asks on the bar as H does (Enter marks it, Esc cancels), a marked one offers Take the heading off, and the
lines the app suggests are dashed; the Customer Doc Structure pane says how many are suggested and Accept the N
suggested marks them all in one Undo step. Outside the passes nothing is suggested and a click does nothing.
Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import compliance as C, effort as E
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
import hangguard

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
import custstruct as CS
from skqt import headlines as HL, shredselbar as SSB
pg = w.assign_page
M = pg.R.M
SHOT = os.environ.get("SK_SHOT_DIR")


def status():
    return w.statusBar().currentMessage()


def ats():
    return sorted(pg.head_boxes, key=CS._pos)


def bar():
    SSB.refresh(pg); app.processEvents()
    return pg.sel_bar


def labels():
    return [r["label"] for r in CS.tree(M, pg.file)]


if pg.file != "Section_L_print.pdf":
    pg.open_file("Section_L_print.pdf"); app.processEvents()
check("on Requirements: the heading lines are boxes, none suggested, none to click", len(pg.head_boxes) == 10
      and all(b.state == "" and not b.toolTip() for b in pg.head_boxes.values()) and HL.pick(pg, ats()[1]) is None, len(pg.head_boxes))
w.go("comppass"); app.processEvents()
sug = HL.suggestions(pg)
check("in a pass: every numbered heading line is suggested, dashed", len(sug) == 10 and all(b.state == "sug" and b.pen().style() == Qt.DashLine for b in pg.head_boxes.values()),
      [(b.text, b.state) for b in pg.head_boxes.values()])
check("... the status line says so once", status().startswith("10 headings suggested in this document"), status())
OUTLINE = [C.outline_label(o) for o in M.outline]
check("... nothing is kept for a suggestion", CS.heads(M) == {})
a1 = ats()[1]                                                           # "L.1 General Instructions"
p0 = pg.view.mapFromScene(pg.head_boxes[a1].sceneBoundingRect().center())
QTest.mouseClick(pg.view.viewport(), Qt.LeftButton, Qt.NoModifier, p0); app.processEvents()
f = pg.sel_bar
check("a click on a heading line: the bar asks, as H does for a piece", f is not None and f.isVisible() and f.head_edit is not None
      and f.head_edit.text() == "L.1: General Instructions" and f.head_level.currentText() == "Section" and f.head_ok.text() == "Mark it  Enter"
      and not pg.selected(), (f, pg.selected()))
check("... the bar sits in the margin, level with the line", f.geometry().left() >= pg.view.viewport().geometry().right() and
      abs(f.geometry().top() - (pg.view.viewport().geometry().top() + HL.pick_top(pg))) < 60, f.geometry())
if SHOT:
    w.grab().save(os.path.join(SHOT, "s7_heading_line_asked.png"))
QTest.keyClick(f.head_edit, Qt.Key_Escape); app.processEvents()
check("Esc cancels: nothing marked, the bar is gone", CS.heads(M) == {} and pg.sel_bar is None and HL.picked(pg) is None)
HL.pick(pg, a1); app.processEvents()
QTest.keyClick(pg.sel_bar.head_edit, Qt.Key_Return); app.processEvents()
k1 = CS.line_key(pg.file, a1)
check("Enter marks the heading line (open item 47 i)", k1 in CS.heads(M) and labels() == ["L.1 General Instructions"] and pg.head_boxes[a1].state == "mark", labels())
check("... the status line says how many pieces now say so", status().startswith("Customer heading: L.1 General Instructions.") and "under it now say so" in status(), status())
rows = pg.R.rows_of(pg.file)
check("... the pieces under it take its reference", CS.ref_of(M, rows[0]) == "L.1")
check("... nine are still suggested", len(HL.suggestions(pg)) == 9 and sum(1 for b in pg.head_boxes.values() if b.state == "sug") == 9)
HL.pick(pg, a1); app.processEvents()
f = pg.sel_bar
check("a marked line picked: its label and Take the heading off", f is not None and f.head_off is not None and f.under.text() == "Customer heading: L.1 General Instructions" and f.head_edit is None)
f.head_off.click(); app.processEvents()
check("Take the heading off: it is suggested again", k1 not in CS.heads(M) and pg.head_boxes[a1].state == "sug" and "no longer a customer heading" in status(), status())
pg.do_undo(); app.processEvents()
check("Undo puts it back", k1 in CS.heads(M) and pg.head_boxes[a1].state == "mark")
pg.select(rows[1]["id"]); app.processEvents()
HL.pick(pg, ats()[2]); app.processEvents()
check("picking a line puts the selection down", not pg.selected() and HL.picked(pg) == {"at": ats()[2]})
pg.select(rows[1]["id"]); app.processEvents(); f = bar()
check("selecting a piece puts the line down; the piece's bar is back", HL.picked(pg) is None and f is not None and getattr(f, "head", None) is not None and f.head.text() == "Customer heading  H")

# ---- the pane: how many are suggested, and Accept
pg.cds_btn.click(); app.processEvents()
check("the pane says how many are marked and how many more are suggested", pg.cds_state.text() == "This document: 1 heading marked, 9 more suggested", pg.cds_state.text())
check("... with one button, Accept the 9 suggested", pg.cds_accept.isVisibleTo(pg) and pg.cds_accept.text() == "Accept the 9 suggested")
if SHOT:
    w.grab().save(os.path.join(SHOT, "s7_suggested_and_the_pane.png"))
pg.cds_accept.click(); app.processEvents()
check("Accept: all ten are marked, nested by level", len(labels()) == 10 and labels()[0].startswith("Section L") and labels()[4:6] == ["L.3.1 Technical Approach", "L.3.2 Technical Risk"]
      and [CS.heads(M)[CS.line_key(pg.file, a)]["level"] for a in ats()[3:6]] == [1, 2, 2], labels())
check("... the status line says how many, and that Ctrl+Z undoes it", status().startswith("9 suggested headings marked. References changed:") and "Ctrl+Z" in status(), status())
check("... nothing is left to suggest: the button goes", not pg.cds_accept.isVisibleTo(pg) and pg.cds_state.text() == "This document: 10 headings marked", pg.cds_state.text())
check("... the tree shows them, a subhead under its heading", pg.cds_tree.topLevelItemCount() == 6 and pg.cds_tree.topLevelItem(3).childCount() == 2,
      [pg.cds_tree.topLevelItem(i).text(0) for i in range(pg.cds_tree.topLevelItemCount())])
last = [it for it in rows if it.get("section") == "L.4.2"]
check("... each piece says the heading it is under", bool(last) and CS.ref_of(M, last[0]) == "L.4.2" and CS.ref_of(M, rows[0]) == "L.1", last[:1])
if SHOT:
    w.grab().save(os.path.join(SHOT, "s7_accepted.png"))
item = pg.cds_tree.topLevelItem(3).child(1)
pg.cds_tree.itemClicked.emit(item, 0); app.processEvents()
check("a click on a heading line in the tree goes to it on the page", HL.picked(pg) == {"at": ats()[5]} and pg.sel_bar is not None and pg.sel_bar.head_off is not None, HL.picked(pg))
pg.do_undo(); app.processEvents()
check("one Undo takes all nine back", labels() == ["L.1 General Instructions"] and len(HL.suggestions(pg)) == 9, labels())
check("our outline never changed", [C.outline_label(o) for o in M.outline] == OUTLINE)

# ---- another document: a piece that is itself a heading line, and lines that are not suggested
pg.open_file("SOW.pdf"); app.processEvents()
sug = HL.suggestions(pg)
check("the SOW: numbered lines and the pieces that are heading lines are suggested; table rows are not",
      [s["num"] or s["title"] for s in sug] == ["STATEMENT OF WORK", "1", "2", "2.1", "2.2", "2.3", "3", "4"] and not any("A001" in s["title"] for s in sug), sug)
check("... a suggested piece gets a faint outline of its own", len(pg._head_marks) == sum(1 for s in sug if s["id"]) >= 1, len(pg._head_marks))
n = HL.accept_all(pg); app.processEvents()
check("Accept there marks lines and pieces alike", n == len(sug) and len(CS.tree(M, "SOW.pdf")) == len(sug) and not pg._head_marks
      and any(not CS.is_line(r["id"]) for r in CS.tree(M, "SOW.pdf")), CS.tree(M, "SOW.pdf"))
w.go("delivpass"); app.processEvents()
check("the Deliverables pass shows the marked lines too", any(b.state == "mark" for b in pg.head_boxes.values()))
w.go("assign"); app.processEvents()
check("out of the passes: a click on a heading line does nothing", HL.pick(pg, ats()[0]) is None and HL.picked(pg) is None)
M.save(); M2 = C.Matrix(M.path, "Kestrel") if hasattr(M, "path") else None
if M2 is not None:
    M2.load()
    check("saved and opened again: the marked lines are there", CS.heads(M2) == CS.heads(M))
w.close()
print(f"QT HEADLINES 4900 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
