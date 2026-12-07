"""4.132.0 offscreen: Quick tools leftovers (open item 52 m). Work kept from Quick tools that holds nothing can be
taken away from Recent work with a visible button (a copy of its folder kept in the app's backups); work that holds
something, or is open, cannot. Shred to setup with a file the effort already has says so and opens Shred on it,
adding nothing again. Fictional (Kestrel)."""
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
import docversions as DV, pdfmini
import quickhomes as QH
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
SOW = os.path.join(tmp, "Kestrel_SOW-Rev_3.pdf")
pdfmini.write(SOW, [["The contractor shall deliver a monthly status report.", "The contractor shall keep the station running."]], size=9)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=3):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


msgs, toasts = [], []
_status, _toast = w.status, w.toast
w.status = lambda m, *a, **k: (msgs.append(m), _status(m, *a, **k))[1]
w.toast = lambda m, *a, **k: (toasts.append(m), _toast(m, *a, **k))[1]
from skqt import quickview as QV
tp = w.tools_page

# ---------------------------------------------------------------- an empty home can be taken away
empty = QH.make(w.efforts, A.DATA_DIR, [os.path.join(tmp, "Kestrel_Empty.docx")])
folder = os.path.dirname(w.efforts.get(empty)["path"])
w.go("tools"); pump(); tp.fill_quick(); pump()
check("Recent work has a visible Take away button", tp.qw_take.text() == "Take away" and tp.qw_take.isVisibleTo(w))
check("... offered for work that holds nothing", QH.empty(w.efforts, empty) and tp.qw_take.isEnabled())
ok = tp.take_quick(); pump()
backups = os.path.join(A.DATA_DIR, "backups")
check("taken away: off the list, its folder gone, a copy kept in the backups", ok and empty not in QH.names(w.efforts)
      and not os.path.isdir(folder) and any(f.endswith(".zip") and "taken away" in f for f in os.listdir(backups)),
      (ok, QH.names(w.efforts), msgs[-2:]))
check("... and it says so", any("is taken away" in t for t in toasts), toasts[-2:])

# ---------------------------------------------------------------- work that holds something cannot
NAME = "Kestrel SOW Rev 3"
got = tp.files_in([SOW], use="shred", choices={})
check("Shred to setup keeps the file as quick work", wait(lambda: w.effort_name == NAME and w.stack.currentWidget() is w.assign_page, 120))
check("open work cannot be taken away", QV.take_away(w, NAME) is False and "is open" in msgs[-1], msgs[-1:])
check("work that holds a document is not empty", not QH.empty(w.efforts, NAME))

# ---------------------------------------------------------------- strict: anything else, or a store not read, is not empty
odd = QH.make(w.efforts, A.DATA_DIR, [os.path.join(tmp, "Kestrel_Odd.docx")])
odd_list = w.efforts.get(odd)["path"]
w.open_effort(odd); pump(5)
check("work opened once and left is still empty", w.effort_name == odd and QH.empty(w.efforts, odd), w.effort_name)
w.open_effort(NAME); pump(5)
open(os.path.join(os.path.dirname(odd_list), "notes.txt"), "w").write("kept")
check("work with any other file in its folder is not empty", not QH.empty(w.efforts, odd))
os.remove(os.path.join(os.path.dirname(odd_list), "notes.txt"))
check("... and empty again without it", QH.empty(w.efforts, odd))
import workspace as WS
os.makedirs(WS.data_dir_for(odd_list), exist_ok=True)
open(os.path.join(WS.data_dir_for(odd_list), "settings.json"), "w").write("{not json")
check("work whose saved settings cannot be read is not empty", not QH.empty(w.efforts, odd))

# ---------------------------------------------------------------- the same document again
toasts.clear()
n0 = len(DV.Library(w.ws.p("documents")).load().all)
from skqt import doorsview as DVW                          # Shred to setup into the work open now (an effort's own route)
DVW.shred(w, w.effort_name, [SOW], {})
check("the same file again: Shred opens on it", wait(lambda: w.stack.currentWidget() is w.assign_page and toasts, 120), toasts)
check("... with a line that the work already has it, and nothing added again",
      any("already has Kestrel_SOW-Rev_3.pdf" in t and "nothing was added again" in t for t in toasts)
      and len(DV.Library(w.ws.p("documents")).load().all) == n0, toasts)
w.go("tools"); pump(); tp.fill_quick(); pump()
check("... and Take away stays off for work that holds something", not tp.qw_take.isEnabled())

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
