"""CS-A (4.282.0) offscreen: the acronym decision card built for speed (claude/stationkeeper-acronyms-direction.md, "The
decision card built for speed"; his cards CS-Q1 to CS-Q3 of 2026-12-21 17:25 to 17:26 MT). Rows per kind with icons and
colors; one size on every find, his size kept after a move; the term's line moves the card and the hand closes on press;
choices that do not apply greyed in place; Edit the find's tiles never cut off; the quick bar under a clicked find.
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
from skqt import acrselbar as SB, acrmargin as MG, acrmove as MV, cardtiles as CT, cardicons as CI, quickbar as QB, decidecard as DD, cardmin as CM, cardrows as CR
import acrmore as AM
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- 0. with no window: the tiles' words and colors
check("every icon the card uses is drawn in code", all(k in CI.DRAW for k in ("add", "review", "effort", "doc", "page", "inword",
      "misread", "nottext", "ordinary", "excl_effort", "excl_every", "excl_only", "edit", "pick", "plural", "form", "wrong")))
for theme, toks in (("light", D.LIGHT), ("dark", D.DARK)):
    worst = min(D.contrast(toks[fg], toks[bg]) for fg, bg in CT.KINDS.values())
    check(f"{theme}: each kind's words on its tint are at least 4.5:1", worst >= 4.5, worst)
    check(f"{theme}: a greyed tile's words are at least 4.5:1", D.contrast(toks["muted"], toks["surface2"]) >= 4.5,
          D.contrast(toks["muted"], toks["surface2"]))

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
text_key = next(k for k in keys if k and k.startswith("Kestrel_Technical_Volume") and "(section" in k)   # on the PC its first page is a picture with no finds
show(PKEY)
pi = open_finds()
check("a picture page with finds to decide", bool(pi), [(op.items[i].get("term"), MV._open_here(op, i)) for i in range(len(op.items))])
b = pick(pi[0])
check("the card opens 410 wide by default (4.296.0; 360 before)", b is not None and b.width() == 410 == MG.CARD_W, b.width() if b else None)
heads = [r.head for r in (b.here_row, b.never_row, b.change_row)]
check("layout A: a row per kind under its heading: Not a term here, Never a term, Change the term", heads ==
      ["Not a term here", "Never a term", "Change the term"], heads)
check("... each choice a tile with its icon; Add orange, Author review purple beside it", b.main.property("kind") == "primary"
      and isinstance(b.four["later"], CT.Tile) and b.four["later"].kind == "review"
      and abs(b.four["later"].geometry().center().y() - b.main.geometry().center().y()) <= 3)
check("... the rows' colors: slate, red (4.318.0; amber before), blue", [r.tiles[0].kind for r in (b.here_row, b.never_row, b.change_row)]
      == ["here", "never", "change"])
tiles = b.findChildren(CT.Tile)
check("every tile's short word fits it; its full name and what it does are its hover", tiles and all(x.fits()
      for x in tiles) and all(x.toolTip().startswith(x.text()) for x in tiles if x.isEnabled()),
      [x.words for x in tiles if not x.fits()])
check("... and there is room for two lines of the Windows type, 26 px (the first PC build's fault)", CT.TILE_H - CT.WORDS_Y - 2 >= 26
      and CT.ICON_Y + 18 <= CT.WORDS_Y, (CT.TILE_H, CT.WORDS_Y))
check("... no hover names a key that is not set (4.281.0)", not any("(key" in x.toolTip() or "(X)" in x.toolTip() for x in tiles))
for r in (b.here_row, b.never_row, b.change_row):
    ys = [x.mapTo(b, QPoint(0, 0)).y() for x in r.tiles]     # 4.318.0: three small ones to a line
    check(f"at the default width the {r.head} row has three to a line", all(ys[i] == ys[i // 3 * 3] for i in range(len(ys))), ys)
check("a picture find: Misread and Not text can be pressed", b.why["misread"].isEnabled() and b.why["nottext"].isEnabled())
h_pic, order_pic = b.height(), [x.text() for x in b.never_row.tiles]
y_edit_pic = b.b_fix.mapTo(b, QPoint(0, 0)).y()

# ---- 1. one size and one place for every choice, a picture find or a typed one
show(text_key)
ti = open_finds()
b = pick(ti[0])
check("a typed find: the same height as the picture find's card (design item 1)", b.height() == h_pic, (b.height(), h_pic))
check("... Misread and Not text greyed in their place, saying why, never removed", [x.text() for x in b.never_row.tiles] == order_pic
      and not b.why["misread"].isEnabled() and not b.why["nottext"].isEnabled() and "picture" in b.why["nottext"].toolTip())
check("... Edit the find in the same spot on the card", b.b_fix.mapTo(b, QPoint(0, 0)).y() == y_edit_pic,
      (b.b_fix.mapTo(b, QPoint(0, 0)).y(), y_edit_pic))
check("... the meanings box is one height on every card", b.mean_scroll is not None and b.mean_scroll.height() == CR.MEANS_H)
if len(ti) > 1:
    b2 = pick(ti[1])
    check("the next find's card: the same size", b2.height() == h_pic and b2.width() == 410, (b2.height(), b2.width()))

# ---- 2. his size is the size, kept after a move (his words 2026-12-21 17:21 MT: "it didn't stay resized. It expanded again")
b = pick(ti[0])
MG.resize_to(op, (340, 420)); app.processEvents()
check("resized smaller: the card is that size", (b.width(), b.height()) == (340, 420), (b.width(), b.height()))
mouse(b.grip, QEvent.MouseButtonPress, QPoint(40, 8), Qt.LeftButton)
check("the hand closes as the mouse goes down on the term's line (design item 2)", b.grip.cursor().shape() == Qt.ClosedHandCursor,
      b.grip.cursor().shape())
start = b.pos()
mouse(b.grip, QEvent.MouseMove, QPoint(10, 30), Qt.LeftButton)
mouse(b.grip, QEvent.MouseButtonRelease, QPoint(10, 30), Qt.NoButton)
check("... the term's line moves the card", b.pos() != start and MG.free_at() is not None, (start, b.pos()))
check("... the hand opens again on release", b.grip.cursor().shape() == Qt.OpenHandCursor)
check("... and the card keeps his size after the move", (b.width(), b.height()) == (340, 420), (b.width(), b.height()))
b = pick(ti[0])
check("... and on the next card too", (b.width(), b.height()) == (340, 420), (b.width(), b.height()))
MG.set_size(None); MG.pin(op); app.processEvents()

# ---- 3. Edit the find at the default width: nothing cut off (design item 4)
b = pick(ti[0])
DD.open_fix(op, b); app.processEvents()
right = max(x.mapTo(b, x.rect().topRight()).x() for x in b.fix_w.findChildren(QPushButton) if x.isVisibleTo(b))
check("Edit the find: every button inside the card at the default width", right < b.width() - 4, (right, b.width()))
check("... its exclusion tiles greyed in place until a term is typed", all(not x.isEnabled() and x.isVisibleTo(b)
      for x in b.fix_excl.values()))
check("... no quick bar while Edit the find is open (call d)", op.quick is None or not op.quick.isVisible())
b.cand.setText(b.terms[0] + "Q"); app.processEvents()
check("... typed: Ordinary word and Exclusion list: every effort can be pressed", b.fix_excl["ordinary"].isEnabled()
      and b.fix_excl["every"].isEnabled())
b.keys["Escape"](); app.processEvents()

# ---- 4. the quick bar under a clicked find (design item 5)
b = pick(ti[0])
CM.minimize(op); app.processEvents()                       # 4.296.0: the bar and the card, never both
q = op.quick
check("a clicked find: four icon buttons right under it", q is not None and q.isVisible() and len(q.btns) == 4)
r = op.sel_rect().translated(op.text.viewport().geometry().topLeft())
check("... under the find (or above it), never over it", q.geometry().top() >= r.bottom() or q.geometry().bottom() <= r.top(),
      (q.geometry(), r))
check("... a typed find: the third is Ordinary word", q.third == "ordinary")
t = b.terms[0]
s.results[t]["definitions"] = ["Kestrel One", "Kestrel Two"]; QB.place(op)
check("two or more meanings known: quick Add waits and reads Pick meaning (CS-Q3; it opens the card, qt_cardmin42960)", q.btns["add"].text()
      == QB.PICK and QB.ADD_WAIT in q.btns["add"].toolTip(), q.btns["add"].toolTip())
s.results[t]["definitions"] = []; QB.place(op)
check("... one or none known: quick Add can be pressed", q.btns["add"].isEnabled(), q.btns["add"].toolTip())
q.btns["edit"].click(); app.processEvents()
check("quick Edit the find opens it on the card", b.fix_w.isVisibleTo(b) and not q.isVisible())
b.keys["Escape"](); app.processEvents()
check("... back: the quick bar again", q.isVisible())
q.btns["not"].click(); t0 = time.time()
while time.time() - t0 < 5 and (s.results.get(t) or {}).get("status") != "Not a term":
    app.processEvents(); time.sleep(0.02)
check("quick Not a term: this effort decides the find as the card's This effort does", (s.results.get(t) or {}).get("status")
      == "Not a term" or t in (getattr(s.effort, "rows", {}) or {}), (s.results.get(t) or {}).get("status"))
op.select([]); app.processEvents()
check("no find picked: no quick bar", op.quick is None or not op.quick.isVisible())
show(PKEY)
pi = open_finds()
if pi:
    pick(pi[0])
    check("a picture find: the quick bar's third is Not text", op.quick is not None and op.quick.third == "nottext")
    op.select(pi[:2] if len(pi) > 1 else pi); app.processEvents()
    if len(pi) > 1:
        check("several finds picked: no quick bar (call d)", op.quick is None or not op.quick.isVisible())
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
