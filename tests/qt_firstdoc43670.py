"""4.367.0 (D83), offscreen: sections typed on Setup in a new effort, then the first document picked in Shred's list: its
page opens when it is extracted. It stayed blank until the app was started again. Fictional."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docintake as DI, docversions as DV, effort as E, toollists as TL
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
pg = w.assign_page
lib = DV.Library(w.ws.p("documents")).load(); ids = []
for n, name in (("Section_L_print.pdf", "Section L"), ("SOW.pdf", "SOW")):
    p = os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n)
    d, _v = lib.add(p, DI.read(p), doc_name=name, role="matrix", initial=name[0], dtype="SOW")
    ids.append(d["id"])
TL.add(w.ws, "shred", ids)
w.go("setups"); app.processEvents()
w.setups_page.use_headings("1 Technical Approach\n1.1 Understanding")
w.go("assign"); app.processEvents()
check("the sections typed made a matrix with no document in it", w.review is not None and not w.review.files())


def pick(did):
    pg.files.setCurrentText(next(k for k, v in pg.extract_entries.items() if v == did))
    wait()


def wait():
    t0 = time.time()
    while (w.read_page.running() or getattr(w.read_page, "_then", None)) and time.time() - t0 < 120:
        app.processEvents(); time.sleep(0.02)
    for _ in range(10):
        app.processEvents(); time.sleep(0.02)


pick(ids[0])
check("the document picked first is the one open", pg.file == "Section_L_print.pdf" and pg.files.currentText() == pg.file, (pg.file, pg.files.currentText()))
check("its page and its pieces are drawn", getattr(pg, "canvas", None) is not None and len(pg.view.boxes) > 5, len(pg.view.boxes))
check("the sections typed are still there", [o["title"] for o in w.review.M.outline][:1] == ["Technical Approach"], w.review.M.outline[:2])
pick(ids[1])
check("a second document picked opens too", pg.file == "SOW.pdf" and pg.files.currentText() == "SOW.pdf" and len(pg.view.boxes) > 5, (pg.file, pg.files.currentText()))
from skqt import shredpick as SP
old = list(pg.view.boxes.values()); SP.extract_file(w, "SOW.pdf"); wait()
check("the open document read again is drawn again, from what was just read", pg.file == "SOW.pdf" and len(pg.view.boxes) > 5 and not any(a is b for a, b in zip(old, pg.view.boxes.values())))
n = sum(checks)
print(f"QT FIRST DOCUMENT {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
from hangguard import end
end(0 if n == len(checks) else 1)
