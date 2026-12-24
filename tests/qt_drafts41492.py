"""4.149.2 (Nicholas 2026-12-07, "build both", open items 111 and 113): the Drafts folder set before the response
structure stays in use after it is built (each Word file a row beside the volumes'), and a Word file in Our Documents
has Read as a draft on its right-click menu, ticked when on, that Drafts reads. Offscreen, on an effort read from the
fictional RFP with a two-volume outline. Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, docxw, draftvols as DV, acrcarry as AC, docversions as DVS
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import docstatus as DS
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws0 = W.Workspace(W.data_dir_for(LIST), "Kestrel")


def draft(path, heads, words=40):
    doc = docxw.Doc()
    for h in heads:
        doc.heading(h, 1); doc.rich([(" ".join(["kestrel"] * words), None)])
    doc.save(path)
    return path


# the Drafts folder, set while there was no structure
F = os.path.join(tmp, "drafts"); os.makedirs(F)
loose = draft(os.path.join(F, "Early thermal.docx"), ["Thermal Approach"])
DV.set_folder(ws0, DV.LOOSE, F)
# a Word file in Our Documents that is not marked a draft (filed before 4.149.1, say)
ref = draft(os.path.join(tmp, "Plan notes.docx"), ["Management Plan"])
AC.add_documents({"path": LIST}, [ref], what="ours")
_lib = DVS.Library(ws0.p("documents")).load()
for _d in _lib.all:
    DV.set_draft(_lib, _d, False)
cust = draft(os.path.join(tmp, "Customer memo.docx"), ["Section L"])
AC.add_documents({"path": LIST}, [cust], what="reference")
ws0.set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk\nVolume II Management\n2.1 Management Plan")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page)
M = w.review.M
check("the effort has a response structure now", M is not None and M.outline and DV.LOOSE not in DV.volumes(M))
import draftoffer as DO
# 4.174.0 (DH5; his card D2): the folder is not read; its file is offered, and filed with File as the next draft
check("the Drafts folder set before the structure still offers its file", [o["path"] for o in DO.offers(w.ws, M)] == [loose]
      and not any(r["file"] for r in DV.drafts(w.ws, M)))
check("... filed, it is a draft on Documents named by its file", DO.file_all(w.ws, M) == 1)
rows = DV.drafts(w.ws, M)
check("... and it is read after the volumes", os.path.basename(rows[-1]["file"] or "") == "Early thermal.docx"
      and rows[-1]["volume"] == "Early thermal", [(r["volume"], r["file"]) for r in rows])
got = DV.read_all(M, w.ws)
lr = next(r for r in got if r["volume"] == "Early thermal")
check("... read, by its own headings when the structure's are not in it", lr["rep"] is not None and lr["said"], lr["said"])

w.go("drafts"); app.processEvents()
pg = w.drafts_page
seen = {}
import skqt.draftfolders as DF
DF.ask = lambda parent, vols, cur: seen.setdefault("v", list(vols)) and None
pg.edit_folders()
check("Volume folders still offers the Drafts folder beside the volumes", seen.get("v", [])[-1:] == [DV.LOOSE]
      and len(seen["v"]) == len(DV.volumes(M)) + 1, seen)

w.go("library"); app.processEvents()
lp = w.library_page
lib = lp.lib
d = next(x for x in lib.all if "Plan notes" in (x.get("name") or "") or any("Plan notes" in (v.get("file") or "") for v in x["versions"]))
check("a file in Our Documents not marked is not read as a draft", d.get("category") == "ours" and not d.get("draft")
      and not any("Plan notes" in p for p in DV.marked(w.ws)))
c = next(x for x in lib.all if x is not d)
lp.fill(); app.processEvents(); lp.select(c["id"]); app.processEvents()
def type_acts():
    m = DS.row_menu(lp, None, run=False)
    sub = next(a.menu() for a in m.actions() if a.text() == "Type")
    return {a.text(): a for a in sub.actions() if a.text()}


# 4.172.0 (DH3): Read as a draft is Type > Deliverable Draft, one of the eight types; the saved word (draft) is the same
check("a customer's document cannot be a Draft, and its menu says why", not type_acts()["Deliverable Draft"].isEnabled() and "Word file" in type_acts()["Deliverable Draft"].toolTip())
lp.fill(); app.processEvents(); lp.select(d["id"]); app.processEvents()
acts = type_acts()
check("its right-click menu has Type > Deliverable Draft, not ticked", acts["Deliverable Draft"].isCheckable() and acts["Deliverable Draft"].isEnabled()
      and not acts["Deliverable Draft"].isChecked(), list(acts))
from skqt import draftofask as _DOA                           # 4.193.0 (DV2): ticking Draft asks Draft of first
_DOA.choose = lambda page, d, current=None, answer=None, run=True: answer or "*whole"
acts["Deliverable Draft"].trigger(); app.processEvents()
d = lp.lib.doc(d["id"])
check("ticked, Drafts reads it", d.get("draft") and any("Plan notes" in p for p in DV.marked(w.ws))
      and any("Plan notes" in (r["file"] or "") for r in DV.drafts(w.ws, M)), DV.marked(w.ws))
check("... and the mark is kept with the effort", any(x.get("draft") for x in DVS.Library(w.ws.p("documents")).load().all))
lp.select(d["id"]); app.processEvents()
a = type_acts()["Deliverable Draft"]
check("the menu shows it ticked", a.isChecked())
a.trigger(); app.processEvents()
check("unticked, it is no longer read", not any("Plan notes" in p for p in DV.marked(w.ws)))
w.close()
n = sum(checks)
print(f"QT DRAFTS 41492 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
