"""4.300.0 (WP-B of claude/stationkeeper-acronyms-direction.md, "Word files on Decide in their own look", call (a); open
item 227; his words 2026-12-22 17:40 MT: "I def want PDF scrolling like word especially for acronyms and first use"),
offscreen, on a fictional effort.

A PDF on Decide shows every page in the one scrolling view Word files have: the finds are the same as before (the page's
typed text, else the scan's readings), boxed on their own page; the pages coming into view get their boxes; a decision
that moves to the next page glides there; Back, Go to page and the list beside the page work as on a Word file. What a
page of a PDF could do as a picture it still does: the training crop, the resized box, Read this area again, a term added
from a box. The customer's file is never held open. A picture file stays one picture. Fictional (Kestrel) content only."""
import collections, os, sys, tempfile, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_MOTION"] = "1"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, office_pdf as OP, acrpages as AG, acrmore as AM, pictures as PIC, picreadings as PR
OP.available = lambda: False
from PIL import Image, ImageDraw
from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrpageview as PV, acrwordview as WV, acrmove as MV, acrselbar as SB, findgrip as GR, foundview as FV, acrpdfview as PD, redrawbox as RB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


PX = 300 / 72                                 # a page picture's pixels a point (what the scan reads at)
FILL = "The bay holds the plan and the crew follows it on every shift of the week."
TERMS = {0: ["QVRP", "HZQT"], 1: ["KVMX"], 2: ["QVRP", "JQXR"], 5: ["WZQP"], 7: ["HZQT"], 10: ["XQVB"]}
SCANNED = 4                                   # a page that is only a picture: read by the stand-in reader
# the readings: page picture pixels, words, how sure the reader is
READ = [((300, 400, 1100, 460), "ZQVK PLAN", 0.97), ((300, 700, 1100, 760), "PVJQ BAY", 0.10)]


def scan_page():
    im = Image.new("L", (850, 1100), 255)
    d = ImageDraw.Draw(im)
    for (x0, y0, _x1, _y1), t, _c in READ:
        d.text((x0 / 3, y0 / 3), t, fill=0, font_size=18)
    return im


def pdf(path, n):
    """n pages of lines (Helvetica 11); page SCANNED holds only a picture of its words."""
    im = scan_page(); raw = zlib.compress(im.tobytes())
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            f"<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /DeviceGray /BitsPerComponent 8 "
            f"/Filter /FlateDecode /Length {len(raw)} >>\nstream\n".encode() + raw + b"\nendstream"]
    kids = []
    for i in range(n):
        lines = [f"SECTION {i + 1}", ""]
        for t in TERMS.get(i, []):
            lines += [f"The {t} binder is kept beside the pump.", FILL, ""]
        lines += [FILL] * 12 + ["Marigold lantern stays by the door.", ""] + [FILL] * 12
        body = "BT /F1 11 Tf 72 740 Td 14 TL " + " ".join(f"({x}) Tj T*" for x in lines) + " ET"
        if i == SCANNED:
            body = "q 612 0 0 792 0 0 cm /Im1 Do Q"
        objs.append(f"<< /Length {len(body)} >>\nstream\n{body}\nendstream".encode())
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objs)} 0 R "
                    "/Resources << /Font << /F1 3 0 R >> /XObject << /Im1 4 0 R >> >> >>".encode())
        kids.append(len(objs))
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {n} >>".encode()
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    with open(path, "wb") as f:
        f.write(out)


reads = []


def reader(_png):
    reads.append(1)
    return [(b, t, c, "read") for b, t, c in READ]


A.scan_readings = reader
PIC.read_region_lines = lambda crop: [((0, 0, crop.width, crop.height), "ZQVK", 0.93)]
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
NAME = "Kestrel_Pump_SOW.pdf"
DOC, PNG = os.path.join(tmp, NAME), os.path.join(A.BASE_DIR, "test_samples", "Kestrel_System_Diagram.png")
pdf(DOC, 12)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1700, 948); w.show()     # 4.310.0: 52 less, the lines the key took over the pages
P = lambda n: f"{NAME} (p.{n})"               # noqa: E731


def pump(n=20):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def settle(secs=20):
    t = time.time()
    while time.time() - t < secs:
        pump(20)
        g = op.doc_view.glide
        if op.state != "reading" and op._pd_job is None and not [x for x in FV._ALIVE if x.isRunning()] and (g is None or g.state() != g.State.Running) \
                and not (getattr(op, "_pd_later", None) is not None and op._pd_later.isActive()) and not op._wp_follow.isActive():
            break
    pump(5)


def show(key):
    op.go(key); op.wait(); settle()


def pick(term):
    i = next(i for i, x in enumerate(op.items) if x["term"] == term and op.visible(i))
    op.select([i]); op.into_view(i); settle()
    return i


w.open_effort("Kestrel")
w.go("acronyms"); pump()
ap = w.acronym_page
op = ap.onpage
ap.scan([DOC, PNG])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
for n, ts in list(TERMS.items()) + [(SCANNED, ["ZQVK", "PVJQ"])]:
    for t in ts:
        if P(n + 1) not in [AG.place_of(x) for x in (s.results.get(t) or {}).get("locations") or []]:
            AM.add_manual(s, t, "Acronym", "", document=P(n + 1), to=("results",))
PR.put(PR.key_of(PIC._render_pdf_page(DOC, SCANNED)), reader(None))     # kept with the effort, as the scan's own reader does
ap.fill(); pump()


def run():
    # ---- every page in one view
    show(P(1))
    v = op.doc_view
    check("a PDF shows its pages in the scrolling view", op.state == "pages" and op.stack.currentWidget() is v, op.state)
    if op.state != "pages":
        return
    check("... every page, one under another", len(v.sizes) == 12 and v.tops == sorted(v.tops) and len(set(v.tops)) == 12, len(v.sizes))
    check("the place line says the page", " page 1 of 12" in op.where.text(), op.where.text())
    check("Go to page is there; no Show as text (a PDF has only its pages)", op.wp_goto.isVisible() and not op.wp_switch.isVisible())
    check("the customer's file is not held open", v._doc is None)

    # ---- the same finds, on their own letters
    want = {t for t, d in s.results.items() if AG._real(t, d) and P(1) in [AG.place_of(x) for x in d["locations"]]}
    check("the page's finds are the scan's", {x["term"] for x in op.items} == want and {"QVRP", "HZQT"} <= want,
          ({x["term"] for x in op.items}, want))
    import wordbox as WB

    def under(b, pg):
        return " ".join(t for bx, t in WB.page_words(DOC, pg) for q in [v.to_scene(pg, bx)]
                        if q[0] < b[2] and b[0] < q[2] and q[1] < b[3] and b[1] < q[3])
    check("each box is on its own letters", all(x["term"] in under(x["box"], 0) for x in op.items),
          [(x["term"], under(x["box"], 0)) for x in op.items])

    # ---- the find selected stands out as on a Word file's pages, and a typed word has no handles over its letters
    i = pick("QVRP")
    ring = max((it for it in op._drawn if it.zValue() == 6), key=lambda it: it.rect().width())
    gap = (op.items[i]["box"][0] - ring.rect().left()) / v.s
    check("the ring is as far from the letters as on a Word file's page (7 points)", abs(gap - 7) < 0.1, gap)
    check("typed words have no resize handles over them (there is no reading to correct)", not getattr(op, "_grips", None)
          and GR.card(op) is None, len(getattr(op, "_grips", [])))
    op.select([])

    # ---- the pages near the view get their boxes as they come into view
    op.wp_goto.setValue(3); settle()
    boxed = {(k, t) for _b, k, t in op._wp_hits if t}
    check("scrolled to page 3: its finds are boxed while page 1 is still the place", {(P(3), "QVRP"), (P(3), "JQXR")} <= boxed
          and op.key == P(1), boxed)
    check("... and page 11's are not read yet (pages are read as they come into view)", (P(11), "XQVB") not in boxed)
    check("the list beside the page follows the scroll", op.list.currentItem().data(Qt.UserRole) == P(3), op.list.currentItem().text())
    b = next(b for b, k, t in op._wp_hits if (k, t) == (P(3), "JQXR"))
    items0 = v.scene_
    WV.click(op, QPointF((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); settle()
    check("a click on another page's box: that page, that find selected", op.key == P(3) and op.sel
          and op.items[op.sel[0]]["term"] == "JQXR" and op.bar is not None, (op.key, op.sel))
    check("... in the same view, at the same boxes", v.scene_ is items0 and op.items[op.sel[0]]["page"] == 2
          and abs(op.items[op.sel[0]]["box"][1] - b[1]) < 3, (op.items[op.sel[0]]["box"], b))
    check("... and page 1's finds are still boxed", (P(1), "QVRP") in {(k, t) for _b, k, t in op._wp_hits})

    # ---- a decision that moves to the next page glides there; Back returns
    show(P(2)); pick("KVMX")
    sb, moves = v.verticalScrollBar(), []
    hook = sb.valueChanged.connect(lambda y: moves.append(y))
    y0 = sb.value()
    at = MV.order_of(op.items[op.sel[0]])
    MV.skip(op); op.wait(); settle()
    r = v.shown()
    bx = op.items[op.sel[0]]["box"] if op.sel else (0, 0, 0, 0)
    check("after a decision, the next page's first find is selected and in view", op.key == P(3) and op.sel
          and r.contains((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2), (op.key, op.sel))
    check("... reached by a glide, in small steps", len(set(moves)) > 3 and sb.value() != y0, len(set(moves)))
    sb.valueChanged.disconnect(hook)
    WV.back(op); op.wait(); settle()
    check("Back returns to the find just decided", op.key == P(2) and op.sel and MV.order_of(op.items[op.sel[0]]) == at, (op.key, op.sel))

    # ---- a scanned page: the scan's readings, their doubt, and everything a picture could do
    n0 = len(reads)
    show(P(5))
    got = {x["term"]: x for x in op.items}
    check("a scanned page is boxed from the scan's readings, not read again", {"ZQVK", "PVJQ"} <= set(got) and len(reads) == n0,
          (list(got), len(reads) - n0))
    zq = got["ZQVK"]
    top = v.tops[SCANNED]
    check("... where the reading is, on its own page", 290 <= zq["box"][0] <= 1110 and top + 380 <= zq["box"][1] <= top + 470, (zq["box"], top))
    check("... with the reader's doubt kept", op.kind(got["PVJQ"]) == "doubt" and op.kind(zq) == "decide",
          (op.kind(got["PVJQ"]), op.kind(zq)))
    pick("ZQVK")
    cut = SB.crop(op, zq["box"])
    page = PIC._render_pdf_page(DOC, SCANNED)
    px = [int(round(c - (top if i % 2 else 0))) for i, c in enumerate(zq["box"])]
    ref = page.crop((max(0, px[0] - 4), max(0, px[1] - 4), px[2] + 4, px[3] + 4))
    check("the training crop is cut from that page at the find", cut is not None and cut.size == ref.size
          and cut.tobytes() == ref.tobytes(), cut and (cut.size, ref.size))
    check("the find's box can be resized (its handles show on the page)", GR.card(op) is not None
          and len([g for g in op._grips if hasattr(g, "grip")]) == 8, len(getattr(op, "_grips", [])))
    p = v.mapFromScene(QPointF(*GR._corners(zq["box"])["r"]))
    check("... and a press on a handle is the handle's", GR.handle_at(op, p) == "r")
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QMouseEvent
    vp = v.viewport()
    for kind, q in ((QEvent.MouseButtonPress, p), (QEvent.MouseMove, p + type(p)(12, 0)), (QEvent.MouseMove, p + type(p)(30, 0)),
                    (QEvent.MouseButtonRelease, p + type(p)(30, 0))):
        app.sendEvent(vp, QMouseEvent(kind, QPointF(q), QPointF(vp.mapToGlobal(q)), Qt.LeftButton if kind != QEvent.MouseMove
                                      else Qt.NoButton, Qt.LeftButton, Qt.NoModifier)); app.processEvents()
    check("... dragging it resizes the box", getattr(op.bar, "resized", None) and op.bar.resized[1][2] > zq["box"][2] + 10,
          getattr(op.bar, "resized", None))
    settle(); op.select([]); op.close_bar()
    op.go(P(3)); op.wait(); settle()
    pen = {t: it for (b_, k, t), it in zip([h for h in op._wp_hits if h[2]], [i for i in op._wp_others if hasattr(i, "pen")]) if k == P(5)}
    check("on a page beside the one shown, a doubtful reading keeps its color", "PVJQ" in pen
          and pen["PVJQ"].pen().color().name().lower() == AG.COLORS["doubt"].lower(),
          {t: i.pen().color().name() for t, i in pen.items()})

    # ---- words the scan never found, on a page with no finds: a term added there keeps its place
    show(P(3))
    words = WB.page_words(DOC, 8)
    tgt = [bb for bb, t in words if t in ("Marigold", "lantern")]
    box = v.to_scene(8, (min(b[0] for b in tgt) - 1, min(b[1] for b in tgt) - 1, max(b[2] for b in tgt) + 1, max(b[3] for b in tgt) + 1))
    n0 = len(reads)
    op.wp_goto.setValue(9); settle()
    WV.drag(op, box); op.wait(); settle()
    check("a box dragged on a page with no finds holds its words; that page is the place", op.key == P(9)
          and op.new_text == "Marigold lantern" and op.bar is not None, (op.key, op.new_text))
    check("... with nothing read by the picture reader (the words are typed)", len(reads) == n0)
    op.close_bar(); op.sel = []
    op.add_selected("Marigold lantern", op.drag_box); settle()
    locs = [AG.place_of(x) for x in (s.results.get("Marigold lantern") or {}).get("locations") or []]
    check("added from the page: its place is page 9", P(9) in locs, locs)
    x = next((x for x in op.items if x["term"] == "Marigold lantern"), None)
    check("... boxed where it was dragged", op.key == P(9) and x is not None and x["box"][1] >= v.tops[8]
          and "Marigold" in under(x["box"], 8), (op.key, x))
    kept = AG.drawn(s.ws, P(9))
    check("... the box kept with the effort in the page's own pixels (as before)", all(d["box"][3] <= 792 * PX + 1 for d in kept), kept)

    # ---- a page whose readings are not kept is not read in the background; a click reads it
    real = PR.get
    try:
        PR.get = lambda k: None
        for k in [k for k in PV._PICS if k.startswith(NAME)]:
            PV._PICS.pop(k)
        op.wp["lay"] = None
        n0 = len(reads)
        show(P(6)); op.wp_goto.setValue(5); settle()
        mark = [(b_, k) for b_, k, t in op._wp_hits if t is None]
        check("a scanned page with no kept readings says so, and is not read by itself", [k for _b, k in mark] == [P(5)]
              and len(reads) == n0, (mark, len(reads) - n0))
        if mark:
            b_ = mark[0][0]
            WV.click(op, QPointF(b_[0] + 5, b_[1] + 5)); op.wait(); settle()
            check("a click on it reads the page", op.key == P(5) and {"ZQVK", "PVJQ"} <= {x["term"] for x in op.items}, op.key)
    finally:
        PR.get = real

    # ---- zoomed in, the page is drawn sharper; far pages are let go
    show(P(1)); v.draw_visible()
    low = v.res[0]
    for _ in range(6):
        v.zoom(1.4)
    pump(30); v.draw_visible()
    pg = v.page_at(v.shown().center().y())
    check("zoomed in, the page in view is drawn sharper", v.res[pg] > low and v.res[pg] <= PX + 1e-6, (low, v.res[pg]))
    v.fit_width(); pump(20)

    # ---- a new term found on a page read before is boxed there
    show(P(8)); show(P(1))
    AM.add_manual(s, "pump", "Acronym", "", document=P(8), to=("results",)); ap.fill()
    op.wp_goto.setValue(8); settle()
    check("a term added since a page was read is boxed on it", (P(8), "pump") in {(k, t) for _b, k, t in op._wp_hits},
          (op.key, op.wp["lay"]["wants"].get(P(8)), op.wp["lay"]["finds"].get(P(8)), WV.places(op).get(P(8)), s.results.get("pump")))

    # ---- 4.316.0: a typed word's box drawn again (its own words are read, never the picture reader; no training line)
    show(P(3)); i = pick("JQXR"); f = op.bar
    old = tuple(op.items[i]["box"])
    cuts, real_cut = [], PIC.read_region_lines
    PIC.read_region_lines = lambda c: (cuts.append(1), real_cut(c))[1]
    import efftrain as ET
    n_lines = len(ET.load(ET._root(s))) if ET._root(s) else 0
    next(b for b in f.choices if b.icon_key == "redraw").click(); pump()
    WV.drag(op, v.to_scene(0, (72, 40, 140, 60))); pump()
    check("a box drawn on another page is not taken; the card still waits", op.key == P(3) and op.bar is f and RB.waiting(op)
          and f.fix_hint.text() == RB.SAME_PAGE, (op.key, f.fix_hint.text()))
    nb = (old[0] - 4, old[1] - 5, old[2] + 4, old[3] + 5)
    WV.drag(op, nb); pump()
    check("a typed word's box drawn again reads the page's own word", f.cand.text() == "JQXR" and not cuts, (f.cand.text(), cuts))
    f.fix_add.click(); settle()
    now = [tuple(round(c) for c in x["box"]) for x in op.items if x["term"] == "JQXR"]
    check("... in the new box at once, before the page is opened again", now == [tuple(round(c) for c in nb)], (now, nb))
    on3 = lambda: [tuple(round(c) for c in b) for b, k, t in op._wp_hits if k == P(3) and t == "JQXR"]  # noqa: E731
    show(P(4))
    check("... and there still, seen from the next page", on3() == [tuple(round(c) for c in nb)], (on3(), nb))
    show(P(3))
    got = [tuple(round(c) for c in x["box"]) for x in op.items if x["term"] == "JQXR"]
    check("... and keeps the new box, with no training line", got == [tuple(round(c) for c in nb)]
          and (len(ET.load(ET._root(s))) if ET._root(s) else 0) == n_lines, (got, nb))
    PIC.read_region_lines = real_cut

    # ---- a picture file stays one picture, and the pages keep nothing behind
    show("Kestrel_System_Diagram.png (Image)")
    check("a picture file stays today's picture view", op.state == "picture" and op.stack.currentWidget() is op.pic_view, op.state)
    check("... its page controls hidden, nothing left on the pages", not op.wp_row.isVisible()
          and not [it for it in v.scene_.items() if it.zValue() > 0])
    op.go(P(1)); op.go("Kestrel_System_Diagram.png (Image)"); op.wait(); settle()
    check("... also when it is opened while a page is being read", op.state == "picture" and op.key.endswith("(Image)")
          and not [it for it in v.scene_.items() if it.zValue() > 0], op.state)
    show(P(3))
    check("and back to the PDF's pages", op.state == "pages" and op.items, op.state)

    # ---- pages are read ahead only while someone can see them
    w.go("home"); pump()
    for k in (P(11), P(12)):
        PV._PICS.pop(k, None); op.wp["lay"]["wants"].pop(k, None); op.wp["lay"]["finds"].pop(k, None)
    calls, real = [], PV.read_page
    PV.read_page = lambda *a, **k: (calls.append(a[2]), real(*a, **k))[1]
    try:
        v.verticalScrollBar().setValue(v.verticalScrollBar().maximum()); PD.later(op); settle()
        check("Decide out of sight: no page is read ahead", not v.isVisible() and calls == [], (v.isVisible(), calls))
        w.go("acronyms"); settle()
        t0 = time.time()
        while P(11) not in calls and time.time() - t0 < 10:        # the pages are read one after another: settle can fall between two
            pump(5)
        settle()
        check("... back on Decide: the pages in view are read", v.isVisible() and P(11) in calls, (v.isVisible(), calls))
    finally:
        PV.read_page = real

    # ---- a page that cannot be read, then the file changed or gone
    real_read = PV.read_page
    try:
        PV.read_page = lambda *a, **k: (_ for _ in ()).throw(OSError("busy"))
        PV._PICS.pop(P(2), None); op.wp["lay"]["wants"].pop(P(2), None)
        WV.drag(op, v.to_scene(1, (72, 40, 140, 60))); op.wait(); settle()
        check("a page that cannot be read says so, and nothing waits or stays behind", op.state == "none" and op.after_load is None
              and not [it for it in v.scene_.items() if it.zValue() > 0], (op.state, op.after_load))
    finally:
        PV.read_page = real_read
    show(P(1))
    TERMS[0] = ["HZQT"]; pdf(DOC, 9)
    os.utime(DOC, (time.time() + 5,) * 2)
    show(P(1))
    check("the file replaced by another version: its new pages and places show, not the ones read before", len(v.sizes) == 9
          and "QVRP" not in {x["term"] for x in op.items} and "HZQT" in {x["term"] for x in op.items},
          (len(v.sizes), [x["term"] for x in op.items]))
    os.replace(DOC, DOC + ".away")
    op.go(P(1)); op.wait(); settle()
    check("the file moved away: it says so, no crash", op.state == "missing", op.state)
    os.replace(DOC + ".away", DOC)


try:
    run()
except Exception:  # noqa: BLE001  a fault here is named, not a crash
    import traceback
    check("the checks ran to the end", False, traceback.format_exc())

# ---- the window closed while a page is read: the reading ends first (a job cut off ends the program with an error)
job = PD._job(lambda: time.sleep(1.5), lambda _r: None)
pump(3)
busy = job.isRunning()
w.close()
check("closing the window waits for a page being read", busy and not job.isRunning() and not [x for x in FV._ALIVE if x.isRunning()], busy)

print(f"QT PDFPAGES 43000 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
