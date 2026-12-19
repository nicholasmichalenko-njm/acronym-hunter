"""4.187.4 (Shred walk 1, claude/stationkeeper-shred-one-menu-direction.md, "Walk 1"): SH4 the count line above the page
is the open document's as soon as another document opens (it kept the last one's until a piece was clicked); SH6 a new
version's page says how many of its sentences were reworded and that they wait in Documents > Changes, not only the new
ones outlined on the page (it said "1 piece changed or new" with a sentence reworded and one added); SH7 a new version
extracted while the effort is open is in Shred's list of documents at once (it came only after a restart). Fictional
(an Osprey Section L)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docintake as DI, docversions as DV, effort as E, workspace as W, pdfmini
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
from skqt import design as D
from skqt import shredpick as SP, shredmenu as SM
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Osprey"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
V1 = ["L.3 PROPOSAL VOLUMES", "Volume I Technical shall not exceed 50 pages.", "L.4 RISK MANAGEMENT",
      "The Offeror shall identify the five highest program risks.", "The Offeror shall name an owner for each risk.",
      "L.5 TRANSITION", "The Offeror shall describe its transition approach in ninety days."]
V2 = ["L.3 PROPOSAL VOLUMES", "Volume I Technical shall not exceed 40 pages.", "L.4 RISK MANAGEMENT",
      "The Offeror shall identify the five highest program risks.", "The Offeror shall name an owner for each risk.",
      "The Offeror shall describe a mitigation plan for each high risk.",
      "L.5 TRANSITION", "The Offeror shall describe its transition approach in ninety days."]
P1 = os.path.join(CD, "Osprey_Section_L.pdf"); pdfmini.write(P1, [V1], size=9)
P2 = os.path.join(CD, "Osprey_Section_L_Amd1.pdf"); pdfmini.write(P2, [V2], size=9)
PS = os.path.join(CD, "Osprey_SOW.pdf"); pdfmini.write(PS, [["C.1 SCOPE", "The contractor shall operate the ground station.",
                                                             "The contractor shall staff the station at all hours."]], size=9)
LIST = os.path.join(ED, "Osprey_Effort_List.xlsx"); L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Osprey")
lib0 = DV.Library(ws.p("documents")).load()
dL, _v = lib0.add(P1, DI.read(P1), doc_name="Section L", role="matrix", initial="L", dtype="Section L")
lib0.add(PS, DI.read(PS), doc_name="Statement of Work", role="matrix", initial="S", dtype="SOW")
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=120):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def settle():
    for _ in range(5):
        app.processEvents(); time.sleep(0.03)


w.open_effort("Osprey"); app.processEvents()
w.go("library"); app.processEvents()
SP.extract_paths(w, [p for _l, _d, p in SP.pending(w)], go=False)       # 4.234.0 (NR1): extracted when picked
check("both documents are extracted", wait(lambda: w.review is not None and not w.read_page.running()
                                           and sorted(w.review.files()) == ["Osprey_SOW.pdf", "Osprey_Section_L.pdf"]),
      w.review.files() if w.review else None)
w.go("assign"); settle()
pg = w.assign_page

# ------------------------------------------------------------------ SH4: the count line follows the open document
pg.files.setCurrentText("Osprey_Section_L.pdf"); settle()
rows = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]
pg.select(rows[1]["id"]); settle(); SM.pick(pg, "instruction"); settle()
pg.select(rows[2]["id"]); settle(); SM.pick(pg, "instruction"); settle()
check("SH4: Section L counts its two marks", "2 Response Instruction (L)" in pg.mark_count.text(), pg.mark_count.text())
pg.files.setCurrentText("Osprey_SOW.pdf"); settle()
check("SH4: the SOW opened: the count line is the SOW's at once, with no click", pg.file == "Osprey_SOW.pdf"
      and "Response Instruction" not in pg.mark_count.text(), pg.mark_count.text())
pg.files.setCurrentText("Osprey_Section_L.pdf"); settle()
check("SH4: ... and Section L's again when it opens", "2 Response Instruction (L)" in pg.mark_count.text(), pg.mark_count.text())

# ------------------------------------------------------------------ SH6: a reworded sentence is named on the new version
lib = DV.Library(ws.p("documents")).load()
lib.add(P2, DI.read(P2), doc_id=dL["id"], label="Amendment 1")
SP.take(w, dL["id"])                                                       # 4.234.0 (NR1): offered on Shred, read when picked
check("the amendment is extracted", wait(lambda: not w.read_page.running() and "Osprey_Section_L_Amd1.pdf" in w.review.files()),
      w.review.files())
w.go("assign"); settle()
check("SH7: the new version is in Shred's list of documents at once", pg.files.findText("Osprey_Section_L_Amd1.pdf") >= 0,
      [pg.files.itemText(i) for i in range(pg.files.count())])
pg.files.setCurrentText("Osprey_Section_L_Amd1.pdf"); settle()
added = [k for k, ch in pg.change_of.items() if ch["kind"] == "added"]
note = pg.note.text()
check("the added sentence is outlined as new", len(added) == 1, pg.change_of)
check("SH6: the line names the reworded sentence and where it waits", "1 reworded" in note and "Documents > Changes" in note, note)
check("SH6: ... and the new one on the page", "1 new" in note or "changed or new" in note, note)

print(f"\n{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
