"""4.102.7 offscreen (open item B23, fifth of its fix releases; error E2's kind): saving a large compliance matrix
from the window no longer holds the window. The save two seconds after a change has been written on another thread
since 4.30.4 (skqt.matrixsave), but a save that has to be on disk before what follows (the end of a first read, Save
before an export, closing or switching efforts) was written on the window's thread by MainWindow.save_now: 2.6 s for
7,542 pieces on the build PC. Now a matrix of more than offthread.SAVE_INLINE pieces is written on a worker thread
under a cover that says so, and the window's timers keep running; a smaller one is saved in place as before. The
workbook written is the same either way. Fictional content (Kestrel)."""
import os, random, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT SAVEOFF 41027")
import app_gui as A
import compliance as C, effort as E, pdfmini
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, matrixsave as MS, offthread as OT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
SECL = os.path.join(tmp, "Section_L.pdf")
pdfmini.write(SECL, [["The Offeror shall describe its staffing plan.", "Proposals shall include the staffing plan in Volume I."]], size=9)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
MX = os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
MAIN = threading.current_thread()


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
w.read_page.read([SECL], MX)
check("a matrix is open", wait(lambda: w.review is not None and not w.read_page.running()))
M = w.review.M

HOLD, LIMIT = 1.0, 0.9                                    # 4.378.0 (D42 u): 0.6 and 0.45 before; a busy PC took a moment more with nothing held
seen = {"threads": [], "late": [], "cover": [], "drawn": [], "frozen": []}
real = C.Matrix.save


def watched(self):
    seen["threads"].append(threading.current_thread())
    seen["frozen"].append(__import__("gc").get_freeze_count())
    time.sleep(HOLD)                                       # long enough to tell a window that is held from one that is not
    return real(self)


C.Matrix.save = watched
last = [0.0]


def tick():
    now = time.perf_counter(); seen["late"].append(now - last[0]); last[0] = now
    ov = getattr(w, "overlay", None)
    seen["cover"].append(bool(ov is not None and ov.isVisible()) and (ov.title.text(), ov.detail.text()))
    if seen["cover"][-1]:
        seen["drawn"].append(w.centralWidget().updatesEnabled())   # 4.102.7: is the page under the cover still being redrawn?


def saved(act=None):
    """Change the matrix and save it from the window, with the window's own 20 ms timer running."""
    MS.settle(w); w.save_timer.stop()
    for k in seen:
        seen[k].clear()
    M.items[0]["decision"] = "Drop" if M.items[0].get("decision") == "Keep" else "Keep"
    M.pending = True
    w.toast("A note that is still showing")                 # as in real use (4.102.2)
    t = QTimer(); t.setInterval(20); t.timeout.connect(tick); t.start(); last[0] = time.perf_counter()
    (act or w.save_now)()
    tick(); t.stop(); app.processEvents()


def held():
    return max(seen["late"] or [0.0])


def rows(path):
    m = C.Matrix(path).load()
    return [(x["id"], x["text"], x.get("note"), x.get("section"), x.get("decision")) for x in m.items], m.sources, m.outline


# ---- a small matrix is saved in place, as before
saved()
check("a small matrix: saved on the window's thread, as before", seen["threads"] == [MAIN], seen["threads"])
check("... with no cover", not any(seen["cover"]), seen["cover"][:2])
check("... and it is on disk, marked saved", not M.pending and rows(MX)[0][0][4] == M.items[0]["decision"])

# ---- a large one is written off the window's thread
random.seed(7)
WORDS = [f"w{k}" for k in range(400)]
like = dict(M.items[0])
N = getattr(OT, "SAVE_INLINE", 2000) + 500
for i in range(N):
    M.items.append(dict(like, id=f"K-{i}", key=f"k{i}", page=1 + i // 40, loc=f"p.{1 + i // 40}", section=f"L.{1 + i // 26}.{1 + i % 26}",
                        text="The Offeror shall " + " ".join(random.choice(WORDS) for _ in range(random.randint(6, 16))) + "."))
C.assign_ids(M.items)
saved()
check("a large matrix: written once, off the window's thread", len(seen["threads"]) == 1 and seen["threads"][0] is not MAIN, seen["threads"])
check("... the window answered throughout", held() < LIMIT, round(held(), 2))
check("4.168.4: while it is written, the app's long-lived objects are set aside from garbage collection (a full collection held the window for half a second)",
      seen["frozen"] and seen["frozen"][0] > 10000 and __import__("gc").get_freeze_count() == 0, (seen["frozen"], __import__("gc").get_freeze_count()))
covers = [c for c in seen["cover"] if c]
check("... under a cover that says the matrix is being saved", any("Saving the matrix" in c[0] and "pieces" in c[1] for c in covers), covers[:2])
check("... which is gone when it is saved", getattr(w, "overlay", None) is not None and not w.overlay.isVisible())
check("... the page under the cover is not redrawn while the cover is up", seen["drawn"] and not any(seen["drawn"]), seen["drawn"][:4])
check("... and is drawn again afterwards", w.centralWidget().updatesEnabled())
check("... the matrix is marked saved and the title no longer says otherwise", not M.pending)
got = rows(MX)
plain = os.path.join(tmp, "plain.xlsx")
M2 = C.Matrix(plain); M2.__dict__.update({k: v for k, v in vars(M).items() if k != "path"}); real(M2)
check("... the workbook holds what a plain save writes, piece for piece", got == rows(plain) and len(got[0]) == len(M.items), (len(got[0]), len(M.items)))
check("... nothing is left beside it", not [f for f in os.listdir(ED) if f.startswith(".matrix_")], os.listdir(ED))

# ---- the timer's own save does not start a second write while one is under way
started = []
real_soon_thread = MS._Saver.start
MS._Saver.start = lambda self, *a: (started.append(1), real_soon_thread(self, *a))[1]
saved(lambda: (QTimer.singleShot(100, lambda: MS.soon(w)), w.save_now())[1])
check("the timer's save, coming due while the cover is up, writes nothing of its own", not started and len(seen["threads"]) == 1, (started, seen["threads"]))
MS._Saver.start = real_soon_thread

# ---- a background write under way is waited for under the cover too (settle), then the newest is written
def after_a_background_write():
    t = MS.soon(w)                                         # the timer's save: a copy written on its own thread
    M.items[1]["decision"] = "Drop" if M.items[1].get("decision") == "Keep" else "Keep"   # changed while it is written
    M.pending = True
    w.save_now()
    return t


saved(after_a_background_write)
check("a save while the timer's write is under way: both writes off the window's thread",
      len(seen["threads"]) == 2 and all(th is not MAIN for th in seen["threads"]), seen["threads"])
check("... the window answered throughout", held() < LIMIT, round(held(), 2))
check("... and the newest is what is on disk, marked saved", not M.pending and rows(MX)[0][1][4] == M.items[1]["decision"])

# ---- a workbook open in Excel says so, as before
def locked(self):
    seen["threads"].append(threading.current_thread())
    raise PermissionError("held")


C.Matrix.save = locked
said = []
status = w.status
w.status = lambda text, *a, **k: (said.append(text), status(text, *a, **k))[1]
saved()
w.save_timer.stop()
check("a matrix open in Excel: it says so, and stays not saved", any("open in Excel" in x for x in said) and M.pending, said[-2:])
check("... with no cover left up", getattr(w, "overlay", None) is None or not w.overlay.isVisible())
check("... and the page under it drawn again", w.centralWidget().updatesEnabled())

# ---- closing the effort saves the same way
C.Matrix.save = watched
saved(w.close_effort)
check("closing the effort: the last change is written off the window's thread, before it closes",
      len(seen["threads"]) == 1 and seen["threads"][0] is not MAIN and w.ws is None, (seen["threads"], w.ws))
check("... the window answered throughout", held() < LIMIT, round(held(), 2))
check("... and it is on disk", rows(MX)[0][0][4] == M.items[0]["decision"])

k = sum(checks)
print(f"QT SAVEOFF 41027 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
