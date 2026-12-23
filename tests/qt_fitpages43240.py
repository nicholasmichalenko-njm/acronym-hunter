"""4.324.0 offscreen: every page of the app, with the fictional Kestrel effort open, at Size 100, 125 and 150% on a
1920 x 1080 screen (so in 1920, 1536 and 1280 points of width): no words are drawn cut off, and the window is never
held wider than the screen (the Acronyms page asked for 1430 points, so its right side was off the screen at 150%).
Each size runs in its own process, since Qt reads the size at start. Fictional."""
import json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
SIZES = (100, 125, 150)
if len(sys.argv) < 2:                                       # one process a size, each with its own data and temp folders
    base = tempfile.mkdtemp(prefix="sk_fitpages_")
    runs, bad = [], 0
    for s in SIZES:
        env = dict(os.environ, QT_SCALE_FACTOR="%g" % (s / 100), QT_QPA_PLATFORM="offscreen", AH_TEST="1",
                   SK_DATA_DIR=os.path.join(base, str(s)), SK_TEST_WORKER=f"{os.environ.get('SK_TEST_WORKER', '')}fit{s}")
        out = open(os.path.join(base, f"{s}.txt"), "wb")
        runs.append((s, out, subprocess.Popen([sys.executable, os.path.abspath(__file__), str(s)], env=env, stdout=out, stderr=subprocess.STDOUT)))
    for s, out, p in runs:
        try:
            p.wait(timeout=600)
        except subprocess.TimeoutExpired:
            p.kill(); p.wait()
        out.close()
        print(f"--- Size {s}%")
        print("\n".join(x for x in open(out.name, encoding="utf-8", errors="replace").read().splitlines() if "propagateSizeHints" not in x))
        bad += p.returncode != 0
    print(f"QT FIT PAGES {'FAIL' if bad else 'OK'} ({len(SIZES) - bad}/{len(SIZES)} sizes)")
    sys.exit(1 if bad else 0)

SIZE = int(sys.argv[1])
WIDE, TALL = int(1920 * 100 / SIZE), int(1000 * 100 / SIZE)
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "data")
import effort as E, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
import cutoff
cutoff.watch()
from skqt import design as D
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(WIDE, TALL); w.show()


def spin(n):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
t = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t < 120:
    spin(2)
check("Kestrel has its matrix", w.review is not None)
w.read_page.panel.dismiss()
seen, cut, wide = [], {}, {}
for key, pg in w.pages.items():
    if pg in seen or not w.go(key):
        continue
    seen.append(pg); w.resize(WIDE, TALL); spin(12)
    cutoff.SEEN.clear(); w.grab(); spin(3)
    got = cutoff.cut()
    if got:
        cut[key] = got
    if w.width() > WIDE:
        wide[key] = w.width()
check("every page looked at", len(seen) >= 45, len(seen))
check(f"no page draws its words cut off at {SIZE}%", not cut, json.dumps(cut)[:3000])
check(f"no page holds the window wider than the screen ({WIDE} points)", not wide, wide)
print(f"{sum(checks)}/{len(checks)} checks passed at {SIZE}%, {len(seen)} pages")
sys.stdout.flush()
hangguard.end(0 if all(checks) else 1)
