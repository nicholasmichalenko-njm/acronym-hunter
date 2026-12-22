"""4.188.1 offscreen: the parts of a find under Add to effort list (his words, 2026-12-15 04:21Z: "have the parts underneath
that button where someone could just add the full find to the effort list, select part, or split the finds into multiple
items to add to the list. For example FAT/OAT could be one entry and FAT and OAT could be two more entries for the list";
his card: "Tick boxes under Add"). Invented terms, fictional file."""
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
    ("1. SCOPE", "The contractor shall install the ZQPM unit beside the rack and run the ZFT/ZOT tests on the KTVX-8 link."),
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


# three meanings known for ZQPM: the customer's list, then two in this PC's database (fictional)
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


import acrkeep as KP
from PySide6.QtWidgets import QCheckBox
check("the pieces of a find: split at / and -, letters only", KP.split_pieces("ZFT/ZOT") == ["ZFT", "ZOT"]
      and KP.split_pieces("KTVX-8") == ["KTVX"] and KP.split_pieces("ZQPM") == [], (KP.split_pieces("ZFT/ZOT"), KP.split_pieces("KTVX-8")))
b = pick("ZFT/ZOT")
boxes = [x for x in b.findChildren(QCheckBox) if x.isVisibleTo(b)]
check("under Add: the whole find ticked, then each piece unticked", [(x.text(), x.isChecked()) for x in boxes]
      == [("ZFT/ZOT", True), ("ZFT", False), ("ZOT", False)] and all(x.y() > b.main.y() for x in boxes), [(x.text(), x.isChecked()) for x in boxes])
check("... and Pick letters... on the Change the term row (CS-A, call c; was beside them under Add)", b.b_keep is not None
      and b.b_keep.text() == "Pick letters..." and b.b_keep in b.choices and b.b_keep.mapTo(b, b.b_keep.rect().topLeft()).y()
      > b.b_here.mapTo(b, b.b_here.rect().topLeft()).y(), b.b_keep.text() if b.b_keep else None)
b.parts["ZFT"].setChecked(True); b.parts["ZOT"].setChecked(True); app.processEvents()
check("Add says what it adds", b.main.text() == "Add 3 to effort list", b.main.text())
b.main.click(); app.processEvents(); op.wait(); app.processEvents()
rows = s.effort.rows
check("Add: the whole and both pieces are in the effort list", {"ZFT/ZOT", "ZFT", "ZOT"} <= set(rows), sorted(rows))
op.undo_last(); app.processEvents(); op.wait(); app.processEvents()
check("Undo takes all three back", not ({"ZFT/ZOT", "ZFT", "ZOT"} & set(s.effort.rows)), sorted(s.effort.rows))
show("SCOPE"); b = pick("ZFT/ZOT")
b.whole_box.setChecked(False); b.parts["ZFT"].setChecked(True); b.parts["ZOT"].setChecked(True); app.processEvents()
check("whole unticked: Add 2 to effort list", b.main.text() == "Add 2 to effort list", b.main.text())
b.main.click(); app.processEvents(); op.wait(); app.processEvents()
check("... the pieces are in the list, the whole is not and is decided (tied to its first piece)", {"ZFT", "ZOT"} <= set(s.effort.rows)
      and "ZFT/ZOT" not in s.effort.rows and s.results["ZFT/ZOT"].get("form_of") == "ZFT", (sorted(s.effort.rows), s.results["ZFT/ZOT"].get("form_of")))
# review (2026-12-15): with no meaning picked, the parts count still shows; every meaning's Add takes the parts too
s.effort.rows.pop("ZFT", None); s.effort.rows.pop("ZOT", None)
op.undo_last(); app.processEvents(); op.wait(); app.processEvents()
s.results["ZFT/ZOT"].update(in_db=True, definitions=["Zeta Field Test / Zeta Operational Test"])
show("SCOPE"); b = pick("ZFT/ZOT")
DD.none(b); b.parts["ZFT"].setChecked(True); app.processEvents()
check("no meaning picked and a piece ticked: Add says 2, not Add with no meaning yet", b.main.text() == "Add 2 to effort list", b.main.text())
b.whole_box.setChecked(False); b.parts["ZOT"].setChecked(True); DD.open_all(op, b); app.processEvents()
b.all_add.click(); app.processEvents(); op.wait(); app.processEvents()
check("every meaning's Add (M) takes the ticked parts too", {"ZFT", "ZOT"} <= set(s.effort.rows) and "ZFT/ZOT" not in s.effort.rows,
      sorted(s.effort.rows))
show("SCOPE"); b = pick("ZQPM")
check("a find of one piece has no boxes, Pick letters... still there", not [x for x in b.findChildren(QCheckBox) if x.isVisibleTo(b)]
      and b.b_keep is not None and b.main.text() == "Add to effort list")
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
