"""4.200.0 offscreen (XS-A, open item 169; acronyms direction page "A wrong use or a scan mistake, and excluding
highlighted text in the app or in Word", OK'd 2026-12-15 12:06 MT). His words 2026-12-15 10:57 MT: "I need to be able to
highlight text in the app or in the doc and using the app and a macro to add selected text to the Exclusion list. Also im
struggling to differentiate items that should be excluded because they are just wrong uses of a phrase vs excluding a word
that is mistaken in the acronym process". The card's Not a term... list grouped under Not a term here / Never a term
(XS3); a right-click on highlighted words offers Not a term here (This place only, This effort) and Add to exclusion list
(This effort, Every effort) (XS2); Not a term here never writes an exclusion list. Invented terms, fictional file."""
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


import openpyxl
import acrskip as SK, exclusionlists as XL, effortbookfile as EBF, acrplace as AP
from skqt import notwhy as NW, addsel as AS
from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget
from PySide6.QtCore import QPoint
from PySide6.QtGui import QTextCursor

BOOK = EBF.book_path(LIST, "Kestrel")
wb = openpyxl.Workbook(); wb.active.title = "Read me"; wb.save(BOOK)
key = show("SCOPE")


def no_rows():
    return not any(XL.read(XL.effort_book(s)).values()) and not any(XL.read(None).values())


# ---- XS3: the card's list, grouped
MG.set_free(None); MG.set_size(None)
b = pick("ZQPM"); MG.place(op); app.processEvents()
words = [b.why[k].text() for k in b.why]          # 4.233.0 (NC1): on the card, one click each
check("the choices: This effort first, then This document, This page only, Part of a word..., Ordinary word, Exclusion list",
      words == ["This effort", "This document", "This page only", "Part of a word...", "Ordinary word", "Exclusion list: this effort",
                "Exclusion list: every effort", "Exclusion list: only as a meaning"], words)   # 4.280.0 (OM1): shown once a meaning is chosen
heads = [x.text() for x in b.middle.findChildren(QLabel) if x.isVisibleTo(b) and x.text().startswith("<b>")]
check("... under two headings, Not a term here and Never a term", ["<b>Not a term here:</b>", "<b>Never a term:</b>"] == [h for h in heads if h in ("<b>Not a term here:</b>", "<b>Never a term:</b>")], heads)
order = [x.text() for x in b.middle.findChildren(QWidget) if isinstance(x, (QAbstractButton, QLabel)) and x.isVisibleTo(b)]
check("... Not a term here before its choices, Never a term before the exclusion list",
      order.index("<b>Not a term here:</b>") < order.index("This page only") < order.index("<b>Never a term:</b>")
      < order.index("Exclusion list: every effort"), order)
check("... each choice still says what it does", all(b.why[k].toolTip() for k in b.why))


# ---- XS2: right-click on highlighted words
def select_text(word):
    c = op.text.document().find(word)
    op.text.setTextCursor(c); app.processEvents()
    return c.hasSelection()


def menu():
    return op.text.show_menu(QPoint(4, 4), run=False)


def sub(m, title):
    return next((a.menu() for a in m.actions() if a.menu() is not None and a.text().startswith(title)), None)


def acts(menu_):
    return {a.text(): a for a in menu_.actions()} if menu_ is not None else {}


op.text.setTextCursor(QTextCursor(op.text.document())); app.processEvents()
m = menu()
names = [a.text() for a in m.actions() if a.text()]
check("right-click: Not a term here, Ordinary word (4.233.0) and Add to exclusion list come after Add selected as a term",
      len(names) >= 4 and names[0].startswith(AS.LABEL) and names[1].startswith("Not a term here")
      and names[2] == "Ordinary word" and names[3].startswith("Add to exclusion list"), names)
check("... greyed until words are selected", not any(a.isEnabled() for a in m.actions() if a.text().startswith(("Not a term here", "Add to exclusion", "Ordinary word"))))

check("highlighted ZQPM", select_text("ZQPM"))
m = menu()
nh, ex = acts(sub(m, "Not a term here")), acts(sub(m, "Add to exclusion list"))
check("Not a term here asks This place only or This effort", list(nh) == ["This place only", "This effort"] and all(a.isEnabled() for a in nh.values()), list(nh))
check("Add to exclusion list asks This effort or Every effort", list(ex) == ["This effort", "Every effort"] and all(a.isEnabled() for a in ex.values()), list(ex))
check("... each says what it does", all(a.toolTip() for a in list(nh.values()) + list(ex.values())))

nh["This place only"].trigger(); app.processEvents()
check("This place only: ZQPM off this page, still a find elsewhere in the effort, no exclusion row",
      not AP.here(s, "ZQPM", key) and AP.places(s, "ZQPM") >= 1 and no_rows(), s.results.get("ZQPM"))
op.undo_last(); app.processEvents()
check("... Undo puts it back on this page", AP.here(s, "ZQPM", key))

select_text("ZQPM"); m = menu()
acts(sub(m, "Not a term here"))["This effort"].trigger(); app.processEvents()
check("This effort: ZQPM marked Not a term in this effort, no exclusion row",
      (s.results["ZQPM"].get("effort") == "Not a term" or s.results["ZQPM"].get("excluded")) and no_rows(), s.results["ZQPM"])
op.undo_last(); app.processEvents()
check("... Undo: to decide again", s.results["ZQPM"].get("effort") != "Not a term" and not s.results["ZQPM"].get("excluded"), s.results["ZQPM"])

select_text("KTVX-8"); m = menu()
acts(sub(m, "Add to exclusion list"))["This effort"].trigger(); app.processEvents()
got = XL.read(XL.effort_book(s))
check("Add to exclusion list, This effort: KTVX-8 is a number, so KTVX# on the effort's Exclusion List tab (4.275.0, DN-A)",
      [r["term"] for r in got[XL.ACRONYMS]] == ["KTVX#"] and "KTVX-8" not in SK.terms()
      and "Left out 1 KTVX number in this effort." in op.undo_lab.text(), (got, op.undo_lab.text()))
op.undo_last(); app.processEvents()
check("... Undo takes it off", XL.read(XL.effort_book(s))[XL.ACRONYMS] == [])

select_text("KTVX-8"); m = menu()
acts(sub(m, "Add to exclusion list"))["Every effort"].trigger(); app.processEvents()
check("Every effort: KTVX# on the shared workbook, Added from the effort", any(r["term"] == "KTVX#" and r["added_from"] == "Kestrel"
      for r in XL.read(None)[XL.ACRONYMS]))
op.undo_last(); app.processEvents()
check("... Undo takes it off", "KTVX-8" not in SK.terms())

select_text("beside the rack"); m = menu()
nh = acts(sub(m, "Not a term here"))
check("words that are not a find: This place only greyed", not nh["This place only"].isEnabled())
said = []
op.page.host.status = lambda t, *a, **k: said.append(t)
acts(sub(m, "Add to exclusion list"))["This effort"].trigger(); app.processEvents()
check("... still added to the exclusion list as written", [r["term"] for r in XL.read(XL.effort_book(s))[XL.TERMINOLOGY] + XL.read(XL.effort_book(s))[XL.ACRONYMS]] == ["beside the rack"],
      XL.read(XL.effort_book(s)))
check("... the line says Not found in this effort yet", "Not found in this effort yet" in (op.undo_lab.text() + " ".join(said)), op.undo_lab.text())
op.undo_last(); app.processEvents()

# ---- The list's preview (foundview) takes the same two items
lp = w.acrlist_page
w.go("acronyms"); app.processEvents()
s.add(["HZ27"], "Kestrel Heat Zone plan"); lp.refresh(); app.processEvents()
found = next((t for t in lp.terms if (s.results.get(t) or {}).get("locations")), None)
lp.select([found]) if found else None
app.processEvents()
fv = lp.where_view
check("The list: a term's page shows beside it", fv is not None, (found, lp.terms))
if fv is not None:
    c = fv.text.document().find(found); fv.text.setTextCursor(c); app.processEvents()
    m = fv.text.show_menu(QPoint(2, 2), run=False)
    nh, ex = acts(sub(m, "Not a term here")), acts(sub(m, "Add to exclusion list"))
    check("... its right-click has Not a term here and Add to exclusion list", list(nh) == ["This place only", "This effort"]
          and list(ex) == ["This effort", "Every effort"], [a.text() for a in m.actions()])
    ex["Every effort"].trigger(); app.processEvents()
    check("... Every effort from there writes the shared workbook", found in SK.terms() or found in XL.leaves_out())
    SK.unexclude(s, [found], "every")

os.remove(BOOK)
select_text("ZQPM"); m = menu()
ex = acts(sub(m, "Add to exclusion list"))
check("an effort with no workbook: This effort greyed, Every effort offered", not ex["This effort"].isEnabled() and ex["Every effort"].isEnabled())
MG.set_size(None); MG.set_free(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
