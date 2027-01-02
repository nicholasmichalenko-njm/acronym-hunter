"""How long the main window takes to build, and where the time goes (open item D46). A build tool, not in the app.
Run from the app's folder, in a folder of its own for data (nothing of the person's is read):
    python tools/start_time.py            one start, timed in parts
    python tools/start_time.py profile    the same with the slowest functions
    python tools/start_time.py nogc | nohint | nofmt      the same start without one thing, to see what it costs
Made-up data only; nothing leaves the PC."""
import builtins
import os
import shutil
import sys
import tempfile
import time

T = time.perf_counter
t0 = T()
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
what = sys.argv[1] if len(sys.argv) > 1 else ""
tmp = tempfile.mkdtemp()
os.environ.update(AH_TEST="1", SK_SANDBOX_TEMP="temp_qt", SK_DATA_DIR=os.path.join(tmp, "Stationkeeper Data"))
import app_gui as A                                       # noqa: E402
t1 = T()
from PySide6.QtWidgets import QApplication, QWidget       # noqa: E402
from skqt import design, motion                           # noqa: E402
from skqt.mainwin import MainWindow                       # noqa: E402
t2 = T()
if what == "nohint":
    del motion._Waits.styleHint
if what == "nofmt":
    import skqt.prodstdpage as PS

    class _None(QWidget):
        def __init__(self, *_a):
            super().__init__()

        def __getattr__(self, _n):
            return lambda *a, **k: None
    PS.StandardsPage = _None
app = QApplication([])
design.apply(app, "light")
cfg = os.path.join(tmp, "config")
os.makedirs(cfg)
late, sheet = [0.0, 0], [0.0]
real, out = builtins.__import__, design.sheet_aside.__exit__


def counted(name, globals=None, locals=None, fromlist=(), level=0):        # noqa: A002  the outermost import of a module not loaded yet
    new = name not in sys.modules or any(f"{name}.{x}" not in sys.modules and not hasattr(sys.modules[name], x) for x in fromlist or ())
    if late[1] or not new:
        return real(name, globals, locals, fromlist, level)
    late[1] = 1
    a = T()
    try:
        return real(name, globals, locals, fromlist, level)
    finally:
        late[0] += T() - a
        late[1] = 0


def timed(self, *a):
    s = T()
    r = out(self, *a)
    sheet[0] += T() - s
    return r


design.sheet_aside.__exit__ = timed
if what != "profile":
    builtins.__import__ = counted
if what == "nogc":
    import gc
    gc.disable()
p = None
if what == "profile":
    import cProfile
    p = cProfile.Profile()
    p.enable()
t3 = T()
w = MainWindow(app, cfg, A.APP_VERSION)
t4 = T()
if p:
    p.disable()
builtins.__import__ = real
w.show()
app.processEvents()
t5 = T()
print(f"START {what or 'plain'}: engine {t1 - t0:.2f}, Qt and window code {t2 - t1:.2f}, window {t4 - t3:.2f} (of it: late imports "
      f"{'not timed' if p else format(late[0], '.2f')}, the style sheet {sheet[0]:.2f}), shown {t5 - t4:.2f}, all {t5 - t0:.2f} s; {len(app.allWidgets())} parts")
if p:
    import pstats
    s = pstats.Stats(p)
    s.sort_stats("tottime").print_stats(30)
    s.sort_stats("cumtime").print_stats(60)
shutil.rmtree(tmp, ignore_errors=True)
sys.path.insert(0, os.path.join(HERE, "tests"))
import hangguard                                          # noqa: E402  ends without Windows' crash on unloading
hangguard.end(0)
