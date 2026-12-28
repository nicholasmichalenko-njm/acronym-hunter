"""4.292.0 offscreen: the Quick Bar's buttons are his to choose (his words 2026-12-21 19:21 MT: "want to be able to
customize the buttons here include add and remove them"). A right-click on the bar ticks any of the Decision Card's
choices on or off, up to six, kept on this PC; Back to the usual four. A picked button presses the card's own choice.
Fictional (the Kestrel set) and invented terms."""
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
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import pictures as PIC
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrmargin as MG, acrmove as MV, cardtiles as CT, cardicons as CI, quickbar as QB, decidecard as DD, cardrows as CR
import acrmore as AM
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")



A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
LINES = [((40, 40, 300, 80), "TT8C ANTENNA", 0.05), ((40, 140, 520, 180), "MISSION OPERATIONS CENTER (MOC)", 0.97),
         ((40, 240, 300, 280), "GEP / SITE B", 0.96), ((40, 340, 520, 380), "trace each site in the DC-RVM", 0.97)]
A.scan_readings = lambda b: [(bx, t, c, "read") for bx, t, c in LINES]
PIC.read_region_lines = lambda crop: [((0, 0, crop.width, crop.height), "GEP / SITE B", 0.93)]
import picreadings as PR
PR.get = lambda key: None; PR.put = lambda *a, **k: None; PR.flush = lambda *a, **k: None
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1000); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
SAMPLES = os.path.join(A.BASE_DIR, "test_samples")
ap.scan([os.path.join(SAMPLES, n) for n in ("Kestrel_Technical_Volume.docx", "Kestrel_System_Diagram.png")])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
PKEY = "Kestrel_System_Diagram.png (Image)"
for t in ("TT8C", "DC", "DC-RVM"):
    if t not in s.results:
        AM.add_manual(s, t, "Acronym", "", document=PKEY, to=("results",))
ap.fill(); app.processEvents()


def show(key):
    op.go(key); op.wait(); app.processEvents()
    return op.state


def open_finds():
    """Finds whose card is the decision card (a read with doubt opens its own card first)."""
    out = []
    for i in sorted([i for i in range(len(op.items)) if MV._open_here(op, i)], key=lambda i: MV.order_of(op.items[i])):
        pick(i)
        if op.bar is not None and op.bar.kind == "decide" and len(op.bar.terms) == 1:
            out.append(i)
    op.select([]); app.processEvents()
    return out


def pick(i):
    op.select([i]); app.processEvents()
    if op.bar is not None and op.bar.kind != "decide":           # a read with doubt: decide it as a term here
        SB.keep_part(op); app.processEvents()
    return op.bar


def mouse(w_, kind, at, buttons=Qt.LeftButton):
    g = w_.mapToGlobal(at)
    e = QMouseEvent(kind, QPointF(at), QPointF(g), Qt.LeftButton, buttons, Qt.NoModifier)
    QApplication.sendEvent(w_, e); app.processEvents()


keys = [op.list.item(i).data(0x0100) for i in range(op.list.count())]
text_key = next(k for k in keys if k and k.startswith("Kestrel_Technical_Volume") and "(section" in k)
from skqt import cardmin as CM
MG.set_size(None); MG.set_free(None); QB.set_chosen(None)
CM.minimize(op); app.processEvents()                       # 4.296.0: the bar shows while the Decision Card is minimized
show(text_key)
ti = open_finds()
check("a typed find to decide", len(ti) >= 1, ti)
b = pick(ti[0]); q = op.quick
check("before any choice: the usual four", q is not None and list(q.btns) == QB.USUAL == ["add", "not", "third", "edit"])
check("... the bar's hover says a right-click chooses its buttons", QB.CHOOSE_TIP in q.toolTip()
      and all(QB.CHOOSE_TIP in x.toolTip() for x in q.btns.values()))
m = QB.choose_menu(q, run=False)
ticks = {a.data(): a for a in m.actions() if a.isCheckable()}
check("the right-click list holds every choice of the card, the usual four ticked", list(ticks) == list(QB.CHOICES)
      and [k for k, a in ticks.items() if a.isChecked()] == QB.USUAL, list(ticks))
check("... and Back to the usual four, greyed while they are the four", any(a.text() == "Back to the usual four"
      and not a.isEnabled() for a in m.actions()))
ticks["not"].setChecked(False); app.processEvents()
q = op.quick
check("unticking removes a button: three left, kept on this PC", q is not None and q.isVisible()
      and list(q.btns) == ["add", "third", "edit"] and QB.chosen() == ["add", "third", "edit"], q and list(q.btns))
m = QB.choose_menu(q, run=False)
{a.data(): a for a in m.actions() if a.isCheckable()}["doc"].setChecked(True); app.processEvents()
q = op.quick
m = QB.choose_menu(q, run=False)
{a.data(): a for a in m.actions() if a.isCheckable()}["pick"].setChecked(True); app.processEvents()
q = op.quick
check("ticking adds a button, in the card's order", list(q.btns) == ["add", "doc", "third", "edit", "pick"], list(q.btns))
check("... each in its row's color and words: This document, Pick letters", q.btns["doc"].text() == "This document"
      and q.btns["pick"].text() == "Pick letters")
check("... a choice that does not apply on the card is greyed here too", q.btns["pick"].isEnabled() == b.b_keep.isEnabled())
show(PKEY)
pi = open_finds()
b = pick(pi[0]); q = op.quick
check("another find, on a picture: its bar has the same buttons", list(q.btns) == ["add", "doc", "third", "edit", "pick"], list(q.btns))
m = QB.choose_menu(q, run=False)
{a.data(): a for a in m.actions() if a.isCheckable()}["misread"].setChecked(True); app.processEvents()
q = op.quick
m = QB.choose_menu(q, run=False)
ticks = {a.data(): a for a in m.actions() if a.isCheckable()}
check(f"at {QB.MOST} buttons the unticked choices grey, the ticked can still go", len(q.btns) == QB.MOST
      and all(not a.isEnabled() for a in ticks.values() if not a.isChecked())
      and all(a.isEnabled() for a in ticks.values() if a.isChecked()), [k for k, a in ticks.items() if a.isEnabled()])
w0 = q.width()
check("... six still fit across the page beside the card, on a second line when they must", q.geometry().right()
      <= MG.host(op).viewport().geometry().right() and q.geometry().left() >= MG.host(op).viewport().geometry().left()
      and all(x.geometry().right() <= q.inner.width() for x in q.btns.values()), (q.geometry(), MG.host(op).viewport().geometry()))
t = b.terms[0]
q.btns["doc"].click(); t0 = time.time()
while time.time() - t0 < 5 and t in [op.items[i].get("term") for i in range(len(op.items)) if op.visible(i)
                                     and op.items[i].get("term") == t and MV._open_here(op, i)]:
    app.processEvents(); time.sleep(0.02)
check("quick This document does what the card's This document does", op.undo is not None
      and "Kestrel_System_Diagram.png" in (op.undo.get("line") or ""), op.undo and op.undo.get("line"))
op.undo_last(); app.processEvents()
b = pick(pi[0]); q = op.quick
m = QB.choose_menu(q, run=False)
back = next(a for a in m.actions() if a.text() == "Back to the usual four")
check("... Back to the usual four can be pressed now", back.isEnabled())
back.trigger(); app.processEvents()
check("Back to the usual four: the four again, on this PC too", list(op.quick.btns) == QB.USUAL and QB.chosen() == QB.USUAL)
QB.set_chosen(["edit"]); QB._rebuild(op)
m = QB.choose_menu(op.quick, run=False)
{a.data(): a for a in m.actions() if a.isCheckable()}["edit"].setChecked(False); app.processEvents()
check("the last button cannot be unticked: the bar keeps one, so it can still be right-clicked", list(op.quick.btns) == ["edit"])
QB.set_chosen(None); QB._rebuild(op)
CM.expand(op); app.processEvents()
sp = ap.decide_split                                       # his words 2026-12-21 19:35 MT: the list drags narrower
for sizes in ([10, 3000], [600, 700]):
    sp.setSizes(sizes)
    for _ in range(5):
        app.processEvents(); time.sleep(0.01)
    vp = MG.host(op).viewport().geometry()
    check(f"the bar dragged to {sp.sizes()[0]}: the Decision Card is still in the margin, off the page's words, and no Quick Bar with it",
          op.bar.geometry().left() > vp.right() and op.bar.geometry().right() <= MG.host(op).width()
          and not op.quick.isVisible(), (op.bar.geometry(), vp, op.quick.geometry()))
keep_items, said = op.items, ""                        # a new scan left fewer finds than the open card names
op.items = []
try:
    placed = MG.place(op)
except IndexError as e:
    placed, said = "error", str(e)
op.items = keep_items
check("the page's width changing while a new scan has taken the card's find places nothing, and raises nothing", placed is None, (placed, said))
# his words 2026-12-21 20:00 MT: "The justification of the headers and the content beneath them needs to be the same"
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem
import glob, re
H = Qt.AlignLeft | Qt.AlignRight | Qt.AlignHCenter


def ways(tb):
    """[(heading, its alignment, its cells' alignment)] for the columns with cells."""
    from PySide6.QtCore import Qt as Q
    out, m = [], tb.model()
    for c in range(m.columnCount()):
        a = m.headerData(c, Q.Horizontal, Q.TextAlignmentRole)
        a = Q.AlignmentFlag(int(a)) if a is not None else tb.horizontalHeader().defaultAlignment()
        cells = [m.index(r, c).data(Q.TextAlignmentRole) for r in range(m.rowCount())]
        for x in cells:
            x = Q.AlignmentFlag(int(x)) if x is not None else Q.AlignLeft
            out.append((m.headerData(c, Q.Horizontal), a & H, x & H))
    return out


got = ways(ap.table)
check("Decide's term list: every heading, Count too, starts where its cells do", got and all(a == b_ for _h, a, b_ in got),
      [x for x in got if x[1] != x[2]][:3])
check("... and Count is centered, heading and numbers, at any width of the list (his words 2026-12-21 21:55 MT)",
      {x[1:] for x in got if x[0] == "Count"} == {(Qt.AlignHCenter, Qt.AlignHCenter)}, [x for x in got if x[0] == "Count"][:2])
tb = QTableWidget(1, 2); tb.setHorizontalHeaderLabels(["Kestrel", "Count"]); tb.setItem(0, 1, QTableWidgetItem("2")); tb.show()
app.processEvents()
check("any new table's headings start at the left, as its cells do", all(a == Qt.AlignLeft == b_ for _h, a, b_ in ways(tb)), ways(tb))
D.head_like(tb, (1,), Qt.AlignRight | Qt.AlignVCenter); tb.item(0, 1).setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
check("... a column of right-set numbers has a right-set heading", (ways(tb)[-1][1], ways(tb)[-1][2]) == (Qt.AlignRight, Qt.AlignRight), ways(tb))
tb.close()
left_out = []
for p in glob.glob(os.path.join(os.path.dirname(HERE), "skqt", "*.py")):
    src = open(p, encoding="utf-8").read()
    if re.search(r"\bit(em)?\.setTextAlignment\(Qt\.Align(Right|Center)", src) and "head_like(" not in src:
        left_out.append(os.path.basename(p))
check("every page that sets a table's cells right or center sets the heading the same way", not left_out, left_out)
# his words 2026-12-21 20:08 MT, on the drop-downs over the list: "entirely unreadable ... I rarely ever use them"
from skqt import acrdecidetab as DT, acrfilter as FI, acrlayout as AL


def drain():
    for _ in range(8):
        app.processEvents(); time.sleep(0.01)


def act(sub, word):
    return next(a for a in sub.actions() if a.text().startswith(word))


FI.back(ap); drain()
usual = list(ap.terms)
check("nothing sits over the term list: no drop-down, no count line", not ap.show_box.isVisibleTo(w)
      and not ap.showing_box.isVisibleTo(w) and not ap.showing.isVisibleTo(w))
check("the usual view: the button says Filter, and its hover how many are left", ap.b_filter.text() == "Filter"
      and (f"{len(usual)} to decide and {len(ap.ordinary)} likely ordinary word" if ap.ordinary else "to decide of") in ap.b_filter.toolTip(),
      (ap.b_filter.text(), ap.b_filter.toolTip()))      # 4.365.0: with a picture reader, KESTREL and DIAGRAM are in the group
m = FI.menu(ap)
check("Filter holds Show and Document, with the one in use ticked", act(m.sub_show, "To decide").isChecked()
      and act(m.sub_doc, "All documents").isChecked(), [a.text() for a in m.sub_show.actions()])
check("Back to every term to decide is grey while nothing is narrowed", not act(m, FI.BACK).isEnabled())
act(m.sub_show, "every term").trigger(); drain()
check("Show, every term: the list shows them and the button says so", AL.current_count(ap) is None and "every term" in ap.b_filter.text(), ap.b_filter.text())
FI.back(ap); drain()
check("Back puts the list and the button as they were", ap.terms == usual and ap.b_filter.text() == "Filter", (ap.terms, usual, ap.b_filter.text()))
for kind in (AL.ASKED, AL.LEFT):          # 4.365.0: Ordinary words in capitals is a group now
    FI._pick_show(ap, ap.show_box.findData(kind)); drain()
    m = FI.menu(ap)
    check(f"Show, {kind}: the button names it, and it is the one ticked", ap.b_filter.text() == f"Filter: {kind}"
          and [a.data() for a in m.sub_show.actions() if a.isChecked()] == [kind], ap.b_filter.text())
    act(m, FI.BACK).trigger(); drain()
    check("... and Back shows what is left to decide again", ap.terms == usual and ap.b_filter.text() == "Filter", (ap.terms, ap.b_filter.text()))
DT.fill_showing(ap)
m = FI.menu(ap); one = next(a for a in m.sub_doc.actions() if a.data() and not str(a.data()).startswith("+"))
one.trigger(); drain()
check("Document, one document: the list is that document's and the button names it", DT.choice(ap) == one.data()
      and str(one.data())[:20] in ap.b_filter.text(), (one.data(), ap.b_filter.text()))
m = FI.menu(ap)
act(m, FI.BACK).trigger(); drain()
check("... and Back clears it", DT.choice(ap) == "" and ap.b_filter.text() == "Filter", ap.b_filter.text())
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
