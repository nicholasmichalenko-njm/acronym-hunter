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
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
BIG = os.path.join(tmp, "Statement_of_Work.pdf")
pdfmini.write(BIG, [[f"The Offeror shall describe item {p * 30 + k} of the Kestrel bus for the customer." for k in range(30)]
                    for p in range(80)], size=9, lead=20)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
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
SECS = 8
# as it happens in use: a large document is read into the matrix, and the check after it is long plain Python work
real = CR.text_check


def long_check(M):
    seen["n"] = work(SECS)
    return real(M)


CR.text_check = long_check
t0 = time.perf_counter()
w.read_page.read([BIG], os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
while not (w.review is not None and w.stack.currentWidget() is w.assign_page and "Text check" in w.statusBar().currentMessage()) \
        and time.perf_counter() - t0 < 120:
    app.processEvents(); time.sleep(0.01)
took = time.perf_counter() - t0
CR.text_check = real
got = seen.get("n", 0)
tm.stop(); P.on = False; app.processEvents()
check("a large read: its matrix is made", w.review is not None and len(w.review.M.items) > CR.INLINE_CHECK,
      w.review is not None and len(w.review.M.items))
late = max(P.late) if P.late else 99.0
print(f"TIMING a read whose check is {SECS} s of plain Python work off the window's thread ({took:.1f} s in all): a posted event was at most {late:.2f} s late; "
      f"{ticks[0]} timer ticks; {len(P.late)} events handled")
check("the work ran off the window's thread and came back with its result", seen.get("thread") is not MAIN and got > 0, seen)
check("... with the switch interval shortened while it ran", seen.get("switch", 1) <= 0.001, seen.get("switch"))
check("... and put back after", sys.getswitchinterval() == before, (sys.getswitchinterval(), before))
check("... the window got to every posted event within 4 seconds", late < 4.0, late)
check("... and its own timers ran (at least 2 a second)", ticks[0] >= 2 * SECS, ticks[0])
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
