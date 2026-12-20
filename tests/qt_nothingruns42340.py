"""4.234.0 offscreen (step NR1 of the Documents hub, "Nothing runs by itself"; his cards N1, N3 and N4 of 2026-12-18 and
calls a and b): adding a document starts no tool. The window's timer extracts nothing and scans nothing for acronyms;
a document is extracted when picked on Shred and scanned when picked on Acronyms; a new version is offered on Shred and
read when picked; a new draft is offered under the Acronyms tabs ("is new", Check it) and read only when pressed. Add
documents never guesses a type or a version: Type starts on No type unless the folder gives one, and a file that looks
like a document here says so but is added as a new document. The watch adds a file outside the customer's folder with
no type. Replaces qt_acrauto460 (4.6.0: the customer's documents were scanned as soon as they were in). Fictional (Osprey)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import docintake as DI, docversions as DV, effort as E, workspace as W, pdfmini, typemarks as T
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt import shredpick as SP
from skqt.mainwin import MainWindow

hangguard.arm("QT NOTHING RUNS 42340", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Osprey"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
V1 = ["L.3 PROPOSAL VOLUMES", "Volume I Technical shall not exceed 50 pages. The Integrated Master Schedule (IMS) shall be current.",
      "L.4 RISK MANAGEMENT", "The Offeror shall identify the five highest program risks."]
V2 = V1 + ["The Offeror shall describe a mitigation plan for each high risk."]
P1 = os.path.join(CD, "Osprey_Section_L.pdf"); pdfmini.write(P1, [V1], size=9)
P2 = os.path.join(CD, "Osprey_Section_L_Amd1.pdf"); pdfmini.write(P2, [V2], size=9)
LIST = os.path.join(ED, "Osprey_Effort_List.xlsx"); L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Osprey")
lib0 = DV.Library(ws.p("documents")).load()
dL, _v = lib0.add(P1, DI.read(P1), doc_name="Section L", role="matrix", initial="L", dtype="Section L")
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def tick(n=3):
    for _ in range(n):
        w.rd_timer.timeout.emit(); app.processEvents(); time.sleep(0.05)


w.open_effort("Osprey"); app.processEvents()
w.go("library"); app.processEvents()
tick()
ap = w.acronym_page
check("N1: the window's timer extracts nothing (a Customer document waits)", not w.read_page.running() and w.review is None
      and dL["id"] in [d for _l, d, _p in SP.pending(w)] + [d for _l, d in getattr(SP, "suggested", lambda h: [])(w)])
check("N1: ... and scans nothing for acronyms", ap.worker is None and not ((ap.session.last_scan or {}).get("paths") if ap.session else None))
src = open(os.path.join(os.path.dirname(HERE), "skqt", "mainwin.py"), encoding="utf-8").read()
check("... the timer calls neither the extract nor the scan", "auto_tick" not in src and "auto_scan" not in src
      and not hasattr(SP, "auto_tick") and not hasattr(SP, "auto_scan"))
w.go("assign"); app.processEvents()
pg = w.assign_page
lab0 = "Section L" + getattr(SP, "SUGG", SP.TAIL)          # 4.235.0 (NR2): suggested until it is on Shred's list
check("Shred lists it to pick", pg.files.findText(lab0) >= 0, [pg.files.itemText(i) for i in range(pg.files.count())])
pg.files.setCurrentText(lab0); app.processEvents()
check("picked, it is extracted", wait(lambda: w.review is not None and not w.read_page.running()
                                      and w.review.files() == ["Osprey_Section_L.pdf"]), w.review.files() if w.review else None)
tick()
check("extracted, nothing scans it for acronyms by itself", ap.worker is None and not ((ap.session.last_scan or {}).get("paths") if ap.session else None))

# ---- N4: a new version is offered on Shred, read when picked
lib = DV.Library(ws.p("documents")).load()
lib.add(P2, DI.read(P2), doc_id=dL["id"], label="Amendment 1")
w.go("library"); app.processEvents(); tick()
check("N4: a new version is not read by itself", not w.read_page.running() and "Osprey_Section_L_Amd1.pdf" not in w.review.files())
w.go("assign"); app.processEvents()
lab = "Section L" + SP.NEW
check("N4: ... Shred lists it as new, to pick", pg.files.findText(lab) >= 0 and SP.offers(w) == [(lab, dL["id"])],
      [pg.files.itemText(i) for i in range(pg.files.count())])
pg.files.setCurrentText(lab); app.processEvents()
check("N4: picked, the new version is read into the shred", wait(lambda: not w.read_page.running()
                                                                  and "Osprey_Section_L_Amd1.pdf" in w.review.files()), w.review.files())
check("... and is offered no more", wait(lambda: not SP.offers(w), 10), SP.offers(w))

# ---- Acronyms: scanned when he picks the document (Decide's Select a file)
from skqt import acrselect as SL
w.go("acronyms"); app.processEvents()
got = SL.files(ap)
check("Acronyms' Select a file lists the effort's document", [n for _k, n, _p in got] == ["Osprey_Section_L_Amd1.pdf"], got)
SL.read(ap, got)
check("... and scans it once picked", wait(lambda: ap.worker is None and ap.session.results) and "IMS" in set(ap.session.results.keys()),
      list(ap.session.results)[:10] if ap.session.results else None)

# ---- N3 and call b: Add documents guesses no type and no version
LK = os.path.join(tmp, "Osprey_Section_L_copy.pdf"); pdfmini.write(LK, [V1 + ["L.6 ORAL PRESENTATION", "The Offeror shall present its approach orally in sixty minutes."]], size=9)
RF = os.path.join(tmp, "Osprey_RFP_Notes.pdf"); pdfmini.write(RF, [["Notes on the RFP and the customer's amendment."]], size=9)
lib = DV.Library(ws.p("documents")).load()
plan = DI.plan(lib, [LK, RF])
check("call b: a file that looks like a document here is planned as a new document, the likeness kept",
      plan[0]["choice"] == "new" and plan[0]["best"] and plan[0]["best"][0]["id"] == dL["id"], (plan[0]["choice"], plan[0]["best"]))
check("... a file added before from this very place is still its next version (the same file, not a likeness)",
      DI.plan(lib, [lib.path_of(lib.latest(dL))])[0]["choice"] in ("version", "skip", "replace"))
from skqt import adddocs as AD
lp = w.library_page
T.set_folder_type(lib, "Customer documents", "customer")     # this fixture's customer folder, as Documents sets it
dlg = AD.AddDialog(lp, plan, lib, None, put_in="")
check("N3: Add documents starts on No type outside a folder with a type", dlg.type.currentText() == "No type" and dlg.type.currentData() == ""
      and dlg.type_of(0) == "" and dlg.type_of(1) == "", (dlg.type.currentText(), dlg.type_of(0)))
check("call b: the row says it looks like a version, and starts as New document", dlg.kind(0) == "new"
      and dlg.rows[0]["what"].currentText() == "New document, looks like a version of Section L", dlg.rows[0]["what"].currentText())
check("... the version is still there to pick", any(dlg.rows[0]["what"].itemData(k) == ("version", dL["id"]) for k in range(dlg.rows[0]["what"].count())))
res = dlg.result_plan()
check("No type adds the file with no mark", res[1]["role"] == "not_needed" and res[1]["choice"] == "new")
cust = next((p for p in dlg.places if T.gives(lib, p) == "customer"), None)
if cust is not None:
    dlg.put.setCurrentIndex(dlg.put.findData(cust)); app.processEvents()
check("N3: a folder with a type gives it (the customer's folder: Customer document)", cust is not None and dlg.type.currentData() == "customer",
      (cust, dlg.type.currentData()))
dlg.close()
src = open(os.path.join(os.path.dirname(HERE), "skqt", "watchauto.py"), encoding="utf-8").read()
check("N3: the watch adds a file outside the customer's folder with no type", 'role="matrix" if cust else "not_needed"' in src)
w.close()
print(f"QT NOTHING RUNS 42340 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
