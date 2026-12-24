"""CD1 (4.168.0) offscreen: the card for a find to decide as version A, his pick (claude/stationkeeper-acronyms-direction.md,
"The decision card, redrawn"). The order; round marks with + Also and its hover text; Add says how many meanings; M, K, F,
L and More open in place of the middle with Back (Esc); the card stays inside a 700 px window. Invented terms, fictional
file."""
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
import acrkeep as KP
import acrpages as AG
import acrfix as F
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- 0. the rules, with no window
check("a find as its pieces: letters, marks and numbers, each its own", [p[0] for p in KP.pieces("QVRA-8")] == ["QVRA", "-", "8"]
      and [p[0] for p in KP.pieces("FY27")] == ["FY", "27"] and [p[3] for p in KP.pieces("QVRA-8")] == [True, False, True])   # SF5: a number can be picked
check("... a find with a part to keep, and one without", KP.can_keep("QVRA-8") and KP.can_keep("FY27") and KP.can_keep("ITs")
      and not KP.can_keep("Q") and not KP.can_keep("12"))       # SF6 (4.167.4): one piece too, the part typed
check("... the letters in front are picked first", KP.part_of("QVRA-8", KP.lead("QVRA-8")) == "QVRA"
      and KP.part_of("MRTV-STD-7000", KP.lead("MRTV-STD-7000")) == "MRTV-STD" and KP.part_of("QVRA-8", []) == ""
      and KP.part_of("FY27", [0]) == "FY" and KP.part_of("FY27", [1]) == "")
check("SF5: T2 of T2MDS by its pieces, or typed", KP.part_of("T2MDS", [0, 1]) == "T2" and KP.typed_part("T2MDS", "T2") == "T2"
      and KP.typed_part("ITs", "IT") == "IT" and KP.typed_part("T2MDS", "T3") == "" and KP.typed_part("T2MDS", "2") == "" and KP.typed_part("T2MDS", "T2MDS") == "")
check("... the pattern is the part, a hyphen and a number, nothing wider", KP.patterned("QVRA-8", "QVRA") and KP.patterned("QVRA-120", "QVRA")
      and not KP.patterned("QVRA-8A", "QVRA") and not KP.patterned("FY27", "FY") and not KP.patterned("XQVRA-8", "QVRA"))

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
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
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
b = pick("ZQPM")
labs = labels(b)
check("CD1: the card is version A (4.188.1: Fix the reading first under Change the term)", b is not None and b.kind == "decide"
      and "Edit the find..." in labs and labs.index("Edit the find...") > labs.index("Tag: Author Review"), labs)
check("... one state line: to decide, in the text, where", any(x.text().startswith("To decide. Text") for x in b.findChildren(type(D.label(""))))
      , [x.text() for x in b.findChildren(type(D.label("")))][:6])
check("... the meanings: round marks, the first picked, each with where it is from, all on the card (4.188.1: in a box that scrolls)",
      len(b.inline_rows) == 4 and b.inline_rows[0].mark.isChecked() and not b.inline_rows[1].mark.isChecked()
      and "Kestrel Acronym List.xlsx" in b.inline_rows[0].text.text() and b.b_all is None and b.mean_scroll is not None, [r.meaning for r in b.inline_rows])
check("... + Also on each meaning not picked, its hover text short", not b.inline_rows[0].also.isVisibleTo(b)
      and b.inline_rows[1].also.isVisibleTo(b) and b.inline_rows[1].also.text() == "+ Also"
      and b.inline_rows[1].also.toolTip() == "Keep this meaning too")
order = ["Acro.", "Abb.", "Unit", "Symbol", "Add to effort list", "Tag: Author Review", "This effort",
         "Ordinary word", "Edit the find...", "Pick letters..."]   # CS-A: Author review beside Add; Pick letters on Change the term
check("... then It is on one line, Add with Author review beside it, the Not a term rows, then Change the term",
      [x for x in labs if x in order] == order and len({b.type_btns[n].y() for n in b.type_btns}) == 1
      and abs(b.four["later"].geometry().center().y() - b.main.geometry().center().y()) <= 3 and "not" not in b.four, labs)
check("SF18: no More menu; every action is on the card (4.233.0: no Not a term... step)", "More" not in labs and "Not a term..." not in labs
      and {"Exclusion list: every effort", "This page only", "Ordinary word"} <= set(labs))
check("... nothing is wider than the card", all(x.geometry().right() <= MG.room() + 30 for x in b.findChildren(QPushButton) if x.isVisibleTo(b)))
# 4.169.0: the type tags' legend (his words of 2026-12-09 17:18 MT) adds one line above the page, about 22 px
check("the card stays inside a 700 px view (CS-A, call f: what does not fit scrolls inside it)", op.text.height() >= 660
      and b.height() <= op.text.height(), (b.height(), b.inner.sizeHint().height(), op.text.height()))

w.resize(1600, 700); app.processEvents(); MG.place(op); app.processEvents()
check("a short view: the meanings stay in their box that scrolls; the buttons stay", b.height() <= op.text.height() and b.inline_rows[0].isVisibleTo(b)
      and b.mean_scroll.isVisibleTo(b) and all(x.isVisibleTo(b) for x in b.four.values()),
      (b.height(), op.text.height()))
w.resize(1600, 1016); app.processEvents()
for r in b.inline_rows:
    r.setVisible(True)
MG.place(op); app.processEvents()
# ---- meanings
second = b.inline_rows[1].meaning
b.inline_rows[1].also.click(); app.processEvents()
check("+ Also keeps a second meaning beside the first; Add says how many", b.picked == ["Kestrel Quarter Plan Monitor", second]
      and b.main.text() == "Add with 2 meanings", (b.picked, b.main.text()))
b.inline_rows[2].mousePressEvent(None); app.processEvents()
check("a click on a meaning uses it alone", b.picked == [b.inline_rows[2].meaning] and b.main.text() == "Add to effort list")
SB.key(op, "1"); app.processEvents()
check("1 to 5 pick a meaning", b.picked == ["Kestrel Quarter Plan Monitor"])
SB.key(op, "M"); app.processEvents()
check("M: every meaning in place of the card's middle, with Find, Add and Back; the picks kept",
      not b.middle.isVisibleTo(b) and b.all_w.isVisibleTo(b) and len([r for r in b.mean_rows if r.isVisibleTo(b)]) == 4
      and "Back to the card" in labels(b) and b.picked == ["Kestrel Quarter Plan Monitor"], labels(b))
last = [r for r in b.mean_rows if r.isVisibleTo(b)][-1]
last.also.click(); app.processEvents()
check("... + Also there too; its Add says 2 meanings", b.all_add.text() == "Add with 2 meanings", b.all_add.text())
SB.key(op, "Escape"); app.processEvents()
check("Esc: back to the card, both meanings still picked", b.middle.isVisibleTo(b) and len(b.picked) == 2
      and b.main.text() == "Add with 2 meanings")
b.typed.setText("Kestrel Zone Power Monitor"); app.processEvents(); DD.refresh(b)
check("a new meaning typed goes in beside the ones picked", DD.picked_text(b).endswith("; Kestrel Zone Power Monitor")
      and b.main.text() == "Add with 3 meanings", DD.picked_text(b))
SB.key(op, "enter"); app.processEvents(); op.wait(); app.processEvents()
got = (s.effort.rows.get("ZQPM") or {}).get("Definition")
check("Enter adds the term with all three, in order", got == "Kestrel Quarter Plan Monitor; Kestrel Queue Planning Matrix; Kestrel Zone Power Monitor", got)

# ---- a decided term: its meanings come first, under Decided in this effort
b = pick("ZQPM")
check("the card of a decided term: its meanings first, all picked", b is not None and b.picked[:3] ==
      ["Kestrel Quarter Plan Monitor", "Kestrel Queue Planning Matrix", "Kestrel Zone Power Monitor"]
      and b.all_means[0]["decided"], b.picked if b else None)

# ---- Keep part, Fix the reading, Later, More: in place of the middle
b = pick("HZ27")
SB.key(op, "K"); app.processEvents()
check("K opens Keep part at once, in place of the middle", getattr(b, "keep_w", None) is not None and b.keep_w.isVisibleTo(b)
      and not b.middle.isVisibleTo(b))
SB.key(op, "Escape"); app.processEvents()
check("... Esc: the card again", b.middle.isVisibleTo(b) and getattr(b, "keep_w", None) is None)
SB.key(op, "F"); app.processEvents()
check("F opens Fix the reading with the term as read", b.fix_w.isVisibleTo(b) and b.cand.text() == "HZ27" and not b.middle.isVisibleTo(b))
from skqt import decidecard as _DCD
_two = [{"term": "QZB", "conf": 0.9, "box": (0, 0, 9, 9)}, {"term": "QZB", "conf": 0.8, "box": (20, 0, 29, 9)}]
check("4.187.9: Not text is offered when one term is picked in several places in pictures", len(_DCD.picture_finds(_two)) == 2
      and not _DCD.picture_finds(_two + [{"term": "QZC", "conf": 0.9}]) and not _DCD.picture_finds([{"term": "QZB", "conf": None}]))
check("4.187.9: Pick letters (was Keep part) is not highlighted (his words, 12:42 MT); CS-A: a blue tile on Change the term",
      b.b_keep is not None and b.b_keep.property("kind") is None and b.b_keep in b.choices)
check("4.187.9: Fix the reading has Symbols, Subscript, Superscript and Normal beside the box",
      all(b.cand_tools[k].isVisibleTo(b) for k in ("symbols", "sub", "sup", "normal")))
b.cand.setText("HZ27"); b.cand.setSelection(3, 1); b.cand_tools["sub"].click(); app.processEvents()
check("... Subscript makes the selection subscript", b.cand.text() == "HZ2\u2087", b.cand.text())
b.cand.setSelection(3, 1); b.cand_tools["normal"].click(); app.processEvents()
b.cand.setSelection(3, 1); b.cand_tools["sup"].click(); app.processEvents()
check("... Normal puts it back, Superscript raises it", b.cand.text() == "HZ2\u2077", b.cand.text())
b.cand.setText("HZ28"); app.processEvents()
check("... a fix typed: the decisions read Fix and...", b.four["add"].text() == "Fix and add to effort list"
      and acrdecide.candidate(b) == "HZ28")
SB.key(op, "Escape"); app.processEvents()
check("... Esc: the term as read again, nothing changed", b.middle.isVisibleTo(b) and b.cand.text() == "HZ27"
      and b.four["add"].text() == "Add to effort list")
check("SF18: no Later reasons on the card (Author review is one press)", "Come back to it" not in labels(b))
check("every action of the old card is still on it", all(x in [y.text() for y in b.findChildren(QPushButton)] for x in
      ("Pick letters...", "Plural of...", "A form of...", "Exclusion list: every effort", "This page only",
       "Fix and mark for author review", "Fix and add to effort list")))

# ---- SF18 (4.168.1; his words 2026-12-09: "The pop up window for selection in the acronyms needs to be resizeable..right now
# it requires scrolling already and clicking keep part shrinks the window ... pinning to the right means that it should stay
# exactly where it is"; "the keep.button doesn't appear to be responding to clicks")
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt as _Qt
b = pick("HZ27"); app.processEvents()
check("SF18: the card opens showing all it holds, no scrolling", b.scroll.verticalScrollBar().maximum() == 0,
      b.scroll.verticalScrollBar().maximum())
h0, y0 = b.height(), b.y()
QTest.mouseClick(b.b_keep, _Qt.LeftButton); app.processEvents()
check("SF18: a click on Keep part opens it; the card does not shrink and its Keep button is in view", getattr(b, "keep_w", None) is not None
      and b.height() >= h0 and b.scroll.verticalScrollBar().maximum() == 0 and b.keep_main.isVisibleTo(b), (b.height(), h0))
op.text.verticalScrollBar().setValue(op.text.verticalScrollBar().value() + 60); app.processEvents(); MG.place(op)
check("SF18: pinned, it stays exactly where it is when the page scrolls", b.y() == y0 and MG.free_at() is None, (b.y(), y0))
QTest.mouseClick(b.keep_main, _Qt.LeftButton); app.processEvents()
check("SF18: a click on the Keep button keeps the part", "HZ is kept from HZ27" in op.undo_lab.text(), op.undo_lab.text())
b = op.bar
check("SF18: the card's lower left corner resizes it", b is not None and b.sizer.toolTip() == "Drag to resize the Decision Card")   # 4.291.0 (PN-A): the Resize Corner
MG.resize_to(op, (420, 600)); app.processEvents()
check("... wider and taller, the margin following it, kept on this PC", b.width() == 420 and b.height() >= min(600, op.text.height() - 2 * MG.GAP)
      and op.text.viewportMargins().right() == 420 + 2 * MG.GAP and MG.size_saved() == (420, 600), (b.width(), b.height(), MG.size_saved()))
b2 = pick("ZQPM"); app.processEvents()
check("... the next card opens at that size", b2.width() == 420, b2.width())
MG.set_size(None); MG.gutter(op, True)
# ---- SF18 (4.168.1), the rest of his 2026-12-09 findings
from PySide6.QtWidgets import QScrollArea
from skqt import acrmove as MV
import acrskiphere as SH
sa = next((x for x in w.findChildren(QScrollArea) if getattr(x, "page", None) is ap), None)
check("SF18: the Acronyms page never scrolls as a whole (only the text under review scrolls)", ap.fixed_page and sa is not None
      and sa.verticalScrollBarPolicy() == _Qt.ScrollBarAlwaysOff)
seen = []
real = op.into_view
op.into_view = lambda i: (seen.append(i), real(i))[1]
key = show("SCOPE")
item = next(op.list.item(i) for i in range(op.list.count()) if op.list.item(i).data(0x0100) == key)
op.select([]); op._picked(item); app.processEvents()
check("SF18: a page picked in the left list opens with its first find to decide selected, in view", bool(op.sel) and bool(seen)
      and seen[-1] == op.sel[0], (op.sel, seen))
first = op.sel[0]; t_sk = op.items[first]["term"]
MV.skip(op); app.processEvents()
check("SF18: Skip is a decision about that find: kept with the effort, drawn as skipped here, the next one served and in view",
      SH.has(s, key, t_sk) and op.kind(op.items[first]) == "skipped" and bool(op.sel) and op.sel[0] != first and seen[-1] == op.sel[0]
      and "skipped on this page" in op.undo_lab.text(), (op.kind(op.items[first]), op.sel, op.undo_lab.text()))
check("... counted apart from To decide on the page list", any(p.get("skipped") for p in op.pages() if p["key"] == key))
op.undo_last(); app.processEvents()
check("... and Undo takes it back", not SH.has(s, key, t_sk) and op.kind(op.items[first]) != "skipped")
op.into_view = real
op.select([first]); app.processEvents()
check("SF18: the find selected stands out in the text (larger, underlined, its own color)", "#9d0065" in op.text.toHtml().lower())
from skqt import symbols as SYM
lp = w.acrlist_page
real_ask = SYM.ask_text
SYM.ask_text = lambda parent, title, label, text="": (text, True)
if s.effort is not None and "ZQPM" not in s.effort.rows:
    s.add(["ZQPM"], "")
lp.meaning_from_page("ZQPM", "Kestrel Quarter Plan Monitor")
SYM.ask_text = real_ask
check("SF18: on The list, Use as the meaning puts the words on the term's row", s.effort.rows["ZQPM"].get("Definition") == "Kestrel Quarter Plan Monitor",
      s.effort.rows["ZQPM"].get("Definition"))

from PySide6.QtCore import QPoint as _QP
pick("ZQPM"); app.processEvents()
QTest.mouseClick(op.text.viewport(), _Qt.LeftButton, pos=_QP(op.text.viewport().width() - 5, op.text.viewport().height() - 5)); app.processEvents()
check("SF18: a plain click on the page, off any find, closes the card", op.bar is None and not op.sel, (op.sel,))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
