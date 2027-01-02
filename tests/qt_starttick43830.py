"""4.383.0 offscreen (open item D46): while the main window is built, the opening window's bar moves on between pages, no
event is handled, and what Qt asks Python for about every part is out of the way until the window is up."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QStyle
import hangguard
from skqt import design as D, opening as OP
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); D.apply(app, "light")
WAIT = QStyle.SH_ToolTip_WakeUpDelay
check("with no opening window, a tick does nothing", OP.tick() is False)
w = OP.show(app, "4.383.0", "")
time.sleep(OP.EVERY * 2)
fired = []
QTimer.singleShot(0, lambda: fired.append(1))
a = w.bar.grab().toImage()
check("a tick is taken, and a second one at once is not", OP.tick() is True and OP.tick() is False)
time.sleep(OP.ROUND / 5)
check("the bar has moved on", w.bar.grab().toImage() != a and OP.tick() is True)
check("a tick handles no event: a page's timer waits for the window", fired == [])

seen, real, before = [], OP.Bar.repaint, app.style().styleHint(WAIT)


def moved(self):
    seen.append((time.monotonic(), app.style().styleHint(WAIT))); real(self)


OP.Bar.repaint = moved
win = MainWindow(app, os.path.join(tmp, "config"), A.APP_VERSION)
OP.Bar.repaint = real
check("the bar moves on many times while the pages are built", len(seen) >= 8, len(seen))
check("no event was handled while they were built", fired == [])
check("the app's own waits are aside during the build and back after it", before == 500 and all(h != 500 for _t, h in seen)
      and app.style().styleHint(WAIT) == 500, (before, seen[:2], app.style().styleHint(WAIT)))
OP.done(w)
time.sleep(OP.EVERY * 2)
check("once it is gone, a tick does nothing", OP.tick() is False)
win.show(); app.processEvents()
check("the window's timers run as soon as it is up", fired == [1])
n = sum(checks)
print(f"QT START TICK 43830 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")

hangguard.end(0 if n == len(checks) else 1)
