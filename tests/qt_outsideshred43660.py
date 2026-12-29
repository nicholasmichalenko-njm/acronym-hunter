"""4.366.0 offscreen (open item 293): shredding after a matrix started from theirs. The matrix is open but no customer
document is in it, so Shred's list starts with nothing chosen; the first document can be picked, by the person's own
click, and its pages show when it is read. With no, one and two documents, and after the start is undone. Found in the
built app on 2026-12-28. Fictional content (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docintake as DI, docversions as DV, effort as E, pdfmini, workspace as W
import outside_fixture as K
import outsideplan as OP
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as D, shredpick as SP
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
X = K.book(os.path.join(tmp, "Capture matrix.xlsx"))
DOCS = {"Kestrel_Section_L.pdf": ["L.2 DUE DATE", K.SAYS, "L.5.1 TECHNICAL", K.L51], "Kestrel_SOW.pdf": ["4.3.1 CARGO", K.CARGO, "4.8.1 UPLINK", K.UPLINK]}


def effort(name, files):
    """An effort whose Documents hold these customer documents, none of them shredded."""
    d = os.path.join(tmp, name); cust = os.path.join(d, "Customer documents"); os.makedirs(cust)
    L = E.EffortList(os.path.join(d, f"{name}_Effort_List.xlsx"), name); L.pending = True; L.save()
    reg.put(name, path=L.path, customer_dir=cust)
    lib = DV.Library(W.Workspace(W.data_dir_for(L.path), name).p("documents")).load()
    for f in files:
        p = os.path.join(cust, f); pdfmini.write(p, [DOCS[f]], size=9)
        lib.add(p, DI.read(p), doc_name=f[:-4].replace("_", " "), role="matrix", initial=f[8], dtype="Section L" if "Section" in f else "SOW")


one, two = list(DOCS)[:1], list(DOCS)
effort("Osprey", []); effort("Kestrel", one); effort("Heron", two); effort("Merlin", one)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
sp = w.assign_page


def pump(secs=0.3):
    t = time.time()
    while time.time() - t < secs:
        app.processEvents(); time.sleep(0.01)


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def start(name):
    """Their matrix brought in to an effort with nothing shredded, then Shred."""
    w.open_effort(name); w.go("matrix"); pump()
    w.matrix_page.bring_in(X, accept=True); pump()
    w.go("assign"); pump()


def click(text):
    """Pick a line of the document list the way a person does: open the list, click the line."""
    k = next(i for i in range(sp.files.count()) if sp.files.itemText(i).startswith(text))
    sp.files.showPopup(); pump(0.1)
    v = sp.files.view(); v.scrollTo(v.model().index(k, 0)); pump(0.1)
    QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, v.visualRect(v.model().index(k, 0)).center()); pump(0.1)


def shows(f):
    """The document's page is on the screen, with its pieces boxed."""
    return sp.file == f and sp.files.currentText() == f and bool(sp.pdf) and bool(sp.view.boxes)


def read(f):
    return wait(lambda: not w.read_page.running() and f in w.review.files()) and (pump(0.5) or True)


# ------------------------------------------------------------------ no document
start("Osprey")
check("no document: nothing chosen, and the list says so", sp.files.currentIndex() == -1 and sp.files.placeholderText() == "No documents on Shred yet",
      (sp.files.currentText(), sp.files.placeholderText()))
check("the page asks for a document and shows none", "choose the documents" in sp.note.text() and not sp.file, (sp.note.text(), sp.file))

# ------------------------------------------------------------------ one document
start("Kestrel")
check("one document: nothing chosen, and the list asks for a pick", sp.files.currentIndex() == -1 and sp.files.placeholderText() == "Pick a document to shred",
      (sp.files.currentText(), sp.files.placeholderText()))
w.go("matrix"); w.go("assign"); pump()
check("still nothing chosen on coming back", sp.files.currentIndex() == -1, sp.files.currentText())
click("Kestrel Section L")
check("a click on the only document shreds it", w.read_page.running() or w.review.files() == one, w.review.files())
check("... and its page shows when it is read", read(one[0]) and shows(one[0]), (sp.file, sp.files.currentText(), sp.pdf, len(sp.view.boxes)))
check("their rows are still there, marked", len(OP.theirs(w.review.M)) == 9)
w.go("matrix"); w.matrix_page.refresh(); pump()
check("Matrix offers the rows found in it", w.matrix_page.theirs_line.isVisible() and "are in the documents shredded" in w.matrix_page.theirs_line.b.text(),
      w.matrix_page.theirs_line.b.text())

# ------------------------------------------------------------------ two documents, the second first
start("Heron")
check("two documents: nothing chosen", sp.files.currentIndex() == -1, sp.files.currentText())
click("Kestrel SOW")
check("the second document is read and its page shows", read(two[1]) and shows(two[1]), (sp.file, sp.files.currentText(), sp.pdf, len(sp.view.boxes)))
click("Kestrel Section L")
check("then the first, and its page shows", read(two[0]) and shows(two[0]), (sp.file, sp.files.currentText(), sp.pdf, len(sp.view.boxes)))
click(two[1])
check("back to the second", shows(two[1]), sp.file)

# ------------------------------------------------------------------ the start undone, then the document shredded
start("Merlin")
w.undo_here(); pump(); w.go("assign"); pump()
check("undone to nothing: nothing chosen", not w.review.M.items and sp.files.currentIndex() == -1, sp.files.currentText())
click("Kestrel Section L")
check("... and the document can be shredded and shows", read(one[0]) and shows(one[0]), (sp.file, sp.files.currentText(), len(sp.view.boxes)))
w.close()

print(f"QT OUTSIDE SHRED 43660 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
import hangguard
hangguard.end(0 if all(checks) else 1)
