"""4.313.0 (UF-2, G12), offscreen: after files are added, after the last piece in Shred and after the last find, one line names
the next step with one button. It is hidden while there is anything left here. Fictional (Heron)."""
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



from skqt import nextline as NL


def add(paths, kind):
    plan = DI.plan(pg.lib, list(paths), DI.read)
    d = AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), "", ("Volume I Technical",)); d.type.setCurrentIndex(d.type.findData(kind))
    out = d.result_plan(); d.deleteLater()
    pg._plan, pg.focus = out, True
    made = DI.apply(pg.lib, out, "")
    pg._added(made, [])
    app.processEvents()
    return made


w.go("library"); app.processEvents()
check("nothing added: no line", getattr(w, "next_line", None) is None or not w.next_line.isVisibleTo(w))
made = add([P2], "")
check("a file added with no type: one line says so, with the types on its button", w.next_line.isVisibleTo(w) and w.next_line.button.text() == "Pick the type"
      and "no tool reads it" in w.next_line.say.text(), w.next_line.say.text())
m = NL.pick_type(w, [made[0][0]["id"]], run=False)
next(a for a in m.actions() if a.text() == "Reference").trigger(); app.processEvents(); NL.show(w)
check("... a type picked: the line goes", T.of(pg.lib, pg.lib.doc(made[0][0]["id"])) == ["reference"] and not w.next_line.isVisibleTo(w), T.of(pg.lib, pg.lib.doc(made[0][0]["id"])))
add([P1], "customer")
check("a customer document added: Shred is next", w.next_line.isVisibleTo(w) and w.next_line.got[2] == ("page", "assign"), w.next_line.got)
w.next_line.button.click(); app.processEvents()
check("... its button opens Shred, and nothing was read by itself", w.stack.currentWidget() is w.assign_page and w.review is None)
w.go("library"); app.processEvents()
check("... said once: back on Documents it is gone", not w.next_line.isVisibleTo(w))

w.read_page.read([P1], os.path.join(root, "Heron_Compliance_Matrix.xlsx"))
check("read", wait(lambda: w.review is not None and not w.read_page.running() and w.review.M.items))
w.go("assign"); app.processEvents()
M, ap = w.review.M, w.assign_page
import compmark as CM
rows = CM.open_rows(M, ap.file)
check("pieces left in Shred: no line", rows and not w.next_line.isVisibleTo(w), (ap.file, len(rows)))
for it in rows:
    it["decision"] = "Drop"
w.finish_line.refresh(); app.processEvents()
check("the last piece decided: the line names what is next", w.next_line.isVisibleTo(w) and "Every piece" in w.next_line.say.text(), w.next_line.say.text())
rows[0]["decision"] = ""
w.finish_line.refresh(); app.processEvents()
check("a piece opened again: the line goes", not w.next_line.isVisibleTo(w))

print(f"QT NEXT LINE 43130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
