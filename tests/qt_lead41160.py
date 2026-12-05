"""4.116.0 offscreen (M2 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT):
a Lead column on the matrix, set per section. By requirement, each row shows its section's lead and sets it (every row
in that section follows); By section, the section's row sets it; one stored value (the outline's, the one Authors
reads), contributors kept; the Outline and Setup show it read only; the export carries it. Fictional (Kestrel)."""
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
import skqt.matrixpage as MP
from PySide6.QtCore import Qt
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
import authorlist as AUL
from skqt import people as PP
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
mp, g = w.matrix_page, w.matrix_page.grid
kept = [it for it in M.items if it.get("suggest") != "Drop"][:6]
for it in kept:
    it["decision"] = "Keep"
labs = SD.labels(M)
sec = labs[1]
AL.assign(M, [kept[0]["id"], kept[1]["id"]], sec)
w.go("matrix"); mp.switch(MP.BY_REQ); app.processEvents()
hdr = [g.table.horizontalHeaderItem(i).text() for i in range(g.table.columnCount())]
check("By requirement: a Lead column after Section", hdr[2:4] == ["Section", "Lead"], hdr)
rows = [i for i, d in enumerate(g.data) if d["sections"] == [sec]]
un = next(i for i, d in enumerate(g.data) if not d["sections"])
check("an assigned row's Lead cell can be set; a row with no section cannot",
      bool(g.table.item(rows[0], 3).flags() & Qt.ItemIsEditable) and not (g.table.item(un, 3).flags() & Qt.ItemIsEditable))
check("... and its editor opens only with a section", g.table.itemDelegateForColumn(3).createEditor(g.table.viewport(), None, g.table.model().index(un, 3)) is None)
ed = g.table.itemDelegateForColumn(3).createEditor(g.table.viewport(), None, g.table.model().index(rows[0], 3))
check("the editor is the effort's people, never typed", ed is not None and not ed.isEditable() and ed.findText(PP.ADD_PERSON) >= 0)
ed.deleteLater()
SD.set_people(M, sec, "", "Kit Ash")
n = g.set_lead(sec, "Avery Pine"); app.processEvents()
rows = [i for i, d in enumerate(g.data) if d["sections"] == [sec]]
check("setting it keeps one value, the section's, with its contributors", n == 1 and SD.setup_of(M)["owners"][sec] == {"lead": "Avery Pine", "with": "Kit Ash"} and M.pending)
check("every row in that section shows it", len(rows) == 2 and all(g.table.item(r, 3).text() == "Avery Pine" for r in rows))
check("the lead is the value Authors reads (setupdoc.section_people)", SD.section_people(M, sec)["lead"] == "Avery Pine")
sub = next((l for l in labs if l.startswith(sec.split()[0] + ".")), None)
if sub:
    AL.assign(M, [kept[2]["id"]], sub); g.refresh()
    r = next(i for i, d in enumerate(g.data) if d["sections"] == [sub])
    check("a subsection with no lead shows its parent's", g.table.item(r, 3).text() == "Avery Pine")
mp.switch("outline"); app.processEvents()
keys = [c["key"] for c in mp.d["columns"]]
col = keys.index("lead") if "lead" in keys else keys.index("assigned_to")
check("By section: the section's row carries its lead", mp._lead_col == col)
r = next(i for i, it in enumerate(mp._shown) if it.get("map") == sec)
check("... its cell can be set, a row without a section cannot", mp.model.item(r, col).isEditable()
      and "Avery Pine" in mp.model.item(r, col).text() and not mp.model.item(r, 0 if col else 1).isEditable())
check("set By section: the same value", mp.set_lead(sec, "Rowan Hale") and SD.setup_of(M)["owners"][sec]["lead"] == "Rowan Hale"
      and "Rowan Hale" in mp.model.item(next(i for i, it in enumerate(mp._shown) if it.get("map") == sec), col).text())
check("... the contributors stay", SD.setup_of(M)["owners"][sec]["with"] == "Kit Ash")
res = mp.export(os.path.join(tmp, "m.xlsx"))
import openpyxl
ws = openpyxl.load_workbook(os.path.join(tmp, "m.xlsx")).active
vals = [str(c.value or "") for row in ws.iter_rows() for c in row]
check("the export carries the lead", res and any("Rowan Hale" in v for v in vals))
w.go("outline"); app.processEvents()
sp = w.setups_page
check("the Outline shows the lead, read only (set on Matrix)", sp.f_lead.isReadOnly() and "Matrix" in sp.f_lead.toolTip())
w.close()
print(f"QT LEAD 41160 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
