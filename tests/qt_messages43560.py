"""4.356.0 (E17, E18), offscreen: messages that were wrong, cut off, or stayed too long. Fictional (Kestrel)."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A  # noqa: E402
import supportfile as SF  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

checks, boxes = [], []
QMessageBox.information = staticmethod(lambda *a, **k: boxes.append(a[2]))
from skqt import design as theme  # noqa: E402
from skqt.mainwin import MainWindow  # noqa: E402


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


for why in ("twice", "soon"):
    line, more = SF.safe_words(why)
    check(f"the safe start's line is short enough for Size 150% ({why})", len(line) <= 80 and line.startswith("Safe start:"), line)
    check("... and the rest is said over it, in lines", all(len(x) <= 80 for x in more.split("\n")) and "support file" in more, more)

cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1300, 800); w.show(); app.processEvents()
w.next_status("Kestrel is ready. Next: add the customer's documents in Documents.")
said = lambda: w.toaster.said if w.toaster.isVisible() else ""        # noqa: E731  4.357.0: the notice says it, not the status bar
check("what comes next is said", "Next:" in said(), said())
w.go("library"); app.processEvents()
check("... and still on the page it names", "Next:" in said(), said())
w.go("settings"); app.processEvents()
check("... but not on a later one", "Next:" not in said(), said())
from skqt import offthread as OT  # noqa: E402
w.go("library"); w.next_status("Kestrel is ready. Next: add the customer's documents in Documents.")
OT._hide_note(w); app.processEvents()
check("a notice a job's cover hid is kept in the status bar", "Next:" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
w.go("settings"); app.processEvents()
check("... and leaves it on a later page too", "Next:" not in w.statusBar().currentMessage(), w.statusBar().currentMessage())
w.status("Saved"); w.go("overview"); app.processEvents()
check("another message stays its time", w.statusBar().currentMessage() == "Saved", w.statusBar().currentMessage())

import workspace as W  # noqa: E402
import effort as E  # noqa: E402
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
w.efforts.put("Kestrel", path=LIST)
real = W.Workspace.acquire_lock
W.Workspace.acquire_lock = lambda self, force=False: False
w.open_effort("Kestrel")
W.Workspace.acquire_lock = real
check("an effort open in another window says why, without old words", boxes and "edition" not in boxes[-1] and "same files" in boxes[-1], boxes)

print(f"QT MESSAGES 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
