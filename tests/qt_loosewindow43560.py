"""4.356.0 (open item D58: 12), offscreen: the Acronym Check window (a file with no effort open) shows its own title and the whole
card, at its usual size and at the size a laptop leaves it. Its title was cut in two lines and the card ran off the right
edge. Fictional content."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A, docx
from PySide6.QtWidgets import QApplication
from skqt import design as D, loosecheck as LC

hangguard.arm("QT LOOSE WINDOW 43560", 300)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


A.DB_FILE = os.path.join(tmp, "My_Acronyms.xlsx")
app = QApplication([]); D.apply(app)
p = os.path.join(tmp, "Kestrel notes.docx")
d = docx.Document(); d.add_paragraph("The Kestrel Ground Segment (KGS) and the KNAV relay hold the KMV on its track at 5 GHz."); d.save(p)
w = LC.open_on([p], tmp)


def pump(n=15):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


for _ in range(1500):
    pump(1)
    if w.page.worker is None and w.page.session is not None and w.page.session.results:
        break
for size in ((1440, 900), (1280, 720)):
    w.resize(*size); w.page.select("KGS"); pump()
    check(f"{size[0]} wide: the title is on one line, whole", not w.head.wordWrap() and w.head.width() >= w.head.fontMetrics().horizontalAdvance(w.head.text()) and w.head.height() < 2 * w.head.fontMetrics().height(),
          (w.head.size(), w.head.sizeHint()))
    bar = w.page.card_area.horizontalScrollBar()
    check(f"{size[0]} wide: the whole card shows", bar.maximum() == 0 and w.page.card.width() <= w.page.card_area.viewport().width(),
          (bar.maximum(), w.page.card.width(), w.page.card_area.viewport().width()))
    check(f"{size[0]} wide: the page beside it keeps its room", w.page.mid.width() >= 400, w.page.mid.width())
    check(f"{size[0]} wide: the window is no wider than asked", w.width() == size[0], w.width())
w.done = True; w.close(); pump()

print(f"QT LOOSE WINDOW 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
