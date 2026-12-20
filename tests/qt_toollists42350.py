"""4.235.0 offscreen (step NR2 of the Documents hub, "Nothing runs by itself"; his card N1 of 2026-12-18 19:32 MT, "In each
tool, suggested by type"; calls c, d and g): Acronyms, Shred and Redlining each keep their own list of documents. A
document's type only suggests it there; nothing reads it until it is picked in the tool. Add from Documents... puts any
document on a list; a document can be on several lists or on none. An effort from before keeps what its tools already
read on their lists. Fictional (Osprey)."""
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
import docintake as DI, docversions as DV, effort as E, workspace as W, pdfmini, toollists as TL
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt import shredpick as SP
from skqt.mainwin import MainWindow

hangguard.arm("QT TOOL LISTS 42350", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Osprey"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
PL = os.path.join(CD, "Osprey_Section_L.pdf"); pdfmini.write(PL, [["L.3 VOLUMES", "The Integrated Master Schedule (IMS) shall be current."]], size=9)
PM = os.path.join(CD, "Osprey_Section_M.pdf"); pdfmini.write(PM, [["M.1 EVALUATION", "The Source Selection Authority (SSA) decides."]], size=9)
PN = os.path.join(CD, "Osprey_Notes.pdf"); pdfmini.write(PN, [["Notes", "The Ground Control Segment (GCS) is old."]], size=9)
LIST = os.path.join(ED, "Osprey_Effort_List.xlsx"); L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Osprey")
lib0 = DV.Library(ws.p("documents")).load()
dL, _v = lib0.add(PL, DI.read(PL), doc_name="Section L", role="matrix", initial="L", dtype="Section L")
dM, _v = lib0.add(PM, DI.read(PM), doc_name="Section M", role="matrix", initial="M", dtype="Section M")
dN, _v = lib0.add(PN, DI.read(PN), doc_name="Notes", role="not_needed", category="ours")
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Osprey"); app.processEvents()
# ---- Shred
w.go("assign"); app.processEvents()
pg = w.assign_page
items = [pg.files.itemText(i) for i in range(pg.files.count())]
check("Shred: nothing on its list yet; the Customer documents are suggested, then Add from Documents...",
      not SP.pending(w) and "Section L" + SP.SUGG in items and "Section M" + SP.SUGG in items and items[-1] == SP.ADD
      and not any(i.startswith("Notes") for i in items), items)
check("... and nothing is extracted", not w.read_page.running() and w.review is None)
pg.files.setCurrentText("Section L" + SP.SUGG); app.processEvents()
check("a suggested document picked goes on Shred's list and is extracted", TL.has(w.ws, "shred", dL["id"])
      and wait(lambda: w.review is not None and not w.read_page.running() and w.review.files() == ["Osprey_Section_L.pdf"]),
      w.review.files() if w.review else None)
from skqt import toolpick as TP
got = TP.rows(w, "shred")
check("Add from Documents lists what is not on the list, the suggested first", [g[1] for g in got] == [dM["id"], dN["id"]]
      and got[0][0] == TP.SUGGESTED and got[1][0] == TP.OTHERS, got)
check("... adding one puts it on the list, not extracted", TP.choose(pg, "shred", pick=[dN["id"]]) == [dN["id"]]
      and not w.read_page.running() and [d for _l, d, _p in SP.pending(w)] == [dN["id"]])
items = [pg.files.itemText(i) for i in range(pg.files.count())]
check("... Shred lists it as not extracted yet", "Notes" + SP.TAIL in items, items)

# ---- Acronyms
from skqt import acrdecidetab as DT, acrdoclist as AL
ap = w.acronym_page
w.go("acronyms"); app.processEvents()
DT.docs_again(ap, force=True)
box = ap.showing_box
texts = [box.itemText(i) for i in range(box.count())]
check("Acronyms: its own list starts empty; Customer documents are suggested in the Document list, then Add from Documents...",
      not TL.on(w.ws, "acronyms") and "Section L (suggested: Customer document)" in texts and texts[-1] == AL.ADD_WORDS
      and not any(t.startswith("Notes") for t in texts), texts)
check("... and nothing is scanned", ap.worker is None and not (ap.session.last_scan or {}).get("paths"))
check("Scan again with nothing on the list reads nothing", DT.read_again(ap) is None and ap.worker is None)
box.setCurrentIndex(box.findText("Section M (suggested: Customer document)")); app.processEvents()
check("a suggested document picked goes on Acronyms' list and is scanned", TL.has(w.ws, "acronyms", dM["id"])
      and wait(lambda: ap.worker is None and ap.session.results and "SSA" in set(ap.session.results.keys())),
      list(ap.session.results)[:8] if ap.session.results else None)
check("... the chooser goes back to All documents", box.currentIndex() == 0)
check("... only that document was read (Section L stays suggested)", "IMS" not in set(ap.session.results.keys())
      and AL.paths(ap) == [PM], AL.paths(ap))
check("a document can be on two lists or on one (Section L on Shred only, Section M on Acronyms only)",
      TL.has(w.ws, "shred", dL["id"]) and not TL.has(w.ws, "acronyms", dL["id"]) and not TL.has(w.ws, "shred", dM["id"]))

# ---- Redlining
lib = DV.Library(w.ws.p("documents")).load()
lib.set_returns(dN["id"], ["redline"]); lib.save()
w.go("redline"); app.processEvents()
rp = w.redline_page
check("Redlining: a document marked before its first look is on its list (call g)", [r[0] for r in rp.rows] == [dN["id"]] and not rp.sugg,
      (rp.rows, rp.sugg))
lib = DV.Library(w.ws.p("documents")).load()
lib.set_returns(dM["id"], ["redline"]); lib.save()
rp.refresh(); app.processEvents()
check("... one marked To redline later is suggested, not on the list", [r[0] for r in rp.rows] == [dN["id"]]
      and [r[0] for r in rp.sugg] == [dM["id"]] and rp.table.rowCount() == 2, (rp.rows, rp.sugg))
check("... its row has Add, and Add puts it on the list", rp.table.cellWidget(1, 3).text() == "Add" and rp.take_in(dM["id"])
      and [r[0] for r in rp.rows] == [dN["id"], dM["id"]] and not rp.sugg)

# ---- call g: an effort from before keeps what its tools read
ws2 = w.ws
ws2.set(TL.KEY, {})
SP.pending(w)
check("seeding: Shred's list gets what is already in the shred (Section L)", TL.on(ws2, "shred") == [dL["id"]], TL.on(ws2, "shred"))
AL.seed(ap)
check("... Acronyms' list gets the files of its last scan (Section M)", TL.on(ws2, "acronyms") == [dM["id"]], TL.on(ws2, "acronyms"))
check("... once: a document taken out stays out", TL.take_out(ws2, "acronyms", dM["id"]) and AL.seed(ap) == 0
      and not TL.on(ws2, "acronyms") and dM["id"] not in [d["id"] for d in TL.suggested(ws2, DV.Library(ws2.p("documents")).load(), "acronyms")])
w.close()
print(f"QT TOOL LISTS 42350 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
