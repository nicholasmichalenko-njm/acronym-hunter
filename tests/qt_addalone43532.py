"""4.353.2 offscreen (open item D60): one add at a time. The watch adds a file by itself when it lands in the effort's
folder. It waits while the person is adding documents (the file window, the reading, the Add Documents window) or has
any other window open to answer, so it never starts a second add beside theirs: two at once closed the app or lost the
type and folder picked. The file it waited with comes in at the next check. Fictional content."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT ADD ALONE 43532")
import app_gui as A
import docversions as DV, effortfolders as EF
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, offthread as OT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


def wait(cond, secs=60):
    t = time.time()
    while time.time() - t < secs and not cond():
        app.processEvents(); time.sleep(0.02)
    return cond()


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.settings_page.new_effort({"name": "Heron", "path": os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx"), "first_use": "volume"})
app.processEvents()
root = EF.root(w.effort_path)
w.go("library"); lp = w.library_page; lp.refresh(); app.processEvents()
w.watch_now(); wait(lambda: not lp.running())            # the folder's first check
names = lambda: sorted(os.path.basename(d["versions"][-1].get("source") or d["versions"][-1].get("path") or d["name"]) for d in DV.Library(w.ws.p("documents")).load().all)   # noqa: E731
started = []
_add = lp.add


def add(paths=None, *a, **k):
    if paths is not None:
        started.append([os.path.basename(p) for p in paths])
    return _add(paths, *a, **k)


lp.add = add


def lands(name):
    """A file lands in the effort's folder and the watch looks. Returns the adds it started."""
    put(os.path.join(root, "06_Cost and Pricing", name), f"The Kestrel ground station rates are in {name}.")
    n = len(started)
    w.watch_now()
    return started[n:]


# ---- the file window is open
mine = put(os.path.join(tmp, "from", "Heron Draft A.txt"), "Our Heron draft describes the ground station.")
during = {}


def file_window(*a, **k):
    during["file window"] = lands("Rates one.txt")
    return [mine], ""


def table(self):
    """The Add Documents window, really open; the watch looks while it is, then the person presses Add."""
    def look():
        during["table"] = lands("Rates two.txt")
        during["worker"] = lp.worker
        self.accept()
    QTimer.singleShot(50, look)
    return _exec(self)


_open, _exec = QFileDialog.getOpenFileNames, QDialog.exec
QFileDialog.getOpenFileNames = staticmethod(file_window)
QDialog.exec = table
plans = []
from skqt import adddocs as AD
_window = AD.window


def window(page, plan):
    dlg = _window(page, plan)
    plans.append([os.path.basename(e["path"]) for e in plan])
    for e in plan:                                        # what the person picks in the window
        e.update(category="ours", folder="03_Briefings and Approvals", choice="new")
    return dlg


AD.window = window
got = lp.add()
check("a file lands while the file window is open: the watch waits", during.get("file window") == [], during)
check("... and the person's own add goes on", got is not None and lp.worker is got, got)
check("a file lands while the documents are read: the watch waits", lands("Rates three.txt") == [])
wait(lambda: "table" in during and not lp.running())
QDialog.exec = _exec
QFileDialog.getOpenFileNames = _open
check("a file lands while Add Documents is open: the watch waits, no second job", during.get("table") == [] and during.get("worker", 1) is None, during)
check("... the window held the person's file only", plans == [["Heron Draft A.txt"]], plans)
lib = DV.Library(w.ws.p("documents")).load()
d = next((x for x in lib.all if x["name"].startswith("Heron")), None)
check("... and it landed where the person put it, alone", d is not None and d.get("folder") == "03_Briefings and Approvals" and len(lib.all) == 1,
      [(x["name"], x.get("category"), x.get("folder")) for x in lib.all])

# ---- the next check brings in what waited
w.watch_now(); wait(lambda: not lp.running())
lib = DV.Library(w.ws.p("documents")).load()
check("the next check brings in the three files that waited, each once", len(lib.all) == 4 and sum("Rates" in x["name"] for x in lib.all) == 3, [x["name"] for x in lib.all])

# ---- another window to answer, and work under the cover
box = QDialog(w); box.setModal(True); box.open(); app.processEvents()
check("any other window waiting for an answer: the watch waits", lands("Rates four.txt") == [])
box.close(); app.processEvents()
seen = []
QTimer.singleShot(50, lambda: seen.append(lands("Rates five.txt")))
OT.run(w, "Working", "a long save", lambda: time.sleep(0.6))
check("work under the cover (a reviewer's PDF being added): the watch waits", seen == [[]], seen)
w.watch_now(); wait(lambda: not lp.running())
lib = DV.Library(w.ws.p("documents")).load()
check("... and both come in after", sum("Rates" in x["name"] for x in lib.all) == 5, [x["name"] for x in lib.all])

# ---- the add is over however it ends
QFileDialog.getOpenFileNames = staticmethod(lambda *a, **k: ([], ""))
check("the file window closed with nothing picked: the page is free again", lp.add() is None and not lp.running())
QFileDialog.getOpenFileNames = _open
QDialog.exec = lambda self: QDialog.Rejected
_add([put(os.path.join(tmp, "from", "Heron Draft B.txt"), "Our second Heron draft.")])
wait(lambda: not lp.running()); QDialog.exec = _exec
check("Add Documents closed without adding: the page is free again", not lp.running() and lands("Rates six.txt") == [["Rates six.txt"]])
wait(lambda: not lp.running())


def broken(page, plan):
    raise RuntimeError("the window could not open")


AD.window = broken
hook, sys.excepthook = sys.excepthook, lambda *a: None
_add([os.path.join(tmp, "from", "Heron Draft B.txt")])
wait(lambda: not lp.running())
sys.excepthook = hook
check("an error on the way to the window: the page is free again", not lp.running())
AD.window = _window

n = sum(checks)
print(f"QT ADD ALONE 43532 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})", flush=True)
hangguard.end(0 if n == len(checks) else 1)
