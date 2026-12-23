"""4.318.0 offscreen: the Decision Card's choices known at a glance. His words 2026-12-23 11:46 MT: "Still relies alone on
reading. I think some contrast for different tool categories or maybe more prominent button designs with the text"; his
card 11:51 MT: "B. Big four, then the rest". The four used most are large and solid in their kind's color; the rest are
smaller under their headings; Never a term is red. Fictional (the Kestrel set) and invented terms."""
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
from skqt import acrselbar as SB, acrmargin as MG, acrmove as MV, cardtiles as CT, cardicons as CI, quickbar as QB, decidecard as DD, cardmin as CM, cardrows as CR, notwhy as NW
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



top = lambda x: x.mapTo(b, QPoint(0, 0))  # noqa: E731
lum = D.contrast

# ---- 0. the colors, with no window
for theme, toks in (("light", D.LIGHT), ("dark", D.DARK)):
    check(f"{theme}: each big tile stands out from the card, 2 to 1 or more (the old tints were about 1.2)",
          all(lum(c, toks["surface"]) >= 2 for c in CT.SOLID.values()), {k: lum(c, toks["surface"]) for k, c in CT.SOLID.items()})
check("white words on every solid color are at least 4.5:1", all(lum(CT.ON_SOLID, c) >= 4.5 for c in CT.SOLID.values()))
check("Never a term is red, not the amber beside Add's orange", CT.KINDS["never"] == ("crit", "crit_soft"))

# ---- 1. a picture find
show(PKEY)
pi = open_finds()
b = pick(pi[0])
big = b.big_row.tiles
check("at its own size every choice shows with no scrolling", b.scroll.verticalScrollBar().maximum() == 0, (b.height(), b.scroll.verticalScrollBar().maximum()))
check("the big four, in order: Not in this effort, Not text, Ordinary word, Edit the find",
      big == [b.why["effort"], b.why["nottext"], b.why["ordinary"], b.b_fix], [x.words for x in big])
check("... on one line right under Add", len({top(x).y() for x in big}) == 1 and top(big[0]).y() > top(b.main).y()
      and top(big[0]).y() - top(b.main).y() - b.main.height() <= 14, [top(x).y() for x in big])
rest = b.here_row.tiles + b.never_row.tiles + b.change_row.tiles
check("... each about twice the size of any other choice, and above it",
      all(x.width() * x.height() >= 1.9 * max(y.width() * y.height() for y in rest) and top(x).y() < min(top(y).y() for y in rest)
          for x in big))
check("no choice is on the card twice or lost", len(set(map(id, big + rest))) == len(big + rest)
      and set(map(id, b.why.values())) | set(map(id, b.choices)) == set(map(id, big + rest)))
check("the rest say their whole choice on one line, beside the icon", all(x.look == CT.LINE and "\n" not in x.words for x in rest))
check("every word fits", all(x.fits() for x in b.findChildren(CT.Tile)), [x.words for x in b.findChildren(CT.Tile) if not x.fits()])
pic = b.grab().toImage(); dpr = pic.devicePixelRatio()


def face(x, at=(6, 6)):
    p = top(x) + QPoint(*at)
    return pic.pixelColor(int(p.x() * dpr), int(p.y() * dpr)).name()


b.scroll.verticalScrollBar().setValue(0); app.processEvents(); b.setGraphicsEffect(None); pic = b.grab().toImage()
got = [face(x) for x in big if x.isEnabled()]
check("drawn: slate, red, red, blue", got == [CT.SOLID[k].lower() for k in ("here", "never", "never", "change")], got)
check("a screen reader hears Not a term: this effort", b.why["effort"].accessibleName() == "Not a term: this effort")
check("Tab goes from Ordinary word to Edit the find", b.why["ordinary"].nextInFocusChain() is b.b_fix)
at = [(top(x).x(), top(x).y()) for x in big + rest]

# ---- 2. a typed find: nothing moves
show(next(k for k in (op.list.item(i).data(0x0100) for i in range(op.list.count())) if k and k.startswith("Kestrel_Technical_Volume") and "(section" in k))
ti = open_finds()
b = pick(ti[0])
big = b.big_row.tiles; rest = b.here_row.tiles + b.never_row.tiles + b.change_row.tiles
def cut():
    v = b.scroll.viewport(); x = b.change_row.tiles[-1]
    return x.mapTo(v, QPoint(0, 0)).y() + x.height() - v.height(), b.scroll.verticalScrollBar().maximum(), b.height(), MG.needed(b)


check("... its last row shows whole", cut()[0] <= 0, cut())
now = [(top(x).x(), top(x).y()) for x in big + rest][:len(at)]
check("a typed find: every choice in the same spot", now == at[:len(now)], [(x, y) for x, y in zip(at, now) if x != y])
check("... Not text greyed in its place, saying why", not big[1].isEnabled() and "picture" in big[1].toolTip())

# ---- 3. narrow, short, and Edit the find
MG.resize_to(op, (410, 420)); app.processEvents()
check("a short card scrolls: the big four still on one line", len({top(x).y() for x in big}) == 1, [top(x).y() for x in big])
check("... three small ones to a line", len({top(x).y() for x in b.here_row.tiles}) == 1)
MG.resize_to(op, (320, 600)); app.processEvents()
wide = b.scroll.viewport().width() + 12
check("a narrow card wraps them, none past its edge", all(top(x).x() + x.width() <= wide for x in big + rest))
MG.set_size(None); b = pick(ti[0])
b.b_fix.click(); app.processEvents()
check("Edit the find opens from the big row", b.fix_w.isVisibleTo(b))
DD.back(op, b); app.processEvents()

# ---- 4. several terms picked: no Edit the find, the other three stay
two = [i for i in ti if op.items[i]["term"] != op.items[ti[0]]["term"]][:1]
if two:
    op.select([ti[0], two[0]]); app.processEvents(); b = op.bar
    check("several terms picked: the big row without Edit the find", b.kind == "decide" and [x.words for x in b.big_row.tiles]
          == [NW.BIG[k] for k in ("effort", "nottext", "ordinary")], getattr(b, "kind", None))
term = op.items[ti[0]]["term"]
b = pick(ti[0]); b.why["effort"].click(); t0 = time.time()
while time.time() - t0 < 5 and (s.results[term].get("effort") or "") != "Not a term":
    app.processEvents(); time.sleep(0.02)
check("the big Not in this effort does what This effort did", s.results[term].get("effort") == "Not a term", s.results[term].get("effort"))

# ---- 5. with the find's label (4.317.0): the check on every look, and More on the Quick Bar mirrors the Big Four
def white(x, at):
    x.repaint(); im = x.grab().toImage(); r = im.devicePixelRatio()
    return im.pixelColor(int(at[0] * r), int(at[1] * r)).name()


b = pick(ti[1]); hears = b.why["effort"].accessibleName()
for x in (b.why["effort"], b.why["doc"]):
    x.set_now(True)
check("the label is heard too, the big one with its whole choice", b.why["effort"].accessibleName() == "Not a term: this effort, its label now",
      b.why["effort"].accessibleName())
got = [white(b.why["effort"], (b.why["effort"].width() - 16, 8)), white(b.why["effort"], (40, 3))]
check("a big tile's label: a white ring and a white disc on its solid color", got[1] == "#ffffff" and got[0] == "#ffffff", got)
d_ = b.why["doc"].grab().toImage(); r_ = d_.devicePixelRatio()
check("a small tile's label: the disc sits where its icon was, clear of its words",
      d_.pixelColor(int((CT.LINE_X + 2) * r_), int(13 * r_)).name() == CT.colors("here")[0].lower(), d_.pixelColor(int((CT.LINE_X + 2) * r_), int(13 * r_)).name())
if os.environ.get("SK_SHOT"):
    b.setGraphicsEffect(None); b.grab().save(os.environ["SK_SHOT"] + "-card.png")
for x in (b.why["effort"], b.why["doc"]):
    x.set_now(False)
check("... and off again", b.why["effort"].accessibleName() == hears)
import skqt.quickmore as QM
CM.set_hidden(op, True) if hasattr(CM, "set_hidden") else CM.minimize(op)
QM.set_open(True); pick(ti[1]); QB.place(op); app.processEvents()
f = op.bar
check("More on the Quick Bar has the Big Four first, as the card draws them",
      [(x.icon_key, x.look) for x in op.quick.panel.tiles][:4] == [(x.icon_key, x.look) for x in f.big_row.tiles]
      and len(op.quick.panel.tiles) == sum(len(r.tiles) for r in (f.big_row, f.here_row, f.never_row, f.change_row)),
      [(x.icon_key, x.look) for x in op.quick.panel.tiles])
check("... none past the bar's edge", all(x.mapTo(op.quick, QPoint(0, 0)).x() + x.width() <= op.quick.width() for x in op.quick.panel.tiles),
      (op.quick.width(), [x.mapTo(op.quick, QPoint(0, 0)).x() + x.width() for x in op.quick.panel.tiles]))
if os.environ.get("SK_SHOT"):
    op.quick.grab().save(os.environ["SK_SHOT"] + "-quick.png")
QM.set_open(False)
MG.set_size(None)
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if checks and all(checks) else 1)
