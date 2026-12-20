"""4.87.0 offscreen (Cancelled and re-issued; Nicholas 2026-11-28 17:49 "go"): a mark on a package.
- Right-click a package's group line on Documents: Cancelled and re-issued... asks the package it was re-issued as and its
  solicitation number (a tick makes it the effort's for the Solicitation). The package's documents stay, marked cancelled,
  and stop building the matrix; the group line says so; Part of no longer offers it.
- A re-issued file that is a New version of a cancelled document brings it back in force under the re-issue.
- Not cancelled undoes it. Not in a program. The Internal group has no such menu.
Fictional (Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docintake as DI, docpackages as DP, docreissue as DR, docversions as DV, effort as E, workspace as W, pdfmini
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, docgroups as DG, docstatus as DS, reissue as RI
from skqt.intakedialog import IntakeDialog
from skqt.releasestrip import ReleaseStrip
from skqt.mainwin import MainWindow
import hangguard
import pickversion as PV   # 4.234.0 (call b): his pick of the version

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
LIST = os.path.join(ED, "Effort_List.xlsx"); L = E.EffortList(LIST, "Heron"); L.solicitation = "W912DY-24-R-0001"; L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Heron", path=LIST, customer_dir=CD, solicitation="W912DY-24-R-0001")
ws = W.Workspace(W.data_dir_for(LIST), "Heron")


def pdf(name, lines):
    p = os.path.join(tmp, name); pdfmini.write(p, [lines], size=9); return p


SEC_L = ["L.1 GENERAL", "The offeror shall submit three volumes.", "L.2 VOLUME I", "Volume I shall not exceed 50 pages.",
         "L.3 VOLUME II", "Volume II shall describe the management approach.", "L.4 VOLUME III", "Volume III is the price."]
SOW = ["C.1 SCOPE", "The contractor shall operate the ground segment.", "C.2 TASKS", "Task 1 is operations."]
PWS = ["PWS 1", "The contractor shall staff the help desk.", "PWS 2", "Hours are 0700 to 1900."]

app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Heron"); app.processEvents()
w.go("library"); app.processEvents()
lp = w.library_page

# ---- the Final RFP, then an amendment, and our own notes
F_L, F_SOW, F_PWS = pdf("Section_L.pdf", SEC_L), pdf("SOW.pdf", SOW), pdf("PWS.pdf", PWS)
FINAL = {"part_of": "Solicitation", "arrived_as": "Final RFP", "arrived_on": "2026-10-01"}
lp.add(paths=[F_L, F_SOW, F_PWS], choices={"Section_L.pdf": dict(FINAL, initial="L", type="Section L"),
                                           "SOW.pdf": dict(FINAL, initial="C", type="SOW"),
                                           "PWS.pdf": dict(FINAL, initial="P", type="PWS", role="reference")})
wait(lp)
NOTES = pdf("Our_notes.pdf", ["Notes from the kickoff.", "Win themes to come."])
lp.add(paths=[NOTES], choices={"Our_notes.pdf": {"category": "ours", "choice": "new"}})
wait(lp)
lib = DV.Library(ws.p("documents")).load()
dL = next(d for d in lib.all if d["name"] == "Section L"); dS = next(d for d in lib.all if d["name"] == "SOW")
dP = next(d for d in lib.all if d["name"] == "PWS")
check("before: Section L and the SOW build the matrix", lib.role_of(dL) == "matrix" and lib.role_of(dS) == "matrix", (lib.role_of(dL), lib.role_of(dS)))

# ---- the rules alone
check("the group line of a release stands for its package", DR.part_of_group(lib, DP.release_key("Solicitation", "Final RFP")) == "Solicitation"
      and DR.part_of_group(lib, DP.ISSUED) == "Solicitation" and DR.part_of_group(lib, "") == "")
check("a re-issue's suggested name", DR.suggest_name(lib, "Solicitation") == "Solicitation (re-issued)")
check("a name already a package is refused", DR.cancel(lib, None, "Solicitation", "Discussions & FPR") is None and not DR.is_cancelled(lib, "Solicitation"))
check("a package that does not exist is refused", DR.cancel(lib, None, "No such package", "Another") is None)

# ---- the right-click on the group line
lp.fill(); app.processEvents()
rows = [r for r in range(lp.table.rowCount()) if lp.table.item(r, 0) is not None and lp.table.item(r, 0).data(Qt.UserRole + 1) is not None]
keys = [lp.table.item(r, 0).data(Qt.UserRole + 1) for r in rows]
check("each group line carries its key", DP.release_key("Solicitation", "Final RFP") in keys and "" in keys, keys)
r0 = rows[keys.index(DP.release_key("Solicitation", "Final RFP"))]
at = lp.table.viewport().mapToGlobal(lp.table.visualRect(lp.table.model().index(r0, 0)).center())
m = DS.row_menu(lp, at, run=False)
check("right-click the Solicitation's line: Cancelled and re-issued... is its one item", m is not None and [a.text() for a in m.actions()] == ["Cancelled and re-issued..."],
      m and [a.text() for a in m.actions()])
ri = rows[keys.index("")]
at_i = lp.table.viewport().mapToGlobal(lp.table.visualRect(lp.table.model().index(ri, 0)).center())
check("... the Internal line has none", DS.row_menu(lp, at_i, run=False) is None)
rd = next(r for r in range(lp.table.rowCount()) if lp.table.item(r, 0) and lp.table.item(r, 0).data(Qt.UserRole) == dL["id"])
lp.table.selectRow(rd); app.processEvents()
at_d = lp.table.viewport().mapToGlobal(lp.table.visualRect(lp.table.model().index(rd, 0)).center())
md = DS.row_menu(lp, at_d, run=False)
check("... a document's row keeps its own menu", "Open" in [a.text() for a in md.actions()])

# ---- the window
dlg = RI.ReissueDialog(lp, "Solicitation")
dlg.show(); app.processEvents()
check("the window: the name suggested, the number empty, the tick shown and on", dlg.name.text() == "Solicitation (re-issued)"
      and dlg.number.text() == "" and dlg.use.isVisibleTo(dlg) and dlg.use.isChecked())
check("... with no number the tick cannot be used", not dlg.use.isEnabled())
dlg.number.setText("W912DY-25-R-0007"); app.processEvents()
check("... a number makes it usable", dlg.use.isEnabled() and dlg.ok.isEnabled())
dlg.name.setText("Discussions & FPR"); app.processEvents()
check("... a name already a package stops it and says why", not dlg.ok.isEnabled() and "already a package" in dlg.why.text())
dlg.name.setText("Solicitation (re-issued)"); app.processEvents()
dlg.grab().save(os.path.join(tmp, "reissue_window.png"))
check("... and comes back", dlg.ok.isEnabled() and dlg.values() == ("Solicitation (re-issued)", "W912DY-25-R-0007", True))
dlg.reject()

# ---- mark it
n = RI.cancel(lp, "Solicitation", "Solicitation (re-issued)", "W912DY-25-R-0007", True)
app.processEvents()
lib = DV.Library(ws.p("documents")).load()
dLc = lib.doc(dL["id"])
check("marked: the package's three documents", n == 3, n)
check("... each kept, marked cancelled with the package, no longer building the matrix", DR.cancelled_with(dLc) == "Solicitation"
      and lib.role_of(dLc) == "reference" and dLc["withdrawn"]["role"] == "matrix" and lib.role_of(lib.doc(dP["id"])) == "reference")
check("... our notes are not touched", not next(d for d in lib.all if d["name"] == "Our notes").get("withdrawn"))
check("... they stay in their release group", DP.of(lib, dLc) == DP.release_key("Solicitation", "Final RFP"))
check("the re-issue is a package with its number", "Solicitation (re-issued)" in DP.package_names(lib)
      and "W912DY-25-R-0007" in DP.numbers(lib, "W912DY-25-R-0007"))
check("... the old number is still left out of names", "W912DY-24-R-0001" in DP.numbers(lib, "W912DY-25-R-0007"), DP.numbers(lib, ""))
L2 = E.EffortList(LIST, "Heron").load()
check("the effort's solicitation number is the new one", L2.solicitation == "W912DY-25-R-0007", L2.solicitation)
lp.fill(); app.processEvents()
line = next(lp.table.item(r, 0) for r in range(lp.table.rowCount()) if lp.table.item(r, 0) is not None
            and lp.table.item(r, 0).data(Qt.UserRole + 1) == DP.release_key("Solicitation", "Final RFP"))
check("the group line says so, with how to undo it on hover", line.text().endswith("Cancelled, re-issued as Solicitation (re-issued)")
      and "Not cancelled" in line.toolTip(), line.text())
st = [lp.table.item(r, c).text() for r in range(lp.table.rowCount()) for c in range(lp.table.columnCount()) if lp.table.item(r, c)]
check("each document's row says Cancelled with Solicitation", sum(1 for t in st if t == "Cancelled with Solicitation") == 3, [t for t in st if "ancel" in t])
lp.grab().save(os.path.join(tmp, "documents_cancelled.png"))
m = DS.row_menu(lp, lp.table.viewport().mapToGlobal(lp.table.visualRect(lp.table.model().index(
    next(r for r in range(lp.table.rowCount()) if lp.table.item(r, 0) is line), 0)).center()), run=False)
check("its right-click now says Not cancelled", [a.text() for a in m.actions()] == ["Not cancelled"], [a.text() for a in m.actions()])

# ---- Add documents: Part of moves on; a re-issued file is a new version of the cancelled one
strip = ReleaseStrip(lib, ["Section_L_reissue.pdf"])
items = [strip.part.itemText(i) for i in range(strip.part.count())]
check("Part of no longer offers the Solicitation; the re-issue is guessed, as its Final RFP", "Solicitation" not in items
      and strip.part_name() == "Solicitation (re-issued)" and strip.release() == "Final RFP", (items, strip.part_name(), strip.release()))
F_L2 = pdf("Section_L_reissue_W912DY-25-R-0007.pdf", SEC_L[:3] + ["Volume I shall not exceed 40 pages."] + SEC_L[4:])
lib.numbers = DP.numbers(lib, "W912DY-25-R-0007")
plan = DI.plan(lib, [F_L2], DI.read)
check("the re-issued Section L is shown as like the cancelled one, a New version his pick (4.234.0, call b)", plan[0]["choice"] == "new" and plan[0]["doc"] == dL["id"],
      (plan[0]["choice"], plan[0].get("doc")))
PV.picked(plan)
dlgA = IntakeDialog(lp, plan, lib, lp.effort_rec()); dlgA.show(); app.processEvents()
check("... Add documents' line names the re-issue", dlgA.strip.part_name() == "Solicitation (re-issued)", dlgA.strip.part_name())
check("... its Purpose is the one Section L had, Customer document", dlgA.rows[0]["role"].currentData() == DV.use_key("matrix"),
      dlgA.rows[0]["role"].currentText())
dlgA.grab().save(os.path.join(tmp, "add_reissue.png"))
dlgA.reject()
RE = {"part_of": "Solicitation (re-issued)", "arrived_as": "Final RFP", "arrived_on": "2026-11-27"}
lp.add(paths=[F_L2], choices={os.path.basename(F_L2): dict(RE, choice="version", doc=dL["id"], compare=True)})
wait(lp)
lib = DV.Library(ws.p("documents")).load()
dLn = lib.doc(dL["id"])
check("added: Section L is back in force, building the matrix again", not dLn.get("withdrawn") and lib.role_of(dLn) == "matrix", dLn.get("withdrawn"))
check("... grouped under the re-issue", DP.of(lib, dLn) == DP.release_key("Solicitation (re-issued)", "Final RFP"), DP.of(lib, dLn))
check("... the SOW and PWS stay cancelled", DR.cancelled_with(lib.doc(dS["id"])) == "Solicitation" and DR.cancelled_with(lib.doc(dP["id"])) == "Solicitation")
check("the re-issue's next amendment is its own 0001", DP.next_number(lib, "Solicitation (re-issued)", "Amendment") == 1)
s = getattr(lp, "last_summary", None)
if s is not None:
    s.close()

# ---- Not cancelled
ok = RI.uncancel(lp, "Solicitation")
lib = DV.Library(ws.p("documents")).load()
check("Not cancelled: the two still marked are back, with the purpose each had", ok and not lib.doc(dS["id"]).get("withdrawn")
      and lib.role_of(lib.doc(dS["id"])) == "matrix" and lib.role_of(lib.doc(dP["id"])) == "reference" and not DR.is_cancelled(lib, "Solicitation"))
check("... the re-issue stays a package", "Solicitation (re-issued)" in DP.package_names(lib))
check("... the effort's number goes back, since nobody changed it", E.EffortList(LIST, "Heron").load().solicitation == "W912DY-24-R-0001",
      E.EffortList(LIST, "Heron").load().solicitation)

# ---- in a program: no menu
class P:
    lib = lib; host = w
    def effort_rec(self): return None
check("in a program the group line has no menu", RI.group_menu(P(), DP.release_key("Solicitation", "Final RFP"), run=False) is None)

print("PICTURES", tmp)
print(f"QT REISSUE 4870 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
