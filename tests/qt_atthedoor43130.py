"""4.313.0 (UF-2, G8 and G9), offscreen: Add Documents says beside the Type that no tool will read files with no type, and
names a file that cannot be read. The type is still his to pick (N3), and an unreadable file is added only if asked.
Fictional (Heron)."""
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

IN = os.path.join(tmp, "inbox")
P1 = pdf(os.path.join(IN, "Heron Section L.pdf"), ["L.1 GENERAL", "The offeror shall submit two volumes."])
P2 = docx(os.path.join(IN, "Heron notes.docx"), ["Our own notes on the relay stations."])
BAD = os.path.join(IN, "Heron empty.docx"); open(BAD, "wb").close()


def window(paths, put_in=None):
    return AD.AddDialog(pg, DI.plan(pg.lib, list(paths), DI.read), pg.lib, pg.effort_rec(), put_in, ("Volume I Technical",))


dlg = window([P1, P2], "")
check("no type picked: the top line says no tool will read them", dlg.no_tool.isVisibleTo(dlg) and dlg.type.currentData() == "", dlg.no_tool.text())
check("... and they can still be added", dlg.ok.isEnabled() and dlg.ok.text() == "Add 2 documents", dlg.ok.text())
dlg.type.setCurrentIndex(dlg.type.findData("customer"))
check("a type picked: the words go", not dlg.no_tool.isVisibleTo(dlg))
dlg.rows[1]["typ"].pick("")
check("one file set to No type says it on its own row", dlg.rows[1]["says"].text() == "No tool will read it." and dlg.rows[1]["says"].isVisibleTo(dlg)
      and not dlg.no_tool.isVisibleTo(dlg) and not dlg.rows[0]["says"].isVisibleTo(dlg), dlg.rows[1]["says"].text())
dlg.type.setCurrentIndex(dlg.type.findData("")); dlg.rows[0]["typ"].pick("customer"); dlg.rows[1]["typ"].pick("reference")
check("every file has its own type: nothing is said on top", not dlg.no_tool.isVisibleTo(dlg))
dlg.reject()

dlg = window([P1, BAD], "")
r = dlg.rows[1]
check("an empty file is named at the door", r["what"].currentText() == "Cannot be read" and r["says"].text() == "Not read: it is empty.", (r["what"].currentText(), r["says"].text()))
check("... and left out unless asked", dlg.ok.text() == "Add 1 document" and dlg.result_plan()[1]["choice"] == "skip", dlg.ok.text())
r["what"].setCurrentIndex(1)
check("Add it anyway keeps the file, its reason still said", dlg.ok.text() == "Add 2 documents" and dlg.result_plan()[1]["choice"] == "new" and "empty" in r["says"].text(), dlg.ok.text())
dlg.reject()
dlg = window([BAD], "")
check("only an unreadable file: Add waits, and nothing says pick a type", not dlg.ok.isEnabled() and not dlg.no_tool.isVisibleTo(dlg))
dlg.reject()

print(f"AT THE DOOR 43130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
