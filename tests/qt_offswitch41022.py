"""4.102.2 offscreen (C2 checkpoint of 2026-12-02): work done off the window's thread no longer starves the window on
Windows. offthread.run (4.95.1) moved long work to a worker thread, but while a worker does plain Python work the
window's thread must wait for Python's thread switch (5 ms by default) each time it enters Python, and every event
passes the cover's own filter: on the build PC the window got to a posted event 28.7 s late during the 30 s check after
a 300-page read, though the work was off its thread. Now run() shortens the switch interval to offthread.SWITCH while
the work runs and puts it back after, so the window's thread gets its turn. Fictional content only."""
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


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
MAIN = threading.current_thread()
before = sys.getswitchinterval()
seen = {}


def work(secs):
    """Plain Python work, as the text check's and the linking's loops are: nothing in it lets go of Python by itself."""
    seen["thread"] = threading.current_thread()
    seen["switch"] = sys.getswitchinterval()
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
        self.late.append(time.perf_counter() - sent)


check("the switch interval for work off the window's thread is a number, shorter than Python's own",
      isinstance(getattr(OT, "SWITCH", None), float) and 0 < OT.SWITCH <= 0.001, getattr(OT, "SWITCH", None))
ticks = [0]
tm = QTimer(); tm.setInterval(50); tm.timeout.connect(lambda: ticks.__setitem__(0, ticks[0] + 1)); tm.start()
P = Ping(); app.processEvents(); P.late.clear()
SECS = 6
t0 = time.perf_counter()
got = OT.run(w, "Working", "a test", lambda: work(SECS))
took = time.perf_counter() - t0
tm.stop(); P.on = False; app.processEvents()
late = max(P.late) if P.late else 99.0
print(f"TIMING plain Python work for {took:.1f} s off the window's thread: a posted event was at most {late:.2f} s late; "
      f"{ticks[0]} timer ticks; {len(P.late)} events handled")
check("the work ran off the window's thread and came back with its result", seen.get("thread") is not MAIN and got > 0, seen)
check("... with the switch interval shortened while it ran", seen.get("switch", 1) <= 0.001, seen.get("switch"))
check("... and put back after", sys.getswitchinterval() == before, (sys.getswitchinterval(), before))
check("... the window got to every posted event within 2 seconds", late < 2.0, late)
check("... and its own timers ran (at least 4 a second)", ticks[0] >= 4 * SECS, ticks[0])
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
check("with no window to keep answering the work is done plainly, the switch interval untouched",
      OT.run(None, "Working", "a test", lambda: work(0.05)) >= 0 and seen.get("thread") is MAIN and seen.get("switch") == before, seen)

k = sum(checks)
print(f"QT OFFSWITCH 41022 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
