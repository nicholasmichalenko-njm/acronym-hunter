"""4.375.0 offscreen (E43): an effort that was refused as it opened (a copy whose matrix is open in Excel; one open in another
window) can be opened again from the menu and from its card once the cause is gone, as the message says. Fictional (Kestrel)."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
SAID = []
QMessageBox.information = staticmethod(lambda *a, **k: SAID.append(a[2]))
from skqt import design as D, frame
import compliance as C, effort as E, effortrelink as ER, workspace as W
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))


def effort(name):
    d = os.path.join(tmp, name); os.makedirs(d)
    p = os.path.join(d, f"{name}_Effort_List.xlsx"); L = E.EffortList(p, name); L.pending = True; L.save()
    m = os.path.join(d, f"{name}_Compliance_Matrix.xlsx"); C.Matrix(m, name).save()
    W.Workspace(W.data_dir_for(p), name).set("compliance_path", m)
    reg.put(name, path=p)
    return d, p, m


kd, kp, km = effort("Kestrel"); effort("Osprey")
# a copy made and worked in before 4.374.0: its matrix path is the original's, and nothing says which folder it is in
cd = os.path.join(tmp, "Kestrel copy"); shutil.copytree(kd, cd)
cp, cm = os.path.join(cd, os.path.basename(kp)), os.path.join(cd, os.path.basename(km))
later = time.time() + 60; os.utime(km, (later, later))
COPY = "Kestrel (2)"; reg.put(COPY, path=cp)
from skqt import mainwin as MW
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
entries = lambda: [a.text() for a in frame.effort_menu(w).actions()]
data = lambda p: open(p, "rb").read()


def nothing_open(why, name):
    app.processEvents()
    check(f"{why}: nothing is open, and the window doesn't say it is", w.ws is None and w.review is None and name not in w.windowTitle(), w.windowTitle())
    check("... Efforts and Programs shows, not the effort open before", w.stack.currentWidget() is w.efforts_page)
    check("... the menu offers it, and no Overview", f"Switch to {name}" in entries() and "Overview" not in entries(), entries())
    check("... and no card says it is open", not [n for n, c in w.efforts_page.cards.items() if "Open now" in " ".join(x.text() for x in c.findChildren(MW.QLabel))])


w.open_effort("Osprey"); w.go("overview"); app.processEvents()
was, before = os.replace, (data(km), data(cm))


def busy(a, b, *x, **k):
    if os.path.abspath(b) == os.path.abspath(cm):
        raise PermissionError("open in Excel")
    return was(a, b, *x, **k)


os.replace = busy
check("a copy whose matrix is open in Excel is not opened, and says why", w.open_effort(COPY) is False and len(SAID) == 1 and "close it there" in SAID[0], SAID)
nothing_open("refused", COPY)
check("... neither matrix changed, and nothing is left beside them", (data(km), data(cm)) == before and not [f for f in os.listdir(cd) if f.endswith(".tmp")], os.listdir(cd))
w.go("overview"); app.processEvents()
check("Overview has nothing of the effort open before", w.overview_page.empty.isVisibleTo(w) and not w.overview_page.body.isVisibleTo(w))
check("the hold on it is let go", not os.path.isfile(os.path.join(W.data_dir_for(cp), "lock.json")))
os.replace = was
w.go("efforts"); check("Excel closed: its card opens it", w.efforts_page.open(COPY) and w.ws is not None and w.review.M.path == cm, w.review and w.review.M.path)
check("... and the window says so", w.effort_name == COPY and w.stack.currentWidget() is w.overview_page and data(km) == before[0])

# ---- open in another window: the effort open before can be opened again too
real = W.Workspace.acquire_lock; W.Workspace.acquire_lock = lambda self, force=False: False
w.open_effort("Osprey"); W.Workspace.acquire_lock = real
nothing_open("open elsewhere", COPY)
frame.switch(w, COPY); app.processEvents()
check("the menu opens the one that was open before", w.ws is not None and w.effort_name == COPY)

# ---- an effort closed by archiving it, then restored
w.efforts_page.archive(COPY, answer=True); w.efforts_page.restore(COPY); app.processEvents()
check("an effort archived while open, then restored, opens from its card", w.ws is None and w.efforts_page.open(COPY) and w.ws is not None)
print(f"QT REFUSED 43750 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
