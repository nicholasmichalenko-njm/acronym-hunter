"""3.90.0 Review's tabs and views, offscreen (decision 13): Review's tabs are Verify, Read, Compare, Review in the order of
the work (Compare left the Effort Library group; the Library is one page); L to M and Coverage are views beside Review's
page, not pages (go("crosswalk") and go("prove") open them there); an L to M row shows its instruction's sentence on the
page; a Coverage row opens its file; the lines go to Our structure only; Verify's last page, verified, offers Read for a
file not read yet; a Verify change after the read says so on Review, and read it again extracts that file again (4.1.0);
Layout says covers moved to Section designs. Fictional content (Kestrel)."""
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": Shred has no tabs.
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SHRED_CLASSIC"] = "1"           # 4.5.0: tests the machinery under the focused Shred screen
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
import app_gui as A
import effort as E, workspace as W, office_pdf as OP, pdfmini, verifystate as VS
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow, TABS, RAIL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); CUST = os.path.join(EDIR, "Customer documents"); os.makedirs(CUST)
IN = os.path.join(tmp, "incoming"); os.makedirs(IN)
L_ = ["L.3 PROPOSAL VOLUMES", "Volume I Technical shall not exceed 50 pages.",
      "L.4 RISK MANAGEMENT", "The Offeror shall identify the five highest program risks.",
      "M.2 EVALUATION OF RISK", "The Government will evaluate the realism of the risk approach."]
P1 = os.path.join(IN, "Kestrel_Section_LM.pdf"); pdfmini.write(P1, [L_], size=9)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
Lst = E.EffortList(LIST, "Kestrel"); Lst.pending = True; Lst.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CUST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk Management")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


check("4.1.0: Shred's tabs start Requirements (no Extract); Text check and Changes are Documents'", TABS["assign"][0] == ("assign", "Shred")   # MP1
      and "library" not in TABS and __import__("skqt.mainwin", fromlist=["x"]).HEAD_OF["compare"] == "library")   # 4.170.0 (DH1): What changed opens from a version's row   # 4.6.0: Customer, Ours, Changes
w.open_effort("Kestrel")
w.go("docs"); app.processEvents()
w.docs_page.add([P1], choices=[{}])
C1 = os.path.join(CUST, "Kestrel_Section_LM.pdf")
# Verify first: the last page, verified, offers Read
__import__("skqt.fixtext", fromlist=["x"]).page_check(w); app.processEvents()
vp = w.verify_page
vp.open_doc(C1); app.processEvents()
vp.store().verify(vp.doc, 1); vp.show_page(); app.processEvents()
check("Text check's last page, checked: the next step is Extract", "Next: extract it for the shred" in vp.line.text(), vp.line.text())
check("... which extracts it at once and opens Shred (4.1.0)", vp.read_next() == 1 and w.stack.currentWidget() is w.assign_page
      and not w.stepper.isVisibleTo(w), (list(w.stepper.chips), w.stack.currentWidget()))   # 4.112.0: no tab row
check("read", wait(lambda: w.review is not None and not w.read_page.running()))
pg = w.assign_page
w.go("assign"); app.processEvents()
pg.open_file("Kestrel_Section_LM.pdf"); app.processEvents()
check("Review opens on Our structure", pg.views.current() == "structure" and pg.views.tabs.tabText(0) == "Our structure")
# L to M is a view of Review, not a page
w.go("crosswalk"); app.processEvents()
check("go(crosswalk): Review with the Crosswalk view", w.stack.currentWidget() is pg and pg.views.current() == "lm"
      and w.crosswalk_page.isVisibleTo(pg) and w.step_btns["assign"].isChecked())          # 4.3.0: Matrix & Outline's
cw = w.crosswalk_page
row = next(i for i, r in enumerate(cw.rows) if r["num"] == "L.4")
cw.table.selectRow(row); app.processEvents()
risk = next(it for it in w.review.M.items if "five highest" in it["text"])
check("an Crosswalk row shows its instruction's sentence on the page", pg.cur == risk["id"] or risk["id"] in [b for b, x in pg.view.boxes.items() if x.isSelected()],
      pg.cur)
check("the lines go to Our structure only", pg.placer.gutter.compute() == [])
w.go("prove"); app.processEvents()
check("go(prove): Review with the Coverage view", w.stack.currentWidget() is pg and pg.views.current() == "coverage" and w.prove_page.isVisibleTo(pg))
pv = w.prove_page
r0 = next(r for r in range(pv.table.rowCount()) if pv.table.item(r, 0).text() == "Kestrel_Section_LM.pdf")
check("a Coverage row opens its file on the page", pg.views.open_file_row(r0) == "Kestrel_Section_LM.pdf" and pg.views.current() == "structure"
      and pg.file == "Kestrel_Section_LM.pdf")
# Verify changes the file after the read
pg.placer.show_left()
check("nothing changed since the read: no line", "read it again" not in pg.placer.left_lbl.text())
st = vp.store()
st.doc("Kestrel_Section_LM.pdf")["changed"] = "2999-01-01T00:00"; st.save()
pg.placer.show_left()
check("Verify changed the file after the read: Review says so", "Verify changed this file after it was read" in pg.placer.left_lbl.text()
      and "href='reread'" in pg.placer.left_lbl.text(), pg.placer.left_lbl.text())
check("... read it again extracts that file again at once, on Shred", pg.placer.select_left("reread") == 1
      and w.stack.currentWidget() is w.assign_page and w.read_page.worker is not None and w.read_page.worker.paths == [C1])
wait(lambda: not w.read_page.running())
check("Verify stamps a change", VS.changed_after(st, "Kestrel_Section_LM.pdf", "2026-01-01 00:00") and not VS.changed_after(st, "Kestrel_Section_LM.pdf", "2999-12-31 00:00"))
# Layout says where covers went
w.go("layoutstd"); app.processEvents()
lay = w.layoutstd_page
check("Layout holds no covers, title pages or back covers; no sentence points to where they are (4.46.0, decision 72: the menu shows it)",
      lay.moved_note.isVisibleTo(lay) and "Quick Parts" not in lay.moved_note.text() and "on Styles" not in lay.moved_note.text()
      and not any(lay.cats.item(r).text().startswith(("Covers", "Title pages", "Back covers")) for r in range(lay.cats.count())))
if os.environ.get("SHOT_DIR"):
    w.go("crosswalk"); app.processEvents()
    w.grab().save(os.path.join(os.environ["SHOT_DIR"], "review_lm_view.png"))
w.close()
n = sum(checks)
print(f"QT REVIEW 390 PASS ({n}/{len(checks)})" if n == len(checks) else f"QT REVIEW 390 FAIL ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
