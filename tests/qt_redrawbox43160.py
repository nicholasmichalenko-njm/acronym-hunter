"""4.316.0 (his words 2026-12-23 11:42 MT: "I want to be able to delete a find box and just make a new one. Sometime the
find boxes are oddly shaped or not exactly over the find. In that case, I want to jsut redraw the box and set the find"; his
card: "Redraw Box on the Decision Card"): the button takes the old box off, the next drag draws the new one, the app reads it
into Edit the find, and the decision keeps it. Esc brings the old box back; Undo too. On a picture here; a PDF's typed words in
qt_pdfpages43000, a Word file's pages in qt_wordpages42880. Fictional (the Kestrel set); the picture reader is a stand-in."""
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
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from PIL import Image
import pictures as PIC
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import findgrip as GR, redrawbox as RB
import acrpages as AG
import acrmore as AM
import efftrain as ET
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
LINES = [((40, 40, 300, 80), "TWAS PLAN", 0.95), ((40, 140, 420, 180), "QZT BAY", 0.95),
         ((40, 240, 420, 280), "HDQ LINK", 0.95), ((40, 340, 420, 380), "KVM RACK", 0.95)]
A.scan_readings = lambda b: [(bx, t, c, "read") for bx, t, c in LINES]
READ = {"text": "QZT-9"}                                     # what the stand-in reader reads in any cut-out
CUTS = []


def _lines(crop):
    CUTS.append(crop.size)
    return [((0, 0, crop.width, crop.height), READ["text"], 0.93)] if READ["text"] else []


PIC.read_region_lines = _lines
PIC.read_region_as_one_line = lambda crop: ("", 0.0)
import picreadings as PR
PR.get = lambda key: None; PR.put = lambda *a, **k: None; PR.flush = lambda *a, **k: None
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
d = docx.Document()
d.add_heading("1. SCOPE", 1)
d.add_paragraph("The pump bay holds the QVRP binder beside the HZQT plan.")
DOC = os.path.join(tmp, "Kestrel_Grip_SOW.docx"); d.save(DOC)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
import branding as _BR, effortrec as _RR
_BR.set_identity(_RR.Record(w.ws.root), sensitivity="CUI"); w.apply_marking()   # samples are kept only for an effort at most CUI
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
PNG = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_System_Diagram.png")
ap.scan([DOC, PNG])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
PKEY = "Kestrel_System_Diagram.png (Image)"
for t in ("TWAS", "QZT", "HDQ", "KVM"):
    if t not in s.results:
        AM.add_manual(s, t, "Acronym", "", document=PKEY, to=("results",))
ap.fill(); app.processEvents()
from skqt import acrpageview as APV
APV._PICS.pop(PKEY, None)
op.fill(); op.go(PKEY); op.wait(); app.processEvents()
check("the picture shows with its finds", op.state == "picture" and {"TWAS", "QZT", "HDQ", "KVM"} <= {x["term"] for x in op.items},
      [x["term"] for x in op.items])
vp = op.view.viewport()


def pick(term):
    i = next(i for i, x in enumerate(op.items) if x["term"] == term and op.visible(i))
    op.select([i]); app.processEvents()
    op.view.centerOn(*[(a + b) / 2 for a, b in zip(op.items[i]["box"][:2], op.items[i]["box"][2:])]); app.processEvents()
    return i, op.bar


def mid():
    """Inside the selected find's box, a quarter in from its left, between handles (4.282.0: the card is wider, so the
    page is drawn smaller and the box's middle lies within reach of its top and bottom handles)."""
    b = GR.box_of(op, op.items[op.sel[0]])
    return b[0] + (b[2] - b[0]) / 4, (b[1] + b[3]) / 2


def at(name):
    x = op.items[op.sel[0]]
    px, py = GR._corners(GR.box_of(op, x))[name]
    return op.view.mapFromScene(QPointF(px, py))


def mouse(kind, p, buttons=Qt.LeftButton):
    btn = Qt.LeftButton if kind != QEvent.MouseMove else Qt.NoButton
    ev = QMouseEvent(kind, QPointF(p), QPointF(vp.mapToGlobal(p)), btn, buttons, Qt.NoModifier)
    QApplication.sendEvent(vp, ev); app.processEvents()


def drag(name, dx, dy, esc=False):
    p = at(name)
    mouse(QEvent.MouseButtonPress, p)
    q = p + QPoint(dx // 2, dy // 2); mouse(QEvent.MouseMove, q)
    q = p + QPoint(dx, dy); mouse(QEvent.MouseMove, q)
    if esc:
        tgt = QApplication.focusWidget() or vp
        for t in (QEvent.ShortcutOverride, QEvent.KeyPress):
            QApplication.sendEvent(tgt, QKeyEvent(t, Qt.Key_Escape, Qt.NoModifier)); app.processEvents()
    mouse(QEvent.MouseButtonRelease, q, Qt.NoButton)


def wait_read(f):
    t0 = time.time()
    while getattr(f, "reread", None) is None and time.time() - t0 < 20:
        app.processEvents(); time.sleep(0.02)
    app.processEvents()


def lines(kind=None):
    return [r for r in ET.load(ET._root(s)) if kind is None or r["kind"] == kind]


def crop_size(r):
    return Image.open(os.path.join(ET._root(s), *r["crop"].split("/"))).size


def tile(f):
    return next((b for b in f.choices if getattr(b, "icon_key", None) == "redraw"), None)


def shown(term):
    """The boxes of a term drawn on the page now, as whole pixels."""
    return sorted(tuple(int(round(c)) for c in x["box"]) for x in op.items if x["term"] == term and op.visible(op.items.index(x)))


def ring():
    """The magenta rings of the selected find on the page."""
    return [it for it in op._drawn if it.zValue() == 6]


def press_undo():
    op.undo_last(); app.processEvents()


# ---- the button, and the old box gone until a new one is drawn
READ["text"] = "QZT"
i, f = pick("QZT")
was = tuple(op.items[i]["box"])
b = tile(f)
check("the Decision Card has Redraw Box, on for one find with a box", b is not None and b.isEnabled() and b.text() == RB.NAME, b)
b.click(); app.processEvents()
check("pressed: the find's box is off the page, no handles, and Edit the find says to draw", RB.waiting(op) and not ring()
      and not op._grips and f.fix_w.isVisible() and f.fix_hint.text() == RB.DRAW, (ring(), op._grips, f.fix_hint.text()))
check("... no decision can be pressed until it is drawn", not f.fix_add.isEnabled() and not f.fix_btns["not"].isEnabled())

# ---- Esc brings the old box back; nothing is lost
f.keys["Escape"](); app.processEvents()
check("Esc: the old box is back, selected, nothing changed", not RB.waiting(op) and ring() and GR.box_of(op, op.items[i]) == was
      and f.cand.text() == "QZT" and f.middle.isVisible() and f.main.isEnabled(), (RB.waiting(op), f.cand.text()))

# ---- too small a box: still waiting
b.click(); app.processEvents()
op.dragged((was[0], was[1], was[0] + 3, was[1] + 3)); app.processEvents()
check("a box too small to read: it says so and still waits for a box", RB.waiting(op) and f.fix_hint.text() == RB.TOO_SMALL, f.fix_hint.text())

# ---- drawn again well off the old one: read, and kept with the find read as it was
new1 = (was[0] + 230, was[1] - 20, was[2] + 230, was[3] + 6)
n = len(CUTS)
op.dragged(new1); app.processEvents(); wait_read(f)
check("the new box is read into Edit the find, on the same card", op.bar is f and f.cand.text() == "QZT" and len(CUTS) == n + 1
      and tuple(GR.box_of(op, op.items[i])) == new1 and f.fix_add.isEnabled(), (f.cand.text(), GR.box_of(op, op.items[i])))
new2 = (was[0] + 235, was[1] - 22, was[2] + 240, was[3] + 8)
f.reread = None
op.dragged(new2); app.processEvents(); wait_read(f)
check("a second drag draws it again", op.bar is f and tuple(GR.box_of(op, op.items[i])) == new2, GR.box_of(op, op.items[i]))
before = {x["id"] for x in lines()}
f.fix_add.click(); app.processEvents()
check("Add with the letters as they were: QZT is on the list, in the new box only", s.results["QZT"].get("effort") == "In the list"
      and shown("QZT") == [tuple(int(round(c)) for c in new2)], shown("QZT"))
new = [x for x in lines() if x["id"] not in before]
check("... one right reading kept, cut from the new box", len(new) == 1 and new[0]["kind"] == "confirmed"
      and abs(crop_size(new[0])[0] - (new2[2] - new2[0] + 8)) <= 1, new)
op.go(PKEY); op.wait(); app.processEvents()
check("the page opened again: still the new box only", shown("QZT") == [tuple(int(round(c)) for c in new2)], shown("QZT"))
i, f = pick("QZT")
tile(f).click(); app.processEvents()
new3 = (was[0] + 5, was[1] + 1, was[2] + 9, was[3] + 4)
op.dragged(new3); app.processEvents(); wait_read(f)
f.fix_btns["skip"].click(); app.processEvents()
check("a box drawn before can be drawn again; Fix only keeps it", shown("QZT") == [tuple(int(round(c)) for c in new3)], shown("QZT"))
press_undo()
check("Undo: the box before it is back", shown("QZT") == [tuple(int(round(c)) for c in new2)], shown("QZT"))

# ---- the find set to other letters
READ["text"] = "HDQ-7"
i, f = pick("HDQ")
was = tuple(op.items[i]["box"])
tile(f).click(); app.processEvents()
nb = (was[0] - 6, was[1] - 4, was[2] + 40, was[3] + 6)
op.dragged(nb); app.processEvents(); wait_read(f)
f.fix_add.click(); app.processEvents()
check("read as HDQ-7: HDQ-7 is on the list in the new box, the old box gone", s.results["HDQ-7"].get("effort") == "In the list"
      and shown("HDQ-7") == [tuple(int(round(c)) for c in nb)] and not shown("HDQ"), (shown("HDQ-7"), shown("HDQ")))
press_undo()
check("Undo: HDQ in its old box, HDQ-7 gone", shown("HDQ") == [tuple(int(round(c)) for c in was)] and not shown("HDQ-7"),
      (shown("HDQ"), shown("HDQ-7")))

# ---- leaving it halfway: the find keeps its old box
i, f = pick("KVM")
was = shown("KVM")
tile(f).click(); app.processEvents()
pick("TWAS")
check("another find picked before a box is drawn: the old box stays", not RB.waiting(op) and shown("KVM") == was and ring(), shown("KVM"))

# ---- typed text with no boxes: greyed, saying why
key = next(op.list.item(k).data(0x0100) for k in range(op.list.count()) if "Grip_SOW" in str(op.list.item(k).data(0x0100)))
op.go(key); op.wait(); app.processEvents()
op.select([next(j for j, x in enumerate(op.items) if x["term"] == "QVRP")]); app.processEvents()
b = tile(op.bar)
check("plain text has no boxes: Redraw Box is greyed and says why", b is not None and not b.isEnabled() and RB.WHY_NOT in b.toolTip(),
      b and b.toolTip())

# ---- a large box around a smaller find of the same term: only the one drawn again moves
import acrfixbox as AFB
two = [{"term": "QZT", "box": (0, 0, 100, 100)}, {"term": "QZT", "box": (10, 10, 30, 20)}]
got = AFB.redrawn(two, {AFB.MOVED: {"p": [["QZT", [0, 0, 100, 100], [200, 0, 240, 20], 0]]}}, "p")
check("a large old box around a smaller find: the large one is the one that moves",
      [x["box"] for x in got] == [(200, 0, 240, 20), (10, 10, 30, 20)], got)

# ---- Graphify review of PR 143: one Undo takes back one move, though the same move was made before
class Ws(dict):
    def set(self, k, v):
        self[k] = v


a, b = ["QZT", [0, 0, 10, 10], [5, 0, 15, 10], 0], ["QZT", [5, 0, 15, 10], [0, 0, 10, 10], 0]
ws = Ws({AFB.MOVED: {"p": [a, b, list(a)]}})
AFB._drop(ws, AFB.MOVED, "p", a)
check("Undo takes back the last move only, though the first was the same", ws[AFB.MOVED]["p"] == [a, b], ws[AFB.MOVED])

# ---- ... and a find set to letters a reading already boxes: its old box goes, that reading takes the box drawn
READ["text"] = "KVM"
op.go(PKEY); op.wait(); app.processEvents()
kvm = shown("KVM")[0]
i, f = pick("TWAS")
was = shown("TWAS")
tile(f).click(); app.processEvents()
nb = (kvm[0] - 4, kvm[1] - 4, kvm[2] + 6, kvm[3] + 4)
op.dragged(nb); app.processEvents(); wait_read(f)
f.fix_add.click(); app.processEvents()
check("set to KVM where KVM is boxed already: one KVM box, the one drawn, and the old TWAS box gone",
      shown("KVM") == [tuple(nb)] and not shown("TWAS"), (shown("KVM"), nb, shown("TWAS")))
press_undo()
check("Undo: both as they were", shown("KVM") == [kvm] and shown("TWAS") == was, (shown("KVM"), shown("TWAS")))

# ---- ... and where that reading only touches the box drawn: a box of its own, and the old one still goes
i, f = pick("TWAS")
tile(f).click(); app.processEvents()
nb = (kvm[2] - 20, kvm[1], kvm[2] + 180, kvm[3])
op.dragged(nb); app.processEvents(); wait_read(f)
f.fix_add.click(); app.processEvents()
check("set to KVM just beside a KVM: both boxes, and the old TWAS box gone", shown("KVM") == [kvm, tuple(nb)] and not shown("TWAS"),
      (shown("KVM"), kvm, nb, shown("TWAS")))
press_undo()
check("Undo: both as they were, the box beside gone", shown("KVM") == [kvm] and shown("TWAS") == was, (shown("KVM"), shown("TWAS")))

print(f"{sum(checks)}/{len(checks)} passed")
hangguard.end(0 if all(checks) else 1)
