"""4.354.1 offscreen (error E20): closing the window while a big document is read. The reading ended only after the whole
file: the program stayed on with no window for minutes, then the Add Documents window opened by itself, and a start in
between said "Safe start". Now a job that only reads ends at once, nothing opens after the window has closed, and the
close is on record as soon as the window goes. A job that writes still finishes. Fictional content."""
import os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT CLOSE READ 43541")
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
AT_ONCE = 6                                               # seconds a close may take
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


def closed_in(w):
    t = time.time(); w.close(); took = time.time() - t
    wait(lambda: False, 1.0)                              # what was waiting in line for the window arrives now
    return took


# ---- Documents: a file being read to add it
SF.begin(A.SANDBOX_DIR); SF.started(A.SANDBOX_DIR); SF.opened(A.SANDBOX_DIR)      # as a start that reopened its effort
w = fresh("Heron")
docs = w.ws.p("documents")
read, DI.read = DI.read, lambda p: DV.snapshot(os.path.basename(p), slow_words(p))
w.go("library"); w.library_page.focus = True
job = w.library_page.add([paper("Heron matrix.txt")])
check("the file is being read", wait(inside.is_set) and job.isRunning())
took = closed_in(w)
check("closing the window ends the reading at once, not after the file", took < AT_ONCE and not state.get("finished"), (took, state))
check("... and the job is over, so the program ends", not job.isRunning())
check("... no Add Documents window opens by itself", opened == [], opened)
check("... and nothing was half added", DV.Library(docs).load().all == [])
check("a start right after it is an ordinary start", SF.begin(A.SANDBOX_DIR) is False, SF.REASON)
SF.started(A.SANDBOX_DIR); SF.opened(A.SANDBOX_DIR)
DI.read = read

# ---- Shred: the customer's documents being read
w = fresh("Osprey")
from skqt import readpage as RP
rp = w.read_page
wk = RP.ReadWorker([paper("Osprey SOW.txt")], slow_words)
rp.worker = wk; wk.start()
check("Shred reads a document", wait(inside.is_set))
took = closed_in(w)
check("closing ends that reading at once too", took < AT_ONCE and not state.get("finished") and not wk.isRunning(), (took, state))

# ---- a job that writes is never cut off, and the close is on record while it ends
w = fresh("Kestrel")
SF.begin(A.SANDBOX_DIR); SF.started(A.SANDBOX_DIR); SF.opened(A.SANDBOX_DIR)


def writes(_prog, _stop):
    inside.set(); t = time.time()
    while time.time() - t < 2 and "clean" not in state:
        state["seen"] = SF._read(A.SANDBOX_DIR).get("clean")
        if state["seen"]:
            state["clean"] = True
        time.sleep(0.02)
    time.sleep(0.5)
    state["written"] = True


wr = JobWorker(writes); wr.start(); wait(inside.is_set)
w.close()
check("a job that writes finishes before the program ends", state.get("written") is True and not wr.isRunning(), state)   # looked at at once
wait(lambda: False, 1.0)
check("... while it does, a second start is not taken for one after a fault", state.get("clean") is True, state)
mine = SF._read(A.SANDBOX_DIR)

# ---- the first program's end does not speak for a second one, started meanwhile
SF.ended(A.SANDBOX_DIR)
other = dict(SF._read(A.SANDBOX_DIR), began=mine["began"] + 5, clean=False)
SF._write(A.SANDBOX_DIR, other)
SF.ended(A.SANDBOX_DIR)
check("the end of one program is not written over another's start", SF._read(A.SANDBOX_DIR)["clean"] is False)

# ---- one that started while the app's own objects were set aside from garbage collection is waited for too
import gc
from skqt import closing as CL
state.clear(); inside.clear()
wr = JobWorker(writes); wr.start(); wait(inside.is_set); gc.freeze()
n = CL.finish(w)
check("a job under a freeze (offthread.run) is waited for", n >= 1 and state.get("written") is True and not wr.isRunning(), (n, state))
gc.unfreeze(); w.closed_for_good = False

# ---- the reading ends while the question about closing is up: the Add Documents window waits for the answer
from skqt import closing as CL
w = fresh("Merlin")
w.go("library")
page = w.library_page
gate = threading.Event()
DI.read = lambda p: (inside.set(), gate.wait(60), DV.snapshot(os.path.basename(p), [("p.1", "The contractor shall report.")]))[-1]
page.add([paper("Merlin note.txt")]); wait(inside.is_set)
seen = {}


def no():
    gate.set(); wait(lambda: False, 2.0)                  # the reading ends now, with the question on the screen
    seen["over it"] = list(opened)
    return False


check("No keeps the window open", CL.may_stop_adding(w, ask=no) is False)
check("nothing opens over the question", seen["over it"] == [], seen)
check("after No the Add Documents window comes, once", wait(lambda: opened, 10) and len(opened) == 1, opened)
DI.read = read

# ---- one big sheet: the lines after each line are not gone through again for every line of it
import compliance as C


def rows(n):
    text = "\n".join(f"3.{i % 40 + 1} The contractor shall keep ground station {i} on the air." for i in range(n))
    t = time.process_time(); got = C.read_items([("Sheet1", text)], "Kestrel matrix.xlsx"); return time.process_time() - t, len(got)


(t1, _n1), (t2, n2) = rows(15000), rows(60000)
check("four times the rows take about four times as long, not sixteen", n2 >= 60000 and t2 < 8 * t1, (round(t1, 2), round(t2, 2), n2))

# ---- Stop, and a read that ends by itself, as before
res = []
j = JobWorker(lambda _p, _s: 7, reads=True); j.done.connect(res.append); j.start(); wait(lambda: res)
check("a job that only reads still gives its answer", res == [7], res)
print(f"QT CLOSE READ 43541 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
