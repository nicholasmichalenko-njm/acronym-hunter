"""4.365.0 offscreen (OG-A, open item 289; his cards 2026-12-27 08:28 to 08:29 MT: "Last, after the other terms", "Tick list, one
button", "Words everywhere, names this effort"): the Likely Ordinary Words group at the foot of Decide's Term List. Fictional content."""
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
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\n"
             "PANEL,Kestrel Panel Item,Acronym,Include\n")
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


SOW = make("Kestrel_A_SOW.docx", [("1. SCOPE", "The KTX runs. The BRACKET is held by the KTX. A drawing by PATEL shows it."),
                                  ("2. PLAN", "The KRM runs daily. The SURFACE is checked by CHEN."),
                                  ("3. NOTES", "The BRACKET has a T0RQUE value and the CARGOLATCH closes. The PANEL opens.")])
ICD = make("Kestrel_B_ICD.docx", [("1. BOX", "The KRM stores frames. Each SURFACE is DRAWN once."),
                                  ("2. PARTS", "The KQV is stored. The SHIELD and the KVX are read.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
hangguard.arm("qt_ordinarygroup43650", 300)


def drain(n=6):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); drain()
    return ap.session


from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from skqt import acrdecidetab as DT, acrfilter as FI, acrlayout as AL, acrmove as MV, acrselbar as SB, acrtabcount as TC
from skqt import acrordinaryui as UI
import acrordinary as AO, acrpages as AG, exclusionlists as XL
WORDS = ["BRACKET", "CARGOLATCH", "CHEN", "DRAWN", "PATEL", "SHIELD", "SURFACE", "T0RQUE"]
TERMS = ["KQV", "KRM", "KTX", "KVX", "PANEL"]
s = scan([SOW, ICD])
g = ap.ordinary_group


def shot(name):
    if os.environ.get("SHOT"):
        time.sleep(5); drain(60); w.grab().save(os.path.join(os.environ["SHOT"], name))


def row(t):
    return [g.table.item(i, 0).data(Qt.UserRole) for i in range(g.table.rowCount())].index(t)


def state(t):
    return AG.shown_state(s.results[t])


def click(t, col, x=None):
    """A real click on a row: on its words, or (x) that far from the cell's left edge."""
    r = g.table.visualItemRect(g.table.item(row(t), col))
    QTest.mouseClick(g.table.viewport(), Qt.LeftButton, Qt.NoModifier, QPoint(r.left() + x, r.center().y()) if x is not None else r.center())
    drain()


# the group, closed
check("the Term List holds the other terms only", sorted(ap.terms) == TERMS, ap.terms)
check("the group is under it, closed, with its count", g.isVisibleTo(w) and g.head.text() == "Likely Ordinary Words (8)" and not g.body.isVisibleTo(w)
      and g.mapTo(ap, QPoint(0, 0)).y() > ap.table.mapTo(ap, QPoint(0, 0)).y(), g.head.text())
check("they still count: the tab says 13, its hover both numbers", ap._counts["To decide"] == 13
      and "5 terms to decide and 8 likely ordinary words" in w.page_tabs.tabToolTip(0), (ap._counts["To decide"], w.page_tabs.tabToolTip(0)))
check("... and so does the Filter button's hover", "5 to decide and 8 likely ordinary words" in ap.b_filter.toolTip(), ap.b_filter.toolTip())
m = FI.menu(ap)
check("Filter no longer lists Ordinary words in capitals: one home", not any("capitals" in a.text() for a in m.sub_show.actions()), [a.text() for a in m.sub_show.actions()])
check("the first page opened has a term to decide that is not in the group", any(x["term"] in TERMS for x in op.items), op.key)
shot("closed.png")

# open: the tick list
QTest.mouseClick(g.head, Qt.LeftButton); drain()
check("a click opens it: every word, ticked", g.body.isVisibleTo(w) and [g.table.item(i, 0).data(Qt.UserRole) for i in range(g.table.rowCount())] == WORDS
      and all(g.table.item(i, 0).checkState() == Qt.Checked for i in range(8)))
check("where each goes: words to every effort, names and misreads to this one", {t: g.table.item(row(t), 2).text() for t in WORDS}
      == {t: "Every Effort" if t in ("BRACKET", "DRAWN", "SHIELD", "SURFACE") else "This Effort" for t in WORDS})
check("where each was found", "Kestrel_B_ICD" in g.table.item(row("DRAWN"), 1).text() and "2" in g.table.item(row("SURFACE"), 1).text()
      and "Kestrel_A_SOW" in g.table.item(row("SURFACE"), 1).toolTip(), (g.table.item(row("DRAWN"), 1).text(), g.table.item(row("SURFACE"), 1).text()))
getattr(app, "_sk_tuner").sweep(); drain(20)
hh = g.table.horizontalHeader()
check("all three columns are in view, Goes To in full", sum(hh.sectionSize(c) for c in range(3)) <= g.table.viewport().width() and hh.sectionSize(2) >= g.table.sizeHintForColumn(2)
      and not g.table.horizontalScrollBar().isVisibleTo(w), ([hh.sectionSize(c) for c in range(3)], g.table.viewport().width()))
shot("open.png")
click("DRAWN", 1)
check("a click on a row shows the word on its page, with its card", "ICD" in op.key and op.bar is not None and op.bar.terms == ["DRAWN"], (op.key, op.bar and op.bar.terms))
check("... and the card says why", op.bar.caps_word is not None and op.bar.caps_word.text() == SB.CAPS_WORD)
click("PATEL", 0)
check("... a name's card says a name", op.bar.terms == ["PATEL"] and "name" in op.bar.caps_word.text(), op.bar.caps_word and op.bar.caps_word.text())
click("T0RQUE", 1)
check("... a misread's card says what it reads as", "TORQUE" in op.bar.caps_word.text(), op.bar.caps_word and op.bar.caps_word.text())
key, was = op.key, list(op.bar.terms)
click("SHIELD", 0, 10)
check("a click on the tick only unticks", g.table.item(row("SHIELD"), 0).checkState() == Qt.Unchecked and op.key == key and op.bar.terms == was, (op.key, op.bar.terms))
click("CHEN", 2)
check("a click on Goes To changes it", g.table.item(row("CHEN"), 2).text() == "Every Effort" and op.bar.terms == was)
g.table.setCurrentCell(row("CHEN"), 2); QTest.keyClick(g.table, Qt.Key_Return); drain()
check("... Enter too", g.table.item(row("CHEN"), 2).text() == "This Effort")
g.table.setCurrentCell(row("DRAWN"), 0); QTest.keyClick(g.table, Qt.Key_Space); drain()
check("Space unticks", g.table.item(row("DRAWN"), 0).checkState() == Qt.Unchecked)
click("SURFACE", 2)
ap.fill(); drain()
check("ticks and where each goes stay when the list is drawn again", {t for t in WORDS if g.table.item(row(t), 0).checkState() == Qt.Unchecked} == {"SHIELD", "DRAWN"}
      and g.table.item(row("SURFACE"), 2).text() == "This Effort")
click("SURFACE", 2)

# other views
FI._pick_show(ap, ap.show_box.findData(None)); drain()
check("Show, every term: they are in the list, and the group is out of sight", "BRACKET" in ap.terms and not g.isVisibleTo(w))
FI.back(ap); drain()
check("... Back brings the group", g.isVisibleTo(w) and "BRACKET" not in ap.terms)
ap.showing_box.setCurrentIndex(next(i for i in range(ap.showing_box.count()) if "ICD" in str(ap.showing_box.itemData(i)))); drain()
check("one document: only its words", g.head.text() == "Likely Ordinary Words (3)", g.head.text())
FI.back(ap); drain()

# Next to Decide: every other term first
g.open(False)
seen = []
for _ in range(20):
    DT.next_to_decide(ap); op.wait(); drain()
    if g.body.isVisibleTo(w):
        break
    seen.append(op.bar.terms[0] if op.bar else None)
check("Next to Decide never lands on one of them, and opens the group last", g.body.isVisibleTo(w) and seen and not set(seen) & set(WORDS) and None not in seen, seen)
check("... after every page with another term", len(seen) >= 4 and "still to decide" in op.said, (seen, op.said))
g.open(False)
op.go(AG.place_of(s.results["KTX"]["locations"][0])); op.wait(); drain()
op.select([next(i for i, x in enumerate(op.items) if x["term"] == "KTX")]); drain()
served = []
for _ in range(20):
    if op.bar is None or g.body.isVisibleTo(w):
        break
    served.append(op.bar.terms[0]); MV.skip(op); op.wait(); drain()
check("deciding too: the other terms first, then the group opens", g.body.isVisibleTo(w) and set(served) == set(TERMS), (served, op.said))
check("... with a line saying what to do", op.said.startswith("Only likely ordinary words are left") and "Leave Out the Ticked Words" in op.said, op.said)

# the workbook open in Excel: nothing changes
real = XL.add
def shut(*a, **k):
    raise PermissionError("open")
XL.add = shut
g.b_out.click(); drain()
XL.add = real
check("Ordinary Words open in Excel: it says so and nothing changes", XL.ORDINARY_LOCKED in op.said and all(state(t) == "decide" for t in WORDS) and g.head.text().endswith("(8)"), op.said)

# the press
saves, wrote = [], XL._save
XL._save = lambda *a, **k: (saves.append(1), wrote(*a, **k))[1]
g.b_out.click(); drain()
check("one press: the ticked words are on the shared Ordinary Words list, in one write", {"BRACKET", "SURFACE"} == XL.word_keys() and len(saves) == 1, (XL.word_keys(), len(saves)))
check("... names and misreads are Not in This Effort", all(s.results[t].get("effort") == "Not a term" for t in ("CHEN", "PATEL", "T0RQUE", "CARGOLATCH")))
check("... all six have left To Decide", all(state(t) == "not" for t in WORDS if t not in ("SHIELD", "DRAWN")), {t: state(t) for t in WORDS})
check("... the unticked ones are in the Term List, still to decide", {"SHIELD", "DRAWN"} <= set(ap.terms) and state("SHIELD") == "decide" and not g.isVisibleTo(w), ap.terms)
check("... one line says it, with Undo", "6 left out: 2 of every effort, 4 of this effort. 2 joined the Term List." in op.undo_lab.text() and "Undo" in op.undo_lab.text(), op.undo_lab.text())
shot("after.png")
del saves[:]
XL.remove, gone = shut, XL.remove
MV.undo_last(op); drain()
XL.remove = gone
check("Undo with the workbook open in Excel: nothing changes, and Undo is still there", state("BRACKET") == "not" and state("PATEL") == "not" and op.undo and "Undo" in op.undo_lab.text()
      and XL.ORDINARY_LOCKED in op.said, (op.said, op.undo_lab.text()))
MV.undo_last(op); drain()
check("one Undo brings all of them back", all(state(t) == "decide" for t in WORDS) and not XL.word_keys() and len(saves) == 1 and g.head.text().endswith("(8)"), ({t: state(t) for t in WORDS}, XL.word_keys(), len(saves)))
check("... with the ticks as they were", {t for t in WORDS if g.table.item(row(t), 0).checkState() == Qt.Unchecked} == {"SHIELD", "DRAWN"})
g.b_out.click(); drain()
s = scan([SOW, ICD])
check("a new scan does not put an unticked word back in the group", {"SHIELD", "DRAWN"} <= set(ap.terms) and not g.isVisibleTo(w), (ap.terms, g.head.text()))
DT.go_term(ap, "SHIELD"); drain()
check("... and its card no longer calls it an ordinary word", op.bar.terms == ["SHIELD"] and getattr(op.bar, "caps_word", None) is None)
AO.unkeep(s, ["SHIELD", "DRAWN"]); ap.fill(); drain()
g.open(True)
for t in ("SHIELD", "DRAWN"):
    if g.table.item(row(t), 0).checkState() == Qt.Checked:
        click(t, 0, 10)
check("nothing ticked: the button says what it does", g.b_out.text() == "Move All to the Term List", g.b_out.text())
g.b_out.click(); drain()
check("... and does it", {"SHIELD", "DRAWN"} <= set(ap.terms) and "2 joined the Term List" in op.undo_lab.text() and "left out" not in op.undo_lab.text(), op.undo_lab.text())

# another PC put one of them on the list first: Undo leaves that one there
AO.unkeep(s, ["SHIELD", "DRAWN"]); g.open(True); ap.fill(); drain()
for t in ("SHIELD", "DRAWN"):
    if g.table.item(row(t), 0).checkState() != Qt.Checked:
        click(t, 0, 10)
XL.add(XL.TERMINOLOGY, [{"term": "DRAWN", "added_from": "another PC"}])
g.b_out.click(); drain()
both = {"SHIELD", "DRAWN"} <= XL.word_keys()
MV.undo_last(op); drain()
check("Undo takes off only the words this press added: one another PC added first stays", both and "DRAWN" in XL.word_keys() and "SHIELD" not in XL.word_keys(), (both, XL.word_keys()))

# a later step fails: the shared list goes back too
AO.unkeep(s, ["SHIELD"]); g.open(True); ap.fill(); drain()
if g.table.item(row("SHIELD"), 0).checkState() != Qt.Checked:
    click("SHIELD", 0, 10)
real_keep, AO.keep = AO.keep, shut
g.b_out.click(); drain()
AO.keep = real_keep
check("a later step fails: it says so, and the shared list is as it was", "SHIELD" not in XL.word_keys() and state("SHIELD") == "decide" and UI.FAILED in op.said, (XL.word_keys(), op.said))

# reading the list again fails after the write: the same
import acrskip
real_again, acrskip.reapply = acrskip.reapply, shut
try:
    g.b_out.click(); drain()
except PermissionError:
    pass
acrskip.reapply = real_again
check("reading the shared list again fails: it says so, and the list is as it was", "SHIELD" not in XL.word_keys() and UI.FAILED in op.said, (XL.word_keys(), op.said))

# another PC adds the same word between the look and the write, then a step fails: its word stays
def first(tab, items, folder=None):
    real(tab, [{"term": "SHIELD", "added_from": "another PC"}], folder)
    return real(tab, items, folder)
XL.add, AO.keep = first, shut
g.b_out.click(); drain()
XL.add, AO.keep = real, real_keep
check("a word another PC added at the same moment stays on the list", "SHIELD" in XL.word_keys(), XL.word_keys())

# the Acronym Finder has no group
from skqt.acrtool import open_tool
f = open_tool(cfg); drain()
fp = getattr(f, "page", None) or f.findChild(type(ap))
check("the Acronym Finder window has no group, and keeps its Show choice", getattr(fp, "ordinary_group", None) is None and fp.show_box.findData(AL.CAPS) >= 0)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
