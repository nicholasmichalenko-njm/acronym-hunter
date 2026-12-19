"""4.224.0 (Nicholas 2026-12-18: "I clicked and dragged a doc into the app before an effort was made. It asked me what I
wanted to do and I named the effort. It scanned the doc and says there is a doc in the effort but it is not at all in
the doc menu for the effort"), offscreen. A file dropped with nothing open, sent to Acronyms in a new effort named in
the drop's window, is put through Documents' Add documents window first and is listed in the effort's Documents; then
Acronyms reads it. The same with an effort already open. A drop on Check a document still changes nothing. Fictional
(Kestrel, Heron)."""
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
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import docxw, draftvols as DVL, homes as HM
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import adddocs as AD, doorsview as DV, librarypage as LP
from skqt.mainwin import MainWindow

hangguard.arm("QT DROP FILED 42240", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


ASKED = []


def _accept(dlg):
    ASKED.append([os.path.basename(dlg.plan[r]["path"]) for r in range(len(dlg.rows))])
    return QDialog.Accepted


AD.AddDialog.exec = _accept
LP.IntakeDialog.exec = lambda self: QDialog.Accepted
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def word(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    d = docxw.Doc(); d.heading("Kestrel Statement of Work", 1); d.rich([(text, None)]); d.save(p)
    return p


def names():
    return [x["name"] for x in DVL._library(w.ws).all]


def idle():
    ap = w.acronym_page
    return not w.library_page.running() and not (ap.worker is not None and ap.worker.isRunning()) if hasattr(ap, "worker") \
        else not w.library_page.running()


sow = word(os.path.join(tmp, "src", "Kestrel SOW.docx"), "The KRT team runs the KSAT link. The KRT is on call. " * 3)
check("nothing is open at the start", w.ws is None)
folder = os.path.join(tmp, "Efforts"); os.makedirs(folder)
got = DV.ask(w, [sow], answer=("acronyms", (HM.NEW_EFFORT, "Kestrel", folder)))
check("dropped with nothing open, Acronyms in a new effort named Kestrel: the effort is made and opened",
      got == "Kestrel" and w.effort_name == "Kestrel" and w.ws is not None, (got, w.effort_name))
check("... the file goes through Documents' Add documents window", wait(lambda: bool(ASKED)) and ASKED[0] == ["Kestrel SOW.docx"], ASKED)
wait(lambda: not w.library_page.running() and w.stack.currentWidget() is w.acronym_page); pump(20)
wait(idle); pump(20)
check("... and is listed in the effort's Documents", any(n.startswith("Kestrel SOW") for n in names()), names())
check("... then Acronyms reads it", w.stack.currentWidget() is w.acronym_page
      and "KRT" in (w.acronym_page.session.results if w.acronym_page.session else {}),
      (w.stack.currentWidget(), list((w.acronym_page.session.results or {}) if w.acronym_page.session else [])[:5]))

# an effort already open
ASKED.clear()
spec = word(os.path.join(tmp, "src", "Kestrel Spec.docx"), "The KPWR unit feeds the KRT. " * 3)
got = DV.ask(w, [spec], answer=("acronyms", (HM.HOME, "Kestrel")))
check("dropped with the effort open: it goes through Add documents too", wait(lambda: bool(ASKED)) and ASKED[0] == ["Kestrel Spec.docx"], ASKED)
wait(lambda: not w.library_page.running() and w.stack.currentWidget() is w.acronym_page); pump(20)
wait(idle); pump(20)
check("... and is listed in Documents", any(n.startswith("Kestrel Spec") for n in names()), names())
ASKED.clear()
from skqt import acrextras as AX
VER = []
AX.ask_version = lambda page, pairs: VER.append(len(pairs)) or "version"   # "A file read before": a new version of it
got = DV.ask(w, [spec], answer=("acronyms", (HM.HOME, "Kestrel"))); pump(20)
check("the same file dropped again is not added again: it is read at once (asked only whether it is a new version)", not ASKED and VER == [1]
      and sum(n.startswith("Kestrel Spec") for n in names()) == 1, (ASKED, names()))
wait(idle); pump(10)

# Check a document changes nothing
ASKED.clear()
before = len(names())
chk = word(os.path.join(tmp, "src", "Heron Note.docx"), "A short KRT note. " * 3)
DV.ask(w, [chk], answer=("check", (HM.HOME, "Kestrel"))); pump(20)
check("Check a document still adds nothing to Documents", not ASKED and len(names()) == before, (ASKED, names()))

n = sum(checks)
print(f"QT DROP FILED 42240 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
w.close(); app.quit()
sys.exit(0 if n == len(checks) else 1)
