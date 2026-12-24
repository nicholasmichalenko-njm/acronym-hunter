"""4.312.0 (UF-1, G10), offscreen: in Add Documents a file that looks like a document here has one button, Yes, it's a new
version. It is still his to say: untouched, the file is added as a new document. Fictional (Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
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
TEXT = ["L.1 GENERAL", "The offeror shall submit two volumes.", "The technical volume shall not exceed 40 pages.",
        "The offeror shall describe the approach to relay operations.", "The offeror shall identify key personnel."]
P1 = pdf(os.path.join(IN, "Heron Section L.pdf"), TEXT)
P2 = pdf(os.path.join(IN, "a1", "Heron Section L Amd 1.pdf"), [x.replace("40", "45") for x in TEXT])
P3 = pdf(os.path.join(IN, "Heron site visit.pdf"), ["Site visit", "Bring a badge to the north gate at nine."])
P4 = docx(os.path.join(IN, "Heron Volume I.docx"), TEXT + ["Our relay crew operates the northern stations."])


def window(paths, put_in=None, vols=("Volume I Technical", "Volume II Cost")):
    plan = DI.plan(pg.lib, list(paths), DI.read)
    return AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), put_in, vols)


got = lib.add(P1, DI.read(P1), doc_name="Section L", role="matrix", initial="L", dtype="Section L"); lib.save(); d1 = got[0]
d = window([P2, P3])
d.show(); app.processEvents()
r2, r3 = d.rows
L_AS = "Version of Section L"
check("the row that looks like Section L says so and offers it as a version (4.337.0: in its one chooser)", r2["what"].isVisibleTo(d)
      and r2["what"].findText(L_AS) > 0, r2["what"].currentText())
check("... it still says New Document until it is picked", d.kind(0) == "new" and r2["what"].currentText() == "New Document (looks like Section L)", r2["what"].currentText())
check("the other file has nothing to pick", not r3["what"].isVisibleTo(d))
r2["what"].setCurrentIndex(r2["what"].findText(L_AS)); app.processEvents()
check("one pick: a version of Section L, its type from it, ready to compare", tuple(r2["what"].currentData()) == ("version", d1["id"])
      and r2["typ"].currentText() == "Customer Doc" and not r2["typ"].isEnabled() and d.compare_with(0) is not None)
r2["what"].setCurrentIndex(0); app.processEvents()
check("... changed back, it is a new document again, its type its own", d.kind(0) == "new" and r2["typ"].isEnabled() and d.compare_with(0) is None)
r2["what"].setCurrentIndex(r2["what"].findText(L_AS)); app.processEvents()
p = d.result_plan()
check("the plan adds it as that document's version", p[0]["choice"] == "version" and p[0]["doc"] == d1["id"] and p[1]["choice"] == "new", [(x["choice"], x["doc"]) for x in p])
d.close()
d = window([P4]); d.show(); app.processEvents()
r = d.rows[0]
r["typ"].pick("draft"); app.processEvents()
check("a Draft that quotes the customer is never asked to be the customer's version", not r["what"].currentText().startswith("Version of") and d.kind(0) == "new", r["what"].currentText())
d.close()

print(f"QT YES VERSION {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
