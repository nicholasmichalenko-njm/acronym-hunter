"""RB-A (open item 220): a find's box on a picture resized with its handles, read again into Edit the find, and the training
line cut from the new box (his words 2026-12-21 16:35 MT: "Could the selection and correction be solved by being able to
resize the box for found items then correct? It might make the training more accurate"; his cards 16:42 to 16:44 MT:
"Pictures only", "Read it again, then let me correct", "Both fixes and right re-reads"). Fictional (the Kestrel set); the
picture reader is a stand-in."""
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
from skqt import decidecard as DD, findgrip as GR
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


# ---- handles: only on the one selected find on a picture, with its card open
i, f = pick("QZT")
check("one find selected on a picture: eight handles on its box", f is not None and len([g for g in op._grips if hasattr(g, "grip")]) == 8,
      len(getattr(op, "_grips", [])))
check("the handle under the bottom-right corner is found; the middle of the find is no handle",
      GR.handle_at(op, at("br")) == "br" and GR.handle_at(op, op.view.mapFromScene(QPointF(*mid()))) is None)
op.select([i, next(j for j, x in enumerate(op.items) if x["term"] == "HDQ")]); app.processEvents()
check("two finds selected: no handles (call a)", not [g for g in op._grips if hasattr(g, "grip")])

# ---- Esc while dragging puts the box back (call c)
i, f = pick("QZT")
was = tuple(op.items[i]["box"])
drag("r", 60, 0, esc=True)
check("Esc while dragging: the box is as it was, nothing read", not getattr(f, "resized", None) and tuple(GR.box_of(op, op.items[i])) == was
      and not f.fix_w.isVisible(), (getattr(f, "resized", None), f.fix_w.isVisible()))

# ---- too small a box is not read (call b)
n = len(CUTS)
drag("tl", int(op.view.mapFromScene(QPointF(was[2], was[3])).x() - at("tl").x()) - 1,
     int(op.view.mapFromScene(QPointF(was[2], was[3])).y() - at("tl").y()) - 1)
check("a box dragged smaller than 6 pixels is not read; the card says to make it larger",
      not getattr(f, "resized", None) and len(CUTS) == n, (getattr(f, "resized", None), len(CUTS) - n))

# ---- a real resize: read again into Edit the find; re-read kept as is = a right reading from the new box
READ["text"] = "QZT-9"
drag("r", 40, 0)
wait_read(f)
r = getattr(f, "resized", None)
check("letting go reads the new box and opens Edit the find with what it read",
      r is not None and f.fix_w.isVisible() and f.cand.text() == "QZT-9" and f.reread == "QZT-9", (r, f.cand.text()))
nb = r[1] if r else was
check("the resized box is wider to the right and is the box drawn", nb[2] > was[2] + 10 and nb[0] == was[0]
      and tuple(GR.box_of(op, op.items[i])) == tuple(nb), (was, nb))
check("only the new box was read (its cut-out is the new box plus 4 pixels)",
      CUTS and abs(CUTS[-1][0] - (int(round(nb[2])) - int(round(nb[0])) + 8)) <= 2, (CUTS[-1:], nb))
before = {x["id"] for x in lines()}
f.fix_add.click(); app.processEvents()
new = [x for x in lines() if x["id"] not in before]
check("Add with the re-read kept as it is: one right-reading line, QZT-9, cut from the resized box",
      len(new) == 1 and new[0]["kind"] == "confirmed" and new[0]["right"] == "QZT-9"
      and abs(crop_size(new[0])[0] - CUTS[-1][0]) <= 1, new)
check("... QZT-9 is on the effort list and keeps the resized box on the page",
      (s.results.get("QZT-9") or {}).get("effort") == "In the list"
      and any(r_["term"] == "QZT-9" and abs(r_["box"][2] - nb[2]) < 1 for r_ in AG.drawn(s.ws, PKEY)), AG.drawn(s.ws, PKEY))
op.undo_last(); app.processEvents()
check("Undo takes back the line, the find and the box",
      not [x for x in lines() if x["id"] not in before] and not [r_ for r_ in AG.drawn(s.ws, PKEY) if r_["term"] == "QZT-9"]
      and (s.results.get("QZT-9") or {}).get("effort") != "In the list", (lines(), AG.drawn(s.ws, PKEY)))

# ---- letters changed after the re-read: a fix line (what was read -> what it should be) from the resized box
READ["text"] = "TWAS"
i, f = pick("TWAS")
was = tuple(op.items[i]["box"])
drag("l", -12, 0)
wait_read(f)
check("TWAS box resized and read again", f.cand.text() == "TWAS" and getattr(f, "resized", None), f.cand.text())
f.cand.setText("TWAs"); app.processEvents()
before = {x["id"] for x in lines()}
cut = CUTS[-1]
f.fix_add.click(); app.processEvents()
new = [x for x in lines() if x["id"] not in before]
check("letters changed: one fix line, TWAS read as TWAs, cut from the resized box (not the box first read)",
      len(new) == 1 and new[0]["kind"] == "misread" and (new[0]["read"], new[0]["right"]) == ("TWAS", "TWAs")
      and abs(crop_size(new[0])[0] - cut[0]) <= 1 and crop_size(new[0])[0] > (was[2] - was[0]) + 8 + 6, (new, cut, was))
op.select([]); app.processEvents()

# ---- nothing read in the new box: the old reading stays and the card says so (call d)
READ["text"] = ""
i, f = pick("HDQ")
drag("r", 20, 0)
wait_read(f)
check("nothing read: Edit the find keeps HDQ and says Nothing read in that box",
      f.cand.text() == "HDQ" and f.fix_hint.text() == GR.NOTHING and f.reread == "", (f.cand.text(), f.fix_hint.text()))

# ---- Back drops the resize
f.keys["Escape"](); app.processEvents()
check("Back (Esc) on Edit the find: the box is as it was read again", not getattr(f, "resized", None)
      and tuple(GR.box_of(op, op.items[i])) == tuple(op.items[i]["box"]), getattr(f, "resized", None))

# ---- a drag that starts off the handles does what it did before (call e)
op.select([]); app.processEvents()
i, f = pick("KVM")
p = op.view.mapFromScene(QPointF(30, 330))
check("a press away from the handles is not taken by them", GR.handle_at(op, p) is None)

# ---- typed text: no handles (Pictures only)
key = next(op.list.item(k).data(0x0100) for k in range(op.list.count()) if "Grip_SOW" in str(op.list.item(k).data(0x0100)))
op.go(key); op.wait(); app.processEvents()
j = next(j for j, x in enumerate(op.items) if x["term"] == "QVRP")
op.select([j]); app.processEvents()
check("typed text: a find's card has no handles", GR.card(op) is None and not [g for g in getattr(op, "_grips", []) if hasattr(g, "grip")])

print(f"{sum(checks)}/{len(checks)} passed")
hangguard.end(0 if all(checks) else 1)
