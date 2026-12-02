"""4.102.4 offscreen (open item B23, second of its fix releases; error E2's kind): opening an effort with a large
compliance matrix no longer holds the window while the matrix is read from its workbook. Before, compliance.Matrix.load
ran on the window's thread from MainWindow.open_effort (about 2.2 of the 3.7 s the build PC's window did not answer
when an effort of 7,542 pieces was opened again). Now a workbook larger than offthread.LOAD_INLINE is read on a worker
thread, under the cover an effort opens under, and the window's timers keep running; a smaller one is read in place as
before. The matrix that opens is the same either way. Fictional content (Kestrel)."""
import os, random, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT OPENOFF 41024")
import app_gui as A
import compliance as C, effort as E, pdfmini
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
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
w.save_now()
small_n = len(w.review.M.items)

seen = {"threads": [], "ticks": 0, "cover": [], "late": []}
real = C.Matrix.load


def watched(self):
    seen["threads"].append(threading.current_thread())
    time.sleep(0.6)                                       # long enough to tell a window that is held from one that is not
    return real(self)


C.Matrix.load = watched
last = [0.0]


def tick():
    now = time.perf_counter()
    seen["ticks"] += 1; seen["late"].append(now - last[0]); last[0] = now
    ov = getattr(w, "overlay", None)
    seen["cover"].append(bool(ov is not None and ov.isVisible()) and (ov.title.text(), ov.detail.text(), ov.safe.text()))


def opened(how):
    """Open Kestrel again with the window's own 20 ms timer running. What the window did meanwhile is in seen."""
    w.close_effort(); app.processEvents()
    seen["threads"].clear(); seen["cover"].clear(); seen["late"].clear(); seen["ticks"] = 0
    t = QTimer(); t.setInterval(20); t.timeout.connect(tick); t.start(); last[0] = time.perf_counter()
    ok = how()
    t.stop(); app.processEvents()
    return ok


# ---- a small effort opens as it always did
check("a small effort opens", opened(lambda: w.open_effort("Kestrel")) is True and w.review is not None)
check("... its matrix read in place, on the window's thread, as before", seen["threads"] == [MAIN], seen["threads"])
check("... with no cover", not any(seen["cover"]), seen["cover"][:3])
check("... and the same pieces", len(w.review.M.items) == small_n, len(w.review.M.items))

# ---- a large one: the workbook is read off the window's thread
random.seed(7)
WORDS = [f"w{k}" for k in range(400)]
M = w.review.M
like = dict(M.items[0])
N = 4000
for i in range(N):
    M.items.append(dict(like, id=f"K-{i}", key=f"k{i}", page=1 + i // 40, loc=f"p.{1 + i // 40}",
                        section=f"L.{1 + i // 26}.{1 + i % 26}",
                        text="The Offeror shall " + " ".join(random.choice(WORDS) for _ in range(random.randint(6, 16))) + "."))
C.assign_ids(M.items)
M.save()
size = os.path.getsize(MX)
from skqt import offthread as OT
check("the large workbook is past the line for reading in place", size > getattr(OT, "LOAD_INLINE", size), (size, getattr(OT, "LOAD_INLINE", None)))
want = real(C.Matrix(MX))
check("the saved matrix holds the pieces", len(want.items) == small_n + N, len(want.items))

w.toast("A note that is still showing")                     # as in real use: a note of a moment ago (4.102.2)
ok = opened(lambda: w.open_effort("Kestrel"))
check("a large effort opens", ok is True and w.review is not None)
check("... its matrix read once, off the window's thread", len(seen["threads"]) == 1 and seen["threads"][0] is not MAIN, seen["threads"])
check("... the window's own timers ran meanwhile", seen["ticks"] >= 5, seen["ticks"])
covers = [c for c in seen["cover"] if c]
check("... under a cover that says the effort is opening", any("Opening Kestrel" in c[0] and "matrix" in c[1] for c in covers), covers[:3])
check("... and that the work is safe", any("safe" in c[2].lower() for c in covers), covers[:1])
check("... which is gone when it is open", getattr(w, "overlay", None) is not None and not w.overlay.isVisible())
got = w.review.M
check("... the matrix is the one a plain read gives, piece for piece",
      [(x["id"], x["text"], x.get("section"), x.get("decision")) for x in got.items]
      == [(x["id"], x["text"], x.get("section"), x.get("decision")) for x in want.items] and got.sources == want.sources)
check("... and Shred shows it", w.stack.currentWidget() is w.assign_page and w.assign_page.review is w.review
      if hasattr(w.assign_page, "review") else w.stack.currentWidget() is w.assign_page)
check("... the effort is held as open", w.ws is not None and w.effort_name == "Kestrel")

# ---- opened under the cover of a start or an update (open_with_progress): one cover, kept to the end
ok = opened(lambda: w.open_with_progress("Kestrel"))
covers = [c for c in seen["cover"] if c]
check("opened under the start's cover: read off the window's thread", ok is True and len(seen["threads"]) == 1 and seen["threads"][0] is not MAIN, seen["threads"])
check("... the timers ran meanwhile", seen["ticks"] >= 5, seen["ticks"])
check("... the cover kept its own words", covers and all("Opening Kestrel" in c[0] for c in covers) and any("loading the compliance matrix" in c[1] for c in covers), covers[:3])
check("... and is gone at the end, its bar back to a share done", not w.overlay.isVisible() and w.overlay.bar.maximum() > 0, w.overlay.bar.maximum())
check("... the same matrix", len(w.review.M.items) == small_n + N)

# ---- a workbook that cannot be read says so, as before
C.Matrix.load = real
w.close_effort(); app.processEvents()
with open(MX, "wb") as f:
    f.write(b"not a workbook " * 60000)
check("the damaged file is past the line too", os.path.getsize(MX) > getattr(OT, "LOAD_INLINE", 10 ** 12))
w.safety.health = lambda: ([], [])                           # the damaged file is left as it is for this check
said = []
status = w.status
w.status = lambda text, *a, **k: (said.append(text), status(text, *a, **k))[1]
ok = w.open_effort("Kestrel")
check("a workbook that cannot be read: the effort still opens, with no matrix", ok is True and w.review is None, (ok, w.review))
check("... and the status line said so", any("could not be opened" in x for x in said), said)
check("... with no cover left up", not w.overlay.isVisible() if getattr(w, "overlay", None) is not None else True)

k = sum(checks)
print(f"QT OPENOFF 41024 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
