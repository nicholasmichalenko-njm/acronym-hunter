"""4.187.7: On the page puts each find to decide in the middle of the view, at the zoom he set, also on the next page;
"Keep my zoom and place" leaves the view where he put it. Nicholas, 2026-12-14 11:25 MT: "everytime I make a selection
the preview on a graphic jumps up and away ... it should snap the item in question dead center ... This should be
toggleable to so the user has the option to set the zoom and position themselves and it not move at all for each
candidate." Offscreen, on the fictional Kestrel program manual. Fictional content only.
4.300.0 (WP-B): a PDF's pages scroll in one view now, as a Word file's (qt_pdfpages43000), so the pages here are picture
files of the same manual's pages: a picture is what this rule still holds for."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT ACR CENTER 41877", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


w.open_effort("Kestrel"); pump(); w.go("acronyms"); pump()
ap = w.acronym_page
import acrmore as AM, pictures as PIC, picreadings as PR, re, wordbox as WB
MANUAL, PAGES, READ = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Program_Manual.pdf"), [], {}
for n in range(1, 6):                          # pages 2 to 6 as pictures, with the readings a reader would give
    im = PIC._render_pdf_page(MANUAL, n)
    PAGES.append(os.path.join(tmp, f"Kestrel_Manual_Page_{n + 1}.png")); im.save(PAGES[-1])
    READ[PR.key_of(im)] = [(tuple(c * 300 / 72 for c in b), t, 0.97, "read") for b, t in WB.page_words(MANUAL, n)]
A.scan_readings = lambda png: READ[PR.key_of_bytes(png)]
ap.scan(PAGES)
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    pump()
pump(20)
for f, words in zip(PAGES, READ.values()):     # the scan here reads no pictures: its terms are listed by hand
    for t in sorted({m for _b, x, _c, _h in words for m in re.findall(r"\b[A-Z]{2,}\b", x)}):
        AM.add_manual(ap.session, t, "Acronym", "", document=f"{os.path.basename(f)} (Image)", to=("results",))
ap.fill()
from skqt import acrmove as MV, acrviewkeep as VK
op = ap.onpage
op.fill(keep=False); op.wait(120); pump(20)
v = op.view
check("a picture page is shown", op.state == "picture" and op.items, (op.state, len(op.items)))
from skqt import acrfilter as FI
check("Keep my zoom and place is in Filter beside Show Not a term, off at first (4.310.0)",
      ap.keep_view_box.text() == VK.LABEL and not ap.keep_view_box.isChecked()
      and [a.text() for a in FI.menu(ap).actions() if a.isCheckable()] == ["Include comments", "Show Not a term", VK.LABEL])


def mid():
    c = v.mapToScene(v.viewport().rect().center())
    return c.x(), c.y()


def centered(i):
    b = op.items[i]["box"]
    x, y = mid()
    z = v.transform().m11()                   # within 6 screen pixels of dead center (Qt rounds the view to whole pixels)
    return abs(x - (b[0] + b[2]) / 2) * z <= 6 and abs(y - (b[1] + b[3]) / 2) * z <= 6


v.scale(1.6, 1.6); pump(5)
zoom = v.transform().m11()
MV.serve(op, MV.next_here(op)); pump(10)
check("a find served is in the middle of the view", op.sel and centered(op.sel[0]), (mid(), op.items[op.sel[0]]["box"]))
pages, ok_mid, ok_zoom = set(), True, True
for _ in range(8):
    MV.skip(op); op.wait(60); pump(25)
    if not op.sel:
        break
    t0 = time.time()
    while not centered(op.sel[0]) and time.time() - t0 < 10:       # 4.325.0: a busy PC can take longer than half a second for the next page
        pump(5)
    pages.add(op.key)
    ok_mid &= centered(op.sel[0])
    ok_zoom &= abs(v.transform().m11() - zoom) < 1e-3
check("after each decision the next find is in the middle, on the next page too", ok_mid and len(pages) > 1, pages)
check("... at the zoom he set (a new page is not fitted again)", ok_zoom, (v.transform().m11(), zoom))

ap.keep_view_box.setChecked(True); pump(3)
check("ticked: kept on this PC", A.load_settings().get(VK.KEY) is True)
v.scale(0.8, 0.8); v.centerOn(250, 250); pump(5)
here, z2 = mid(), v.transform().m11()
still = True
for _ in range(4):
    MV.skip(op); op.wait(60); pump(25)
    still &= abs(mid()[0] - here[0]) * z2 <= 6 and abs(mid()[1] - here[1]) * z2 <= 6 and abs(v.transform().m11() - z2) < 1e-3
check("ticked: the view does not move or zoom between finds, nor on a new page", still, (mid(), here))
ap.keep_view_box.setChecked(False); pump(3)
check("unticked: kept off", A.load_settings().get(VK.KEY) is False)


# ---- no scroll bar on the right: the page fits its window and the picture moves only inside itself (his words 2026-12-14
# 11:28 MT: "It should not scroll at all so user only needs to move within the preview to see")
from PySide6.QtWidgets import QScrollArea
from PySide6.QtCore import Qt
w.resize(1366, 740); pump(30)
ap = w.stack.currentWidget(); sa = ap.parentWidget()
while sa is not None and not isinstance(sa, QScrollArea): sa = sa.parentWidget()
check("the Acronyms page is no taller than the room the window gives it", sa is not None and ap.height() <= sa.viewport().height(),
      f"{ap.height()} in {sa.viewport().height() if sa else None}")
bot = v.mapTo(sa.viewport(), v.rect().bottomLeft()).y() if sa else 9999
check("the whole preview is inside the window", bot <= sa.viewport().height(), str(bot))
check("the preview has no scroll bars of its own", v.verticalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
      and v.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff)
y0 = v.verticalScrollBar().value(); v.verticalScrollBar().setValue(y0 + 40); pump(3)
check("the picture still moves inside the preview (drag or Space)", v.verticalScrollBar().value() != y0 or v.verticalScrollBar().maximum() == 0)

from PySide6.QtGui import QWheelEvent
from PySide6.QtCore import QPoint, QPointF


def wheel(dy, mods=Qt.NoModifier):
    c = QPointF(v.viewport().rect().center())
    ev = QWheelEvent(c, QPointF(v.viewport().mapToGlobal(c.toPoint())), QPoint(0, 0), QPoint(0, dy), Qt.NoButton, mods,
                     Qt.NoScrollPhase, False)
    v.wheelEvent(ev); pump(2)


z0, y0 = v.transform().m11(), v.verticalScrollBar().value()
wheel(-120)
check("the wheel moves the picture down and does not zoom (his words: \"Scroll wheel needs to stop zooming in\")",
      abs(v.transform().m11() - z0) < 1e-6 and v.verticalScrollBar().value() > y0, (v.transform().m11(), z0))
x0 = v.horizontalScrollBar().value(); wheel(-120, Qt.ShiftModifier)
check("Shift+wheel moves it sideways", abs(v.transform().m11() - z0) < 1e-6 and v.horizontalScrollBar().value() > x0)
wheel(120, Qt.ControlModifier)
check("Ctrl+wheel zooms in one small step", abs(v.transform().m11() / z0 - 1.1) < 1e-3, v.transform().m11() / z0)

print(f"QT ACR CENTER 41877 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
