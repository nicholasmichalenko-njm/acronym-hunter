"""4.353.3 offscreen (faults E8, E9 and E10 of the pressure test): a decision that cannot be saved is never lost without a
question. The disk is full, the effort's folder cannot be written in, or it is moved while the effort is open: the line
under the header says what is not saved and why, closing (or opening another effort) asks, the save goes through by
itself once it can, and a moved folder is never made again at its old place. Fictional content."""
import builtins, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT NOT SAVED 43533")
import app_gui as A
import compliance as C, effort as E, effortrec as R2, workspace as W
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


def wait(cond, secs=20):
    t = time.time()
    while time.time() - t < secs and not cond():
        app.processEvents(); time.sleep(0.02)
    return bool(cond())


class Refuse:
    """Every write in a folder fails with this error, as Windows gives it: a full disk (28) or no permission (13). Python's
    own mkstemp and mkdtemp try two billion names on Windows when a folder has no permission: here that is FROZEN."""
    on, frozen = None, []

    def __init__(self):
        self.open, self.os_open, self.mkdir = builtins.open, os.open, getattr(W, "_mkdir", os.mkdir)
        self.mkstemp, self.mkdtemp = tempfile.mkstemp, tempfile.mkdtemp
        builtins.open, os.open = self._open, self._os_open
        tempfile.mkstemp = lambda *a, **k: self._endless(self.mkstemp, *a, **k)
        tempfile.mkdtemp = lambda *a, **k: self._endless(self.mkdtemp, *a, **k)
        if hasattr(W, "_mkdir"):
            W._mkdir = self._mk

    def _in(self, p):
        return self.on is not None and isinstance(p, (str, bytes)) and os.path.abspath(os.fsdecode(p)).startswith(self.on[0])

    def _hit(self, p):
        if self._in(p):
            raise (PermissionError if self.on[1] == 13 else OSError)(self.on[1], "refused", p)

    def _open(self, p, mode="r", *a, **k):
        if any(x in mode for x in "wax+"):
            self._hit(p)
        return self.open(p, mode, *a, **k)

    def _os_open(self, p, flags, *a, **k):
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            self._hit(p)
        return self.os_open(p, flags, *a, **k)

    def _mk(self, p, *a, **k):
        self._hit(p)
        return self.mkdir(p, *a, **k)

    def _endless(self, real, *a, **k):
        if k.get("dir") and self._in(k["dir"]):
            if self.on[1] == 13:
                self.frozen.append(k["dir"]); time.sleep(1)
            self._hit(k["dir"])
        return real(*a, **k)


R = Refuse()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
EDIR = {}
for name in ("Heron", "Osprey"):
    d = EDIR[name] = os.path.join(tmp, "Efforts", name); os.makedirs(d)
    p = os.path.join(d, f"{name}_Effort_List.xlsx")
    L = E.EffortList(p, name); L.pending = True; L.save()
    M = C.Matrix(os.path.join(d, f"{name}_Compliance_Matrix.xlsx"), name)
    M.items = C.extract([("Section L.docx", [("Page 1", "L.4 Technical. The Offeror shall describe the thermal design. The Offeror shall provide the schedule.")])])
    M.outline = C.parse_outline("1.1 Technical Approach\n1.2 Schedule"); M.save()
    W.Workspace(W.data_dir_for(p), name).set("compliance_path", M.path)
    reg.put(name, path=p)
app = QApplication([]); D.apply(app)
HOME = EDIR["Heron"]
asked = []


def by_itself(w):
    """Every repeating timer of the window goes off once. Seconds taken on the window's thread."""
    t = time.time()
    for q in w.findChildren(QTimer):
        if q.isActive() and not q.isSingleShot():
            q.timeout.emit()
    app.processEvents()
    return time.time() - t


WIN = []


def window(effort="Heron"):
    """The window as it opens again: one window, shown again with nothing kept in it (a new one each time takes 12 s)."""
    if not WIN:
        WIN.append(MainWindow(app, cfg, A.APP_VERSION)); WIN[0].resize(1500, 950)
    w = WIN[0]; w.show(); w.acronym_page.session = None
    w.open_effort(effort); w.go("acronyms"); app.processEvents()
    return w


def answers(w, *say):
    """The question's answers in turn; each is kept with what the question said. "again" can be a function to run first."""
    say = list(say)

    def one(text):
        a = say.pop(0) if say else "leave"
        asked.append(text)
        if callable(a):
            a(); return "again"
        return a
    w.save_answer = one
    asked.clear()


def decide(w, term, meaning):
    s = w.acronym_page.session
    s.results.setdefault(term, {"category": "Acronym", "status": "Needs Review", "locations": ["Draft.docx, page 1"], "count": 1, "definitions": []})
    s.add([term], meaning); s.save(); app.processEvents()


def settled(w):
    pg = w.acronym_page
    return not pg._save_timer.isActive() and not (getattr(pg, "_saver", None) is not None and pg._saver.isRunning())


def on_disk(term, effort="Heron"):
    p = os.path.join(EDIR[effort], f"{effort}_Effort_List.xlsx")
    row = E.EffortList(p, effort).load().rows.get(term) or {}
    got = ((W.read_json(os.path.join(W.data_dir_for(p), "session.json"), {}) or {}).get("results") or {}).get(term) or {}
    return row.get("Definition"), bool(got)


# ---- E8: the disk is full
w = window()
R.on = (HOME, 28)
decide(w, "KGS", "Kestrel Ground Station"); wait(lambda: settled(w)); wait(lambda: not w.save_strip.isHidden(), 5)
text = w.save_strip.text.text()
check("full disk: the line under the header says what is not saved and that the disk is full", not w.save_strip.isHidden() and "acronym decisions" in text and "full" in text, text)
check("... and does not say another program has the file", "another program" not in text + w.acronym_page.progress.text(), w.acronym_page.progress.text())
check("... beside the tabs it is one short line: a long one pushed the buttons out of the window", w.acronym_page.progress.text().startswith("Not saved yet") and len(w.acronym_page.progress.text()) < 45, w.acronym_page.progress.text())
check("... no half-written copy is left", not [f for r, _d, fs in os.walk(HOME) for f in fs if f.endswith(".tmp")])
answers(w, "stay"); w.close(); app.processEvents()
check("closing asks, and Keep Working keeps the window and the effort open", w.isVisible() and w.ws is not None and len(asked) == 1 and "full" in asked[0], asked)
answers(w, "stay")
check("opening another effort asks too, and stays", w.open_effort("Osprey") is False and w.effort_name == "Heron" and len(asked) == 1, (w.effort_name, asked))
R.on = None
w.safety.tick(); app.processEvents()
check("... and beside the tabs it no longer says Not saved yet", "Not saved" not in w.acronym_page.progress.text(), w.acronym_page.progress.text())
check("space again: it is saved by itself and the line goes", on_disk("KGS") == ("Kestrel Ground Station", True) and w.save_strip.isHidden(), (on_disk("KGS"), w.save_strip.text.text()))
answers(w); w.close(); app.processEvents()
check("nothing is asked when all is saved", not asked and not w.isVisible(), asked)

# ---- closing at once, while the write that will fail is still waiting or running
w = window()
R.on = (HOME, 28)
decide(w, "KTM", "Kestrel Test Model"); w.acronym_page._save_timer.setInterval(0); w.acronym_page._save_timer.start(); app.processEvents()
answers(w, lambda: setattr(R, "on", None)); w.close(); app.processEvents()
check("closed while the write was under way: asked, and Try Again saves it once there is space", len(asked) == 1 and on_disk("KTM") == ("Kestrel Test Model", True) and not w.isVisible(), (asked, on_disk("KTM")))

# ---- E9: the folder cannot be written in
w = window()
R.on = (HOME, 13)
decide(w, "KRP", "Kestrel Range Plan"); wait(lambda: settled(w)); wait(lambda: not w.save_strip.isHidden(), 5)
check("a folder that cannot be written in: the line says so", "read-only" in w.save_strip.text.text() and not w.save_strip.isHidden(), w.save_strip.text.text())
w.safety.crash_answer = "keep"; crashes = []
real = w.safety.crashed
w.safety.crashed = lambda *a: (crashes.append(a), real(*a))[1]
hook = w.safety.install_crash_screen()
w.go("overview"); app.processEvents()
check("leaving the page raises nothing", crashes == [], crashes)
os.environ["SK_EFFORTDATA_TEST"] = "1"
took = by_itself(w); job = getattr(w, "_effdata_job", None)
if job:
    job["thread"].join(60); job["state"] = job.get("state") or {"x": 1}
took += by_itself(w)
check("what the window does by itself, every timer: no crash, and no long stop", crashes == [] and took < 3, (took, crashes))
check("... and nothing tries names without end, as Python's own temporary files do on Windows", R.frozen == [], R.frozen)
del os.environ["SK_EFFORTDATA_TEST"]
sys.excepthook = sys.__excepthook__
try:
    w.ws.set("client_lists_off", ["x"])
except OSError as e:
    w.safety._last_crash = 0; real(type(e), None, e)
check("a change refused outright is said not to be saved, never \"Your work is saved\"", "was not saved" in w.safety.refused_text and "read-only" in w.safety.refused_text, w.safety.refused_text)
w.review.req([w.review.M.items[0]], "1.1 Technical Approach"); w.changed(); w.save_now(); app.processEvents()
check("the matrix: Not saved, not Saving, and the line names it", "Not saved" in w.saved.text() and "compliance matrix" in w.save_strip.text.text(), (w.saved.text(), w.save_strip.text.text()))
answers(w, "again", lambda: setattr(R, "on", None)); w.close(); app.processEvents()
got = C.Matrix(os.path.join(HOME, "Heron_Compliance_Matrix.xlsx")).load()
check("closing asks until it is saved: both are named, and both are kept", len(asked) == 2 and "acronym decisions" in asked[0] and "compliance matrix" in asked[0]
      and on_disk("KRP") == ("Kestrel Range Plan", True) and got.items[0]["decision"] == "Keep" and not w.isVisible(), (asked, on_disk("KRP")))

# ---- E10: the folder is moved while the effort is open
w = window()
AWAY = HOME + " moved"
os.rename(HOME, AWAY)
decide(w, "KLV", "Kestrel Launch Vehicle"); wait(lambda: settled(w)); w.safety.tick(); app.processEvents()
text = w.save_strip.text.text()
check("a moved folder: the line says it is not where it was", not w.save_strip.isHidden() and "not where it was" in text and HOME in text, text)
for page in ("library", "overview", "assign", "settings", "acronyms"):
    w.go(page); app.processEvents()
w.review.req([w.review.M.items[1]], "1.2 Schedule"); w.changed(); w.save_now(); w.safety.tick(); time.sleep(0.6); app.processEvents()
DRAFT = os.path.join(tmp, "Kestrel draft.docx"); open(DRAFT, "wb").write(b"x")
import office_pdf as OP, wordpages as WP
WP.make_copies([DRAFT], os.path.join(w.ws.root, "pages"), maker=lambda p, f: OP.make_many(p, f, runner=lambda *a: (0, b"", b"")))    # as Word's job does on Windows
for make in (os.makedirs, lambda p: tempfile.mkdtemp(dir=os.path.dirname(p)), lambda p: __import__("pathlib").Path(p).mkdir(parents=True), lambda p: W.Workspace(w.ws.root)):
    try:
        make(os.path.join(w.ws.root, "new", "deep"))
    except OSError:
        pass
by_itself(w)
check("... nothing is made at the old place, not by the job that copies Word pages either", not os.path.exists(HOME), [os.path.join(r, f) for r, _d, fs in os.walk(HOME) for f in fs][:8])
answers(w, "stay"); w.close(); app.processEvents()
check("... closing asks", w.isVisible() and len(asked) == 1 and "not where it was" in asked[0], asked)
os.rename(AWAY, HOME)
w.safety.tick(); wait(lambda: not w.review.M.pending); w.safety.tick(); app.processEvents()
check("... and beside the tabs too", "Not saved" not in w.acronym_page.progress.text(), w.acronym_page.progress.text())
check("put back: everything is saved by itself and the line goes", on_disk("KLV") == ("Kestrel Launch Vehicle", True) and not w.review.M.pending and w.save_strip.isHidden(),
      (on_disk("KLV"), w.review.M.pending, w.save_strip.text.text()))
os.rename(HOME, AWAY)
decide(w, "KAA", "Kestrel Antenna Array")
answers(w, "leave"); w.close(); app.processEvents(); time.sleep(0.3); app.processEvents()
check("left without saving: closed, and nothing is made at the old place", not w.isVisible() and len(asked) == 1 and not os.path.exists(HOME), (asked, os.path.exists(HOME)))
os.rename(AWAY, HOME)
check("... what was there before the move is intact", on_disk("KLV") == ("Kestrel Launch Vehicle", True) and on_disk("KAA") == (None, False))

# ---- the list open in Excel: its recovery copy holds the decision, so nothing is asked, as before
w = window()
real_save = E.EffortList.save


def locked(self):
    raise E.ListLocked(self.path)


E.EffortList.save = locked
decide(w, "KMC", "Kestrel Mission Control"); answers(w); w.close(); app.processEvents()
E.EffortList.save = real_save
check("the list open in Excel: closing does not ask", not asked and not w.isVisible(), asked)
w = window()
check("... and the decision is back when the effort opens", (w.acronym_page.session.effort.rows.get("KMC") or {}).get("Definition") == "Kestrel Mission Control")
answers(w); w.close()

# ---- from the code review: what the list's save says, a neighbor's folder, a job after closing, the crash screen
w = window(); s = w.acronym_page.session
E.EffortList.save = locked
s.effort.pending = s.list_unsaved = True
check("a list Excel holds is not told as written", s.flush() is False and s.list_unsaved)
E.EffortList.save = real_save; s.flush()
R.on = (HOME, 28); snap = w.safety.snapshot
w.safety.snapshot = lambda *a, **k: 1 / 0
w.safety._last_crash = 0; w.safety.crash_answer = "keep"
w.safety.crashed(OSError, None, OSError(28, "refused", HOME))
check("the crash screen says why also when no snapshot can be made", "full" in w.safety.refused_text, w.safety.refused_text)
w.safety.snapshot = snap; R.on = None; w.safety.tick()
answers(w); w.close(); app.processEvents()

two = os.path.join(tmp, "Two"); a, b = (W.Workspace(os.path.join(two, f"{x} - app data"), x) for x in ("A", "B"))
a.acquire_lock(); b.acquire_lock()
os.rename(a.root, a.root + " away")
b.set("k", 1)
check("two efforts in one folder: one gone does not stop the other's saves", b.get("k") == 1 and W.gone(a.p("x.json")) and not W.gone(b.p("x.json")))
b.release_lock(); os.rename(b.root, b.root + " away")
try:
    b.set("k", 2); made = True
except W.FolderGone:
    made = False
check("moved after it closed: a late job does not make the folder again", not made and not os.path.exists(b.root))
a.release_lock()

import glob, re
own = [os.path.basename(p) for p in glob.glob(os.path.join(os.path.dirname(HERE), "*.py")) + glob.glob(os.path.join(os.path.dirname(HERE), "skqt", "*.py"))
       if re.search(r"tempfile\.mk(stemp|dtemp)\([^)\n]*dir=", open(p, encoding="utf-8").read())]
check("no page or module makes a temporary file in an effort's folder by Python's own way", set(own) <= {"graphicsreview_main.py", "skqt_main.py"}, own)

above = os.path.join(tmp, "Above"); c = W.Workspace(os.path.join(above, "Kestrel", "C - app data"), "C"); c.acquire_lock()
os.rename(above, above + " away")
for make in (lambda: os.makedirs(c.p("pages"), exist_ok=True), lambda: os.makedirs(above, exist_ok=True), lambda: c.set("k", 1), lambda: W.Workspace(c.root)):
    try:
        make()
    except OSError:
        pass
check("the folder above the effort gone too: it is not made again, not even empty", not os.path.exists(above))
os.rename(above + " away", above); os.makedirs(above, exist_ok=True); c.set("k", 2)
check("... and once it is back, saves go through", c.get("k") == 2)
c.release_lock()

# ---- what a page only looks at is not written: no "not saved" window for a page opened or a decision that moves on
import postsub as PS, toollists as TL
from skqt import acrdecidetab as DT
w = window(); ws = w.ws
TL.seed(ws, "acronyms", ["d1"], once=False)
wrote, put = [], W.write_json
W.write_json = lambda p, d: (wrote.append(p), put(p, d))[1]
TL.seed(ws, "acronyms", ["d1"], once=False)
check("a tool's list with nothing to add is not written again at every look", wrote == [], wrote)
W.write_json = put
raised = []
for how in ("moved", "refused"):
    if how == "moved":
        os.rename(HOME, AWAY)
    else:
        R.on = (HOME, 13)
    for name, look in (("a tool's list", lambda: TL.seed(ws, "acronyms", ["d1", "d2"], once=False)), ("Redlining's first look", lambda: TL.seed(ws, "redline", ["d1"])),
                       ("After Submission", lambda: PS.data(R2.Record(ws.root))), ("page redline", lambda: w.redline_page.refresh()),
                       ("Acronyms opening another section of a document", lambda: w.acronym_page.customer_paths()), ("the Document list", lambda: DT.what_reads(w.acronym_page))):
        try:
            look()
        except OSError as e:
            raised.append((how, name, type(e).__name__))
    if how == "refused":
        t = time.time()
        try:
            W.write_json(os.path.join(ws.root, "not there yet", "deeper", "x.json"), {})
        except OSError:
            pass
        t = time.time() - t
    R.on = None
    if how == "moved":
        os.rename(AWAY, HOME)
check("a page looked at while the folder is away or refuses raises nothing", raised == [], raised)
check("a write into a folder still to be made does not wait when the one above refuses", t < 0.3, t)
answers(w); w.close()

n = sum(checks)
print(f"QT NOT SAVED 43533 {'OK' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})", flush=True)
hangguard.end(0 if n == len(checks) else 1)
