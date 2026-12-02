"""4.102.2 offscreen (C2 checkpoint of 2026-12-02): work done off the window's thread no longer starves the window on
Windows. offthread.run (4.95.1) moved long work to a worker thread, but while a worker does plain Python work the
window's thread waits for Python's thread switch (5 ms by default) every time it enters Python, and laying out a page
of thousands of pieces enters Python thousands of times: on the build PC, during the 30 s check after a 300-page read
(7,542 pieces), the window got to nothing for 28 s, though the work was off its thread (4.102.1). Now run() shortens
the switch interval to offthread.SWITCH while the work runs and puts it back after, so the window's thread gets its
turn: 0.6 s. The same read on Linux never showed it, so the timing checks here tell the two apart on Windows only;
the checks on the switch interval itself fail before 4.102.2 everywhere. Fictional content only."""
import os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT OFFSWITCH 41022")
import app_gui as A
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication
from skqt import design as theme, offthread as OT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


import compliance_read as CR, effort as E, pdfmini
from PySide6.QtWidgets import QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
BIG = os.path.join(tmp, "Section_L.pdf")
SUBJ = ["thermal design", "power system", "attitude control", "data handling", "structure", "propulsion", "ground segment"]
VERB = ["describe", "provide", "identify", "demonstrate", "explain", "submit", "address"]
pdfmini.write(BIG, [[f"L.{1 + p // 6}.{k + 1} The Offeror shall {VERB[(p + k) % 7]} the {SUBJ[(p * 3 + k) % 7]} for the Kestrel bus, item {p * 26 + k}."
                     for k in range(26)] for p in range(150)], size=9, lead=13)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CD, solicitation="KES-26-R-0001")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.go("library"); app.processEvents()                      # as in use: the document is in Documents before it is read into the matrix
lp = w.library_page
lp.add(paths=[BIG], choices={"Section_L.pdf": {"part_of": "Solicitation", "arrived_as": "Final RFP", "arrived_on": "2026-11-02",
                                              "initial": "L", "type": "Section L"}})
t0 = time.perf_counter()
while lp.worker is not None and time.perf_counter() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
app.processEvents()
MAIN = threading.current_thread()
before = sys.getswitchinterval()
seen = {}


def work(secs):
    """Plain Python work, as the text check's and the linking's loops are: nothing in it lets go of Python by itself."""
    seen["thread"] = threading.current_thread()
    seen["switch"] = sys.getswitchinterval()
    seen["n"] = 0
    seq = [(str(i % 50), i % 400, 0, 1) for i in range(60000)]
    cover = [0] * len(seq)
    t = time.perf_counter(); n = 0
    while time.perf_counter() - t < secs:
        for k, (_w, l2, _s, _e) in enumerate(seq):
            if l2 == 7 and cover[k] == 0:
                n += 1
    return n


class Ping(QObject):
    """An event posted to the window's thread from another thread every 50 ms, as a key or a click is posted."""
    ping = Signal(float)

    def __init__(self):
        super().__init__(); self.late = []; self.on = True
        self.ping.connect(self.got, Qt.QueuedConnection)
        threading.Thread(target=self.send, daemon=True).start()

    def send(self):
        while self.on:
            self.ping.emit(time.perf_counter()); time.sleep(0.05)

    def got(self, sent):
        self.late.append((sent, time.perf_counter() - sent))


check("the switch interval for work off the window's thread is a number, shorter than Python's own",
      isinstance(getattr(OT, "SWITCH", None), float) and 0 < OT.SWITCH <= 0.001, getattr(OT, "SWITCH", None))
ticked = []
tm = QTimer(); tm.setInterval(50); tm.timeout.connect(lambda: ticked.append(time.perf_counter())); tm.start()
P = Ping(); app.processEvents()
# as it happens in use: a large document is read into the matrix, and the check after it is long plain Python work
real = CR.text_check


def timed_check(M):
    seen["thread"] = threading.current_thread()
    seen["switch"] = sys.getswitchinterval()
    seen["from"] = time.perf_counter()
    try:
        return real(M)
    finally:
        seen["to"] = time.perf_counter()


CR.text_check = timed_check
t0 = time.perf_counter()
w.read_page.read([BIG], os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
while not (w.review is not None and w.stack.currentWidget() is w.assign_page and "Text check" in w.statusBar().currentMessage()) \
        and time.perf_counter() - t0 < 300:
    app.processEvents(); time.sleep(0.01)
took = time.perf_counter() - t0
CR.text_check = real
A0, A1 = seen.get("from", 0.0), seen.get("to", 0.0)      # only what was posted while the check was being worked out counts
SECS = A1 - A0
tm.stop(); P.on = False; app.processEvents()
check("a large read: its matrix is made", w.review is not None and len(w.review.M.items) > CR.INLINE_CHECK,
      w.review is not None and len(w.review.M.items))
during = [d for sent, d in P.late if A0 <= sent <= A1]
late = max(during) if during else 99.0
ticks = [sum(1 for t in ticked if A0 <= t <= A1)]
print(f"TIMING a read of 150 pages ({took:.1f} s in all), its check {SECS:.1f} s off the window's thread: a posted event was at most "
      f"{late:.2f} s late; {ticks[0]} timer ticks; {len(during)} events handled")
check("the check ran off the window's thread", seen.get("thread") is not None and seen.get("thread") is not MAIN, seen)
check("... with the switch interval shortened while it ran", seen.get("switch", 1) <= 0.001, seen.get("switch"))
check("... and put back after", sys.getswitchinterval() == before, (sys.getswitchinterval(), before))
check("... the window got to every posted event within 2 seconds, or within half the time the check took",
      late < max(2.0, 0.5 * SECS), (late, SECS))
check("... and its own timers ran while the check was worked out (at least one a second)", ticks[0] >= max(1, int(SECS)), (ticks[0], SECS))
check("... the cover is gone when it is done", getattr(w, "overlay", None) is not None and not w.overlay.isVisible())


def boom():
    raise ValueError("fictional")


try:
    OT.run(w, "Working", "a test", boom); raised = False
except ValueError:
    raised = True
check("work that raises: the error comes back, and the switch interval is put back all the same",
      raised and sys.getswitchinterval() == before, (raised, sys.getswitchinterval()))
seen.clear()
check("work off the window's thread by run(): the same, and its result comes back",
      OT.run(w, "Working", "a test", lambda: work(0.3)) >= 0 and seen.get("thread") is not MAIN and seen.get("switch", 1) <= 0.001
      and sys.getswitchinterval() == before, seen)
seen.clear()
check("with no window to keep answering the work is done plainly, the switch interval untouched",
      OT.run(None, "Working", "a test", lambda: work(0.05)) >= 0 and seen.get("thread") is MAIN and seen.get("switch") == before, seen)

k = sum(checks)
print(f"QT OFFSWITCH 41022 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
