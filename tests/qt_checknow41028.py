"""4.102.8 offscreen (open item B23, sixth of its fix releases; open items 50 l and 51 o; error E2's kind): Check now
on the Submission Check no longer holds the window while each volume is checked. Before, finalcheck.run read and
checked every volume's Word file on the window's thread (1.4 s for one volume of 150 pages on the build PC, and more
with each volume). Now the volumes are checked on a worker thread under a cover that says so, and the window's timers
keep running; what the page gathers from its own controls is still gathered on the window's thread first. The report
is the same. Fictional content (Kestrel)."""
import os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT CHECKNOW 41028")
import app_gui as A
import docxw, finalcheck as FC
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import mainwin as MW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
MAIN = threading.current_thread()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Kestrel"); f.saved.choose(tmp); f.create(); app.processEvents()
fp = w.finalcheck_page
w.go("finalcheck"); app.processEvents()
d1 = docxw.Doc(); d1.heading("1 Technical Approach", 1); d1.para("The Kestrel bus carries the payload. KESTREL PROPRIETARY."); d1.para("See Figure 2.")
v1 = os.path.join(tmp, "Volume I Technical.docx"); d1.save(v1)
d2 = docxw.Doc(); d2.heading("1 Management Approach", 1); d2.para("The team meets weekly.")
v2 = os.path.join(tmp, "Volume II Management.docx"); d2.save(v2)
fp.add_volumes([v1, v2]); app.processEvents()

seen = {"threads": [], "late": [], "cover": []}
real = FC.run


def watched(vol, ctx):
    seen["threads"].append(threading.current_thread())
    time.sleep(0.4)                                       # long enough to tell a window that is held from one that is not
    return real(vol, ctx)


def strip(reports):
    """A report without the moment it was made."""
    return [(r.get("volume"), r.get("counts"), [(s.get("name"), [(ln.get("status"), ln.get("text"), ln.get("detail")) for ln in s.get("lines", [])])
                                              for s in r.get("sections", [])] if r.get("sections") else r.get("lines")) for r in reports]


def covered():
    ov = getattr(w, "overlay", None)
    return ov is not None and ov.isVisible()


plain = fp.check()
check("a check gives one report per volume, the whole effort and the deliverables", len(plain) >= 3, len(plain))
want = strip(plain)

FC.run = watched
last = [0.0]


def tick():
    now = time.perf_counter(); seen["late"].append(now - last[0]); last[0] = now
    ov = getattr(w, "overlay", None)
    seen["cover"].append(bool(ov is not None and ov.isVisible()) and (ov.title.text(), ov.detail.text()))


w.toast("A note that is still showing")                     # as in real use (4.102.2)
t = QTimer(); t.setInterval(20); t.timeout.connect(tick); t.start(); last[0] = time.perf_counter()
out = fp.check()
tick(); t.stop(); app.processEvents()
check("Check now: each volume is checked, off the window's thread", len(seen["threads"]) == 2 and all(th is not MAIN for th in seen["threads"]), seen["threads"])
check("... the window answered throughout", max(seen["late"]) < 0.35, round(max(seen["late"]), 2))
covers = [c for c in seen["cover"] if c]
check("... under a cover that says the volumes are being checked", any("Checking" in c[0] and "2 volumes" in c[1] for c in covers), covers[:2])
check("... which is gone when it is done", getattr(w, "overlay", None) is not None and not w.overlay.isVisible())
check("... the report is the one a check on the window's thread gives", strip(out) == want, (strip(out)[:1], want[:1]))
check("... the page shows it, as of this check", fp.reports is out and fp.tree.topLevelItemCount() >= 3 and fp.last)
check("... and it is kept in the effort", (fp._ws().get("final_last") or {}) == fp.last)
from PySide6.QtWidgets import QApplication as QA
check("... the wait cursor is put back", QA.overrideCursor() is None)

# ---- a check that fails says so as before, and leaves no cover
def broken(vol, ctx):
    raise RuntimeError("the volume cannot be read")


FC.run = broken
err = None
try:
    fp.check()
except RuntimeError as e:
    err = e
check("a check that raises: the error comes back as from a plain call", err is not None)
check("... with no cover left up and the cursor put back", not covered() and QA.overrideCursor() is None)
FC.run = real

# ---- with no volume there is nothing to cover
check("with no volume given, nothing is checked and no cover goes up", fp.check(vols=[]) == [] and not covered())

k = sum(checks)
print(f"QT CHECKNOW 41028 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
