"""4.72.0: the Compliance pass on the screen. Shred's second tab; nothing beside the page but the bar: Work Requirement
(SOW), Response Instruction (L), Evaluation Criterion (M) on 1 to 3, In Matrix under with the suggested section, Not
needed, Ask a question, For the setup; a mark is a row of the matrix at once; Enter takes what is suggested and goes on.
Fictional (Kestrel).
4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": the marks are
made from the one menu (skqt/shredmenu); the tab row, the numbers, Not needed, For the setup, Pick another section,
Send to Outline and the document's state line are gone by his marks of that morning."""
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
M = w.review.M
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
import compmark as CM, shredtypes as ST, setupdoc as SDZ, assignlinks as ALZ
from skqt import comppass as CP, shredselbar as SSB
pg = w.assign_page


def bar():
    SSB.refresh(pg); app.processEvents()
    return pg.sel_bar


def fresh():
    global M, rows
    M = pg.R.M
    rows = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


SM = __import__("skqt.shredmenu", fromlist=["x"])
check("the passes' keys open the one page, lighting Shred's Shred tab (MP1: Shred has tabs)", all(MW.HEAD_OF[k] == "assign" and MW.SHOWN_AS[k] == "assign" for k in ("subpass", "comppass", "delivpass")))
M.outline[:] = C.parse_outline("Volume I Technical\n1 Technical Approach\n1.1 Thermal Design\n2 Management")
w.go("comppass"); app.processEvents()
check("the old tab's key opens the Shred page with its menu, titled Shred", w.stack.currentWidget() is pg and pg.focus == "comp" and SM.active(pg)
      and w.page_title.text() == "Shred")
check("nothing is beside the page but the menu: no piece pane, no outline tree, no This document is shredded, no state line",
      not pg.page_side.isVisibleTo(pg) and not pg.struct_panel.isVisibleTo(pg) and not pg.shred_check.isVisibleTo(pg)
      and not pg.comp_state.isVisibleTo(pg) and not pg.comp_none.isVisibleTo(pg))
fresh()
a = rows[6]
pg.select(a["id"]); app.processEvents(); f = bar()
check("a piece selected: the three kinds in the Requirements group, with no numbers; no type chips",
      f is not None and [f.options[k].text() for k in ("instruction", "evaluation", "requirement")] ==
      ["Response Instruction (L)", "Evaluation Criterion (M)", "Work Requirement"] and not hasattr(f, "chips"))
n0 = CM.count(M)
SM.pick(pg, "instruction"); app.processEvents(); fresh()
a = next(x for x in rows if x["id"] == a["id"])
check("Response Instruction (L): the piece is a requirement of the matrix at once, marked L", CM.kinds_of(a) == ["instruction"] and a["decision"] == "Keep"
      and a.get("lm") == "L" and CM.count(M) == n0 + 1, (CM.kinds_of(a), a.get("decision"), a.get("lm")))
check("... the count above the page follows at once", "1 Response Instruction (L)" in pg.mark_count.text(), pg.mark_count.text())
f = bar()
check("... the option is pressed", f.options["instruction"].isChecked())
import assignlinks as ALX
ALX.assign(M, [a["id"]], "1.1 Thermal Design"); app.processEvents(); fresh()
a = next(x for x in rows if x["id"] == a["id"])
check("a section given in Matrix > Assign: the menu's Goes to shows it (4.304.0, SF-2: his card answer of 2026-12-22 19:36 MT)", bar().sec is not None and bar().sec.currentData() == "1.1 Thermal Design")
check("... Matrix > Assign reads the same link", [r["sections"] for r in ALZ.rows(M, "all") if r["id"] == a["id"]] == [["1.1 Thermal Design"]])
SM.pick(pg, "instruction"); app.processEvents(); fresh()
a = next(x for x in rows if x["id"] == a["id"])
check("clicked again takes the kind off", CM.kinds_of(a) == [] and CM.count(M) == n0)
# Enter: the suggested kind, the suggested section, and on
c_ = next((x for x in rows if CP._suggested_kind(pg, x)), None)
check("the app suggests a kind for some piece here", c_ is not None)
if c_ is not None:
    pg.select(c_["id"]); app.processEvents(); f = bar()
    sug = CP._suggested_kind(pg, c_)
    want = CM.suggested_section(M, c_)
    check("the suggestion is labelled Suggested in words, with Take the suggestion", f.suggested is not None and f.suggested.text().startswith("Suggested: ")
          and f.take is not None, (sug, want))
    QTest.keyClick(pg.view, Qt.Key_Return); app.processEvents(); fresh()
    c2 = next(x for x in rows if x["id"] == c_["id"])
    check("Enter takes the kind (and the suggested section when there is one)", sug in CM.kinds_of(c2) and (not want or SDZ.item_sections(M, c2) == [want]),
          (CM.kinds_of(c2), SDZ.item_sections(M, c2)))
    sel = [x["id"] for x in pg.selected()]
    check("... and goes to the next piece not dealt with", sel and sel[0] != c_["id"] and sel[0] in [x["id"] for x in CM.open_rows(M, pg.file)], sel)
    pg.do_undo(); app.processEvents(); fresh()
# Customer Doc Heading
import custstruct as CS, structmark as SMZ
pg.open_file([fn for fn in pg.R.files() if "Section_L" in fn][0]); app.processEvents(); fresh()
check("a document picked does not bring back Mark shredded or Next document", not any(getattr(pg, n).isVisibleTo(pg) for n in ("done_btn", "next_btn", "shred_check") if getattr(pg, n, None) is not None))
h_ = next(x for x in rows if not CM.kinds_of(x) and not x.get("decision") and x["id"] not in CM.marks(M))
later_ = rows[rows.index(h_) + 1]
h_["text"] = "L.3.2 Technical Approach"
pg.select(h_["id"]); app.processEvents(); f = bar()
check("the menu has Customer Doc Heading in Structure", f.options["heading"].text() == "Customer Doc Heading")
n_out = len(M.outline)
SM.pick(pg, "heading"); app.processEvents(); f = bar()
check("Customer Doc Heading: the app proposes the number, title and level, under the option", f.head_edit is not None and f.head_edit.text() == "L.3.2: Technical Approach"
      and f.head_level.currentText() == "Heading" and f.head_ok.text() == "Mark it", f.head_edit and f.head_edit.text())
f.head_edit.setText("L.3.2: Technical Approach and Risk"); QTest.keyClick(f.head_edit, Qt.Key_Return); app.processEvents(); fresh()
h_ = next(x for x in rows if x["id"] == h_["id"]); later_ = next(x for x in rows if x["id"] == later_["id"])
check("Enter takes it as edited: a customer heading, never added to our outline", CS.heads(M).get(h_["id"]) == {"num": "L.3.2", "title": "Technical Approach and Risk", "level": 2}
      and len(M.outline) == n_out and h_["id"] not in SMZ.marks(M), CS.heads(M).get(h_["id"]))
f = bar()
check("... the menu says what it is, and the option is pressed", "Customer Doc Heading: L.3.2 Technical Approach and Risk" in f.marked.text()
      and f.options["heading"].isChecked(), f.marked.text())
pg.select(later_["id"]); app.processEvents(); f = bar()
check("the piece under it carries the heading's number as its reference", CS.ref_of(M, later_) == "L.3.2" and "L.3.2" in f.selected.text(), f.selected.text())
pg.select(h_["id"]); app.processEvents(); SM.pick(pg, "heading"); app.processEvents()
check("clicked again, the heading comes off: the piece under it falls back to what the reader found", h_["id"] not in CS.heads(M) and CS.ref_of(M, later_) == (later_.get("section") or ""))
check("the page has no margin for a bar: the menu is beside it", pg.view.viewportMargins().right() == 0, pg.view.viewportMargins().right())
w.go("structpass"); app.processEvents()
check("the marking on Outline is as it was: its tree, its own bar", pg.focus == "struct" and pg.struct_panel.isVisibleTo(pg) and not SM.active(pg))
w.go("assign"); app.processEvents()
check("Shred again: the one menu", pg.focus == "comp" and SM.active(pg) and not pg.page_side.isVisibleTo(pg) and not pg.struct_panel.isVisibleTo(pg))
w.close()
print(f"QT COMPPASS 4720 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
