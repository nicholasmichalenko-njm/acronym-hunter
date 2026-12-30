"""4.375.0 (E35), offscreen: a document picked in Shred is drawn once and not twice, a large one's pages are read off the
window's thread with the same boxes, and after a piece moves only its page is read again. Fictional."""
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
w.go("assign"); app.processEvents()

def pick(did):
    pg.files.setCurrentText(next(k for k, v in pg.extract_entries.items() if v == did))
    wait()


def wait():
    t0 = time.time()
    while (w.read_page.running() or getattr(w.read_page, "_then", None)) and time.time() - t0 < 120:
        app.processEvents(); time.sleep(0.02)
    for _ in range(10):
        app.processEvents(); time.sleep(0.02)


import threading
import pagesent as PS
from skqt import offthread as OT, shredpages as SG
OT.SAVE_INLINE = 0                                             # every document counts as a large one here
reads, main = [], threading.main_thread()
real = PS.place_map


def spy(pdf, n, *a, **k):
    reads.append((n, threading.current_thread() is main))
    return real(pdf, n, *a, **k)


PS.place_map = spy
draws, was_draw = [], pg.build_boxes
pg.build_boxes = lambda: (draws.append(pg.file), was_draw())[1]
pick(ids[1])
pages = len(pg.tops)
check("the first document picked is open, with its boxes", pg.file == "SOW.pdf" and pages > 1 and len(pg.view.boxes) > 5, (pg.file, pages, len(pg.view.boxes)))
check("it was drawn once", draws == ["SOW.pdf"], draws)
check("each page was read once, not on the window's thread", sorted(n for n, _m in reads) == list(range(1, pages + 1)) and not any(m for _n, m in reads), reads)
check("no cover is left", not OT.busy(w) and not w.overlay.isVisible())


def boxes():
    return {i: [(round(r.x(), 1), round(r.y(), 1), round(r.width(), 1)) for r in rs] for i, rs in pg.view.words.items()}


one = boxes(); pg._page_maps = {}; OT.SAVE_INLINE = 10 ** 6
pg.build_boxes()
check("read in place, the boxes are the same", boxes() == one and len(one) > 5, len(one))
reads.clear(); pg.build_boxes()
check("drawn again with nothing moved: no page is read again", reads == [] and boxes() == one, reads)
rows = pg.R.rows_of("SOW.pdf")
two = next((a, b) for a, b in zip(rows, rows[1:]) if a["id"] in pg.placed and b["id"] in pg.placed
           and PS.parse_place(pg.placed[a["id"]][0])[0][0] == PS.parse_place(pg.placed[b["id"]][0])[-1][0])
at = PS.parse_place(pg.placed[two[0]["id"]][0])[0][0]
pg.R.combine(list(two), pg.placed); reads.clear(); pg.build_boxes()
check("two pieces combined: only their page is read again", [n for n, _m in reads] == [at], (reads, at))
check("the page is as it is now", SG.fresh(pg) is False)      # combined since open_file drew it
pg.open_file("SOW.pdf"); check("opened, it is", SG.fresh(pg))
sg = dict(pg.sg); pg.sg.clear(); OT.SAVE_INLINE = 0; pg.run_suggest()
check("the suggestions worked out off the window's thread are the same", {k: v.get("cat") for k, v in pg.sg.items()} == {k: v.get("cat") for k, v in sg.items() if k in pg.sg} and len(pg.sg) > 5, len(pg.sg))
n = sum(checks)
print(f"QT SHRED PAGES {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
from hangguard import end
end(0 if n == len(checks) else 1)
