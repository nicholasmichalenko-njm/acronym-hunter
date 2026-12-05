"""4.113.0 (SM2 of claude/stationkeeper-shred-one-menu-direction.md, section 2; UX decisions 170, 166, 206, 244, 245; his
words of 2026-12-04 09:47 MT on the board: "Yes with an info or hover that clearly tells the user what they should
assign this with"): every option of Shred's menu has a "?" beside it; its card says what the option is for (who the piece
is about for the three requirement kinds), where such words usually are, example words and where the mark goes; the card
shows on hover, stays on a click, opens with ? from the keyboard, sits over the menu and never over the page, and Esc
closes it; the agreed words of 204, 244 and 245 are the cards' words; the screen's count of controls does not grow; no
option is cut short. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox, QAbstractButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


try:
    import shredcards as SC
    from skqt import shredcardview as CV
except ImportError as e:                          # before 4.113.0 there is no card at all
    check("the cards exist (shredcards, skqt.shredcardview)", False, e)
    print("QT SHRED CARDS FAIL"); sys.exit(1)

tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QPoint, QPointF, QEvent
from PySide6.QtGui import QEnterEvent
from skqt import shredmenu as SM
pg = w.assign_page


def settle():
    for _ in range(4):
        app.processEvents(); time.sleep(0.03)


def bar():
    SM.refresh(pg); settle()
    return pg.sel_bar


w.go("assign"); settle()
f = bar()
keys = list(f.options)
check("every option of the menu has a \"?\" beside it", keys and set(f.marks) == set(keys)
      and all(f.marks[k].text() == "?" and f.marks[k].isVisibleTo(pg) for k in keys), [k for k in keys if k not in f.marks])
check("... and every option has a card with what it is for and where it goes",
      all(SC.card(k).get(SC.WHAT) and (SC.card(k).get(SC.GOES) or SC.card(k).get(SC.HOW)) for k in keys),
      [k for k in keys if not SC.card(k).get(SC.WHAT)])
check("the \"?\" is a mark, not a command: no button is added to the screen",
      not any(isinstance(m, QAbstractButton) for m in f.marks.values()))
cut = [b.text() for b in f.options.values() if b.fontMetrics().horizontalAdvance(b.text()) + 20 > b.width()]
check("no option is cut short at the menu's width", not cut, cut)
check("the menu does not scroll sideways", pg.menu_scroll.widget().width() <= pg.menu_scroll.viewport().width() + 1,
      (pg.menu_scroll.widget().width(), pg.menu_scroll.viewport().width()))

# ------------------------------------------------------------------ the words (170, 166, 204, 244, 245, the direction page)
L_ = SC.card("instruction")
check("Response Instruction (L): what it is for and who it is about, with the direction's words",
      L_[SC.WHAT] == "What the proposal must contain or how it is laid out." and "offeror" in L_[SC.WHO]
      and "The offeror shall describe" in L_[SC.WORDS] and "The proposal shall include" in L_[SC.WORDS])
check("Work Requirement: work we must do after award; the contractor", SC.card("requirement")[SC.WHAT]
      == "Work we must do after award, wherever it is written." and "contractor" in SC.card("requirement")[SC.WHO])
check("Evaluation Criterion (M): who judges, and that importance is set on Matrix", "evaluat" in SC.card("evaluation")[SC.WHO].lower()
      and "Matrix, By requirement" in SC.card("evaluation")[SC.GOES])
check("Deliverable: the direction's words", SC.card("deliverable")[SC.WHAT] == "Something we hand in: a volume, a form, a file or a redline."
      and "Deliverables page" in SC.card("deliverable")[SC.GOES])
check("Hot button: decision 206's words", SC.card("hot")[SC.WHAT].startswith("Something the customer cares about most that is not a scored factor")
      and "of particular concern" in SC.card("hot")[SC.WORDS])
check("Contact, Objective, Graphic need, Unit: decisions 244 and 245's words",
      SC.card("contact")[SC.WHAT] == "A person or office the customer names for this solicitation, and how to reach them."
      and "submit questions to" in SC.card("contact")[SC.WORDS]
      and SC.card("objective")[SC.WHAT] == "A result the customer says they want from this work."
      and SC.card("graphic")[SC.WHAT] == "An idea that would be clearer as a picture."
      and "250 nmi" in SC.card("unit")[SC.WORDS])
check("a Customer info fact says where it usually is from Customer information's own hint", "SF 33 block 3" in SC.card("fact:Solicitation number")[SC.WHERE]
      and "Effort Settings" in SC.card("fact:Solicitation number")[SC.GOES])
# 4.118.0 (B28): the card leads with who it is about, then what it is for (rewritten at Nicholas's card answer of 2026-12-05).
check("lines show in one order, who first, then what it is for", [n for n, _t in SC.lines("instruction")][:2] == [SC.WHO, SC.WHAT])

# ------------------------------------------------------------------ how it opens and where it sits
m = f.marks["instruction"]
app.sendEvent(m, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5))); settle()
c = getattr(pg, "menu_card", None)
check("the card shows while the pointer rests on the \"?\"", c is not None and c.isVisible() and CV.shown(pg) == "instruction"
      and "What the proposal must contain" in c.body.text() and c.title.text() == "Response Instruction (L)")
v = pg.view
cx = c.mapTo(pg, QPoint(0, 0)).x()
check("it sits over the menu, never over the page", cx >= v.mapTo(pg, v.rect().topRight()).x()
      and c.parentWidget() is pg.menu_scroll, (cx, v.mapTo(pg, v.rect().topRight()).x()))
check("... tall enough for all its words", c.height() >= c.layout().heightForWidth(c.width()), (c.height(), c.layout().heightForWidth(c.width())))
check("... under its option", c.y() >= f.rows["instruction"].mapTo(pg.menu_scroll, QPoint(0, 0)).y())
app.sendEvent(m, QEvent(QEvent.Leave)); settle()
check("... and goes when the pointer leaves", not c.isVisible())
QTest.mouseClick(m, Qt.LeftButton); settle()
check("a click on the \"?\" keeps it open", c.isVisible() and c.pinned and CV.shown(pg) == "instruction")
QTest.mouseClick(m, Qt.LeftButton); settle()
check("... a second click closes it", not c.isVisible())
b = f.options["evaluation"]
b.setFocus(); settle()
QTest.keyClick(b, Qt.Key_Question, Qt.ShiftModifier); settle()
check("? on an option that has the focus opens its card", CV.shown(pg) == "evaluation", CV.shown(pg))
check("Esc closes the card first", SM.escape(pg) is True and not CV.shown(pg))
QTest.mouseClick(f.marks["fact:NAICS"], Qt.LeftButton); settle()
check("a Customer info fact's card opens too", CV.shown(pg) == "fact:NAICS" and "size standard" in c.body.text())
bar()
check("a change of the menu closes the card", not CV.shown(pg))
check("the card's words hold no retired word (piece, not sentence)", not any("entence" in SC.text(k) for k in keys))

print(f"QT SHRED CARDS {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
