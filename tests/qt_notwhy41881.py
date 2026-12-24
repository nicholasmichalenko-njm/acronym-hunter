"""4.188.1 offscreen: Not a term... asks why (his card, 2026-12-15 04:07Z: "One button that asks why"; his words 04:03Z:
"There is a differenc ebetween somethign found that isnt a term because it was read incorrectly, isnt text at all, or is just
a general word."). The card's Not a term... opens a short list in place: Read wrong, Not text (picture finds), An ordinary
word, Not a term in this effort, Not a term on this page only; each says what it does. Part of a longer term says what it
is for (his question, 04:09Z). Invented terms, fictional file."""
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


from skqt import notwhy as NW
from PySide6.QtWidgets import QScrollArea
b = card()
check("every meaning is on the card; no 'more in your database' (his note, 2026-12-15)", len(b.inline_rows) == 4
      and getattr(b, "b_all", None) is None and not any("more" in x.text() for x in b.findChildren(QAbstractButton)), [r.meaning for r in b.inline_rows])
sa = getattr(b, "mean_scroll", None)
check("... in their own box that scrolls, its scroll bar always showing", isinstance(sa, QScrollArea)
      and sa.verticalScrollBarPolicy() == Qt.ScrollBarAlwaysOn and sa.verticalScrollBar().maximum() > 0, sa)
b = card()
words = [b.type_btns[n].text() for n in ("Acronym", "Abbreviation", "Unit", "Symbol")]
check("It is reads Acro., Abb., Unit, Symbol (his notes, 2026-12-15), the full word on hover", words == ["Acro.", "Abb.", "Unit", "Symbol"]
      and "acronym" in b.type_btns["Acronym"].toolTip() and "abbreviation" in b.type_btns["Abbreviation"].toolTip(), words)
check("... still the switch's look, with the type it is picked", all(x.isCheckable() and x.styleSheet() for x in b.type_btns.values())
      and sum(x.isChecked() for x in b.type_btns.values()) == 1, [x.isChecked() for x in b.type_btns.values()])
b = card()
check("no Part of a longer term on the card (his card, 2026-12-15: Remove it; Fix the reading types the whole term)",
      not any(x.text().startswith("Part of a longer term") for x in b.findChildren(QAbstractButton)))
b = card()
# 4.233.0 (NC1; his card 2026-12-18 19:49 MT: "All on the card, one click"): no Not a term... step, no text under the buttons
check("NC1: no Not a term... button; the choices are rows on the card's middle", b.b_not is None
      and not any(x.text() == "Not a term..." for x in b.findChildren(QAbstractButton)) and b.why["effort"].isVisibleTo(b)
      and b.middle.isAncestorOf(b.why["effort"]))
words = [b.why[k].text() for k in b.why]
check("NC1: the choices in order, This effort first: Not a term here (This effort, This document, This page only, Part of a "
      "word...), Never a term (CS-A: every choice in its place, greyed when not for this find)", words == ["This effort",
      "This document", "This page only", "Part of a word...", "Misread", "Not text", "Ordinary word",
      "Exclusion list: this effort", "Exclusion list: every effort", "Exclusion list: only as a meaning"], words)   # 4.280.0 (OM1)
heads = [x.text() for x in b.middle.findChildren(QLabel) if x.isVisibleTo(b) and x.objectName() == "tileHead"]
check("... under the two headings, before Change the term (CS-A: a row per kind)", heads[-3:] == ["Not a term here", "Never a term",
      "Change the term"], heads)
says = [x.text() for x in b.middle.findChildren(QLabel) if x.isVisibleTo(b) and any(x.text() == SAYS for _w, SAYS in NW.SAYS.values())]
check("NC1: no text under the buttons; what each does is its hover tip", not says and all(b.why[k].toolTip() for k in b.why), says)
check("a text find: Not text greyed in its place, saying why (CS-A)", not b.why["nottext"].isEnabled()
      and "picture" in b.why["nottext"].toolTip())
check("Read wrong is Edit the find..., on the card already (not repeated in the rows)", "read" not in b.why
      and any(x.text() == DD.FIX for x in b.findChildren(QAbstractButton)))
check("NC1 (4.233.0): ZQPM, with several meanings in the database, says check how it is used here", b.several is not None
      and b.several.text() == DD.SEVERAL and b.several.isVisibleTo(b))
b.why["effort"].click(); t0 = time.time()
while time.time() - t0 < 5 and (s.results["ZQPM"].get("effort") or "") != "Not a term":
    app.processEvents(); time.sleep(0.05)
check("This effort, one click, marks it Not a term for the effort", s.results["ZQPM"].get("effort") == "Not a term"
      or s.results["ZQPM"].get("excluded"), s.results["ZQPM"].get("effort"))
check("MM1: a term decided says nothing about several meanings", not DD.several_known(s, "ZQPM"))
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
