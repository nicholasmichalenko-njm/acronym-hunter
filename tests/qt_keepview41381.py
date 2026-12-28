"""4.138.1 offscreen: a box clicked on the card's page for another term keeps the page where it is (Nicholas
2026-12-07: "The preview should remain exactly in the view I have it when I click on an item"). Before, the card opened
on the new term framed at its first find, so the page jumped. Fictional content (the Kestrel program)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import QCoreApplication, QEvent, QPointF
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrlayout as AL, acrpick as PK
import acrpage as P

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d0 = os.path.join(tmp, "Kestrel"); os.makedirs(d0)
L = E.EffortList(os.path.join(d0, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
S = os.path.join(A.BASE_DIR, "test_samples")
ap.scan([os.path.join(S, "Kestrel_Program_Manual.pdf")])
while ap.worker is not None and ap.worker.isRunning():
    app.processEvents()
app.processEvents()
s = ap.session
ap.tabs.setCurrentIndex(1); app.processEvents()
AL.pick_count(ap, "Everything") if hasattr(AL, "pick_count") else None
app.processEvents()


def settle():
    for _ in range(3):
        app.processEvents(); QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


terms = list(ap.terms)
loc = next(l for t in terms for l in (s.results[t].get("locations") or [])
           if "(p." in l and sum(1 for u in terms if l in (s.results[u].get("locations") or [])) >= 2)
pair = [t for t in terms if loc in (s.results[t].get("locations") or [])][:2]
ap.select(pair[0]); settle()
wv = ap.where_view
wv.show_place(wv.locs.index(loc)); wv.wait(); settle()
check("the card's page shows the PDF page as a picture", wv.state == "picture", wv.state)
pv = wv.view
settle()
pv.resetTransform(); pv.scale(0.9, 0.9); pv._room(); pv.centerOn(600, 700); settle()
before = PK.where(pv)
wv.last_click = QPointF(320, 410)
wv.on_pick(f"here is {pair[1]} in a line", loc); settle()
nv = ap.where_view
check("the card is for the term clicked", ap.card.title.text() == pair[1], ap.card.title.text())
nv.wait(); settle()
after = PK.where(nv.view)
check("the new card's page is the same place", nv.locs[nv.k] == loc and nv.state == "picture")
check("... at the same zoom", abs(after[0] - before[0]) < 1e-3, (before, after))
check("... with the same point at its top left corner (the page did not jump)", abs(after[1] - before[1]) < 2 and abs(after[2] - before[2]) < 2,
      (before, after))
check("PK.nearest picks the find nearest the click", PK.nearest([(0, 0, 10, 10), (300, 400, 340, 420)], (1, 0, 0, 320, 410)) == 1)
k = sum(checks)
print(f"{k}/{len(checks)} passed")
import hangguard   # 4.364.0: the picked page may still be reading; leaving at once, or Qt aborts on the thread it finds running
hangguard.end(0 if k == len(checks) else 1)
