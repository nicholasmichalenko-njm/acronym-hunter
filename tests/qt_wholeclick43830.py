"""4.383.0 offscreen (open item D10; his words 2026-11-17: "selecting another found item on the page or on another page
doesn't populate that selection in the candidate window"): a click on any find loads it in the card, and so does a click on
the other letters of a longer term (the QXH- of QXH-MLV, with MLV still to decide), which closed the card before. And D9: a find
fixed as part of a longer term is decided at every place the longer term stands. Invented terms, fictional file."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB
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
d = docx.Document()
d.add_heading("1. SCOPE", 1)
d.add_paragraph("The pump bay holds 18 SDS beside the rack. Each SDS sheet sits in the QVRP binder.")
d.add_heading("2. DELIVERY", 1)
d.add_paragraph("The binder ships with 18 SDS and the HZQT plan. The QXH-MLV bracket and one MLV spare ship.")
SOW = os.path.join(tmp, "Kestrel_Click_SOW.docx"); d.save(SOW)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
ap.scan([SOW])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
ap.fill(); app.processEvents()
s = ap.session


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()


def click(words, into=1):
    """A press on the page's own words, as a person makes it. Returns the card's terms."""
    c = op.text.textCursor(); c.setPosition(op.text.toPlainText().index(words) + into)
    QTest.mouseClick(op.text.viewport(), Qt.LeftButton, Qt.NoModifier, op.text.cursorRect(c).center())
    for _ in range(4):
        app.processEvents()
    return list(getattr(op.bar, "terms", None) or [])


show("SCOPE")
check("D10: one find, then another, with the first not decided: the card follows", [click("QVRP"), click("SDS sheet"), click("QVRP")]
      == [["QVRP"], ["SDS"], ["QVRP"]])
SB.key(op, "F"); app.processEvents()
check("D10: ... with Edit the find open too", click("SDS sheet") == ["SDS"])
show("DELIVERY")
check("D10: ... and on another page", click("HZQT") == ["HZQT"] and click("MLV spare") == ["MLV"])
words = op.text.toPlainText()
check("D10: the other letters of a longer term select the part still to decide", click("QXH-MLV") == ["MLV"] and click("HZQT") == ["HZQT"]
      and click("QXH-MLV", 5) == ["MLV"], getattr(op.bar, "terms", None))
check("D10: ... the page still says what the document says", op.text.toPlainText() == words and "The QXH-MLV bracket" in words, words)
check("D10: a click on plain words closes the card, as before", click("binder ships") == [] and op.bar is None)

# on a page shown as a picture, the same rule by the boxes
keep, op.items = op.items, [{"term": "QXH-MLV", "box": (100, 100, 200, 120), "behind": True},
                            {"term": "MLV", "box": (160, 100, 200, 120), "whole": {"term": "QXH-MLV", "box": (100, 100, 200, 120)}}]
check("D10: on a page picture too", op.text.part_of(op, QPointF(110, 110)) == [1] and op.text.part_of(op, QPointF(300, 110)) == [])
op.items = keep

# ---------------------------------------------------------------- D9
show("SCOPE")
click("SDS beside")
SB.key(op, "F"); app.processEvents()
op.bar.cand.setText("18 SDS"); app.processEvents()
op.bar.fix_add.click(); app.processEvents()
show("DELIVERY")
i = next((i for i, x in enumerate(op.items) if x.get("term") == "18 SDS"), None)
check("D9: fixed as 18 SDS on one page, it is decided on the other too, and not asked again", i is not None and op.kind(op.items[i]) != "decide"
      and not any(x.get("term") == "SDS" for x in op.items), [(x.get("term"), op.kind(x)) for x in op.items])
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
