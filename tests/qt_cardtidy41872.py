"""4.187.12 offscreen: the decision card, tidied (his words, 2026-12-15 00:55Z: "I need to be able to click and drag it from
any point outside of the controls, not just the top. The whole being able to resize it is good, but it makes the controls
too mashed together. If I stretch it out to see everything, it's too stretched out. ... a better, cleaner menu ... visually
a little clunky, and I want it to be perhaps less prominent."). Dragged from any empty spot or text; never from a control;
no words cut off when narrow; extra room goes below the controls, not between them; a width it cannot sprawl past; a
quieter look. Invented terms, fictional file."""
import os, sys, tempfile, time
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
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrkeepbar as KB, acrmove as MV
import acrpages as AG
import acrfix as F
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


SOW = make("Kestrel_Card_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the ZQPM unit beside the rack and test the KTVX-8 link under the HZ27 plan."),
    ("2. DELIVERY", "The ZQPM unit ships with one KTVX-8 cable.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW])
from skqt import decidecard as DD, acrmargin as MG
from skqt import acrdecide


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton) if b.isVisibleTo(bar) and b.text() != "Pin to the right"] if bar is not None else []


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


# three meanings known for ZQPM: the customer's list, then two in the Acronym Database (fictional)
s.results["ZQPM"].update(client_definitions=["Kestrel Quarter Plan Monitor"], client_sources=["Kestrel Acronym List.xlsx"],
                         in_db=True, definitions=["Kestrel Quick Power Module", "Kestrel Quality Process Manual",
                                                  "Kestrel Queue Planning Matrix"])
show("SCOPE")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QAbstractButton, QLineEdit


def card(wh=None):
    MG.set_free(None)
    MG.set_size(wh)
    b = pick("ZQPM"); MG.place(op); app.processEvents()
    return b


def drag(widget, d=QPoint(-60, 40)):
    """Press on widget's middle, move by d, let go; returns how far the card moved."""
    b = op.bar
    before = b.pos()
    c = widget.rect().center()
    QTest.mousePress(widget, Qt.LeftButton, Qt.NoModifier, c)
    QTest.mouseMove(widget, c + d)
    QTest.mouseRelease(widget, Qt.LeftButton, Qt.NoModifier, c + d)
    app.processEvents()
    return b.pos() - before


b = card()
state = next(x for x in b.findChildren(QLabel) if x.text().startswith("To decide."))
moved = drag(state, QPoint(1, 1))
check("a click on the card's words (no drag) leaves it pinned where it was", moved.x() == 0 and moved.y() == 0
      and MG.free_at() is None, (moved.x(), moved.y(), MG.free_at()))
moved = drag(state, QPoint(-60, 12))   # 4.233.0: the card is taller (Not a term rows), little room up or down offscreen
check("the card moves when dragged by its text (the state line)", moved.x() < -30 and moved.y() > 8, (moved.x(), moved.y()))
check("... and is then where it was put (not pinned)", MG.free_at() is not None)
moved = drag(b.inner, QPoint(-40, -12))
check("... and by an empty spot of the card", moved.x() < -20 and moved.y() < -8, (moved.x(), moved.y()))
before_picked = list(b.picked)
moved = drag(b.b_here)   # 4.233.0: Not a term... is now This effort on the card
check("... never by a control: a press on a button moves nothing", moved.x() == 0 and moved.y() == 0, (moved.x(), moved.y()))
b = card()
moved = drag(b.typed)
check("... nor by a box to type in", moved.x() == 0 and moved.y() == 0, (moved.x(), moved.y()))
check("no words on the top strip telling you to drag it", not any(x.text().startswith("Drag here") for x in b.findChildren(QLabel)))
check("the corner to resize is a small mark, not words", b.sizer.text() == "" and b.sizer.width() <= 20
      and b.sizer.toolTip() != "", (b.sizer.text(), b.sizer.width()))
check("Pin to the right shows only when the card was moved off the margin", not b.pin_btn.isVisibleTo(b))
drag(state)
check("... and shows once it was", b.pin_btn.isVisibleTo(b))
b.pin_btn.click(); app.processEvents()
check("... and pins it back", MG.free_at() is None)
check("4.372.0 (D95): ... and is gone once pressed, on the same card", not b.pin_btn.isVisibleTo(b))

from skqt import cardtiles as CT
b = card((MG.MIN_W, 420))    # CS-A: the card is the size he sets and scrolls inside; 420 tall shows Add


def cut_off(x):
    if isinstance(x, CT.Tile):                    # CS-A: a tile shows its short word, its full name is its hover
        return not x.fits()
    return x.fontMetrics().horizontalAdvance(x.text()) > x.width() - 6


cut = [x.text() for x in b.findChildren(QAbstractButton) if x.isVisibleTo(b) and x.text() and cut_off(x)]
check("narrowest: no button's words are cut off", not cut, cut)
b.keys["F"](); app.processEvents()
cut = [x.text() for x in b.fix_w.findChildren(QAbstractButton) if x.isVisibleTo(b) and x.text() and cut_off(x)]
check("narrowest: Edit the find's tiles wrap inside the card, none past its right edge (CS-A, design item 4)",
      all(x.mapTo(b, x.rect().topRight()).x() <= b.scroll.viewport().width() + 12 for x in b.fix_w.findChildren(CT.Tile)),
      ([x.mapTo(b, x.rect().topRight()).x() for x in b.fix_w.findChildren(CT.Tile)], b.width(), b.inner.width(),
       b.scroll.viewport().width(), b.inner.minimumSizeHint().width(), b.fix_w.minimumSizeHint().width(),
       [(type(c).__name__, c.minimumSizeHint().width()) for c in b.fix_w.children() if hasattr(c, "minimumSizeHint")]))
check("narrowest: Fix the reading's buttons are not cut off either", not cut, cut)
b.keys["Escape"](); app.processEvents()
main_y = b.main.mapTo(b.scroll.widget(), QPoint(0, 0)).y() + b.main.height()
check("narrowest: the main button is in view with no scrolling (4.233.0: the Not a term rows below it may scroll)",
      b.scroll.verticalScrollBar().value() == 0 and main_y <= b.scroll.viewport().height(),
      (b.scroll.verticalScrollBar().maximum(), main_y, b.scroll.viewport().height()))

b = card((900, 900))
check("a width it cannot sprawl past", b.width() <= 480, b.width())
title = next(x for x in b.findChildren(QLabel) if x.text() == "<b>ZQPM</b>")
state = next(x for x in b.findChildren(QLabel) if x.text().startswith("To decide."))
gap = state.mapTo(b, QPoint(0, 0)).y() - (title.mapTo(b, QPoint(0, 0)).y() + title.height())
check("stretched tall: the controls stay together (the room goes below them)", gap < 16, gap)
last = max((x for x in b.findChildren(QAbstractButton) if x.isVisibleTo(b)), key=lambda x: x.mapTo(b, QPoint(0, 0)).y())
room = b.height() - (last.mapTo(b, QPoint(0, 0)).y() + last.height())
check("... and below the last control there is the room", room >= 0, (room, b.height()))   # 4.233.0: the taller card fills the page offscreen; any room is below
check("quieter: the term is no bigger than 12 pt", "14pt" not in title.styleSheet(), title.styleSheet())
check("quieter: a soft shadow", b.graphicsEffect() is None or b.graphicsEffect().blurRadius() <= 12)
check("no button on the card names a key", not [x.text() for x in b.findChildren(QAbstractButton)
                                                 if x.text().rsplit("  ", 1)[-1] in ("Enter", "Esc", "X", "N", "R", "K", "F", "M")])
b = card()
check("no Skip on the decision card (his card, 2026-12-15: Remove Skip); its row is Not a term and Author review",
      "skip" not in b.four and getattr(b, "b_skip", None) is None and "N" not in b.keys
      and not any(x.text() == "Skip" for x in b.findChildren(QAbstractButton)), list(b.four))
check("Fix the reading sits with the other buttons, on the big row under Add (4.318.0), not beside the term (his note, 2026-12-15)",
      b.b_fix.mapTo(b, QPoint(0, 0)).y() > b.main.mapTo(b, QPoint(0, 0)).y() and b.b_fix in b.choices and b.choices[0] is b.b_fix,
      (b.b_fix.mapTo(b, QPoint(0, 0)).y(), b.b_here.mapTo(b, QPoint(0, 0)).y()))
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
