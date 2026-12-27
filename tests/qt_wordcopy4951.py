"""4.95.1 offscreen (error E3's freeze, C1 checkpoint of 2026-11-30): making a Word copy of a PDF no longer holds the
window. Before, Quick tools > Make a Word file from a PDF, Redlining's Prepare, Reviewer markups and Deliverables' Make
a Word file all built the copy on the window's thread (12 s for the eight pages of the fictional program manual, 7 s of
it picture encoding), so the window did not answer until it was done. Now the copy is built on a worker thread under a
cover that says what is happening; the window's own timers keep running; the result is the same file, returned as
before. Fictional content (Kestrel)."""
import os, shutil, sys, tempfile, threading
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")     # 4.106.0: Quick tools keeps the work as quick work
import hangguard
hangguard.arm("QT WORDCOPY 4951")
import app_gui as A
import redlinecopy as RC, redlineprep as RP
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
loose = os.path.join(tmp, "loose"); os.makedirs(loose)
PDF = os.path.join(loose, "Kestrel_Program_Manual.pdf")
shutil.copy2(os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Program_Manual.pdf"), PDF)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
MAIN = threading.current_thread()

# ---- where the copy is built, and what the window does meanwhile
seen = {"threads": [], "cover": [], "ticks": 0, "closed": None}
real = RP.prepare


def watched(*a, **k):
    seen["threads"].append(threading.current_thread())
    return real(*a, **k)


RP.prepare = watched


def tick():
    seen["ticks"] += 1
    ov = getattr(w, "overlay", None)
    seen["cover"].append(bool(ov is not None and ov.isVisible()) and ov.title.text())
    if seen["ticks"] == 3:                                 # the window's Close while it works is refused
        seen["closed"] = w.close()


t = QTimer(); t.setInterval(50); t.timeout.connect(tick); t.start()
out = w.tools_page.run("redline", [PDF]); t.stop(); app.processEvents()
out = out[0] if out else None
import quickhomes as QH                                 # 4.106.0 (Nicholas 2026-12-02 23:09 MT, "In the work"): not beside the PDF
check("Quick tools: the Word file is made in the quick work's Redlines folder (4.106.0; beside the PDF before)", out and os.path.isfile(out)
      and os.path.basename(os.path.dirname(out)) == "Redlines" and os.path.normcase(out).startswith(os.path.normcase(QH.quick_dir(A.DATA_DIR)))
      and QH.is_quick(w.efforts, w.effort_name), out)
check("... whole, with its sidecar", out and __import__("zipfile").is_zipfile(out) and len((RC.sidecar(out) or {}).get("paragraphs") or []) >= 10
      and (RC.sidecar(out) or {}).get("source") == os.path.basename(PDF), (out and os.path.getsize(out), (RC.sidecar(out) or {}).get("source")))
check("the copy is built off the window's thread", seen["threads"] and all(th is not MAIN for th in seen["threads"]), seen["threads"])
check("the window's own timers ran while it was built (it was not held)", seen["ticks"] >= 5, seen["ticks"])
check("a cover says what is happening while it works", any(c and "Word file" in c for c in seen["cover"]), seen["cover"][:5])
check("... and is gone when it is done", not w.overlay.isVisible() if getattr(w, "overlay", None) is not None else False)
check("the window's Close while it works is refused, and the window stays", seen["closed"] is False and w.isVisible(), seen["closed"])
check("the status line says it was prepared", "Prepared:" in w.statusBar().currentMessage(), w.statusBar().currentMessage())

# ---- an error in the worker comes back as it did on the window's thread
PIC = os.path.join(loose, "not a pdf.pdf")
open(PIC, "wb").write(b"not a pdf")
seen["threads"].clear()
try:
    bad = w.redline_page.prepare(path=PIC)
    raised = ""
except Exception as ex:  # noqa: BLE001
    bad, raised = None, type(ex).__name__
before = None
try:
    real(PIC, loose)
except Exception as ex:  # noqa: BLE001
    before = type(ex).__name__
check("a file that cannot be read fails the way it did before", (raised or "status") == (before if before not in ("ValueError", "PermissionError") else "status")
      and not bad, (raised, before))
check("... and the cover is gone and the window answers", not w.overlay.isVisible() and w.isEnabled())

# ---- the same for Reviewer markups (it goes through the same Prepare)
seen["threads"].clear(); os.remove(out); os.remove(out + RC.SIDE) if os.path.isfile(out + RC.SIDE) else None
mp = getattr(w, "markups_page", None)
if mp is not None:
    mp = mp.pane                                 # 4.359.0: the Word files made from PDFs are under More
    out2 = mp.from_pdf(PDF); app.processEvents()
    check("Reviewer markups: the Word file is made off the window's thread too", out2 and os.path.isfile(out2)
          and seen["threads"] and all(th is not MAIN for th in seen["threads"]), (out2, seen["threads"]))
else:
    print("SKIP: no Reviewer markups page on this window")

k = sum(checks)
print(f"QT WORDCOPY 4951 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
