"""CC-A (4.293.0; claude/stationkeeper-acronyms-direction.md, "The Decision Card never hides the find you are on"), offscreen.
His words, 2026-12-21 19:54 MT: "the card sometimes blocks the next candidate in review"; his cards 20:18 MT: "The page
slides, the card stays" and "Yes, pick the clearest spot".

Every find of a Word file served with the Decision Card at the right, the middle and the left, in two window sizes: none is
under the card, the card does not move, and a find already clear does not move the page. The page has room to slide while
the card is off its margin and returns when the card is pinned or closed. The picture (Keep my zoom and place too), the
text view, and the Quick Bar's clearest spot. Word is stood in for by a PDF written here. Fictional (Kestrel) content only."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_MOTION"] = "0"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, office_pdf as OP, wordplace as WP, acrpages as AG, acrmore as AM
OP.available = lambda: True
A.scan_readings = lambda b: []
from PySide6.QtCore import QPointF, QRect, QRectF
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrmargin as MG, acrmove as MV, acrpageview as PV, acrviewkeep as VK, acrwordview as WV, cardmin as CM, foundview as FV, quickbar as QB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- 1. the geometry alone: the shortest slide
try:
    from skqt import cardclear as CC
except ImportError:
    CC = None
check("skqt.cardclear is there", CC is not None)
if CC is not None:
    V, FREE, NONE = QRectF(0, 0, 1000, 700), (-900, 900), (0, 0)
    CARD = QRectF(600, 0, 360, 700)

    def after(find, got):
        return find.translated(-got[0], -got[1])
    f = QRectF(100, 100, 60, 20)
    check("a find clear of the card: no slide", CC.best(f, V, CARD, FREE, FREE) is None)
    f = QRectF(700, 100, 60, 20)
    got = CC.best(f, V, CARD, FREE, FREE)
    check("under a tall card: it slides sideways only, out past the card's near side", got is not None and got[1] == 0
          and got[0] > 0 and after(f, got).right() <= CARD.left() - CC.GAP + 1, got)
    check("... by the shortest move", abs(after(f, got).right() - (CARD.left() - CC.GAP)) <= 1, got)
    low = QRectF(300, 200, 360, 200)
    f = QRectF(400, 380, 60, 20)
    got = CC.best(f, V, low, FREE, FREE)
    check("under a short card's foot: it slides down, not sideways", got is not None and got[0] == 0 and got[1] < 0, got)
    check("closer than the gap counts as under it", CC.best(QRectF(535, 100, 60, 20), V, CARD, FREE, FREE) is not None)
    f = QRectF(700, 100, 60, 20)
    got = CC.best(f, V, QRectF(0, 0, 1000, 500), NONE, FREE)
    check("a card as wide as the view: the find goes to the card's nearest edge", got is not None and got[0] == 0
          and after(f, got).top() >= 500, got)
    check("no room to slide at all: nothing moves", CC.best(f, V, CARD, NONE, NONE) is None)


# ---- the effort, the Word file and its page copy
def pdf(path, pages):
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines in pages:
        esc = [x.encode("latin-1", "replace").decode("latin-1").replace("\\", " ").replace("(", "\\(").replace(")", "\\)") for x in lines]
        body = "BT /F1 11 Tf 72 740 Td 14 TL " + " ".join(f"({x}) Tj T*" for x in esc) + " ET"
        objs.append(f"<< /Length {len(body.encode('latin-1'))} >>\nstream\n{body}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objs)} 0 R "
                    "/Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(len(objs))
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    open(path, "wb").write(out)


def wrap(text, most=88):
    out, line = [], ""
    for w_ in text.split():
        if line and len(line) + 1 + len(w_) > most:
            out.append(line); line = w_
        else:
            line = f"{line} {w_}".strip()
    return out + ([line] if line else [])


def word(paths, folder, **_k):
    """Stands in for Word: the file's paragraphs on pages (sections 2 and 3 start pages)."""
    out = {}
    for p in paths:
        pages, cur = [], []
        for q in WP.paragraphs(p):
            if q["n"] in (10, 29) and cur:
                pages.append(cur); cur = []
            cur += wrap(q["text"]) + [""]
        pages.append(cur)
        os.makedirs(folder, exist_ok=True)
        c = OP.copy_path(p, folder); pdf(c, pages); out[p] = c
    return out


OP.make_many = word
WV.TEST_WORD = True                       # this check's own Word stands in (4.288.0)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
DOC = os.path.join(tmp, "Kestrel_Technical_Volume.docx")
shutil.copy(os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx"), DOC)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1920, 1040); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.004)


def gliding():
    return any(getattr(v, "glide", None) is not None and v.glide.state() == v.glide.State.Running for v in (op.doc_view, op.pic_view, op.text))


def settle(secs=15):
    t = time.time(); pump(5)
    while time.time() - t < secs and (op.state == "reading" or gliding() or [x for x in FV._ALIVE if x.isRunning()]):
        pump(5)
    pump(5)


w.open_effort("Kestrel"); w.go("acronyms"); pump()
ap = w.acronym_page
ap.scan([DOC])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.02)
s, op = ap.session, ap.onpage
keys = [p["key"] for p in op.pages()]
P1 = next(k for k in keys if "para 2-9" in k)
op.go(P1); settle()
MV._first(op, False, stay=True); settle(20)
if op.state != "pages":
    op.go(P1); settle(20)
check("the Word file shows on its pages", op.state == "pages", (op.state, op.where.text()))
WORD_PLACES = [k for k in keys if WP.SPAN.search(k) and op.wp["lay"]["finds"].get(k)]
v = op.doc_view


def box_view(i):
    """The find's box in the host view's coordinates (as the card's geometry is)."""
    host = MG.host(op)
    if op.state == "text":
        c = op.text.textCursor(); a, b = op.items[i]["span"]
        c.setPosition(a); r = op.text.cursorRect(c); c.setPosition(b); r = r.united(op.text.cursorRect(c))
    else:
        b = op.items[i]["box"]
        r = op.view.mapFromScene(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1])).boundingRect()
    return r.translated(host.viewport().geometry().topLeft())


def put(where):
    """The card put at the right, the middle or the left of the Preview (as a drag puts it)."""
    h_ = MG.host(op)
    x = {"right": h_.width() - op.bar.width() - 10, "middle": (h_.width() - op.bar.width()) // 2, "left": 10}[where]
    MG.move_to(op, (x, 20)); pump()


def serve_all(limit=60):
    """Serve every find of the file in turn: (served, under the card, out of view, card moved, moved though clear)."""
    n, under, out, moved, needless = 0, [], [], [], []
    for k in WORD_PLACES:
        if op.key != k:
            op.go(k); settle()
        if op.state != "pages":
            continue
        for i in range(len(op.items)):
            if not op.visible(i) or n >= limit:
                continue
            at = op.bar.geometry() if op.bar is not None else None
            r0, view0 = box_view(i), MG.host(op).viewport().geometry()
            was = (v.horizontalScrollBar().value(), v.verticalScrollBar().value())
            MV.serve(op, i); pump(1)
            r, g = box_view(i), op.bar.geometry()
            term = op.items[i]["term"]
            n += 1
            if g.intersects(r):
                under.append((term, r, g))
            if not MG.host(op).viewport().geometry().contains(r):
                out.append((term, r))
            if at is not None and g.topLeft() != at.topLeft():
                moved.append((term, at, g))
            clear0 = view0.adjusted(24, 24, -24, -24).contains(r0) and not g.adjusted(-30, -30, 30, 30).intersects(r0)
            if clear0 and was != (v.horizontalScrollBar().value(), v.verticalScrollBar().value()):
                needless.append(term)
    return n, under, out, moved, needless


for size in ((1920, 1040), (1536, 824)):
    w.resize(*size); pump(); settle()
    for where in ("right", "middle", "left"):
        op.go(P1); settle(); MV._first(op, False, stay=True); settle()
        put(where)
        n, under, out, moved, needless = serve_all()
        tag = f"{size[0]} by {size[1]}, card at the {where}"
        check(f"{tag}: every find served is clear of the card", n > 15 and not under, (n, len(under), under[:2]))
        check(f"{tag}: ... and inside the view", not out, out[:3])
        check(f"{tag}: ... the card never moved", not moved, moved[:2])
        check(f"{tag}: ... a find already clear did not move the page", not needless, needless[:5])

# ---- 3. room to slide while the card is off its margin; the usual place when it is pinned or closed
w.resize(1920, 1040); pump()
op.go(P1); settle(); MV._first(op, False, stay=True); settle()
put("right")
hb = v.horizontalScrollBar()
room = hb.maximum() - hb.minimum()
check("off its margin: the page can scroll past its edges by the card's width each side", room >= 2 * op.bar.width(), room)


def mid():
    return v.mapToScene(v.viewport().rect().center()).x()


def slid():
    """Serve finds until the page has slid sideways; the page's middle before and after."""
    home = mid()
    for i in range(len(op.items)):
        if op.visible(i):
            MV.serve(op, i); pump(1)
            if abs(mid() - home) > 20:
                return home, mid()
    return home, home


home, off = slid()
check("a find under the card slid the page sideways", abs(off - home) > 20, (home, off))
i = op.sel[0]
MG.move_to(op, (box_view(i).left() - 20, 0)); pump()
at = (hb.value(), v.verticalScrollBar().value())
check("the card dragged onto the find: the page does not run from it (call a)", at == (hb.value(), v.verticalScrollBar().value())
      and op.bar.geometry().intersects(box_view(i)), (op.bar.geometry(), box_view(i)))
b = op.items[i]["box"]
op.sel = []
op.clicked(QPointF((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); pump()
check("a click on a find partly under the card slides it clear (call b)", not op.bar.geometry().intersects(box_view(op.sel[0])),
      (op.bar.geometry(), box_view(op.sel[0])))
i = op.sel[0]
MG.move_to(op, (box_view(i).right() + 4, 0)); pump()
at = (hb.value(), v.verticalScrollBar().value())
b = op.items[i]["box"]
op.sel = []
op.clicked(QPointF((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); pump()
check("a click on a find beside the card, not under it, never moves the page (call b)", at == (hb.value(), v.verticalScrollBar().value())
      and not op.bar.geometry().intersects(box_view(i)), (at, hb.value(), op.bar.geometry(), box_view(i)))
put("right"); home2, off = slid()
home = op._home["home"][0]                                # 4.296.0: the wider card can have slid the page before the first count
op.select([]); pump(); settle()
check("the card closed: the page is back at its usual place", op.bar is None and abs(mid() - home) < 6, (home, mid()))
check("... with no more room than before", hb.maximum() - hb.minimum() < 200, hb.maximum() - hb.minimum())
MV._first(op, False, stay=True); settle(); put("right"); slid()
MG.pin(op); pump(); settle()
page_mid = v.scene_.sceneRect().center().x()
check("pinned: the page fills its place beside the card again", MG.free_at() is None and abs(mid() - page_mid) < 0.05 * v.scene_.sceneRect().width(),
      (mid(), page_mid))
was = []
for i in range(min(12, len(op.items))):
    if op.visible(i):
        MV.serve(op, i); pump(1); was.append(hb.value())
check("... and pinned, it never slides sideways", len(set(was)) == 1, set(was))

# ---- a click in the Term List: the term's first find in view and clear of the card
put("right"); op.go(P1); settle(); MV._first(op, False, stay=True); settle()
bad, names = [], []
for k in WORD_PLACES:
    names += [x["term"] for x in op.wp["lay"]["finds"][k] if x.get("boxes") and AG.state_of(s.results.get(x["term"]) or {}) == "decide"]
for t in list(dict.fromkeys(names))[:16]:
    op.show_term(t); settle()
    if op.state != "pages" or not op.sel:
        continue
    r = box_view(op.sel[0])
    if op.bar.geometry().intersects(r) or not MG.host(op).viewport().geometry().contains(r):
        bad.append((t, r))
check("a term clicked in the Term List: its first find is in view and clear of the card", len(names) > 5 and not bad, bad[:3])

# ---- motion: the page glides, and a decision made while it glides ends clear
os.environ["SK_MOTION"] = "1"
put("right"); op.go(P1); settle(); MV._first(op, False, stay=True); settle()
seen = []
hb.valueChanged.connect(lambda x: seen.append(x))
hit = None
for i in range(len(op.items)):
    if op.visible(i) and op.bar is not None and op.bar.geometry().intersects(box_view(i)):
        hit = i; MV.serve(op, i); break
settle()
check("with motion on the page glides there in small steps", hit is not None and len(set(seen)) > 3, (hit, len(set(seen))))
check("... and ends clear of the card", hit is not None and not op.bar.geometry().intersects(box_view(hit)))
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QWheelEvent
from skqt import acrdocview as DV
DV.glide_at(v, hb.value() + 300, 0)
running = gliding()
app.sendEvent(v.viewport(), QWheelEvent(QPointF(50, 50), QPointF(50, 50), QPoint(0, 0), QPoint(0, -120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
check("his wheel ends a glide: the page is his to move", running and not gliding())
for _ in range(20):
    DV.glide_at(v, hb.value(), 0)
from PySide6.QtCore import QCoreApplication, QEvent
QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
from PySide6.QtCore import QVariantAnimation
check("glides taken over by the next one do not pile up", len(v.findChildren(QVariantAnimation)) <= 3, len(v.findChildren(QVariantAnimation)))
settle()
vis = [i for i in range(len(op.items)) if op.visible(i)]
MV.serve(op, vis[0]); pump(3); MV.serve(op, vis[-1]); settle()
check("the next find picked while it still glides ends clear too", not op.bar.geometry().intersects(box_view(op.sel[0]))
      and MG.host(op).viewport().geometry().contains(box_view(op.sel[0])), (op.bar.geometry(), box_view(op.sel[0])))
os.environ["SK_MOTION"] = "0"

# ---- 4. a picture, and Keep my zoom and place
PIC = "Kestrel_Technical_Volume.docx (Body, image 'Picture 1' image1.png)"
img = QImage(1240, 1600, QImage.Format_RGB888); img.fill(0xFFFFFF)
TERMS = ["QTZ", "VXL", "PQRA", "ZKLM", "WQX", "JVB"]
spots = [(60, 80), (1080, 80), (560, 500), (1080, 900), (60, 1400), (1080, 1480)]
lines = [((x, y, x + 100, y + 34), t, 0.95) for t, (x, y) in zip(TERMS, spots)]
for t in TERMS:
    AM.add_manual(s, t, "Acronym", "", document=PIC, to=("results",))
ap.fill()
PV._PICS[PIC] = (img, lines, [], "")
for keep in (False, True):
    VK.set_keep(op, keep)
    op.go(PIC); settle()
    if op.bar is None:
        op.select([0]); pump()
    word_ = "Keep my zoom and place on" if keep else "a picture"
    check(f"{word_}: the picture view, its finds boxed", op.state == "picture" and len(op.items) == len(TERMS), (op.state, len(op.items)))
    for where in ("right", "middle", "left"):
        put(where)
        z, bad, off_ = op.view.transform().m11(), [], []
        for i in range(len(op.items)):
            in_view = MG.host(op).viewport().geometry().contains(box_view(i))
            MV.serve(op, i); pump(1)
            if op.bar.geometry().intersects(box_view(i)):
                bad.append((op.items[i]["term"], box_view(i), op.bar.geometry()))
            if (not keep or in_view) and not MG.host(op).viewport().geometry().contains(box_view(i)):
                off_.append(op.items[i]["term"])
        check(f"{word_}, card at the {where}: every find is clear of the card", not bad, bad[:2])
        check(f"{word_}, card at the {where}: ... and in view", not off_, off_)
        check(f"{word_}, card at the {where}: ... the zoom never changes", abs(op.view.transform().m11() - z) < 1e-6)
VK.set_keep(op, False)

# ---- 5. the text view: lines wrap beside a card against a side; else the find goes above or below it
MG.pin(op); pump()
op.go(P1); settle(); op.wp["as_text"].add(DOC); op.go(P1); settle()
MV._first(op, False, stay=True); pump()
check("the passage shows as text", op.state == "text", op.state)
vis = [i for i in range(len(op.items)) if op.visible(i)]
for where in ("right", "left"):
    put(where)
    g, vp = op.bar.geometry(), op.text.viewport().geometry()
    check(f"text, card at the {where}: the lines wrap beside it", not g.intersects(vp) and vp.width() > 300, (g, vp))
    bad = []
    for i in vis:
        MV.serve(op, i); pump(1)
        if op.bar.geometry().intersects(box_view(i)):
            bad.append(op.items[i]["term"])
    check(f"text, card at the {where}: no find under it", not bad, bad)
MG.set_size((360, 220)); MG.resize_to(op, (360, 220))
put("middle")
check("text, a card in the middle: the lines keep the whole width", op.text.viewportMargins().left() == 0
      and op.text.viewportMargins().right() == 0, op.text.viewportMargins())
real = op.text.height
op.text.setMaximumHeight(420); pump()
bad, room_ = [], op.text.verticalScrollBar()
for i in vis:
    MV.serve(op, i); pump(1)
    r = box_view(i)
    if op.bar.geometry().intersects(r) and room_.minimum() < room_.value() < room_.maximum():
        bad.append((op.items[i]["term"], r))
check("text, a short card in the middle: a find goes above or below it where there is room", not bad, bad[:3])
op.text.setMaximumHeight(16777215)
MG.set_size(None); MG.pin(op); op.wp["as_text"].discard(DOC); pump()
check("text, pinned again: today's right margin only", op.text.viewportMargins().left() == 0
      and op.text.viewportMargins().right() == MG.margin(), op.text.viewportMargins())

# ---- 6. the Quick Bar picks the clearest spot
op.go(P1); settle(); MV._first(op, False, stay=True); settle()


def todo_rects(skip):
    out = []
    for j in range(len(op.items)):
        if j != skip and op.visible(j) and op.kind(op.items[j]) in ("decide", "doubt"):
            out.append(box_view(j))
    return out


CM.minimize(op); pump()                                    # 4.296.0: the bar shows only with the card minimized
for where in ("minimized",):
    own, over, before, card, shown = [], 0, 0, [], 0
    for i in range(len(op.items)):
        if not op.visible(i):
            continue
        MV.serve(op, i); pump(1)
        q = op.quick
        if q is None or not q.isVisible():
            continue
        shown += 1
        g = q.geometry()
        if g.intersects(box_view(i)):
            own.append(op.items[i]["term"])
        if op.bar.isVisible():
            card.append(op.items[i]["term"])
        over += sum(g.intersects(r) for r in todo_rects(i))
        b0, vp = box_view(i), MG.host(op).viewport().geometry()       # where it always went before: under the find, else above
        y = b0.bottom() + QB.GAP
        old = QRect(max(vp.left() + 2, min(b0.left(), vp.right() - g.width() - 2)), y if y + g.height() <= vp.bottom()
                    else b0.top() - QB.GAP - g.height(), g.width(), g.height())
        before += sum(old.intersects(r) for r in todo_rects(i))
    tag = f"Quick Bar, card {where}"
    check(f"{tag}: shown, never over its own find", shown > 5 and not own, (shown, own))
    check(f"{tag}: never with the Decision Card", not card, card)
    check(f"{tag}: covers fewer finds to decide than under-only did, on a crowded page", over < before, (over, before, shown))
CM.expand(op); MG.pin(op); pump()
# a new scan leaves fewer finds than the card's selection: the card's late move (the list dragged, the window resized) waits
MV.serve(op, len(op.items) - 1); pump()
kept, at = op.items, op.bar.geometry()
op.items = []
try:
    op.margin_follow.again(); err = None
except IndexError as e:
    err = e
check("a new scan emptied the page's finds: the card's late move raises nothing and moves nothing", err is None
      and op.bar.geometry() == at, repr(err))
op.items = kept
op.margin_follow.again(); pump()
check("... and with its find back it is placed again", op.bar.isVisible())
if CC is not None and hasattr(QB, "pick"):
    F, VP, SZ = QRect(300, 300, 60, 20), QRect(0, 0, 1000, 700), (330, 38)
    under = QB.pick(F, SZ, VP, [], None)
    check("nothing near: under the find, as before", under == (300, F.bottom() + QB.GAP), under)
    up = QB.pick(F, SZ, VP, [QRect(320, 330, 50, 20)], None)
    check("a find below: above", up[1] == F.top() - QB.GAP - SZ[1], up)
    side = QB.pick(F, SZ, VP, [QRect(320, 330, 50, 20), QRect(320, 260, 50, 20)], None)
    check("finds above and below: beside", QRect(*side, *SZ).top() < F.bottom() and side[0] > F.right(), side)
    full = QB.pick(F, SZ, VP, [QRect(0, 320, 1000, 60), QRect(0, 240, 1000, 55), QRect(400, 300, 40, 12), QRect(200, 300, 40, 12),
                               QRect(320, 330, 20, 20)], None)   # one box above, two under, one each side
    check("nowhere clear: the spot that covers the fewest", sum(QRect(*full, *SZ).intersects(o) for o in (
          QRect(0, 320, 1000, 60), QRect(0, 240, 1000, 55), QRect(400, 300, 40, 12), QRect(200, 300, 40, 12), QRect(320, 330, 20, 20))) == 1, full)
    byc = QB.pick(F, SZ, VP, [], QRect(400, 0, 360, 700))
    check("the Decision Card beside the find: along the line, off the card", not QRect(*byc, *SZ).intersects(QRect(400, 0, 360, 700)), byc)
else:
    check("quickbar.pick is there", False)
print(f"QT CARDCLEAR 42930 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
import hangguard
hangguard.end(0 if all(checks) else 1)
