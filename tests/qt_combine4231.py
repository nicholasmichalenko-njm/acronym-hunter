"""4.231.0 offscreen: CB1, Make one term (his card 2026-12-18 19:49 MT: "Select it, card offers Combine"; his words that
evening: "when I'm selecting a term in the text and what I select is part of a highlighted found item, it unselects
everything ... What I'd like to be able to do is say combine"). Highlighting a find with the words around it, spaces
and all (18 SDS around SDS), makes the card Make one term: 18 SDS; pressed, 18 SDS is on the effort list and holds SDS
everywhere in the effort. A highlight still being made is not redrawn under the mouse. Invented terms, fictional file."""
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


SOW = make("Kestrel_Combine_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the 18 SDS unit beside the ZQPM rack."),
    ("2. DELIVERY", "Each 18 SDS ships with one ZQPM cable. A spare SDS is kept.")])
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


from PySide6.QtGui import QTextCursor
from PySide6.QtCore import Qt
import acrpages as AG

check("AG.combined: a find and the words around it is one term, spaces and all", AG.combined("18 SDS", ["SDS"]) == "18 SDS"
      and AG.combined(" Eb/N0, ", ["N0"]) == "Eb/N0" and AG.combined("OC-N", ["OC"]) == "OC-N")
check("... the find alone, or a whole sentence, is not", AG.combined("SDS", ["SDS"]) == ""
      and AG.combined("the 18 SDS unit was installed here today", ["SDS"]) == "" and AG.combined("18 SDS", []) == "")
check("the scan found SDS", "SDS" in s.results, sorted(s.results))
show("SCOPE")


def highlight(words):
    plain = op.text.toPlainText()
    a = plain.index(words)
    c = op.text.textCursor(); c.setPosition(a); c.setPosition(a + len(words), QTextCursor.KeepAnchor)
    op.text.setTextCursor(c); app.processEvents()


# a highlight still being made (the mouse button down) is left alone: no redraw under the mouse
real = QApplication.mouseButtons
QApplication.mouseButtons = staticmethod(lambda: Qt.LeftButton)
highlight("18 SDS")
op.text_selected(); app.processEvents()
check("while the button is down the highlight stays, no card opens, and it looks again shortly",
      op.text.textCursor().selectedText() == "18 SDS" and (op.bar is None or getattr(op.bar, "kind", "") != "new")
      and op._sel_timer.isActive(), op.text.textCursor().selectedText())
QApplication.mouseButtons = real
op._sel_timer.stop()
op.text_selected(); app.processEvents()
b = op.bar
check("let go: the card is Make one term, its top button Make one term: 18 SDS", b is not None and b.kind == "new"
      and getattr(b, "combine", False) and b.main.text() == "Make one term: 18 SDS" and b.term.text() == "18 SDS",
      (getattr(b, "kind", None), b.main.text() if b else None))
check("... it says what was found inside", "SDS" in b.seen.text() and "one term" in b.seen.text(), b.seen.text())
b.term.setText("18 SDSs"); app.processEvents()
check("... the button follows the term typed", b.main.text() == "Make one term: 18 SDSs", b.main.text())
b.term.setText("18 SDS"); app.processEvents()
b.main.click(); app.processEvents()
check("pressed: 18 SDS is on the effort's list", "18 SDS" in s.effort.rows, sorted(s.effort.rows)[:10])
import acrheld as H
check("... and holds SDS: the SDS inside 18 SDS is part of it", H.holds("18 SDS"))
show("SCOPE")
highlight("ZQPM")
op.text_selected(); app.processEvents()
check("a find alone highlighted still opens its own card", op.bar is not None and op.bar.kind == "decide"
      and op.bar.terms == ["ZQPM"], getattr(op.bar, "kind", None))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
