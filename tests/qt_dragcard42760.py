"""4.276.0 offscreen (fix). His words 2026-12-21 15:52 MT: "when I have something selected and the review window is up,
I sometimes want to highlight something different. But when I do the preview window for the item selected doesn't go
away or replace with the new found item i clicked and dragged over." One drag now replaces the open card: a drag over
part of another find selects that find, and a drag over words with no find opens their card. Words dragged while the
card's meaning box has the cursor are only selected, for copying into the meaning (SF18 kept that way). Fictional
content (the Kestrel program)."""
import csv, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrpageview as PV
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    wr.writerow(["KGS", "Kestrel Ground Station", "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_selkeep.docx")
d = Document()
d.add_paragraph("The KGS team tests the KQZ panel and the KLMB link. The PNTR mast stands by the KGS hut.")
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
check("the scan found KQZ", "KQZ" in ap.session.results, sorted(ap.session.results))
tx = [x for x in QApplication.allWidgets() if isinstance(x, PV.PageText) and x.isVisible()]
check("Decide shows the page as text", len(tx) == 1, len(tx))
tx = tx[0]
pv = tx.parentWidget()
while pv is not None and not hasattr(pv, "text_selected"):
    pv = pv.parentWidget()


from PySide6.QtCore import Qt, QEvent, QPointF
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest


def wait(s=0.8):
    t = time.time()
    while time.time() - t < s:
        app.processEvents(); time.sleep(0.02)


def at(word, off=0):
    k = tx.toPlainText().find(word) + (len(word) if off == "end" else off)
    c = tx.textCursor(); c.setPosition(k)
    return tx.cursorRect(c).center()


def drag(a, b):
    """A real left-button drag on the page, pressed at a and let go at b."""
    vp = tx.viewport()
    QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, a); wait(0.1)
    for i in range(1, 6):
        p = a + (b - a) * i / 5
        QApplication.sendEvent(vp, QMouseEvent(QEvent.MouseMove, QPointF(p), QPointF(vp.mapToGlobal(p)), Qt.LeftButton,
                                               Qt.LeftButton, Qt.NoModifier)); wait(0.05)
    QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, b); wait(1.0)


def card_on():
    return [pv.items[i]["term"] for i in pv.sel] if pv.bar is not None and pv.bar.isVisible() else None


def open_kqz():
    QTest.mouseClick(tx.viewport(), Qt.LeftButton, Qt.NoModifier, at("KQZ", 1)); wait()   # inside the word: on Windows fonts its left edge reads as the space before it
    return card_on() == ["KQZ"]


check("a click on KQZ opens its card", open_kqz(), card_on())
drag(at("KLMB"), at("KLMB", "end"))
check("a drag over all of KLMB replaces the card", card_on() == ["KLMB"], card_on())
check("open KQZ again", open_kqz(), card_on())
drag(at("KLMB", 1), at("KLMB", "end"))
check("a drag over part of KLMB (LMB) replaces the card with KLMB's", card_on() == ["KLMB"], card_on())
check("open KQZ again (2)", open_kqz(), card_on())
drag(at("KLMB", 2), at("KLMB", 3))
check("a drag over one letter inside KLMB replaces the card too", card_on() == ["KLMB"], card_on())
check("open KQZ again (3)", open_kqz(), card_on())
drag(at("mast"), at("stands", "end"))
check("a drag over words with no find closes the find's card and opens theirs",
      pv.bar is not None and pv.bar.isVisible() and not pv.sel and pv.new_text == "mast stands", (pv.sel, pv.new_text))
check("open KQZ again (4)", open_kqz(), card_on())
box = getattr(pv.bar, "typed", None) or getattr(pv.bar, "dfn", None)
check("the card has a meaning box", box is not None)
if box is not None:
    w.activateWindow(); box.setFocus(); wait(0.2)
    check("the meaning box has the cursor", QApplication.focusWidget() is box)
    drag(at("mast"), at("stands", "end"))
    check("with the meaning box in use, a drag over words only selects them; the card stays on KQZ",
          card_on() == ["KQZ"] and tx.textCursor().selectedText() == "mast stands", (card_on(), tx.textCursor().selectedText()))
check("open KQZ again (5)", open_kqz(), card_on())
drag(at("mast"), at("stands", "end"))
check("with the meaning box left, a drag replaces the card again", not pv.sel and pv.new_text == "mast stands",
      (pv.sel, pv.new_text))
print(f"{sum(checks)}/{len(checks)} passed")
hangguard.end(0 if all(checks) else 1)
