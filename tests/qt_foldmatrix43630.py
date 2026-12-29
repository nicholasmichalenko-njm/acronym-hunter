"""4.363.0 (LU-4, open item 281): Coverage and Crosswalk are views of Matrix and Place is gone. Every old link lands on the
right view, and By Requirement does what Place did: the suggestion with its reason, Enter to take it and go on, several rows
put in a section, left out of the matrix with a reason and put back, the rest of a customer heading sent there too, the
customer's page, a key point put in a section, and the cross-reference table. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import assignlinks as AL, effort as E, effortrec as RR, excerpts as EX, homesuggest as HS, setupdoc as SD, workspace as W
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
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
mp, g = w.matrix_page, w.matrix_page.grid
for key in ("place", "prove", "crosswalk"):
    w.go(key); app.processEvents()
    check(f"nothing read yet: go({key}) opens Matrix all the same", w.stack.currentWidget() is mp)
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
by = lambda i: SD.by_id(M)[i]
kept = [it for it in M.items if it.get("suggest") != "Drop" and it.get("type") != "Heading" and it.get("section")][:12]
for it in kept:
    it["decision"] = "Keep"
labs = SD.labels(M)

# ---------------------------------------------------------------- four views, and every old link
check("the switch: By Section, By Requirement, Crosswalk, Coverage", [b.text() for b in mp.layout_btns.values()] ==
      ["By Section", "By Requirement", "Crosswalk", "Coverage"], [b.text() for b in mp.layout_btns.values()])
w.go("prove"); app.processEvents()
cov = mp.cov
check("go(prove): Matrix on Coverage", w.stack.currentWidget() is mp and mp.grids.currentWidget() is cov and mp.layout_btns["cov"].isChecked()
      and cov.isVisibleTo(w) and cov.table.item(cov.table.rowCount() - 1, 0).text() == "Total")
check("... with one main button on the page", not [b for b in cov.findChildren(type(cov.check_btn)) if b.property("kind") == "primary" and b.isVisibleTo(mp)])
check("... every file of the customer's is a row", {cov.table.item(r, 0).text() for r in range(cov.table.rowCount())} >= {os.path.basename(p) for p in PDFS})
cov.check_btn.click(); app.processEvents()
check("... and the text check runs there", len(cov.results) == 2 and "Not run" not in cov.check_line.text(), cov.check_line.text())
r = next(r for r in range(cov.table.rowCount()) if cov.table.item(r, 0).text() == "SOW.pdf")
cov.table.cellDoubleClicked.emit(r, 0); app.processEvents()
check("... a file double-clicked opens in Shred", w.stack.currentWidget() is w.assign_page and w.assign_page.file == "SOW.pdf")
w.go("crosswalk"); app.processEvents()
check("go(crosswalk): Matrix on Crosswalk", w.stack.currentWidget() is mp and mp.grids.currentWidget() is mp.lm and mp.layout_btns["lm"].isChecked())
num = next(r["num"] for r in mp.lm.rows if r["kind"] == "L" and any((it.get("section") or "") == r["num"] for it in M.items))
mp.lm.select(num); mp.lm.table.cellDoubleClicked.emit(mp.lm.table.currentRow(), 0); app.processEvents()
check("... a row double-clicked is shown on the customer's page", w.stack.currentWidget() is w.assign_page and w.assign_page.selected()[0]["section"] == num)
w.go("place"); app.processEvents()
check("go(place): Matrix, By Requirement, the rows not assigned", w.stack.currentWidget() is mp and mp.grids.currentWidget() is g
      and g.show_box.currentData() == "unplaced" and g.table.rowCount() == AL.counts(M)[1])
check("the Shred page has no other copy of them", not hasattr(w.assign_page, "views") and not hasattr(w, "prove_page") and not hasattr(w, "crosswalk_page"))

# ---------------------------------------------------------------- the suggestion, its reason, and Enter
a, b, c, d = kept[:4]
num = a["section"]
HS.map_heading(M, num, labs[2])
w.go("place"); app.processEvents()
row = lambda iid: next(i for i, x in enumerate(g.data) if x["id"] == iid)
check("a mapped heading's section is suggested", g.data[row(a["id"])]["suggested"] == labs[2], g.data[row(a["id"])])
check("... and the cell says why", num in g.table.item(row(a["id"]), 4).toolTip() and labs[2] in g.table.item(row(a["id"]), 4).toolTip(),
      g.table.item(row(a["id"]), 4).toolTip())
g.table.setFocus(); g.table.selectRow(row(a["id"])); app.processEvents()
n0, un0, at = len(w.review.undo), len(g.data), row(a["id"])
QTest.keyClick(g.table, Qt.Key_Return); app.processEvents()
check("Enter takes the suggestion", by(a["id"])["map"] == labs[2] and len(w.review.undo) == n0 + 1, by(a["id"])["map"])
check("... the row leaves and the next one is picked", len(g.data) < un0 and len(g.picked()) == 1 and g.table.selectionModel().selectedRows()[0].row() == min(at, len(g.data) - 1))
w.undo_here(); app.processEvents()
check("... one Undo puts it back", not by(a["id"])["map"])
none = next((i for i, x in enumerate(g.data) if not x["suggested"]), None)
if none is not None:
    g.table.selectRow(none); app.processEvents(); n0 = len(w.review.undo); iid = g.data[none]["id"]
    QTest.keyClick(g.table, Qt.Key_Return); app.processEvents()
    check("Enter on a row with no suggestion changes nothing", not by(iid)["map"] and len(w.review.undo) == n0)

# ---------------------------------------------------------------- the row's menu
names = lambda m: [x.text().replace("&", "") for x in m.actions() if x.text()]
g.table.selectRow(row(b["id"])); app.processEvents()
have = names(g.row_menu())
check("the row's menu has what Place did", all(any(h.startswith(x) for h in have) for x in
      ("Put in a Section", "Also in This Section", "Take Out", "Leave Out of the Matrix", "Show on the Customer's Page")), have)
g.table.clearSelection()
for x in (b, c):
    g.table.selectionModel().select(g.table.model().index(row(x["id"]), 0), g.table.selectionModel().SelectionFlag.Select | g.table.selectionModel().SelectionFlag.Rows)
app.processEvents()
check("several rows put in one section at once", g.put_in(labs[1]) == 2 and by(b["id"])["map"] == by(c["id"])["map"] == labs[1])
w.undo_here(); app.processEvents()

g.table.selectRow(row(d["id"])); app.processEvents()
un = AL.counts(M)[1]
check("left out needs one of the reasons, and Other a note", g.leave_out(("Other", "")) == 0 and not by(d["id"]).get("left_out"))
check("left out of the matrix, with the reason", g.leave_out(("Duplicate", "of L.4")) == 1 and by(d["id"])["left_out"] == "Duplicate: of L.4")
check("... it is no longer counted as not assigned", AL.counts(M)[1] == un - 1 and d["id"] not in [x["id"] for x in g.data])
check("... the count line says how many are left out", "1 left out" in mp.counts.text(), mp.counts.text())
mp.filter("out"); app.processEvents()
check("... and shows them, with the reason", [x["id"] for x in g.data] == [d["id"]] and "Duplicate" in g.table.item(0, 5).text(), g.data)
g.table.selectRow(0); app.processEvents()
check("... where Put Back is on the menu", any(x.startswith("Put Back in the Matrix") for x in names(g.row_menu())), names(g.row_menu()))
check("... and puts it back", g.put_back() == 1 and not by(d["id"])["left_out"] and AL.counts(M)[1] == un and "left out" not in mp.counts.text())

# ---------------------------------------------------------------- the rest of the customer's heading
HS.map_heading(M, num, "")
mp.filter("all"); app.processEvents()
heads = {}
for it in kept:
    heads.setdefault((it["file"], it["section"]), []).append(it)
grp = next((v for v in heads.values() if len(v) > 1), None)
if grp is None:                                        # the sample gives one piece a heading: put two under one
    kept[5].update(section=kept[4]["section"], section_title=kept[4]["section_title"], file=kept[4]["file"]); grp = [kept[4], kept[5]]
for it in grp:
    it["map"] = ""
mp.filter("all"); g.refresh(); app.processEvents()
g.table.selectRow(row(grp[0]["id"])); app.processEvents()
g.put_in(labs[3]); app.processEvents()
g.table.selectRow(row(grp[0]["id"])); app.processEvents()
have = names(g.row_menu())
check("a placed row offers the rest of its heading", any(x.startswith(f"Send the Rest of {grp[0]['section']}") for x in have), have)
rest = [i for i in HS.rest_of(M, by(grp[0]["id"])) if by(i)["decision"] == "Keep"]
check("... and sends it", g.send_rest() == len(rest) > 0 and all(by(i)["map"] == labs[3] for i in rest))
check("... and the heading is matched, so later pieces are suggested there", SD.setup_of(M)["rfp_map"].get(grp[0]["section"]) == labs[3])

# ---------------------------------------------------------------- key points, the page, the table
rec = lambda: RR.Record(w.ws.root)
xid = EX.add(rec(), "keypoint", [EX.part_of(by(grp[0]["id"]), words="the thermal design")])
g.table.selectRow(row(grp[0]["id"])); app.processEvents()
check("a key point on the row: the menu puts it in a section", any(x.startswith("Put Its Key Point in a Section") for x in names(g.row_menu())), names(g.row_menu()))
check("... and it is there", g.key_point_in(labs[2]) == 1 and EX.get(rec(), xid)["sections"] == [labs[2]])
g.table.selectRow(row(grp[0]["id"])); app.processEvents()
g.show_page(); app.processEvents()
check("Show on the Customer's Page: Shred, that piece picked", w.stack.currentWidget() is w.assign_page and [x["id"] for x in w.assign_page.selected()] == [grp[0]["id"]])
w.go("matrix"); app.processEvents()
out = os.path.join(tmp, "xref.xlsx")
check("the cross-reference table is under Export", mp.bar.action("Cross-Reference Table...") is not None, mp.bar.labels())
import openpyxl
check("... and is written", mp.export_crossref(out) == out and [c.value for c in openpyxl.load_workbook(out).active[1]] == ["Customer heading", "Title", "Where we answer it"])
w.go("outline"); app.processEvents()
w.outline_page.b_place.click(); app.processEvents()
check("Outline's Place Requirements: By Requirement, not assigned", w.stack.currentWidget() is mp and g.show_box.currentData() == "unplaced")
# ---------------------------------------------------------------- who had Place, Coverage or Crosswalk has Matrix; Ctrl+K names the views
import roleaccess as RA
check("who shreds can place: Author, Reviewer and Capture open Matrix", all(RA.allowed(p, "matrix") for p in ("Author", "Reviewer", "Capture")))
got = RA._clean({"added": ["Checker"], "roles": {"Checker": {"add": ["crosswalk", "library"], "drop": []}, "Author": {"add": ["prove"], "drop": ["place"]}}})
check("a role of the team's given Crosswalk or Coverage before now has Matrix", got["roles"]["Checker"]["add"] == ["library", "matrix"]
      and got["roles"]["Author"] == {"add": ["matrix"], "drop": []}, got)
drops = lambda role, *off, add=(): RA._clean({"roles": {role: {"add": list(add), "drop": list(off)}}})["roles"][role]["drop"]
check("a role that has Matrix only for the pages it took over doesn't get it when the team had taken all of those away",
      drops("Author", "place") == ["matrix"] and drops("Capture", "place", "crosswalk") == ["matrix"], drops("Author", "place"))
check("... but one that still had any of them does, and one that had Matrix itself keeps it", drops("Capture", "place") == [] and drops("Author", "place", add=["prove"]) == []
      and drops("Reviewer", "place", "prove") == [] and drops("Production", "place") == [])
from skqt import gotopages as GP
names_ = [n for n, _s, _k in GP.pages(w, lambda k: True)]
check("Ctrl+K has Crosswalk and Coverage under Matrix, and no Place", "Shred > Matrix > Crosswalk" in names_ and "Shred > Matrix > Coverage" in names_
      and not any(n.endswith("Place") for n in names_), [n for n in names_ if "Shred" in n])
from skqt import helpcenter as HC
from PySide6.QtCore import Qt as _Qt
def typed(words):
    f = HC.Finder(w); f.fill(words)
    acts = [f.list.item(i).data(_Qt.UserRole) for i in range(f.list.count())]
    texts = [f.list.item(i).text() for i in range(f.list.count())]
    return f, acts, texts
f, acts, texts = typed("audit")
check("Ctrl+K, audit: Check a Draft comes first", acts[:1] == [("page", "audit")] and "Check a Draft" in texts[0], texts[:3])
f, acts, texts = typed("Place ")
check("Ctrl+K, place: Matrix comes first, once", bool(texts) and "Shred > Matrix " in texts[0] and sum("Shred > Matrix " in t and ">" not in t.split("Shred > Matrix ")[1] for t in texts) == 1, texts[:4])
w.go("overview"); f.go(); app.processEvents()
check("... and opens By Requirement, where Place's job is done", w.stack.currentWidget() is mp and mp.layout_btns["lm"].isChecked() is False
      and [b.text() for b in mp.layout_btns.values() if b.isChecked()] == ["By Requirement"], [b.text() for b in mp.layout_btns.values() if b.isChecked()])
f, acts, texts = typed("matrix")
check("Ctrl+K, matrix: as before", acts[:1] == [("page", "matrix")], texts[:3])
w.close()
print(f"QT FOLD MATRIX 43630 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
