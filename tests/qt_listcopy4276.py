"""4.276.0: the dated copy of the effort list never raises the error box, and is never lost quietly.

A support report from another PC (4.274.0): FileNotFoundError from the timer's list copy (safety.tick -> list_copy ->
workspace.backup -> shutil.copy2), at the line that opens the new copy (the destination). On Windows that is what a path
past the 260-character limit gives (a deep Desktop or OneDrive folder; the dated name adds about 50 characters), and
also what a folder a sync tool has not finished making gives. The copy was written without the long-path form, a
refused copy was raised into the timer (the error box), and the 10-minute throttle was spent on a copy that was never
made. Here the refusal is played by a copy that fails the way Windows does."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.LOG_DIR = os.path.join(tmp, "logs")
import effort as E, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


real_copy = shutil.copy2
fails = {"n": 0}


def flaky_copy(src, dst, *a, **k):
    if fails["n"] > 0:
        fails["n"] -= 1
        raise FileNotFoundError(2, "The system cannot find the path specified", dst)
    return real_copy(src, dst, *a, **k)


W.shutil.copy2 = flaky_copy
W.BACKUP_RETRY_WAIT = 0.01

# --- the workspace's dated copy
d = os.path.join(tmp, "Heron"); os.makedirs(d)
wb = os.path.join(d, "list.xlsx"); open(wb, "wb").write(b"v1")
ws = W.Workspace(os.path.join(d, "Heron - app data"), "Heron")
fails["n"] = 1
got = None
try:
    got = ws.backup(wb, "effort")
except OSError as e:
    got = e
check("a copy refused once (a folder still being made) is tried again and made", isinstance(got, str) and os.path.isfile(got), got)
fails["n"] = 99
try:
    got = ws.backup(wb, "effort", force=True)
    raised = None
except OSError as e:
    raised = e
fails["n"] = 0
check("a copy refused every time is reported to the caller (not taken for made)", isinstance(raised, OSError), raised)
ws2 = W.Workspace(os.path.join(d, "Other - app data"), "Other")
fails["n"] = 99
try:
    ws2.backup(wb, "effort")
except OSError:
    pass
fails["n"] = 0
check("... and the 10-minute wait is not spent on a copy that was never made", isinstance(ws2.backup(wb, "effort"), str))
seen = []
real_long = W.long_path
W.long_path = lambda p: (seen.append(p), real_long(p))[1]
ws3 = W.Workspace(os.path.join(d, "Third - app data"), "Third")
dest = ws3.backup(wb, "effort")
W.long_path = real_long
check("the copy is written in the long-path form (paths past 260 characters on Windows)",
      dest and any(os.path.basename(dest) in s for s in seen) and wb in seen, seen)

# --- the timer in the window: no error box, a plain status, and the copy made on a later tick
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(os.path.join(EDIR, "Customer documents"))
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=os.path.join(EDIR, "Customer documents"))
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.show()
w.open_effort("Kestrel")
w.safety.tick()                                          # notes the list as it is
L2 = E.EffortList(LIST).load(); L2.client = "Kestrel Space Command"; L2.pending = True; time.sleep(1.1); L2.save()
w.ws._backup_times.clear()
fails["n"] = 99
err = None
try:
    w.safety.tick()
except Exception as e:  # noqa: BLE001
    err = e
fails["n"] = 0
check("the timer's list copy refused: no error (no error box)", err is None, repr(err))
msg = w.statusBar().currentMessage()
check("... the status line says the dated copy was not made and is tried again", "could not" in msg.lower() and "again" in msg.lower(), msg)
check("... and nothing was copied yet", len(w.ws.backups("effort")) == 0)
w.safety.tick()
check("the next tick makes the dated copy", len(w.ws.backups("effort")) == 1, w.ws.backups("effort"))
# Put back an effort list copy: it goes to the list the app reads (the app's copy), not the old Effort List's place
w.close_effort(); E.retire(LIST); w.open_effort("Kestrel")
w.ws._backup_times.clear(); w.ws.backup(E.store(LIST), "effort", force=True)        # holds "Kestrel Space Command"
time.sleep(1.1)
L3 = E.EffortList(LIST).load(); L3.client = "Changed later"; L3.pending = True; L3.save()
pt = [p for p in w.safety.points() if p["kind"] == "effort"][0]
w.safety.restore(pt)
check("put back an effort list copy: the list the app reads is put back", E.EffortList(LIST).load().client == "Kestrel Space Command",
      E.EffortList(LIST).load().client)
check("... and no stray workbook appears at the old Effort List's place", not os.path.isfile(LIST))
w.close()
n = sum(checks)
print(f"QT LISTCOPY PASS ({n}/{len(checks)})" if n == len(checks) else f"QT LISTCOPY FAIL ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
