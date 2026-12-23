"""4.313.0 (UF-2, G13), offscreen: a page that held Draft 1 goes on to Draft 2 when it comes in, on Formatting (Check a
Draft), Fix a Copy, Copy Review and the rest; an earlier draft picked on purpose stays. Fictional (Heron)."""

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
import deliverables as DL, docfolders as F, docintake as DI, docxw, effortfolders as EF, effortrec as RR, pdfmini, typemarks as T
from PySide6.QtCore import QMimeData, QUrl, Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import adddocs as AD
from skqt import design as D
from skqt import doctree as DT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def wait(cond, secs=60):
    t0 = time.time()
    while time.time() - t0 < secs and not cond():
        app.processEvents(); time.sleep(0.02)
    return cond()


def pdf(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True); pdfmini.write(path, [lines], size=9); return path


def docx(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = docxw.Doc(); [d.para(x) for x in lines]; d.save(path); return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
root = EF.root(w.effort_path)
w.go("library"); app.processEvents()
pg = w.library_page; pg.refresh(); app.processEvents()
lib = pg.lib
for _n, _k in T.OLD_STARTERS.items():                    # DF1: no longer made by the app; his own folders, given their types
    F.new_folder(lib, "", _n); T.set_folder_type(lib, _n, _k)
pg.fill_tree()
CUST = F.rel(lib, EF.folder(LIST, "customer", make=False))
os.makedirs(os.path.join(root, CUST, "Amendment 0001"))
rec = RR.Record(w.ws.root)
d_form = DL.add(rec, "Pricing Form", kind="Form"); DL.get(rec, d_form)["shred_kind"] = "form"; rec.save()


import docversions as DV, newestdraft as ND
VOLS = EF.folder(LIST, "volumes")


def file(name, text, doc_id=None):
    p = docx(os.path.join(VOLS, name), text)
    d, v = DV.Library(lib.folder).load(), None
    d, v = d.add(p, [{"x": x} for x in text], doc_id=doc_id, role="reference", category="ours")
    L2 = DV.Library(lib.folder).load(); L2.doc(d["id"])["draft"] = True; L2.save()
    return p, d["id"]


D1, did = file("Heron Volume I.docx", ["Our crew operates the northern stations."])
w.go("home"); app.processEvents()
pages = {"audit": lambda: w.audit_page.shown_path(), "prodfix": lambda: w.fixcopy_page.path, "techedit": lambda: w.techedit_page.draft.currentData()}
w.audit_page.refresh(); w.fixcopy_page.refresh(); w.fixcopy_page.files.setCurrentRow(0); w.techedit_page.refresh(); w.checks_page.refresh()
check("each page holds Draft 1", all(f() == D1 for f in pages.values()), {k: f() for k, f in pages.items()})
D2, _ = file("Heron Volume I v2.docx", ["Our crew operates the northern and southern stations."], did)
w.audit_page.refresh(); w.fixcopy_page.refresh(); w.techedit_page.refresh(); w.checks_page.refresh()
check("Draft 2 comes in: each page goes on to it", all(f() == D2 for f in pages.values()), {k: os.path.basename(f() or "") for k, f in pages.items()})
check("... Formatting's list holds Draft 2 in place of Draft 1", w.audit_page.paths() == [D2], w.audit_page.paths())
check("... Fix a Copy still lists both", {D1, D2} <= {w.fixcopy_page.files.item(i).data(Qt.UserRole) for i in range(w.fixcopy_page.files.count())})
te = w.techedit_page; te.draft.setCurrentIndex(te.draft.findData(D1)); te.refresh()
check("Draft 1 picked on purpose stays", te.draft.currentData() == D1)
te.draft.setCurrentIndex(te.draft.findData(D2)); te.refresh(); te.run(D2); had = bool(te.found)
D3, _ = file("Heron Volume I v3.docx", ["Our crew operates the northern, southern and western stations."], did)
if not had:
    te.found = [{"id": "x"}]; te.fill = lambda *a, **k: None
te.refresh()
check("findings open: Copy Review does not move away from them", te.draft.currentData() == D2, os.path.basename(te.draft.currentData()))
te.found = []; te._new_seen = {did: ND.DV._library(w.ws).doc(did)["versions"][1]["id"]}; te.refresh()
check("... with none open it does", te.draft.currentData() == D3, os.path.basename(te.draft.currentData()))
w.audit_page.files.setCurrentRow(0); w.audit_page.refresh(); w.audit_page.files.item(0).setSelected(True); w.audit_page.remove(); w.audit_page.refresh()
check("a file he removes from Formatting stays off", w.audit_page.paths() == [], w.audit_page.paths())
w.go("acronyms"); app.processEvents()
from skqt import draftreader as DRR
import toollists as TL
TL.add(w.ws, "acronyms", [did])
ap = w.acronym_page; ap.read_said.setText("Scan again reads: Draft 1 of Heron Volume I.")
DRR.install(w); DRR.show_line(w, True)
check("Decide's line names the newest draft again", ap.read_said.text().startswith("Scan again reads: ") and "Draft 1 of" not in ap.read_said.text(), ap.read_said.text())
ap.read_said.setText("Read at 09:15: Draft 1 of Heron Volume I.")
DRR.install(w); DRR.show_line(w, True)
check("... and keeps when it was read", ap.read_said.text().startswith("Read at 09:15: ") and "Draft 1 of" not in ap.read_said.text(), ap.read_said.text())

print(f"NEW DRAFT 43130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
