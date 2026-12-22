"""Program documents filed in Documents (Nicholas 2026-12-21: "when I clicked on the acronyms process and said I was
doing it on a program doc, I didn't see that it populated the documents panel for the program"), offscreen. A file sent
to Acronyms in a new program, and again with the program open, goes through the program's Add documents window, is
listed in the program's Documents, and is then read by Acronyms. Fictional (Osprey)."""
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

hangguard.arm("QT PROGRAM FILED", 600)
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


import programs as PG
rep = word(os.path.join(tmp, "src", "Osprey Report.docx"), "The KRT team runs the KSAT link. The KRT is on call. " * 3)
got = DV.ask(w, [rep], answer=("acronyms", (HM.NEW_PROGRAM, "Osprey")))
check("Acronyms in a new program named Osprey: the program is made and opened",
      got == "Osprey" and w.effort_name == "Osprey" and PG.is_program(w.efforts, "Osprey"), (got, w.effort_name))
check("... the file goes through the program's Add documents window", wait(lambda: bool(ASKED)) and ASKED[0] == ["Osprey Report.docx"], ASKED)
wait(lambda: not w.library_page.running() and w.stack.currentWidget() is w.acronym_page); pump(20)
wait(idle); pump(20)
check("... and is listed in the program's Documents", any(n.startswith("Osprey Report") for n in names()), names())
check("... then Acronyms reads it", w.stack.currentWidget() is w.acronym_page
      and "KRT" in (w.acronym_page.session.results if w.acronym_page.session else {}),
      (w.stack.currentWidget(), list((w.acronym_page.session.results or {}) if w.acronym_page.session else [])[:5]))

ASKED.clear()
memo = word(os.path.join(tmp, "src", "Osprey Memo.docx"), "The KPWR unit feeds the KRT. " * 3)
DV.ask(w, [memo], answer=("acronyms", (HM.HOME, "Osprey")))
check("with the program open: it goes through Add documents too", wait(lambda: bool(ASKED)) and ASKED[0] == ["Osprey Memo.docx"], ASKED)
wait(lambda: not w.library_page.running() and w.stack.currentWidget() is w.acronym_page); pump(20)
wait(idle); pump(20)
check("... and is listed in the program's Documents", any(n.startswith("Osprey Memo") for n in names()), names())

n = sum(checks)
print(f"QT PROGRAM FILED {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
w.close(); app.quit()
sys.exit(0 if n == len(checks) else 1)
