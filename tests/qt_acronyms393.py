"""3.93.0 offscreen: Acronyms in two tabs, On the page and The list. On the page: the pages with finds to decide, the page
with every find boxed, a click or a drag selects (the drag box is gone when you let go), the bar beside the selection
(found to decide, partly found, read with doubt, not found before), Enter adds, X says Not a term and takes it off the
page (Undo puts it back), the type keys, Page done. The list: In our drafts is its main button; Show on the page opens
the term's page with its finds selected. Fictional content (the Kestrel set); the picture reader is a stand-in."""
# 4.121.0 (AC1): checks rewritten for The list as Acronyms' own tab, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
import io, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "dark"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PIL import Image
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QTextCursor
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import pictures as PIC
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB
import acrpages as AG
import acrmore as AM

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
PNG = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_System_Diagram.png")
PW, PH = Image.open(PNG).size
LINES = [((40, 40, 300, 80), "TT8C ANTENNA", 0.05), ((40, 140, 520, 180), "MISSION OPERATIONS CENTER (MOC)", 0.97),
         ((40, 240, 300, 280), "GEP / SITE B", 0.96), ((40, 340, 520, 380), "trace each site in the DC-RVM", 0.97)]
A.scan_readings = lambda b: [(bx, t, c, "read") for bx, t, c in LINES]
PIC.read_region_lines = lambda crop: [((0, 0, crop.width, crop.height), "GEP / SITE B", 0.93)]
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
check("before a scan: one way in, no tabs", ap.empty.isVisible() and not ap.head_w.isVisible())
S = os.path.join(A.BASE_DIR, "test_samples")
ap.scan([os.path.join(S, n) for n in ("Kestrel_Technical_Volume.docx", "Kestrel_Program_Manual.pdf", "Kestrel_System_Diagram.png")])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
PKEY = "Kestrel_System_Diagram.png (Image)"
for t in ("TT8C", "DC", "DC-RVM"):                                   # the picture's terms (the scan here reads no pictures)
    if t not in s.results:
        AM.add_manual(s, t, "Acronym", "", document=PKEY, to=("results",))
ap.fill(); app.processEvents()
check("4.212.0 (AM3): Decide is one view, the term list beside the page (no view switch)", not ap.tabs.isVisibleTo(w)
      and ap.head_w.isVisible() and ap.table.isVisibleTo(w))
check("it opens on the page while finds are left to decide", ap.tab_stack.currentWidget() is ap.decide_view and op.isVisibleTo(w))
check("On the page has one main button, Next page with finds (4.56.0: Page done is gone), and at most five commands",
      ap.on_bar.main is ap.b_nextpage and ap.b_nextpage.text() == "Next page with finds" and not hasattr(ap, "b_pagedone")
      and len(ap.on_bar.commands) <= 5 and ap.bars.currentWidget() is ap.on_bar)
keys = [op.list.item(i).data(Qt.UserRole) for i in range(op.list.count()) if op.list.item(i).data(Qt.UserRole)]
check("the pages with finds are listed, by file", PKEY in keys and any("Program_Manual.pdf (p." in k for k in keys)
      and "to decide" in op.foot.text() and "undecided" not in op.foot.text(), (keys, op.foot.text()))

# ---- a PDF page: the typed finds where they are written
pdf6 = next(k for k in keys if k.endswith("(p.6)"))
op.go(pdf6); op.wait(); app.processEvents()
terms6 = [x["term"] for x in op.items]
check("a PDF page shows as the page, every find boxed (4.300.0: in the scrolling pages)", op.state == "pages" and "EPS" in terms6 and len(op._drawn) >= 2, terms6)
from skqt import acrtag as TG                 # 4.168.3 (VS1 on the preview's boxes; his word 2026-12-09 14:09 MT)
op.select([terms6.index("EPS")]); app.processEvents()
tags6 = {t.term: t for t in op._tags}         # 4.300.0 (WP-B): as on a Word file's pages, only the find selected is tagged
check("VS1: the find selected on the page carries its type tag", set(tags6) == {"EPS"}
      and tags6["EPS"].text == TG.tag_of(s.results["EPS"].get("category")) and tags6["EPS"].scene() is op.view.scene_, (sorted(tags6), terms6))
check("... hollow while the term has no definition, at the box's top left corner", not tags6["EPS"].filled
      and abs(tags6["EPS"].pos().x() - (next(x for x in op.items if x["term"] == "EPS")["box"][0] - 3)) < 0.01, (tags6["EPS"].filled, tags6["EPS"].pos()))
check("... the tag holds its size when the page is zoomed, and takes no click from the box under it",
      bool(tags6["EPS"].flags() & tags6["EPS"].GraphicsItemFlag.ItemIgnoresTransformations) and tags6["EPS"].acceptedMouseButtons() == Qt.NoButton)
check("... and the boxes are counted as before (the tags are kept apart)", not any(isinstance(it, TG.BoxTag) for it in op._drawn))
was6 = s.results["EPS"].get("selected_definition", "")
s.results["EPS"]["selected_definition"] = "Electrical Power Subsystem"; op.draw_boxes()
check("... filled once it has one", {t.term: t for t in op._tags}["EPS"].filled and len(op._tags) == len(tags6))
s.results["EPS"]["selected_definition"] = was6; op.draw_boxes()


def center(x):
    b = x["box"]
    return QPointF((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


i_eps = terms6.index("EPS")
op.clicked(center(op.items[i_eps])); app.processEvents()
check("a click selects the find; the bar opens", op.sel == [i_eps] and op.bar is not None and op.bar.kind == "decide")
r = op.sel_rect()
check("the card sits beside the selection, never over it (4.56.0: in the right margin)", op.bar.isVisible()
      and op.bar.geometry().left() > op.view.viewport().geometry().right(), (op.bar.geometry(), r))
SB.key(op, "U"); app.processEvents()
check("a type key picks the type", SB.chosen_type(op.bar) == "Unit")
SB.key(op, "A"); SB.key(op, "enter"); app.processEvents()
check("Enter adds it to the list (4.56.0: and the card moves on to the next find to decide)", s.results["EPS"].get("effort") == "In the list"
      and (op.bar is None or "EPS" not in op.bar.terms), s.results["EPS"].get("effort"))
check("... and its box turns green", op.kind(op.items[[x["term"] for x in op.items].index("EPS")]) == "list")


def mouse(kind, pt):
    vp = op.view.viewport()
    p = op.view.mapFromScene(pt)
    ev = QMouseEvent(kind, QPointF(p), QPointF(vp.mapToGlobal(p)), Qt.LeftButton,
                     Qt.NoButton if kind == QEvent.MouseButtonRelease else Qt.LeftButton, Qt.NoModifier)
    {QEvent.MouseButtonPress: op.view.mousePressEvent, QEvent.MouseMove: op.view.mouseMoveEvent,
     QEvent.MouseButtonRelease: op.view.mouseReleaseEvent}[kind](ev)
    app.processEvents()


def drag(a, b):
    mouse(QEvent.MouseButtonPress, a); mouse(QEvent.MouseMove, QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2))
    mouse(QEvent.MouseMove, b); mouse(QEvent.MouseButtonRelease, b)


op.fill(); op.go(pdf6); op.wait()
box = op.view.page_rect(5)                   # page 6 of the pages in the view
drag(QPointF(box.left() + 1, box.top() + 1), QPointF(box.right() - 1, box.bottom() - 1))
check("a drag selects every find inside", len(op.sel) == len([i for i in range(len(op.items)) if op.visible(i)]) and op.sel, op.sel)
check("... and the drag box is gone when you let go", op.view._area_item is None and op.view.area is not None)
op.select([i for i, x in enumerate(op.items) if x["term"] == "kWh"] or op.sel[:1]); app.processEvents()
nt = op.selected()[0]["term"]
n_drawn = len(op._drawn)
op.bar.b_here.click(); app.processEvents()
check("4.56.0: Not a term on this page only (X before 4.56.0): this page only, the term stays in the effort",
      not any(AG.place_of(l) == op.key for l in s.results[nt].get("locations", [])) and s.results[nt].get("effort") != "Not a term", nt)
check("... and takes it off the page at once", len(op._drawn) < n_drawn and "Undo" in op.undo_lab.text(), (len(op._drawn), n_drawn))
op.undo_last(); app.processEvents()
check("Undo puts it back as it was", any(AG.place_of(l) == op.key for l in s.results[nt].get("locations", [])) and not s.results[nt].get("excluded")
      and len(op._drawn) == n_drawn, s.results[nt].get("effort"))

# ---- a picture: read with doubt, partly found, never found
import picreadings as PR                     # the stand-in readings, never the scan's own (a PC with the reader keeps real ones)
PR.get = lambda key: None; PR.put = lambda *a, **k: None; PR.flush = lambda *a, **k: None
from skqt import acrpageview as APV
APV._PICS.pop(PKEY, None)
op.go(PKEY); op.wait(); app.processEvents()
pt = [x["term"] for x in op.items]
check("a picture shows with the reader's finds", op.state == "picture" and "TT8C" in pt and "DC" in pt, pt)
i = pt.index("TT8C")
check("a find read with doubt is orange", op.kind(op.items[i]) == "doubt", op.items[i])
op.select([i]); app.processEvents()
check("its bar: what it was read as, and how sure", op.bar.kind == "doubt" and op.bar.says.text() == "TT8C")
op.bar.says.setText("TT&C"); SB.key(op, "enter"); app.processEvents()
check("Fix the reading: the right term is listed here; the misreading is Not a term", "TT&C" in s.results
      and any(AG.place_of(l) == PKEY for l in s.results["TT&C"].get("locations", []))
      and (s.results["TT8C"].get("effort") == "Not a term" or s.results["TT8C"].get("excluded")))
check("... and this PC reads it right from the next scan", os.path.isfile(A.OCR_FIXES_FILE) and "TT8C" in open(A.OCR_FIXES_FILE, encoding="utf-8").read())
pt = [x["term"] for x in op.items]
i = pt.index("DC")
check("DC inside DC-RVM: DC is boxed, DC-RVM dashed behind it", op.items[i].get("whole") is not None
      and any(x.get("behind") and x["term"] == "DC-RVM" for x in op.items))
op.select([i]); app.processEvents()
check("its bar: part of a longer term", op.bar.kind == "partial" and op.bar.whole == "DC-RVM")
check("SF18 (4.168.1): the find being decided has a thick magenta ring on white, on top of every other box",
      sum(1 for it in op._drawn if it.pen().color().name().lower() == "#d6008f" and it.zValue() == 6) == 1)
SB.key(op, "enter"); app.processEvents()
check("Use DC-RVM ties DC to it; DC-RVM takes the spot", s.results["DC"].get("part_of") == "DC-RVM"
      and any(x["term"] == "DC-RVM" and not x.get("behind") for x in op.items), s.results["DC"])
g = LINES[2][0]
op.select([]); app.processEvents()                    # SF18 (4.168.1): with a card open, a box of words only keeps the card
drag(QPointF(g[0] - 10, g[1] - 10), QPointF(g[2] + 10, g[3] + 10))
check("a drag around words never found: Not found before, as the reader sees them now", op.bar is not None
      and op.bar.kind == "new" and "GEP / SITE B" in op.bar.seen.text() and op.bar.term.text() == "GEP", op.new_text)
check("... the words are selected, the drag box is gone", op.new_boxes == [g] and op.view._area_item is None)
SB.read_again(op, op.bar, op.new_area, wait=True)
check("Read this area again: what it reads now", op.bar.term.text() == "GEP")
check("SF10 (4.167.4): it says it read again, and the button is back", "Read again" in op.bar.seen.text()
      and op.bar.b_again.isEnabled() and op.bar.b_again.text() == "Read this area again", op.bar.seen.text())
check("4.187.9: a box drawn on a picture offers Not text", getattr(op.bar, "b_nottext", None) is not None
      and op.bar.b_nottext.text() == "Not text" and op.bar.b_nottext.isVisibleTo(op.bar))
op.bar.dfn.setText("Gateway Entry Point"); SB.key(op, "enter"); app.processEvents()
check("Add as a term: listed at this page, in the effort's list", "GEP" in s.results
      and any(AG.place_of(l) == PKEY for l in s.results["GEP"].get("locations", []))
      and s.results["GEP"].get("effort") == "In the list", s.results.get("GEP"))
# SF18 (4.168.1; his words 2026-12-09: "Why does the reader not see anything in a box I made" and "adding items I found
# don't update with a box to show what I selected"): a box with no reading of its own is read at once; what is added stays boxed
import time as _t
W_, H_ = op.view.pix.pixmap().width(), op.view.pix.pixmap().height()
ebox = (W_ - 120.0, H_ - 60.0, W_ - 20.0, H_ - 20.0)            # a corner the scan read nothing in
op.dragged(ebox); app.processEvents()
t0 = _t.time()
while op.bar is not None and not op.bar.b_again.isEnabled() and _t.time() - t0 < 60:
    app.processEvents(); _t.sleep(0.05)
app.processEvents()
check("SF18: a box with nothing read in it is read again at once", op.bar is not None and op.bar.kind == "new"
      and "Read again" in op.bar.seen.text(), op.bar.seen.text() if op.bar else None)
op.bar.term.setText("ZQX9"); op.bar.dfn.setText("Fictional corner mark"); SB.key(op, "enter"); app.processEvents()
op.redraw(); app.processEvents()
check("SF18: the term added from that box is boxed on the page where it was drawn", any(x["term"] == "ZQX9"
      and tuple(x["box"]) == ebox for x in op.items), [x["term"] for x in op.items])
op.go(PKEY); app.processEvents()
check("... and still boxed when the page is shown again", any(x["term"] == "ZQX9" for x in op.items))
g = LINES[1][0]                                    # 4.135.0 (T1): a box drawn, then a right-click
drag(QPointF(g[0] - 10, g[1] - 10), QPointF(g[2] + 10, g[3] + 10)); app.processEvents()
m = op.view.on_menu(None, run=False)
acts = [a for a in m.actions() if a.text() == "Add selected as a term"]
check("4.135.0: a right-click after a box is drawn offers Add selected as a term", len(acts) == 1 and acts[0].isEnabled(), [a.text() for a in m.actions()])
acts[0].trigger() if acts else None; app.processEvents()
check("... it adds the box's words as a term at this page, in the effort's list", any(AG.place_of(l) == PKEY for l in
      (s.results.get("MISSION OPERATIONS CENTER (MOC)") or {}).get("locations", []))
      and s.results["MISSION OPERATIONS CENTER (MOC)"].get("effort") == "In the list", s.results.get("MISSION OPERATIONS CENTER (MOC)"))

# ---- typed text
doc = next(k for k in keys if "SCOPE OF WORK" in k)
op.go(doc); app.processEvents()
check("a passage of typed text shows with every find as a link", op.state == "text" and op.items
      and "href='f:" in op.text.toHtml().replace('"', "'"), op.state)
k0 = next(i for i in range(len(op.items)) if op.visible(i))
op.link(f"f:{k0}"); app.processEvents()
check("a click on a find selects it", op.sel == [k0] and op.bar is not None)
op.window().activateWindow(); op.bar.typed.setFocus(); app.processEvents()   # 4.276.0: the meaning box in use first
op.text.setFocus(); app.processEvents()
c = op.text.textCursor(); c.setPosition(0); c.setPosition(5, QTextCursor.KeepAnchor); op.text.setTextCursor(c)
op.text_selected(); app.processEvents()
check("SF18 (4.168.1, 4.276.0): with a find's card open and its meaning box in use, words selected to copy keep the card on its find", op.sel == [k0]
      and op.bar is not None and op.bar.kind == "decide", (op.sel, op.bar.kind if op.bar else None))
op.text.setTextCursor(c)
op.use_as_meaning(op.text.textCursor().selectedText()); app.processEvents()
check("... and right-click, Use as the meaning puts them in its meaning box", op.bar.typed.text() == " ".join(c.selectedText().split()),
      op.bar.typed.text())
op.select([]); app.processEvents()
c = op.text.textCursor(); c.setPosition(0); c.setPosition(5, QTextCursor.KeepAnchor); op.text.setTextCursor(c)
op.text_selected(); app.processEvents()
check("words selected with no find: Not found before", op.bar is not None and op.bar.kind == "new", op.new_text)
sel_words = " ".join(op.text.textCursor().selectedText().split())
m = op.text.show_menu(QPoint(4, 4), run=False)
acts = [a for a in m.actions() if a.text() == "Add selected as a term"]
check("4.135.0: right-click on highlighted words: Add selected as a term, above Copy", acts and m.actions()[0] is acts[0] and acts[0].isEnabled()
      and any("Copy" in a.text() for a in m.actions()), [a.text() for a in m.actions()])
acts[0].trigger() if acts else None; app.processEvents()
check("... it adds those words as a term at this place, in the effort's list", sel_words and any(AG.place_of(l) == doc for l in
      (s.results.get(sel_words) or {}).get("locations", [])) and s.results[sel_words].get("effort") == "In the list", (sel_words, s.results.get(sel_words)))
op.select([]); app.processEvents()
pt_ = op.text.toPlainText(); a_ = pt_.find("OF WORK"); b_ = pt_.find("volume") + len("volume")
c = op.text.textCursor(); c.setPosition(a_); c.setPosition(b_, QTextCursor.KeepAnchor); op.text.setTextCursor(c)
words_ = " ".join(c.selectedText().split())
op.add_selected(words_); app.processEvents()
check("SF18 (4.168.1): words added across a line break show green on the page at once", " " in words_ and any(x["term"] == words_
      and op.kind(x) == "list" for x in op.items), (words_, [(x["term"], op.kind(x)) for x in op.items if x["term"] == words_]))

op.link(f"f:{k0}"); app.processEvents()                 # 4.137.0 (FL1): a flag on the selected find, at this page
fl = op.flag_selected(kind="Written another way", note="Kestrel writes it two ways in this section")
check("4.137.0: Flag this place... on Head start's page keeps the flag at this page", fl is not None and fl["place"] == doc
      and fl["term"] == op.items[k0]["term"] and "Flag this place..." in [a.text() for a in op.text.show_menu(QPoint(2, 2), run=False).actions()], fl)

# ---- Next page with finds (4.56.0: Page done is gone)
op.go(PKEY); op.wait()
nxt = op.next_page(); op.wait(); app.processEvents()
check("Next page with finds shows the next page with finds to decide; no page is marked", (nxt is None or (op.key == nxt and nxt != PKEY))
      and PKEY not in AG.done_set(s.ws), (op.key, nxt))

# ---- The list (4.212.0: the list card as the Acronym Finder shows it)
__import__("listcard").as_finder_list(ap)
ap.tabs.setCurrentIndex(1); app.processEvents()
check("The list: Add a term is its main button (4.23.0; In our drafts is in More)", ap.bars.currentWidget() is ap.bar and ap.bar.main is ap.b_addterm
      and len(ap.bar.commands) <= 5, ap.bar.labels())
ap.show_in_list("EPS"); app.processEvents()
check("4.26.1: Everything found shows the page beside the list", getattr(ap, "where_view", None) is not None and ap.mid.isVisible())
ap.show_on_page(ap.current()); app.processEvents(); op.wait(); app.processEvents()
check("... it opens the term's page with its finds selected", ap.tabs.currentIndex() == 0
      and op.selected() and all(x["term"] == "EPS" for x in op.selected()), (op.key, op.sel))
labs = [b.text() for b in op.bar.findChildren(QPushButton)] if op.bar is not None else []
check("4.26.1: the bar holds Plural of, A form of (4.188.1: no Part of a longer term); SF18 (4.168.1): no More menu",
      all(x in labs for x in ("Plural of...", "A form of...")) and "Part of a longer term..." not in labs and "More" not in labs
      and not hasattr(SB, "more"), labs)
check("... its buttons read Add to effort list and Not a term (4.56.0: no Ignore; 4.282.0: Fix and mark Not a term)",
      any(x.startswith("Add to effort list") for x in labs) and any("Not a term" in x for x in labs) and not any("Ignore" in x for x in labs), labs)

# 4.187.9 (his words, 2026-12-14 12:56 MT: "highlight something and select it as not text and have it influence
# subsequent scans"): Not text on a box drawn keeps its reading off every later picture reading on this PC
import notext as NT
A.OCR_IGNORE_FILE = os.path.join(tmp, "ocr_ignore.csv")
op.go(PKEY); op.wait(); op.select([]); app.processEvents()
op.dragged((W_ - 240.0, H_ - 60.0, W_ - 140.0, H_ - 20.0)); app.processEvents()
t0 = _t.time()
while op.bar is not None and op.bar.b_again is not None and not op.bar.b_again.isEnabled() and _t.time() - t0 < 60:
    app.processEvents(); _t.sleep(0.05)
app.processEvents()
said = op.new_text
ok = op.bar is not None and SB.area_not_text(op)
check("Not text on a box drawn: what it reads is on this PC's readings that are not text, and the card closes",
      ok and any(r[0] == " ".join(said.split()) for r in NT.rows()) and op.bar is None, (said, NT.rows()))
print(f"{sum(checks)}/{len(checks)} passed")
w.close()
sys.exit(0 if all(checks) else 1)
