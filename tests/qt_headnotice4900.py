"""4.90.0 (S7) on the screen: amendment notices on marked headings. With customer headings marked in Shred on the
Final RFP's Section L, Amendment 0001 re-posts Section L with a page limit changed under one heading, one heading
retitled and one renumbered. The window after the add names each customer heading the new version touches, under the
list of new versions and on the version's hover; a heading with nothing changed is not named. With no heading marked, nothing is said.
Fictional (Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docintake as DI, docpackages as DP, docversions as DV, effort as E, workspace as W, pdfmini
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, docgroups as DG, intakesummary as IS
from skqt.intakedialog import IntakeDialog, COLS, C_COMPARE, C_ARRIVED
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def wait(page):
    t0 = time.time()
    while page.worker is not None and time.time() - t0 < 120:
        app.processEvents(); time.sleep(0.02)
    app.processEvents()


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Heron"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Effort_List.xlsx"); L = E.EffortList(LIST, "Heron"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Heron", path=LIST, customer_dir=CD, solicitation="W912DY-24-R-0001")
ws = W.Workspace(W.data_dir_for(LIST), "Heron")


def pdf(name, lines):
    p = os.path.join(tmp, name); pdfmini.write(p, [lines], size=9); return p


SEC_L = ["L.1 GENERAL", "The offeror shall submit three volumes.", "L.2 VOLUME I", "Volume I shall not exceed 50 pages.",
         "L.3 VOLUME II", "Volume II shall describe the management approach.", "Key personnel shall be named in Volume II.",
         "L.4 VOLUME III", "Volume III is the price."]
SEC_L2 = ["L.1 GENERAL", "The offeror shall submit three volumes.", "L.2 VOLUME I", "Volume I shall not exceed 40 pages.",
          "L.3 VOLUME II MANAGEMENT", "Volume II shall describe the management approach.", "Key personnel shall be named in Volume II.",
          "L.5 VOLUME III", "Volume III is the price."]
SOW = ["C.1 SCOPE", "The contractor shall operate the ground segment.", "C.2 TASKS", "Task 1 is operations."]

app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Heron"); app.processEvents()
w.go("library"); app.processEvents()
lp = w.library_page


import custstruct as CS
F_L, F_SOW = pdf("Section_L.pdf", SEC_L), pdf("SOW.pdf", SOW)
FINAL = {"part_of": "Solicitation", "arrived_as": "Final RFP", "arrived_on": "2026-11-02"}
lp.add(paths=[F_L, F_SOW], choices={"Section_L.pdf": dict(FINAL, initial="L", type="Section L"), "SOW.pdf": dict(FINAL, initial="C", type="SOW")})
wait(lp)
lib = DV.Library(ws.p("documents")).load()
w.read_page.read([lib.path_of(d["versions"][0]) for d in lib.all], os.path.join(ED, "Heron_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
check("the Final RFP is read into the matrix", any(it.get("file") == "Section_L.pdf" for it in M.items))
w.go("comppass"); app.processEvents()
pg = w.assign_page
if pg.file != "Section_L.pdf":
    pg.open_file("Section_L.pdf"); app.processEvents()
from skqt import headlines as HL
n = HL.accept_all(pg); app.processEvents()
marked = [r["label"] for r in CS.tree(M, "Section_L.pdf")]
check("its headings are suggested and accepted in Shred", n >= 3 and "L.2 VOLUME I" in marked and "L.3 VOLUME II" in marked and "L.4 VOLUME III" in marked, marked)
w.go("library"); app.processEvents()
dL = next(d for d in lib.all if d["name"] == "Section L")
F_L2 = pdf("Section_L_Amd_0001.pdf", SEC_L2)
AMD = {"part_of": "Solicitation", "arrived_as": "Amendment 0001", "arrived_on": "2026-11-20"}
lp.add(paths=[F_L2], choices={"Section_L_Amd_0001.pdf": dict(AMD, choice="version", doc=dL["id"], compare=True)})
wait(lp)
dlg = getattr(lp, "last_summary", None)
check("after the add: the summary", isinstance(dlg, IS.SummaryDialog), dlg)
s = w.last_changes[0]
by = {t["label"]: t for t in s["headings"]}
check("the new version touches three marked headings; the untouched one is not among them", sorted(by) == ["L.2 VOLUME I", "L.3 VOLUME II", "L.4 VOLUME III"], sorted(by))
check("... a change under one, one retitled, one renumbered", by["L.2 VOLUME I"]["changed"] == 1 and by["L.3 VOLUME II"]["now"] == "L.3 VOLUME II MANAGEMENT"
      and by["L.4 VOLUME III"]["now"] == "L.5 VOLUME III", by)
it = dlg.versions.item(0)
check("the version's line is as it was", "customer heading" not in it.text() and "1 changed, 0 added, 0 removed" in it.text(), it.text())
check("... its hover names them", "Customer heading: L.4 VOLUME III; now L.5 VOLUME III" in it.toolTip(), it.toolTip())
txt = dlg.heads_line.text() if dlg.heads_line is not None else ""
check("a line under the list names each one", txt.splitlines() == ["Customer headings marked in Shred that these touch:", "Section L: L.2 VOLUME I: 1 changed",
      "Section L: L.3 VOLUME II; now L.3 VOLUME II MANAGEMENT", "Section L: L.4 VOLUME III; now L.5 VOLUME III"], txt)
check("... in exactly those words", txt.splitlines()[1:] == ["Section L: L.2 VOLUME I: 1 changed", "Section L: L.3 VOLUME II; now L.3 VOLUME II MANAGEMENT",
                                                         "Section L: L.4 VOLUME III; now L.5 VOLUME III"], txt)
check("the marks themselves are not changed by the add", [r["label"] for r in CS.tree(M, "Section_L.pdf")] == marked)
SHOT = os.environ.get("SK_SHOT_DIR")
if SHOT:
    dlg.show(); app.processEvents(); dlg.grab().save(os.path.join(SHOT, "s7_after_add.png"))
dlg.reject()

# ---- no heading marked: nothing is said
for k in list(CS.heads(M)):
    CS.take_off(M, k)
F_L3 = pdf("Section_L_Amd_0002.pdf", SEC_L2[:3] + ["Volume I shall not exceed 35 pages."] + SEC_L2[4:])
lp.add(paths=[F_L3], choices={"Section_L_Amd_0002.pdf": dict(AMD, arrived_as="Amendment 0002", choice="version", doc=dL["id"], compare=True)})
wait(lp)
dlg = getattr(lp, "last_summary", None)
check("with no heading marked: no count and no line", isinstance(dlg, IS.SummaryDialog) and "customer heading" not in dlg.versions.item(0).text()
      and dlg.heads_line is None and w.last_changes[0]["headings"] == [], dlg and dlg.versions.item(0).text())
if dlg is not None:
    dlg.reject()
w.close()
print(f"QT HEADNOTICE 4900 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
