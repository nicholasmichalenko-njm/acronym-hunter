"""4.112.0 (SM1 and SM5 of claude/stationkeeper-shred-one-menu-direction.md; his words of 2026-12-04 08:29 MT, "Yes, I think
the right-hand menu should replace the top nav", his marks on the Structure Review Board and his ten answers): Shred is
one page with one menu on the right, grouped by purpose, nothing hidden, no letters on the options; the page at its own
width with the menu against it; a mark's question opens under the option that asked it; a count of marks above the page;
the right-click keeps the selection (E7) and repeats Combine and Split; Evaluation Criteria, Acronyms, the Submission
Checklist and the Q&A button are off Shred; a factor's importance is set on Matrix's M rows. Fictional (Kestrel)."""
# 4.121.0 (AC1): checks rewritten for The list as Acronyms' own tab and Shred's acronym marks taken off, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
# 4.114.0: checks rewritten for Acronyms as its own menu item (Head start, Our drafts) and Drafts opening on Status, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox, QAbstractButton, QLabel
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
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
import compmark as CM, custinfo as CI, custqa as Q, authorq as AQ, delivmark as DM, delivnext as DN, effortrec as RR
import custfocus as F, keydatemark as KM
from skqt import shredmenu as SM
pg = w.assign_page


def settle():
    for _ in range(10):
        app.processEvents(); time.sleep(0.03)


def rows():
    return [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


def item(iid):
    return pg.R.item(iid)


def bar():
    SM.refresh(pg); settle()
    return pg.sel_bar


# ------------------------------------------------------------------ one page, one menu
w.go("assign"); settle()
check("Shred opens as one page: its tab row (MP1), no stepper, titled Shred, the menu on the right",
      SM.active(pg) and w.page_tabs.isVisibleTo(w) and w._tab_keys == ["assign", "matrix", "outline", "setups"] and not w.stepper.isVisibleTo(w) and w.page_title.text() == "Shred"
      and pg.menu_scroll.isVisibleTo(w), (w.page_title.text(),))
check("Shred's tab list in the menu's map holds no pass (MP1)", [k for k, _t in MW.TABS["assign"]] == ["assign", "matrix", "outline", "setups"])
gone = [n for n in ("next_btn", "focus_more", "shred_check", "comp_state", "comp_none", "cds_btn", "queue_lbl", "done_btn")
        if getattr(pg, n, None) is not None and getattr(pg, n).isVisibleTo(pg)]
check("above the page: no Next document, no More, no shredded tick, no state line, no Customer Doc Structure", not gone, gone)
check("... the count of marks is above the page", pg.mark_count.isVisibleTo(pg) and pg.mark_count.text().startswith("Marked in this document"))
check("no Q&A button on any page (the log is Overview > Customer Q&A; 4.170.0, DH1)", not hasattr(w, "qa_btn")
      and ("custqa", "Customer Q&A") in MW.TABS["home"])
f = bar()
check("eight groups, in the direction's order (4.121.0: the acronym marks are off Shred)", list(f.groups) == ["structure", "requirements", "submission", "deliverables", "custinfo",
                                                                  "response", "questions", "pieces"], list(f.groups))
words = [b.text() for b in f.options.values()]
check("every option once, with no letter or number beside it", len(words) == len(set(words)) and
      not any(t.rstrip()[-2:].strip() in ("H", "X", "K", "A", "S", "M", "J") and "  " in t for t in words)
      and not any(t[:1].isdigit() for t in words), words[:8])
check("Work Requirement has no (SOW); Set-aside is not in Customer info; Customer is Customer Name",
      "Work Requirement" in words and not any("(SOW)" in t for t in words) and "Set-aside" not in words and "Customer Name" in words)
check("with nothing selected the menu says how to start and the options wait", f.selected is not None and
      "Select a piece" in f.selected.text() and not f.options["instruction"].isEnabled())

# ------------------------------------------------------------------ the page at its own width, the menu against it
v = pg.view
r = v.scene().itemsBoundingRect()
check("the page at its own width: the view is no wider than the page at its own size, and there is no margin for a bar",
      v.maximumWidth() <= int((r.right() + 12) * SM.OWN + 24 + v.verticalScrollBar().sizeHint().width() + 2 * v.frameWidth()) + 1
      and v.viewportMargins().right() == 0, (v.maximumWidth(), v.viewportMargins().right()))
gx = pg.menu_scroll.mapTo(pg, pg.menu_scroll.rect().topLeft()).x() - v.mapTo(pg, v.rect().topRight()).x()
check("the menu sits against the page's right edge", 0 <= gx <= 20, gx)

# ------------------------------------------------------------------ marking
rs = rows()
a = rs[6]
pg.select(a["id"]); settle(); f = bar()
check("a piece selected: its id and reference at the top, and what it is marked so far", f.selected.text().startswith(a["id"])
      and f.marked.text() == "Marked: nothing yet", (f.selected.text(), f.marked.text()))
f.options["instruction"].click(); settle(); f = bar()
check("Response Instruction (L): a row of the matrix at once, the option pressed, the count above the page",
      CM.kinds_of(item(a["id"])) == ["instruction"] and f.options["instruction"].isChecked()
      and "1 Response Instruction (L)" in pg.mark_count.text(), (CM.kinds_of(item(a["id"])), pg.mark_count.text()))
f.options["instruction"].click(); settle(); f = bar()
check("... clicked again, it comes off", not CM.kinds_of(item(a["id"])) and not f.options["instruction"].isChecked())
check("the group's name carries its count of marks", "(" not in f.groups["requirements"].text())
for k in ("2", "X", "K", "M", "S"):
    QTest.keyClick(v, getattr(Qt, f"Key_{k}")); settle()
check("letters and numbers on the page mark nothing (answer 1; keys wait for their own Settings page)",
      not CM.kinds_of(item(a["id"])) and DM.of_piece(RR.Record(w.ws.root), item(a["id"])) is None)

b = rs[9]
pg.select(b["id"]); settle()
SM.pick(pg, "keydate"); settle(); f = bar()
kinds = [x.text() for x in f.ask_box.findChildren(QAbstractButton)] if getattr(f, "ask_box", None) else []
check("Key Date asks under its own option, for the other dates only (answer 4): no Proposal due or Questions due, no numbers",
      kinds and not any("Proposal due" in t or "Questions due" in t for t in kinds) and any("Oral presentations" in t for t in kinds)
      and not any(t[:1].isdigit() for t in kinds), kinds)
QTest.keyClick(v, Qt.Key_Escape); settle(); f = bar()
check("Esc puts the question down", getattr(pg, "_key_ask", None) is None and not getattr(f, "ask_box", None))

SM.pick(pg, "deliverable"); settle(); f = bar()
check("Deliverable asks its name under the option", getattr(f, "name_edit", None) is not None)
QTest.keyClick(v, Qt.Key_Return); settle()
rec = RR.Record(w.ws.root)
d = DM.of_piece(rec, item(b["id"]))
check("... Enter: one Deliverable mark with no kind; Deliverables reads it as Deliverable until its kind is set there (answer 5)",
      d is not None and d.get("shred_kind") == DM.ANY and DN.kind_key(d) == {"Form": "form", "Volume": "write", "Attachment": "file"}.get(d["kind"], "")
      and DN.kind_name(d) in ("Deliverable", d["kind"]), d)
check("the count above the page follows", "1 Deliverable" in pg.mark_count.text(), pg.mark_count.text())
w.assign_page._deliv_file = None

SM.pick(pg, "ask"); settle(); f = bar()
check("Ask a question: the question is typed in the menu, For the customer or For our team (answer 9)",
      getattr(f, "q_edit", None) is not None and f.q_cust.text() == "For the customer" and f.q_team.text() == "For our team")
n0 = len(Q.items(rec))
SM.ask_take(pg, "customer", "Is the page limit per volume?")
rec = RR.Record(w.ws.root)
check("... For the customer: kept in the Q&A log, citing the piece", len(Q.items(rec)) == n0 + 1 and Q.items(rec)[-1]["question"]
      == "Is the page limit per volume?" and Q.items(rec)[-1]["sid"] == b["id"])
SM.pick(pg, "ask"); settle()
SM.ask_take(pg, "team", "Who owns the thermal test?")
rec = RR.Record(w.ws.root)
q = AQ.items(rec)[-1] if AQ.items(rec) else {}
check("... For our team: kept in the Question log on Authors, Open, about Shred and the piece's reference",
      q.get("text") == "Who owns the thermal test?" and q.get("status") == "Open" and AQ.about_text(rec, q).startswith("Shred"), q)
check("... and Shred stays where it was", w.stack.currentWidget() is pg)

SM.pick(pg, "fact:Customer"); settle()
rec = RR.Record(w.ws.root)
check("Customer Name fills Customer information's one value", bool((CI.fact(rec, "Customer") or {}).get("value")))

f = bar()
check("4.121.0: no Acronym, Abbreviation or Unit of Measurement option on Shred's menu", not {"acronym", "abbrev", "unit"} & set(f.options), list(f.options))

# ------------------------------------------------------------------ pieces: Combine and Split, the right-click (E7)
c1, c2 = rs[12], rs[13]
pg.select(c1["id"]); settle(); f = bar()
check("Combine waits for two pieces; Split for the red line", not f.options["combine"].isEnabled() and not f.options["split"].isEnabled())
box2 = v.boxes[c2["id"]]; box2.setSelected(True); settle(); f = bar()
check("... two pieces selected: Combine can be pressed", f.options["combine"].isEnabled())
p = v.mapFromScene(box2.sceneBoundingRect().center())
QTest.mousePress(v.viewport(), Qt.RightButton, Qt.NoModifier, p); settle()
check("E7: a right press on a selected piece keeps the selection", [it["id"] for it in pg.selected()] == [c1["id"], c2["id"]],
      [it["id"] for it in pg.selected()])
QTest.mouseRelease(v.viewport(), Qt.RightButton, Qt.NoModifier, p); settle()
m = pg.sentence_menu(c2["id"])
acts = [x.text() for x in m.actions() if x.text()]
check("the right-click repeats Combine and Split and holds nothing of its own beyond them (answer 10)",
      acts[:2] == ["Combine the selected pieces", "Split at the red line"] and "Clear selection" not in acts
      and not any("Not decided" in t or "dragged words a piece" in t for t in acts), acts)
m.close()

# ------------------------------------------------------------------ folding
SM.fold(pg, "custinfo"); settle(); f = bar()
saved = json.load(open(os.path.join(cfg, SM.FOLD_FILE)))
check("a group folds and stays folded on this PC", "fact:Department" not in f.options and "custinfo" in saved["folded"])
SM.fold(pg, "custinfo"); settle(); f = bar()
check("... and opens again", "fact:Department" in f.options)

# ------------------------------------------------------------------ where the rest went
w.go("comppass"); settle()
check("the passes' keys open the one Shred", w.stack.currentWidget() is pg and SM.active(pg))
w.go("structpass"); settle()
check("the outline's pass has no menu, and the page's keys are back", not SM.active(pg) and not pg.menu_scroll.isVisibleTo(w))
w.go("evalcrit"); settle()
check("Evaluation Criteria opens the one Matrix page now", w.stack.currentWidget() is w.matrix_page)
w.go("requirements"); settle()
check("the Submission Checklist's rules are read in the Submission Check", w.stack.currentWidget() is w.qa_page or
      w.page_title.text() == "Submit", w.page_title.text())   # MP1
w.go("acronyms"); settle()
check("the customer's acronyms are Acronyms > Head start (4.114.0), with no scan button", w.page_title.text() == "Acronyms, Abbreviations, Measurements and Units"
      and ("acronyms", "Decide") in MW.TABS["acronyms"] and not w.acronym_page.b_cust.isVisibleTo(w))
w.go("custqa"); settle()
check("Overview > Customer Q&A is the Q&A log", w.stack.currentWidget() is w.custqa_page and w.page_title.text() == "Overview")

# ------------------------------------------------------------------ SM5: importance on the M rows
M = pg.R.M
w.go("assign"); settle()
mrow = next(it for it in rows()[20:] if not CM.kinds_of(it) and it.get("text"))
pg.select(mrow["id"]); settle()
SM.pick(pg, "evaluation"); settle()
check("Evaluation Criterion (M) marks the piece", "evaluation" in CM.kinds_of(item(mrow["id"])), CM.kinds_of(item(mrow["id"])))
w.go("assignto"); settle()
av = w.assignto_page
av.show_box.setCurrentIndex(1); av.fill()
r_ = next(i for i, d in enumerate(av.data) if d["id"] == mrow["id"])
av.table.selectRow(r_); settle()
# 4.116.0 (M2): the Lead column after Section moves Importance to the eighth column (rewritten at Nicholas's card answer of 2026-12-05).
check("Matrix, By requirement: Importance... can be pressed for an evaluation criterion, and the column is there",
      av.b_imp.isEnabled() and av.table.horizontalHeaderItem(7).text() == "Importance")
n = av.importance(("More important", []))
rec = RR.Record(w.ws.root)
fct = F.factor_of_row(rec, mrow["id"])
check("... the importance is kept on the factor of that row, which the Overview and Deliverables read",
      n == 1 and fct is not None and fct["importance"] == "More important" and fct in F.factors(rec), fct)
r_ = next(i for i, d in enumerate(av.data) if d["id"] == mrow["id"])
check("... and the row shows it", av.table.item(r_, 7).text() == "More important")

print(f"\n{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
