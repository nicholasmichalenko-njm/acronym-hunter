"""4.289.0 offscreen (open item 228). His words 2026-12-21 16:46 MT: "I just want it to grab pg, populate the term with
exactly what it read in my selection box and, if it exists, offer the suggested meanings". The card for words the scan
never found now offers the meanings the acronym databases this PC reads hold for its term, as buttons that fill the Definition
box (nothing is picked for him); they follow the Term box as it is changed. Fictional content (the Kestrel program)."""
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
    wr.writerow(["ZQW", "Zenith Quarter Wave", "Acronym", "Include"])
    wr.writerow(["ZQW", "Zone Quality Watch", "Acronym", "Include"])
    wr.writerow(["ZQV", "Zero Quiet Volume", "Acronym", "Exclude"])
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
from PySide6.QtWidgets import QPushButton


def wait(s=0.8):
    t = time.time()
    while time.time() - t < s:
        app.processEvents(); time.sleep(0.02)


def at(word, off=0):
    k = tx.toPlainText().find(word) + (len(word) if off == "end" else off)
    c = tx.textCursor(); c.setPosition(k)
    return tx.cursorRect(c).center()


def drag(a, b):
    vp = tx.viewport()
    QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, a); wait(0.1)
    for i in range(1, 6):
        p = a + (b - a) * i / 5
        QApplication.sendEvent(vp, QMouseEvent(QEvent.MouseMove, QPointF(p), QPointF(vp.mapToGlobal(p)), Qt.LeftButton,
                                               Qt.LeftButton, Qt.NoModifier)); wait(0.05)
    QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, b); wait(1.0)


def offered():
    box = getattr(pv.bar, "means_box", None)
    return [b.text() for b in box.findChildren(QPushButton)] if box is not None and box.isVisibleTo(pv.bar) else []


drag(at("mast"), at("mast", "end"))
f = pv.bar
check("a drag over a word never found opens its card", f is not None and f.kind == "new" and f.term.text() == "mast",
      (getattr(f, "kind", None), getattr(getattr(f, "term", None), "text", lambda: None)()))
check("no database meaning for mast: none offered", offered() == [], offered())
f.term.setText("ZQW"); wait(0.6)
check("the term changed to ZQW: its two database meanings are offered", offered() == ["Zenith Quarter Wave", "Zone Quality Watch"],
      offered())
check("... nothing is picked for him: Definition stays empty", f.dfn.text() == "")
btn = next(b for b in f.means_box.findChildren(QPushButton) if b.text() == "Zone Quality Watch")
btn.click(); wait(0.2)
check("a click on a meaning fills Definition", f.dfn.text() == "Zone Quality Watch", f.dfn.text())
f.term.setText("ZQV"); wait(0.6)
check("an Exclude row of the database is never offered", offered() == [], offered())
f.term.setText("zqw"); wait(0.6)
check("other capitals are another term: none offered for zqw", offered() == [], offered())
f.term.setText("ZQW"); wait(0.6)
f.main.click(); wait(0.5)
d = ap.session.results.get("ZQW") or {}
check("Add as a term keeps the meaning picked", "Zone Quality Watch" in (d.get("definitions") or [])
      or d.get("selected_definition") == "Zone Quality Watch", d)
print(f"{sum(checks)}/{len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
