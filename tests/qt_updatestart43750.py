"""4.375.0 (error E37, PC night of 2026-12-29): an update or a roll back within ten minutes of opening the app is not taken for
a run that stopped. The old version is on record as closed before the new one starts, so the new one opens the last
effort. The minute's mark of a program that is ending says nothing of the one that began. Fictional."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import supportfile as SF
from PySide6.QtWidgets import QApplication, QWidget
from skqt import updates as UP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


box = A.SANDBOX_DIR = tempfile.mkdtemp()
app = QApplication([])
win = QWidget(); win.toast = win.status = lambda t: None


def running():
    """A program that started, came up and reopened its last effort."""
    SF._write(box, {})
    SF.begin(box); SF.started(box); SF.opened(box)
    return SF.BEGAN


class _U:
    clear_handoff = staticmethod(lambda folder: None)
    restart = staticmethod(lambda folder, prog, args: SEEN.append((SF._read(box).get("clean"), args)) or True)


SEEN = []
real, UP.U = UP.U, _U
quits, UP.QApplication = [], type("Q", (), {"instance": staticmethod(lambda: type("I", (), {"quit": lambda s: quits.append(1)})())})
try:
    old = running()
    UP._finish(win, None, None, "", "update")
finally:
    UP.U, UP.QApplication = real, QApplication
check("the old version is on record as closed when the new one starts", SEEN and SEEN[0][0] is True and quits, SEEN)
check("the new version's start is an ordinary one", SF.begin(box) is False, SF.REASON)

# the old program, still ending, marks its minute after the new one began
new = SF.BEGAN
SF.started(box); SF.opened(box)
SF.BEGAN = old
SF.alive(box); SF.opened(box); SF.started(box)
check("a program that is ending marks nothing on the new one's record", not SF._read(box).get("alive"), SF._read(box))
SF.BEGAN = new
SF.alive(box)
check("the new one's own minute counts", bool(SF._read(box).get("alive")))

# an update made by an older version, which starts the new one before it is on record as closed
running()
check("the first start after an older version's update is an ordinary one", SF.begin(box, after_update=True) is False, SF.REASON)
running()
check("a run that stopped soon still gives a safe start", SF.begin(box) is True and SF.REASON == "soon", SF.REASON)
SF._write(box, {"pending": SF.SAFE_AFTER})
check("a new version that never came up twice still gives a safe start", SF.begin(box, after_update=True) is True and SF.REASON == "twice")
src = open(os.path.join(os.path.dirname(HERE), "skqt_main.py"), encoding="utf-8").read()
check("the program says it was started by an update", 'SF.begin(A.SANDBOX_DIR, after_update="--after-update" in args)' in src)

print(f"{sum(checks)}/{len(checks)} passed")
import hangguard
hangguard.end(0 if all(checks) else 1)
