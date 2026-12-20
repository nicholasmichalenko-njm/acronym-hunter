"""4.236.0 offscreen (step NR3 of the Documents hub, "Nothing runs by itself"; his card N2 of 2026-12-18 20:04 MT, "Ask,
listing what goes"; calls e and f): Take out of this tool... asks Remove them / Keep them, naming what the document left
there; Remove them takes Shred's pieces to the Trash (Restore puts them back) and Acronyms' finds out; Keep them leaves
them. A type change that leaves a tool's list asks the same. Fictional (Osprey)."""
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

hangguard.arm("QT TOOL OUT 42360", 600)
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
import toolout as TO
from skqt import toolask as TA, docmanage as DMG, typetags as TT, acrdoclist as AL
import doctrash as T
# ---- Shred: extract Section L, then take it out
w.go("assign"); app.processEvents()
pg = w.assign_page
pg.files.setCurrentText("Section L" + SP.SUGG); app.processEvents()
check("Section L is on Shred's list and extracted", wait(lambda: w.review is not None and not w.read_page.running()
      and w.review.files() == ["Osprey_Section_L.pdf"]))
n0 = sum(1 for it in w.review.M.items if it.get("file") == "Osprey_Section_L.pdf" and it.get("header") != "Yes")
lib = DV.Library(w.ws.p("documents")).load()
info = TO.goes(w.ws, lib, w.review.M, ap.session if (ap := w.acronym_page) else None, "shred", dL["id"])
check("the question names what goes (pieces of the shred)", n0 > 0 and info["count"] == n0
      and f"{n0} piece" in TO.question(info) and "Remove them?" in TO.question(info) and "Trash" in TO.question(info), (n0, info))
pg.files.setCurrentText("Osprey_Section_L.pdf"); app.processEvents()
check("Shred's document list knows the document picked (for its right-click)", SP.doc_of(pg) == dL["id"], SP.doc_of(pg))
check("Keep them takes it off the list and leaves its pieces", TA.take_out(w, "shred", dL["id"], answer=TA.KEEP) == TA.KEEP
      and not TL.has(w.ws, "shred", dL["id"]) and sum(1 for it in w.review.M.items if it.get("file") == "Osprey_Section_L.pdf") >= n0)
TL.add(w.ws, "shred", [dL["id"]])
check("Remove them takes its pieces out of the shred, into the Trash", TA.take_out(w, "shred", dL["id"], answer=TA.REMOVE) == TA.REMOVE
      and not TL.has(w.ws, "shred", dL["id"]) and not any(it.get("file") == "Osprey_Section_L.pdf" for it in w.review.M.items)
      and not any(r and r[0] == "Osprey_Section_L.pdf" for r in w.review.M.sources))
ent = [e for e in T.entries(w.ws) if e["kind"] == "pieces"]
check("... the Trash holds them", len(ent) == 1 and "taken out of Shred" in ent[0]["name"], ent)
DMG.restore(w.library_page, ent[0]["id"]); app.processEvents()
check("... Restore puts the pieces and the document on Shred's list back", TL.has(w.ws, "shred", dL["id"])
      and sum(1 for it in w.review.M.items if it.get("file") == "Osprey_Section_L.pdf" and it.get("header") != "Yes") == n0
      and any(r and r[0] == "Osprey_Section_L.pdf" for r in w.review.M.sources))

# ---- Acronyms: scan Section M, then take it out
w.go("acronyms"); app.processEvents()
from skqt import acrdecidetab as DT
DT.docs_again(ap, force=True)
box = ap.showing_box
box.setCurrentIndex(box.findText("Section M (suggested: Customer document)")); app.processEvents()
check("Section M scanned on Acronyms' list", wait(lambda: ap.worker is None and "SSA" in set((ap.session.results or {}).keys())))
DT.docs_again(ap, force=True)
k = next((i for i in range(box.count()) if str(box.itemData(i) or "") == "Osprey_Section_M.pdf"), -1)
box.blockSignals(True); box.setCurrentIndex(k); box.blockSignals(False)
check("the Document chooser knows the document picked (for its right-click)", AL.doc_of(ap) == dM["id"],
      [(box.itemText(i), box.itemData(i)) for i in range(box.count())])
box.blockSignals(True); box.setCurrentIndex(0); box.blockSignals(False)
lib = DV.Library(w.ws.p("documents")).load()
info = TO.goes(w.ws, lib, None, ap.session, "acronyms", dM["id"])
check("the question names the acronym finds", info["count"] > 0 and "acronym find" in TO.question(info), info)
check("Remove them takes its finds out", TA.take_out(w, "acronyms", dM["id"], answer=TA.REMOVE) == TA.REMOVE
      and "SSA" not in set((ap.session.results or {}).keys()) and not TL.has(w.ws, "acronyms", dM["id"]))

# ---- Redlining
lib = DV.Library(w.ws.p("documents")).load(); lib.set_returns(dN["id"], ["redline"]); lib.save()
w.go("redline"); app.processEvents()
rp = w.redline_page; rp.refresh(); app.processEvents()
check("Redlining's row has Take out of Redlining...", [r[0] for r in rp.rows] == [dN["id"]])
rp.tool_answer = TA.REMOVE
rp.row_menu(0, pick="Take out of Redlining..."); app.processEvents()
check("... which takes it off the list, and it is not suggested again", not rp.rows and not rp.sugg and not TL.has(w.ws, "redline", dN["id"]), (rp.rows, rp.sugg))

# ---- a type change while on a list (call f)
TL.add(w.ws, "shred", [dL["id"]])
w.go("library"); app.processEvents()
lp = w.library_page; lp.refresh(); app.processEvents()
lp.tool_answer = TA.KEEP
TT.set_type(lp, "customer", [dL["id"]]); app.processEvents()
lib = DV.Library(w.ws.p("documents")).load()
check("unticking Customer document asks; Keep them leaves it in Shred with its pieces", "customer" not in __import__("typemarks").of(lib, lib.doc(dL["id"]))
      and TL.has(w.ws, "shred", dL["id"]) and any(it.get("file") == "Osprey_Section_L.pdf" for it in w.review.M.items))
TT.set_type(lp, "customer", [dL["id"]]); app.processEvents()
lp.tool_answer = TA.REMOVE
TT.set_type(lp, "customer", [dL["id"]]); app.processEvents()
check("... Remove them takes it out of Shred", not TL.has(w.ws, "shred", dL["id"])
      and not any(it.get("file") == "Osprey_Section_L.pdf" for it in w.review.M.items))
before = {dN["id"]: ["redline"]}
check("a document on no list is not asked about", TA.type_changed(w, [dN["id"]], before, answer=TA.REMOVE) == {})
w.close()
print(f"QT TOOL OUT 42360 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
