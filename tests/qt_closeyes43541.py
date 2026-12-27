"""4.354.1 offscreen (error E20): a Yes to the question about closing ends the reading at once, before the close saves
anything, and nothing opens over a question that comes after it. While a job reads, the window gets its turn quickly.
Fictional content."""
import os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT CLOSE YES 43541")
import app_gui as A
import docintake as DI, docversions as DV, supportfile as SF
from PySide6.QtWidgets import QApplication, QDialog
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt.progress import JobWorker

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


def wait(cond, secs=30):
    t = time.time()
    while time.time() - t < secs and not cond():
        app.processEvents(); time.sleep(0.01)
    return cond()


app = QApplication([]); D.apply(app); app.setQuitOnLastWindowClosed(False)
opened = []
QDialog.exec = lambda self, *a, **k: (opened.append(type(self).__name__), QDialog.Rejected)[1]
LONG = 120                                                # how long the big file takes when nothing stops it: never done by itself first
inside, state = threading.Event(), {}


def slow_words(path, *_a):
    """One big file, read row by row, as the reader does: it never looks at Stop until the file is done."""
    inside.set()
    t = time.time(); n = 0
    while time.time() - t < LONG:
        n += sum(range(200))
    state["finished"] = True
    return [("Row 1", "The contractor shall keep the ground station on the air.")]


def fresh(name):
    """A window with an effort open."""
    cfg = os.path.join(tmp, "config " + name); os.makedirs(cfg)
    w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
    w.settings_page.new_effort({"name": name, "path": os.path.join(tmp, "Efforts", name, f"{name}_Effort_List.xlsx"), "first_use": "volume"})
    wait(lambda: False, 1.0)                              # what a new window still does is over before the reading starts
    inside.clear(); state.clear(); opened.clear()
    return w


def paper(name):
    p = os.path.join(tmp, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write("The contractor shall keep the ground station on the air.")
    return p


# ---- Yes ends the reading before the close does anything else, and nothing opens over a later question
from skqt import closing as CL, saveask as SV
read = DI.read
w = fresh("Merlin"); w.go("library"); page = w.library_page
may_leave, seen = SV.may_leave, {}


def leaving(win, *a, **k):
    """The question about unsaved work, answered Keep Working after two seconds."""
    seen["ran on"] = job.isRunning() and not wait(lambda: not job.isRunning(), 1.0)
    wait(lambda: False, 1.0)
    seen["over the second"] = list(opened)
    return False


SV.may_leave = leaving
for name, ends in (("Kite", False), ("Plover", True)):
    gate = threading.Event(); inside.clear(); state.clear(); opened.clear()
    DI.read = (lambda p: (inside.set(), gate.wait(60), DV.snapshot(os.path.basename(p), [("p.1", "The contractor shall report.")]))[-1]) if ends \
        else lambda p: DV.snapshot(os.path.basename(p), slow_words(p))
    job = page.add([paper(name + " note.txt")]); wait(inside.is_set)
    ask = CL._ask_adding
    CL._ask_adding = lambda win: (gate.set(), wait(lambda: False, 1.0 if ends else 0.1), True)[-1]
    os.environ.pop("AH_TEST"); shut = w.close(); os.environ["AH_TEST"] = "1"
    CL._ask_adding = ask
    how = "a reading that ended under the question" if ends else "a reading still going"
    check(f"Yes, then Keep Working ({how}): the window stays", shut is False)
    check("... the reading was over before the second question", seen["ran on"] is False, seen)
    check("... nothing opened over it, or after it", seen["over the second"] == [] and not wait(lambda: opened, 1.0), (seen, opened))
    check("... and documents can be added again", not page.running() and page.b_files.isEnabled())
SV.may_leave = may_leave
DI.read = read

# ---- while a job reads, Python hands the turn over quickly, and it is as it was afterwards
was, turns = sys.getswitchinterval(), []
two = [JobWorker(lambda _p, _s, n=n: (turns.append(sys.getswitchinterval()), time.sleep(n), turns.append(sys.getswitchinterval())), reads=True)
       for n in (0.2, 0.6)]
[j.start() for j in two]; wait(lambda: len(turns) == 4 and not any(j.isRunning() for j in two))
check("while anything reads the window gets its turn within a millisecond", len(turns) == 4 and max(turns) <= 0.0011, turns)
check("... and afterwards it is as it was", sys.getswitchinterval() == was, (sys.getswitchinterval(), was))

print(f"QT CLOSE YES 43541 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
