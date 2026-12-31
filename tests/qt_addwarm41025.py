"""4.102.5 offscreen (open item B23, third of its fix releases; error E2's kind): adding a new version of a customer
document no longer holds the window while the new file's pages are read. Before, the add itself ran on a worker
thread, but when it ended Documents selected the new version and its status panel asked whether the file has scanned
pages (docstatus._verify, ocrpdf.scanned_pages), which read every page of the file (pagesent.read) on the window's
thread: about 2.5 s for 300 pages on the build PC. Now the add's own worker reads the pages of what it added before
it ends (docstatus.warm), so the panel finds them read. What the panel says is the same. Fictional content (Kestrel)."""
import os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT ADDWARM 41025")
import app_gui as A
import effort as E, pagesent as PS, pdfmini
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def pdf(path, extra=""):
    pages = [[f"L.{p + 1}.{k + 1} The Offeror shall describe the staffing plan for task {p}-{k}{extra if k == 2 else ''}." for k in range(8)]
             for p in range(6)]
    pdfmini.write(path, pages, size=9, lead=13)
    return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CD, solicitation="KES-26-R-0001")
src = os.path.join(tmp, "src"); os.makedirs(src)
V1 = pdf(os.path.join(src, "Section_L.pdf"))
V2 = pdf(os.path.join(tmp, "Section_L_Amendment_0001.pdf"), " and the revised delivery dates")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
MAIN = threading.current_thread()
w.open_effort("Kestrel"); w.go("library"); app.processEvents()
lp = w.library_page

HOLD, LIMIT = 1.0, 0.9                                    # 4.378.0 (D42 u): 0.6 and 0.45 before; a busy PC took a moment more with nothing held
seen = {"reads": [], "late": []}
real = PS.read


def watched(path, *a, **k):
    seen["reads"].append((os.path.basename(path), threading.current_thread()))
    time.sleep(HOLD)                                      # long enough to tell a window that is held from one that is not
    return real(path, *a, **k)


PS.read = watched
last = [0.0]


def tick():
    now = time.perf_counter(); seen["late"].append(now - last[0]); last[0] = now


def close_dialogs():
    for d in app.topLevelWidgets():
        if isinstance(d, QDialog) and d.isVisible():
            d.reject()
    dlg = getattr(lp, "last_summary", None)
    if dlg is not None and hasattr(dlg, "done_now"):
        try:
            dlg.done_now()
        except Exception:  # noqa: BLE001
            pass


def add(path, how):
    """Add one file on Documents with the window's own 20 ms timer running; what the window did meanwhile is in seen."""
    seen["reads"].clear(); seen["late"].clear()
    t = QTimer(); t.setInterval(20); t.timeout.connect(tick); t.start(); last[0] = time.perf_counter()
    lp.add(paths=[path], choices={os.path.basename(path): how})
    end = time.time() + 120
    while (lp.worker is not None or time.time() < quiet[0]) and time.time() < end:
        app.processEvents(); time.sleep(0.01)
        if lp.worker is not None:
            quiet[0] = time.time() + 0.5                  # half a second after the add ends: the panel is drawn by then
    tick(); t.stop()
    close_dialogs(); app.processEvents()


quiet = [0.0]


def panel():
    """The words of the status panel for the document selected on Documents."""
    out = []
    for i in range(lp.st_lines.count()):
        wd = lp.st_lines.itemAt(i).widget()
        if wd is not None:
            out.append(wd.text())
    return out


def held():
    return max(seen["late"] or [0.0])


# ---- the first version of a document
add(V1, {"part_of": "Solicitation", "arrived_as": "Final RFP", "arrived_on": "2026-11-02", "initial": "L", "type": "Section L"})
docs = lp.lib.docs
check("the document is added", len(docs) == 1 and len(docs[0]["versions"]) == 1, [(d["name"], len(d["versions"])) for d in docs])
reads = [r for r in seen["reads"] if r[0].startswith("Section_L")]
check("its pages were read while it was added", len(reads) >= 1, seen["reads"])
check("... never on the window's thread", reads and all(th is not MAIN for _n, th in reads), reads)
check("... and the window answered throughout", held() < LIMIT, round(held(), 2))
first_panel = panel()
check("its status panel says where its text stands", any("text" in x.lower() for x in first_panel), first_panel)

# ---- a new version of it
add(V2, {"part_of": "Solicitation", "arrived_as": "Amendment 0001", "arrived_on": "2026-11-20", "initial": "L", "type": "Section L",
         "choice": "version"})   # 4.234.0 (call b): the version is his pick
docs = lp.lib.docs
check("the new version is added to the same document", len(docs) == 1 and len(docs[0]["versions"]) == 2, [(d["name"], len(d["versions"])) for d in docs])
reads = [r for r in seen["reads"] if "Amendment" in r[0]]
check("the new file's pages were read once while it was added", len(reads) == 1, seen["reads"])
check("... not on the window's thread", reads and all(th is not MAIN for _n, th in reads), reads)
check("... and the window answered throughout", held() < LIMIT, round(held(), 2))
got = panel()
PS.read = real
PS._DOCS.clear()
lp.refresh(); lp.select(docs[0]["id"]) if hasattr(lp, "select") else None; app.processEvents()
want = panel()
check("the status panel says what a plain read makes it say", got == want and len(got) >= 2, (got, want))
check("... and it is the new version it speaks of", lp.lib.latest(docs[0]).get("file", "").lower().count("amendment") == 1, lp.lib.latest(docs[0]).get("file"))

# ---- the helper alone
from skqt import docstatus as DS
PS._DOCS.clear()
calls = []
PS.read = lambda path, *a, **k: (calls.append(os.path.basename(path)), real(path, *a, **k))[1]
made = [(docs[0], lp.lib.latest(docs[0]))]
DS.warm(lp.lib, made) if hasattr(DS, "warm") else None
check("warm reads the pages of a customer PDF that was added", len(calls) == 1, calls)
DS.warm(lp.lib, made) if hasattr(DS, "warm") else None
check("... once: a file already read is not read again", len(calls) == 1, calls)
DS.warm(lp.lib, [({"category": "library", "name": "x"}, lp.lib.latest(docs[0])), (docs[0], {"file": "gone.pdf", "id": "none"})]) if hasattr(DS, "warm") else None
check("... and leaves a reference document and a file that is not there alone", len(calls) == 1, calls)
PS.read = real

k = sum(checks)
print(f"QT ADDWARM 41025 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
