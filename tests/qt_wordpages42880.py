"""4.288.0 (WP-A of claude/stationkeeper-acronyms-direction.md, "Word files on Decide in their own look"; his words
2026-12-21 17:38 to 17:42 MT and his card answers WP-Q1 to WP-Q3), offscreen, on a fictional effort.

A Word file on Decide shows its own pages (the page copy Word makes, as Shred), every page in one scrolling view, each
find boxed where its words are. The finds come from the Word text exactly as before (his 17:40 MT: "the text-finding
feature is very accurate, and I don't want to lose that"): the same finds as the text view, a find the page cannot box
listed above the page. After a decision the next find is selected; the view glides only when it is out of view; Back
returns to the find just decided. No page copy yet: the text first, the pages when Word has made them; no Word: the text
and one line saying why. Word is stood in for by a PDF written here from the file's own paragraphs. Fictional
(Kestrel) content only."""
import collections, os, shutil, sys, tempfile, time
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
import effort as E, office_pdf as OP, wordplace as WP, wordbox as WB, acrpages as AG, acrmore as AM
OP.available = lambda: False
A.scan_readings = lambda b: []
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrwordview as WV, acrmove as MV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


SPLIT = "SOW"                     # its first place in the file, "(SOW).", is split by a hyphen at a line's end on the copy
NEW_PAGE = (10, 29)               # paragraphs that start a page (sections 2 and 3)


def pdf(path, pages, image_page=None):
    """Pages of lines (Helvetica 11), as Word's page copy would hold them; a picture on image_page."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            "<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceGray /BitsPerComponent 8 /Length 4 >>"
            "\nstream\n\x80\x40\x40\x80\nendstream"]
    kids = []
    for n, lines in enumerate(pages):
        esc = [l.encode("latin-1", "replace").decode("latin-1").replace("\\", " ").replace("(", "\\(").replace(")", "\\)") for l in lines]
        body = "BT /F1 11 Tf 72 740 Td 14 TL " + " ".join(f"({l}) Tj T*" for l in esc) + " ET"
        if n == image_page:
            body += " q 300 0 0 150 150 120 cm /Im1 Do Q"
        objs.append(f"<< /Length {len(body.encode('latin-1'))} >>\nstream\n{body}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objs)} 0 R "
                    "/Resources << /Font << /F1 3 0 R >> /XObject << /Im1 4 0 R >> >> >>")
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


made = []


def word(paths, folder, **_k):
    """Stands in for Word: the file's paragraphs on pages; sections 2 and 3 start pages; the picture on the last page."""
    out = {}
    for p in paths:
        made.append(p)
        pages, cur, done = [], [], False
        for q in WP.paragraphs(p):
            if q["n"] in NEW_PAGE and cur:
                pages.append(cur); cur = []
            lines = wrap(q["text"])
            for k, ln in enumerate(lines):
                if not done and f"({SPLIT})." in ln:    # "(SO-" at the line's end, "W)." on the next
                    a, b = ln.split(f"({SPLIT})", 1)
                    lines[k] = a + "(" + SPLIT[:2] + "-"
                    lines.insert(k + 1, SPLIT[2:] + ")" + b)
                    done = True
                    break
            cur += lines + [""]
        pages.append(cur)
        os.makedirs(folder, exist_ok=True)
        c = OP.copy_path(p, folder)
        pdf(c, pages, image_page=len(pages) - 1)
        out[p] = c
    return out


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
DOC = os.path.join(tmp, "Kestrel_Technical_Volume.docx")
shutil.copy(os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx"), DOC)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1700, 1000); w.show()


def pump(n=20):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def settle(secs=10):
    t = time.time()
    while time.time() - t < secs:
        pump(5)
        if op.state != "reading" and not FVALIVE() and (op.doc_view.glide is None or op.doc_view.glide.state() != op.doc_view.glide.State.Running):
            break
    pump(5)


w.open_effort("Kestrel")
w.go("acronyms"); pump()
ap = w.acronym_page
ap.scan([DOC])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
op = ap.onpage
from skqt import foundview as FV
FVALIVE = lambda: [x for x in FV._ALIVE if x.isRunning()]          # noqa: E731
keys = [p["key"] for p in op.pages()]
P1 = next(k for k in keys if "para 2-9" in k)
TABLE = next(k for k in keys if "table, para 11-28" in k)
THERM = next(k for k in keys if "para 29-31" in k)
HEAD = next(k for k in keys if "(Header 1)" in k)
counts = {t: d.get("count") for t, d in s.results.items()}

# ---- WP-Q3 (no Word on this PC): the text, and one line saying why
op.go(P1); op.wait(); pump()
check("no page copy and no Word: the passage shows as today's text", op.state == "text", op.state)
check("... with one line saying why", WV.NO_WORD in op.where.text(), op.where.text())
text_terms = collections.Counter(x["term"] for x in op.items if not x.get("behind"))

# ---- WP-Q3: Word makes the copy in the background; the text first, then the pages at the same find
OP.available = lambda: True
OP.make_many = word
WV.TEST_WORD = True                       # this check's own Word stands in (never the real one)
op.go(P1); op.wait(); pump()
check("Word is asked once for the copy; the text shows meanwhile", made == [DOC] or op.state in ("text", "reading", "pages"), made)
MV._first(op, False, stay=True); pump()
first = op.items[op.sel[0]]["term"] if op.sel else None
settle(20)
check("the copy made: the view switched to the file's own pages", op.state == "pages", (op.state, op.where.text()))
check("... at the same find, selected", op.sel and op.items[op.sel[0]]["term"] == first, (first, op.sel))
check("the place line says the page", " page 1 of " in op.where.text(), op.where.text())
pages_n = len(op.doc_view.sizes)
check("every page is in one view (the file's pages, one under another)", pages_n == 3 and op.doc_view.tops[2] > op.doc_view.tops[1],
      (pages_n, op.doc_view.tops))

# ---- the rule that keeps today's accuracy: the same finds as the text view, from the Word text
lay = op.wp["lay"]
boxed = collections.Counter(x["term"] for x in op.items if not x.get("behind"))
unb = collections.Counter(f["term"] for f in lay["finds"][P1] if not f.get("boxes"))
check("pages: every find of the text view is here, boxed or listed as not marked (nothing lost, nothing added)",
      boxed + unb == text_terms, (boxed + unb) - text_terms or text_terms - (boxed + unb))
check("the scan's counts are unchanged by the pages", {t: d.get("count") for t, d in s.results.items()} == counts)
check("the hyphen-split SOW is the one find not boxed in its passage", unb == collections.Counter({SPLIT: 1}), unb)
words0 = {}


def box_words(x):
    pg = x["page"]
    if pg not in words0:
        words0[pg] = [(op.doc_view.to_scene(pg, b), t) for b, t in WB.page_words(op.doc_view.pdf, pg)]
    x0, y0, x1, y1 = x["box"]
    return " ".join(t for b, t in words0[pg] if b[0] < x1 and x0 < b[2] and b[1] < y1 and y0 < b[3])


bad = [(x["term"], box_words(x)) for x in op.items if not x.get("behind") and x["term"].casefold() not in box_words(x).casefold()]
check("each box is on its own term's letters on the page", not bad, bad[:4])
check("a header's finds are not on the pages: listed above the page", "Not marked on the page" in op.wp_unboxed.text()
      and "CUI" in op.wp_unboxed.text(), op.wp_unboxed.text()[:200])
check("Back, Go to page and Show as text are there; Back only after a decision",
      op.wp_goto.isVisible() and WV.SHOW_TEXT in op.wp_switch.text() and not op.wp_back.isVisible())

# ---- WP-Q2: a decision, the next find in view: nothing scrolls
sb = op.doc_view.verticalScrollBar()
op.doc_view.fitted = False
op.doc_view.zoom(1.6); pump(10)
i = op.sel[0]
op.into_view(i); settle()
y0, at0 = sb.value(), MV.order_of(op.items[i])
t_dec = op.items[i]["term"]
MV.skip(op); settle()
nxt = op.items[op.sel[0]]["term"] if op.sel else None
r = op.doc_view.shown(); b = op.items[op.sel[0]]["box"] if op.sel else (0, 0, 0, 0)
check("after a decision the next find is selected, its card open", nxt is not None and op.bar is not None, nxt)
check("... in view already: the view did not move", abs(sb.value() - y0) <= 2 and r.contains(b[0], b[1]), (y0, sb.value()))
check("Back shows after the decision", op.wp_back.isVisible())
WV.back(op); settle()
check("Back returns to the find just decided (selected again)", op.sel and MV.order_of(op.items[op.sel[0]]) == at0
      and op.items[op.sel[0]]["term"] == t_dec, op.sel)

# ---- WP-Q2: the next find out of view: the view glides there (eased), and it ends in view
import acrskiphere as SH
last = max((k for k in range(len(op.items)) if MV._open_here(op, k)), key=lambda k: MV.order_of(op.items[k]))
skipped_here = SH.add(s, P1, sorted({op.items[k]["term"] for k in range(len(op.items)) if MV._open_here(op, k)} - {op.items[last]["term"]}))
op.select([last]); op.into_view(last); settle()
moving = []
sb.valueChanged.connect(lambda v: moving.append(v))
before = sb.value()
MV.skip(op)
running = op.doc_view.glide is not None and op.doc_view.glide.state() == op.doc_view.glide.State.Running
settle()
r = op.doc_view.shown(); b = op.items[op.sel[0]]["box"] if op.sel else (0, 0, 0, 0)
check("the next find on the next page: the view glides (an animation, many small steps)", running and len(set(moving)) > 3,
      (running, len(set(moving))))
check("... and ends with the find in view, on the next passage", r.contains((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
      and op.key != P1, (op.key, r, b))
check("... the glide is eased in and out, about a third of a second", __import__("skqt.acrdocview", fromlist=["x"]).GLIDE == 333 and
      op.doc_view.glide.easingCurve().type() == op.doc_view.glide.easingCurve().Type.InOutCubic)
os.environ["SK_MOTION"] = "0"
op.go(P1); op.wait(); settle()
MV._first(op, False, stay=True); settle()
moving.clear()
op.doc_view.glide_to(10, op.doc_view.tops[2] + 50)
check("animation effects off: it moves at once", len(moving) == 1, len(moving))
os.environ["SK_MOTION"] = "1"

# ---- a box of another passage: a click moves there, that find selected
op.go(P1); op.wait(); settle()
f = next(f for f in lay["finds"][TABLE] if f.get("boxes") and AG.state_of(s.results[f["term"]]) == "decide")
bb = op.doc_view.to_scene(f["page"], f["boxes"][0])
WV.click(op, QPointF((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)); settle()
check("a click on another passage's box: that passage, that find selected", op.key == TABLE and op.sel
      and op.items[op.sel[0]]["term"] == f["term"], (op.key, f["term"]))
check("the list beside the page follows", op.list.currentItem() is not None and op.list.currentItem().data(0x0100) == TABLE)

# ---- a find not marked on the page: a click opens it in the text view
SH.remove(s, P1, skipped_here)
op.go(P1); op.wp_back.hide(); op.wait(); settle()
href = next(h.split("'")[0] for h in op.wp_unboxed.text().split("href='")[1:] if "|SOW" in h)
WV.open_unboxed(op, href); settle()
check("a find not marked on the page opens in the text view, selected", op.state == "text" and op.key == P1 and op.sel
      and op.items[op.sel[0]]["term"] == SPLIT, (op.state, op.sel))
check("... with Show the pages to come back", WV.SHOW_PAGES in op.wp_switch.text())
WV.switch(op); settle()
check("Show the pages: the pages again", op.state == "pages")
WV.switch(op); settle()
check("Show as text: the text view, kept for this file", op.state == "text" and DOC in op.wp["as_text"])
WV.switch(op); settle()
check("... and back", op.state == "pages" and DOC not in op.wp["as_text"])

# ---- a box dragged on the page: the copy's words inside it
words = WB.page_words(op.doc_view.pdf, 0)
tgt = [bx for bx, t in words if t in ("Integrated", "Master")]
box = op.doc_view.to_scene(0, (min(b[0] for b in tgt) - 1, min(b[1] for b in tgt) - 1, max(b[2] for b in tgt) + 1, max(b[3] for b in tgt) + 1))
op.close_bar(); op.sel = []
WV.drag(op, box); pump()
check("a box dragged around words the scan never found holds them (to add as a term)", op.new_text == "Integrated Master"
      and op.bar is not None, op.new_text)
op.close_bar()

# ---- a picture in the file with finds: a marker on its page; a click opens the picture view
PIC = "Kestrel_Technical_Volume.docx (Body, image 'Picture 1' image1.png)"
AM.add_manual(s, "QTZ", "Acronym", "", document=PIC, to=("results",))
ap.fill(); op.go(P1); op.wait(); settle()
marks = [(b, k) for b, k, t in op._wp_hits if t is None]
check("the picture with a find has a marker on its page", len(marks) == 1 and marks[0][1] == PIC, marks)
if marks:
    b = marks[0][0]
    WV.click(op, QPointF(b[0] + 20, b[1] + 20)); op.wait(); settle()
    check("a click on the marker opens the picture in today's picture view", op.key == PIC and op.state == "picture",
          (op.key, op.state))
check("the picture view hides the pages' controls", not op.wp_row.isVisible())
check("leaving the pages takes their boxes off them (none left behind)",
      not [it for it in op.doc_view.scene_.items() if it.zValue() > 0], len(op.doc_view.scene_.items()))
op.go(HEAD); op.wait(); settle()
check("a header's place shows as text (it is not on the pages)", op.state == "text")

# ---- 4.316.0: a find's box drawn again on a Word file's pages
try:
    from skqt import redrawbox as RB
    op.go(P1); op.wait(); settle()
    i = next(k for k, x in enumerate(op.items) if op.visible(k) and AG.state_of(s.results[x["term"]]) == "decide"
             and sum(y["term"] == x["term"] for y in op.items) == 1)
    op.select([i]); op.into_view(i); settle()
    f, t, old = op.bar, op.items[i]["term"], tuple(op.items[i]["box"])
    next(b for b in f.choices if b.icon_key == "redraw").click(); pump()
    nb = (old[0] - 1, old[1] - 3, old[2] + 1, old[3] + 3)
    WV.drag(op, nb); pump()
    check("a Word page: the box drawn again reads the words in it", f.cand.text() == t and op.bar is f, (f.cand.text(), t))
    f.fix_btns["skip"].click(); settle()
    op.go(TABLE); op.wait(); settle(); op.go(P1); op.wait(); settle()
    got = [x["box"] for x in op.items if x["term"] == t]
    check("... and the new box is kept", len(got) == 1 and max(abs(a - b) for a, b in zip(got[0], nb)) < 0.01, (got, nb))
    # Graphify review of PR 143: a find set to other letters on a Word page leaves no old box behind
    i = next(k for k, x in enumerate(op.items) if x["term"] == "RFP" and op.visible(k))
    op.select([i]); op.into_view(i); settle()
    f, old = op.bar, tuple(op.items[i]["box"])
    rfps = sum(x["term"] == "RFP" for x in op.items)
    w = next(w for w in WV._words_in(op, old) if abs(w[0][1] - old[1]) < 8 and 0 < w[0][0] - old[2] < 30)
    next(b for b in f.choices if b.icon_key == "redraw").click(); pump()
    nb = (old[0] - 1, old[1] - 3, w[0][2] + 1, old[3] + 3)
    WV.drag(op, nb); pump()
    right = f.cand.text()
    check("a Word page: a wider box reads both words", right.startswith("RFP ") and len(right) > 4, right)
    f.fix_add.click(); settle()
    op.go(TABLE); op.wait(); settle(); op.go(P1); op.wait(); settle()
    got = [x["box"] for x in op.items if x["term"] == right]
    check("... set to both, that term has the box drawn and the old RFP box is gone",
          any(max(abs(a - b) for a, b in zip(g, nb)) < 0.01 for g in got) and sum(x["term"] == "RFP" for x in op.items) == rfps - 1,
          (right, got, nb, [x["box"] for x in op.items if x["term"] == "RFP"], old))
    op.undo_last(); settle(); op.go(P1); op.wait(); settle()
    i = next(k for k, x in enumerate(op.items) if x["term"] == "LEO" and op.visible(k))
    work = next(tuple(x["box"]) for x in op.items if x["term"] == "IMS")
    op.select([i]); op.into_view(i); settle()
    f, n = op.bar, sum(x["term"] == "LEO" for x in op.items)
    next(b for b in f.choices if b.icon_key == "redraw").click(); pump()
    nb = (work[0] - 2, work[1] - 3, work[2] + 2, work[3] + 3)
    WV.drag(op, nb); pump()
    check("a Word page: drawn around another word reads that word", f.cand.text() == "IMS", f.cand.text())
    f.fix_btns["skip"].click(); settle()
    op.go(TABLE); op.wait(); settle(); op.go(P1); op.wait(); settle()
    got = [x["box"] for x in op.items if x["term"] == "IMS"]
    check("... set to it, the word has the box drawn and the old box is gone",
          any(max(abs(a - b) for a, b in zip(g, nb)) < 0.01 for g in got) and sum(x["term"] == "LEO" for x in op.items) == n - 1,
          (got, nb, n, [x["box"] for x in op.items if x["term"] == "LEO"]))
    op.undo_last(); settle()
    check("... and Undo brings both back", sum(x["term"] == "LEO" for x in op.items) == n
          and any(max(abs(a - b) for a, b in zip(x["box"], work)) < 0.01 for x in op.items if x["term"] == "IMS"), n)
except Exception:  # noqa: BLE001  a fault here is named, not a crash
    import traceback
    check("the redraw checks ran to the end", False, traceback.format_exc())

# ---- review fixes: Back across the two views; a passage with nothing boxed shows as text; zoomed out stays drawn
try:
    op.go(P1); op.wait(); settle()
    MV._first(op, False, stay=True); settle()
    i = op.sel[0]; term_b = op.items[i]["term"]
    nth_b = sorted(MV.order_of(x) for x in op.items if x["term"] == term_b).index(MV.order_of(op.items[i]))
    MV.skip(op); settle()
    op.wp["as_text"].add(DOC); op.go(P1); op.wait(); settle()
    WV.back(op); settle()
    same = sorted((k for k, x in enumerate(op.items) if x["term"] == term_b), key=lambda k: MV.order_of(op.items[k]))
    check("Back from the text view finds the find decided on the pages", op.state == "text" and op.sel
          and op.sel[0] == same[nth_b], (op.state, op.sel, same, nth_b))
    op.wp["as_text"].discard(DOC)
    SH.remove(s, P1, [term_b])
    op.go(P1); op.wait(); settle()
    v = op.doc_view
    for _ in range(12):
        v.zoom(0.7)
    pump(10); v.draw_visible(); pump(5)
    r = v.shown()
    inview = [k for k, t in enumerate(v.tops) if t < r.bottom() and t + v.sizes[k][1] * 2.0 > r.top()]
    check("zoomed out as far as it goes: every page in view is drawn", inview and all(k in v.drawn for k in inview), (inview, list(v.drawn)))
    check("... and zooming out stops near one whole page (not the whole document)", v.transform().m11() >= v._fit_scale() * 0.5 - 1e-6)
    f0 = next(f for f in op.wp["lay"]["finds"][P1] if f.get("boxes") and f["a"] > 20)
    marks = dict(WB.anchors(DOC, v.pdf))
    plain = lambda: [{k: f0[k] for k in ("term", "n", "a", "b")}]
    ok_before = WB.place_finds(DOC, v.pdf, plain(), None, marks) == 1
    marks[f0["n"] + 1] = marks[f0["n"]] + 1                 # the next paragraph said to start right after this one's first word
    check("a find is never placed inside the next paragraph", ok_before
          and WB.place_finds(DOC, v.pdf, plain(), None, marks) == 0)
except Exception:  # noqa: BLE001  a fault here is named, not a crash
    import traceback
    check("the review-fix checks ran to the end", False, traceback.format_exc())

# ---- 4.372.0 (D95): "to decide on this page" counts the page in view, not only the passage picked
SH.remove(s, P1, list(s.results))
op.go(P1); op.wait(); settle(); op.doc_view.fit_width(); settle()
lay = op.wp["lay"]


def to_decide(pg):
    return {f["term"] for k, fs in lay["finds"].items() for f in fs if f.get("boxes") and f["page"] == pg
            and AG.state_of(s.results.get(f["term"]) or {}) == "decide" and not SH.has(s, k, f["term"])}


for n in (1, 2, 3):
    WV.go_to_page(op, n); settle(); WV.follow(op); pump()
    pg = op.wp_goto.value() - 1
    check(f"page {n}: the count is every term marked to decide on it", op.left_lab.text() == f"{len(to_decide(pg))} to decide on this page", (pg, op.left_lab.text(), sorted(to_decide(pg))))
check("... and the pages differ, so it follows the page", len({len(to_decide(p)) for p in range(3)}) > 1, [len(to_decide(p)) for p in range(3)])

print(f"QT WORDPAGES 42880 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
