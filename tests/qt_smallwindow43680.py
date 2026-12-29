"""4.368.0 offscreen (open items D83 and D84, seen in the built app 2026-12-28): small windows. Decide at 1024 by 700 shows the
page beside a whole Decision Card; Setup's Use These Sections is on the screen at Size 150%; Graphics Review's tools are whole
at 1024 by 700. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import docx
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton, QWidget
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(tmp, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\n")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
for name in ("Kestrel", "Osprey"):
    d = os.path.join(tmp, name); os.makedirs(d)
    book = os.path.join(d, name + "_Effort_List.xlsx")
    L = E.EffortList(book, name); L.pending = True; L.save()
    E.Registry(os.path.join(cfg, "efforts.json")).put(name, path=book)
doc = docx.Document(); doc.add_heading("1. SCOPE", 1)
for t in ("The KTX runs beside the KRM.", "Each PDR reads the KQV and the KVX."):
    doc.add_paragraph(t)
SOW = os.path.join(tmp, "Kestrel_A_SOW.docx"); doc.save(SOW)
app = QApplication([]); D.apply(app)
hangguard.arm("qt_smallwindow43680", 300)


def pump(n=20):
    for _ in range(n):
        app.processEvents(); time.sleep(0.005)


def edges(b, top):
    """(left, right, bottom) of a part in top's coordinates."""
    p = b.mapTo(top, QPoint(0, 0))
    return p.x(), p.x() + QWidget.width(b), p.y() + QWidget.height(b)


w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1000); w.show()
w.open_effort("Kestrel"); w.go("acronyms"); pump()

# ---- D84: Decide
from skqt import acrdecidetab as DT, acrdocpick as DP, acrmargin as MG, cardmin as CM
MG.set_size(None); MG.set_free(None); CM.expand(w.acronym_page.onpage)
ap, op = w.acronym_page, w.acronym_page.onpage
ap.scan([SOW]); t0 = time.time()
while ap.worker is not None and time.time() - t0 < 200:
    app.processEvents(); time.sleep(0.02)
ap.fill(); pump()


def view():
    return MG.host(op).viewport()


def card_whole():
    x0, x1, _y = edges(op.bar, w)
    return x0 >= edges(op, w)[0] and x1 <= edges(w.stack.currentWidget().parentWidget(), w)[1] and x1 <= edges(op, w)[1]


def said():
    return dict(split=ap.decide_split.sizes(), page=view().width(), card=op.bar.geometry() if op.bar else None)


DT.go_term(ap, "KTX"); pump()
wide = ap.decide_split.sizes()[0]
check("in a big window the Term List and the card have their usual widths", wide == DP.LIST_W and op.bar.width() == MG.CARD_W, said())
w.resize(1024, 700); pump()
check("D84: at 1024 by 700 the page shows beside the card", view().width() >= 180, said())
check("... the card is whole", card_whole() and op.bar.width() >= MG.MIN_W, said())
check("... and is beside the page, not over it", op.bar.x() >= view().geometry().right(), said())
DT.go_term(ap, "KVX"); pump()
check("... for the next find's card too", card_whole() and view().width() >= 180 and op.bar.x() >= view().geometry().right(), said())
check("... and nothing on the card is cut at its side", all(edges(b, op.bar)[1] <= op.bar.width() for b in op.bar.findChildren(QPushButton)
      if b.isVisibleTo(op.bar)), [(b.text(), edges(b, op.bar)) for b in op.bar.findChildren(QPushButton) if b.isVisibleTo(op.bar)])
check("... the Term List still shows Term and Count", ap.table.horizontalScrollBar().maximum() == 0, ap.decide_split.sizes())
ap.decide_split.setSizes([700, 40]); ap.decide_split.splitterMoved.emit(700, 1); pump()
check("... and the divider cannot be dragged over the card", card_whole() and view().width() >= 60, said())
CM.minimize(op); pump()
check("... minimized, the page has the room", view().width() > 380, said())
CM.expand(op); pump()
MG.resize_to(op, (op.bar.width(), 400)); pump()
check("... a height set here does not make the card narrower in a big window", MG.width() == MG.CARD_W, MG.size_saved())
MG.set_size(None)
w.resize(1600, 1000); pump()
DP_SAVED = DP.list_width()
check("... back in a big window, the usual widths again", ap.decide_split.sizes()[0] == DP_SAVED and op.bar.width() == MG.CARD_W
      and op.text.viewportMargins().right() == MG.margin(), (said(), DP_SAVED))
w.resize(1280, 700); pump()
MG.resize_to(op, (MG.MAX_W, 400)); pump()
check("... in between, a card he makes wider is that wide: the Term List gives way", op.bar.width() == MG.MAX_W and view().width() >= 180
      and card_whole(), said())
MG.set_size(None); MG.resize_to(op, (MG.CARD_W, 700)); pump()
w.resize(1024, 700); pump(); w.go("home"); w.go("acronyms"); DT.go_term(ap, "KRM"); pump()
check("... and the same when Decide is opened in a small window", card_whole() and view().width() >= 180, said())

# ---- D83: Graphics Review's tools
w.go("graphicsreview"); pump(40)
g = w.stack.currentWidget().win
st = g.stage
off = [(t, edges(b, st)) for t, b in g.tool_btns.items() if edges(b, st)[0] < 0 or edges(b, st)[1] > st.width()]
check("D83: at 1024 by 700 every Graphics Review tool is whole", not off and st.toolbar.x() >= 0, (off, st.width(), st.toolbar.geometry()))
check("... and both side panels are on the screen", edges(g.right, w)[1] <= w.width(), g.split.sizes())

# ---- D83: Setup with no sections yet, in the room Size 150% leaves (1920 by 1080 at Windows 125%: about 1024 by 530)
w.open_effort("Osprey"); w.go("setups"); pump()
sp = w.pages["setups"]
use = next(b for b in sp.findChildren(QPushButton) if b.text().lower() == "use these sections")
for size in ((1024, 530), (1280, 510), (1280, 680), (1600, 1000)):
    w.resize(*size); pump()
    area = sp.parentWidget()
    check(f"D83: Use These Sections is on the screen at {size[0]} by {size[1]}", use.isVisible() and edges(use, w)[2] <= edges(area, w)[2],
          (edges(use, w), edges(area, w), QWidget.height(sp)))
check("... and with room the box to type in fills the card", sp.heads.height() > 400, sp.heads.height())

w.close()
print(f"QT SMALLWINDOW {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
