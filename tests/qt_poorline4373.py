"""4.373.0 (PR-2) offscreen: Decide's one line for the pictures that could not be read well, its button opening one at its
place, or a list of them; one opened leaves the line; the line goes when all were opened. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["AH_OCR_ENGINE"] = "tesseract"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PIL import Image
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
import picturn as PT

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.OCR_BACKEND = "tesseract"
A.get_doctr = lambda: None
PT.best = lambda *_a: 0
bad = {}


def once(data):
    import io
    im = Image.open(io.BytesIO(data)).convert("L")
    A._DOCTR_BOXES.words = [("KDL", .4 if im.getpixel((5, 5)) < 200 else .95)] * 6
    return "KDL panel and KPO rail", [((20, 20, 120, 40), "KDL panel and KPO rail", .9, "read")]


A._ocr_once = once
files = []
for n, g in (("Kestrel latch.png", 90), ("Kestrel rail.png", 100), ("Kestrel deck.png", 255)):
    p = os.path.join(tmp, n); Image.new("RGB", (400, 200), (g,) * 3).save(p); files.append(p)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel"); w.go("acronyms"); app.processEvents()
ap = w.acronym_page
check("nothing read: no line", not ap.poor_line.isVisible())


def scan():
    ap.scan(files)
    while ap.worker is not None and ap.worker.isRunning():
        app.processEvents()
    for _ in range(5):
        app.processEvents()


scan()
line = ap.poor_line
check("one line after the read, in plain words", line.isVisible() and line.say.text() == "2 pictures could not be read well. Check them by eye.", line.say.text())
check("its button lists them by name", line.button.text() == "Show Them" and [a.text() for a in line.menu().actions()] == ["Kestrel latch.png (Image)", "Kestrel rail.png (Image)"],
      (line.button.text(), [a.text() for a in line.menu().actions()]))
line.menu().actions()[1].trigger(); app.processEvents(); ap.onpage.wait(); app.processEvents()
check("one picked opens at its place", ap.onpage.key == "Kestrel rail.png (Image)" and ap.onpage.state == "picture", (ap.onpage.key, ap.onpage.state))
check("... and leaves the line", line.say.text() == "1 picture could not be read well. Check it by eye." and line.button.text() == "Show It", line.say.text())
line.button.click(); app.processEvents(); ap.onpage.wait(); app.processEvents()
check("the last one opens at once, and the line goes", ap.onpage.key == "Kestrel latch.png (Image)" and not line.isVisible(), ap.onpage.key)
ap.fill(); app.processEvents()
check("it stays gone until the next read", not line.isVisible())
scan()
check("the next read says them again", line.isVisible() and line.say.text().startswith("2 pictures"))
print(f"POORLINE {sum(checks)} of {len(checks)} passed"); sys.stdout.flush(); os._exit(0 if all(checks) else 1)
