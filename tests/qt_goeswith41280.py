"""4.128.0 (SM3 of claude/stationkeeper-shred-one-menu-direction.md, section 3; his model of 2026-12-04 08:24 MT, agreed
08:29): Goes with in Shred's menu. Supporting text selected goes with a lead (L, M or Work Requirement), named in the menu
before anything changes; Enter takes it, or another lead above is picked; several pieces at once; pressed again it comes
off; an M just marked is offered the L above it and stays a criterion; the group goes into the lead's section, sits
together in the matrix, and the Goes with column is kept in the workbook. Fictional (Kestrel)."""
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
    for _ in range(4):
        app.processEvents(); time.sleep(0.03)


def rows():
    return [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]


def item(iid):
    return pg.R.item(iid)


def bar():
    SM.refresh(pg); settle()
    return pg.sel_bar


import compliance as C, goeswith as GW, matrixdesign as MD, shredcards as SC
from skqt import comppass as CP, shredgoes as G
v = pg.view


def sel(*its):
    pg.view.scene().clearSelection()
    for it in its:
        v.boxes[it["id"]].setSelected(True)
    settle()


w.go("assign"); settle()
rs = rows()
f = bar()
check("Goes with is in the Requirements group, after Work Requirement, with its \"?\" card",
      list(f.options).index("goes") == list(f.options).index("requirement") + 1 and "goes" in f.marks
      and SC.lines("goes"), list(f.options)[:6])

first = rs[0]
pg.select(first["id"]); settle()
check("with no requirement above, Goes with asks nothing and says to mark the lead first",
      SM.pick(pg, "goes") is None and getattr(pg, "_goes_ask", None) is None and "Mark its lead first" in w.statusBar().currentMessage(),
      w.statusBar().currentMessage())

sow, lead, s1, s2, s3, mrow, m2 = rs[18], rs[20], rs[21], rs[22], rs[23], rs[24], rs[26]
pg.select(sow["id"]); settle(); bar().options["requirement"].click(); settle()
pg.select(lead["id"]); settle(); bar().options["instruction"].click(); settle()
check("two leads marked (Work Requirement, then L)", item(sow["id"])["decision"] == "Keep" and CM.kinds_of(item(lead["id"])) == ["instruction"])

sel(s1, s2); f = bar()
check("two pieces selected: Goes with can be pressed", f.options["goes"].isEnabled() and not f.options["goes"].isChecked())
f.options["goes"].click(); settle(); f = bar()
check("... it names the lead before anything changes: the last lead marked, with its words",
      getattr(f, "goes_lbl", None) is not None and lead["id"] in f.goes_lbl.text() and "Goes with:" in f.goes_lbl.text()
      and item(s1["id"]).get("decision", "") == "", getattr(getattr(f, "goes_lbl", None), "text", lambda: "")())
check("... Take it (Enter), another lead above to pick, and Cancel (Esc)", f.goes_take.text().startswith("Take it")
      and any(sow["id"] in b.text() for b in f.goes_other) and f.goes_cancel.text().startswith("Cancel"))
QTest.keyClick(v, Qt.Key_Return); settle(); f = bar()
a, b = item(s1["id"]), item(s2["id"])
check("Enter: both go with the lead, as its supporting text (one press for both)",
      a["decision"] == b["decision"] == "Context" and C.cf_ids(a["context_for"]) == C.cf_ids(b["context_for"]) == [lead["id"]],
      (a["decision"], a.get("context_for"), b.get("context_for")))
check("... they are not requirements of their own, and the option shows pressed", not CM.kinds_of(a) and f.options["goes"].isChecked())
check("... the count above the page counts them", "2 Goes with" in pg.mark_count.text(), pg.mark_count.text())
pg.select(s1["id"]); settle(); f = bar()
check("one piece selected: the menu says what it goes with", f.goes_line is not None and f.goes_line.text() == f"Goes with: {lead['id']}")
pg.select(lead["id"]); settle(); f = bar()
check("the lead selected: the menu says what goes with it", f.goes_line is not None and f.goes_line.text() == "With it: 2 pieces",
      getattr(f.goes_line, "text", lambda: "")())

pg.select(sow["id"]); settle()                       # the last lead clicked is the Work Requirement, above the lead
pg.select(s3["id"]); settle(); SM.pick(pg, "goes"); settle(); f = bar()
check("the last lead clicked is offered first; the nearest lead above is offered after it",
      pg._goes_ask["cands"][:2] == [sow["id"], lead["id"]], pg._goes_ask["cands"])
nxt = next(b for b in f.goes_other if lead["id"] in b.text())
nxt.click(); settle()
check("... another lead picked: the piece goes with that one", C.cf_ids(item(s3["id"])["context_for"]) == [lead["id"]])
pg.select(s3["id"]); settle(); SM.pick(pg, "goes"); settle()
check("Goes with pressed again on a piece that goes with a lead: it comes off", item(s3["id"])["decision"] == ""
      and GW.lead_of(pg.R.M, item(s3["id"])) is None)
pg.select(s3["id"]); settle(); SM.pick(pg, "goes"); settle()
QTest.keyClick(v, Qt.Key_Escape); settle()
check("Esc puts the question down and changes nothing", getattr(pg, "_goes_ask", None) is None and item(s3["id"])["decision"] == "")

pg.select(mrow["id"]); settle(); bar().options["evaluation"].click(); settle(); f = bar()
check("an M just marked is offered the L above it (decision 172)", getattr(f, "goes_lbl", None) is not None
      and "criterion goes with the instruction" in f.goes_lbl.text() and lead["id"] in f.goes_lbl.text()
      and not any(sow["id"] in x.text() for x in f.goes_other), getattr(getattr(f, "goes_lbl", None), "text", lambda: "")())
QTest.keyClick(v, Qt.Key_Return); settle()
m = item(mrow["id"])
check("... Enter: it goes with the L and stays an Evaluation Criterion, a row of its own",
      m.get("goes_with") == lead["id"] and m["decision"] == "Keep" and CM.kinds_of(m) == ["evaluation"], (m.get("goes_with"), CM.kinds_of(m)))
pg.select(m2["id"]); settle(); bar().options["evaluation"].click(); settle()
QTest.keyClick(v, Qt.Key_Escape); settle()
check("... Esc leaves the next M a criterion on its own", not item(m2["id"]).get("goes_with") and CM.kinds_of(item(m2["id"])) == ["evaluation"])

c2 = rs[28]                                          # 4.129.0 (review on PR 4): a criterion cleared goes with nothing
pg.select(c2["id"]); settle(); bar().options["evaluation"].click(); settle(); QTest.keyClick(v, Qt.Key_Return); settle()
had = item(c2["id"]).get("goes_with") == lead["id"]
pg.select(c2["id"]); settle(); bar().options["evaluation"].click(); settle(); f = bar()
check("a criterion that went with an L, cleared: it goes with nothing, in the menu and the workbook",
      had and not item(c2["id"]).get("goes_with") and GW.lead_of(pg.R.M, item(c2["id"])) is None and f.goes_line is None,
      (had, item(c2["id"]).get("goes_with")))

M = pg.R.M
pg.select(lead["id"]); settle()
CP.place(pg, "1.1 Technical Approach"); settle()
secs = {x["id"]: M and __import__("setupdoc").item_sections(M, item(x["id"])) for x in (lead, s1, s2, mrow)}
check("the lead put in a section: its supporting text and its M go there with it", all(s == ["1.1 Technical Approach"] for s in secs.values()), secs)
out, _vals = MD.rows(M, dict(MD.default("sentences"), order="structure"))
ids = [r.get("id") for r in out]
host = next(r for r in out if r.get("id") == lead["id"])
check("in the matrix the L holds its supporting text in its cell, and its M comes right after it",
      [c["id"] for c in host.get("_ctx", [])] == [s1["id"], s2["id"]] and ids[ids.index(lead["id"]) + 1] == mrow["id"], ids[:12])
out2, _ = MD.rows(M, MD.default("sentences"))
ids2 = [r.get("id") for r in out2]
check("... the same in the RFP's order", ids2[ids2.index(lead["id"]) + 1] == mrow["id"])

M.save()
M2 = C.Matrix(M.path).load()
by = {x["id"]: x for x in M2.items}
check("the workbook keeps it: Goes with on the M, Context for on the supporting text",
      by[mrow["id"]].get("goes_with") == lead["id"] and C.cf_ids(by[s1["id"]].get("context_for", "")) == [lead["id"]]
      and "Goes with" in C.COLUMNS)
C.remap_context_for(M2.items, lead["id"], "NEW-1")
check("a lead renamed by a combine: its M follows it", M2.items[[x["id"] for x in M2.items].index(mrow["id"])]["goes_with"] == "NEW-1")

print(f"\n{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
