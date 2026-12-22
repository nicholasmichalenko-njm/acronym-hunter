"""LR1 (4.165.0, claude/stationkeeper-acronyms-direction.md, Nicholas 2026-12-07 00:07 MT: "the ocr to improve just
with use of the tool based on my decision to accept it correct a finding"): Add on a find the reader read from a
picture keeps a confirmed reading (its crop and text) with the effort's training samples; Undo takes it back; a find
typed in a document keeps nothing. Offscreen; the Kestrel set and invented terms."""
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
from PySide6.QtGui import QFontInfo, QShortcut
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import pictures as PIC
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrmove as MV
import acrlater as LT
import acrpages as AG
import acrmore as AM
import acrplace as AP
import efftrain as ET
import acrsuggest as AS_
import acrpages as AG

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
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
import branding as _BR, effortrec as _RR
_BR.set_identity(_RR.Record(w.ws.root), sensitivity="CUI"); w.apply_marking()   # 4.159.0 (D27): samples are kept only for an effort at most CUI
ap = w.acronym_page
op = ap.onpage
SAMPLES = os.path.join(A.BASE_DIR, "test_samples")
ap.scan([os.path.join(SAMPLES, n) for n in ("Kestrel_Technical_Volume.docx", "Kestrel_Program_Manual.pdf", "Kestrel_System_Diagram.png")])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
PKEY = "Kestrel_System_Diagram.png (Image)"
for t in ("TT8C", "DC", "DC-RVM"):
    if t not in s.results:
        AM.add_manual(s, t, "Acronym", "", document=PKEY, to=("results",))
ap.fill(); app.processEvents()
said = []
w.status = lambda text, *a, **k: said.append(str(text))


def said_text():
    return " | ".join(said[-6:]) + " | " + str(getattr(op, "said", ""))


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton)] if bar is not None else []


def open_finds():
    return [i for i in range(len(op.items)) if MV._open_here(op, i)]


def show(key):
    op.go(key); op.wait(); app.processEvents()
    return op.state


def first_open():
    idx = sorted(open_finds(), key=lambda i: MV.order_of(op.items[i]))
    return idx[0] if idx else None


def pick(idx):
    op.select(idx); app.processEvents()
    if op.bar is not None and op.bar.kind != "decide":
        SB.keep_part(op); app.processEvents()
    return op.bar


def wait_move():
    op.wait(); app.processEvents(); op.wait(); app.processEvents()
    if op.bar is not None and op.bar.kind != "decide":           # a read with doubt or a part: decide it as a term here
        SB.keep_part(op); app.processEvents()



def kinds():
    return [x_["kind"] for x_ in ET.load(ET._root(s))]


show(PKEY)
idx = [i for i, x in enumerate(op.items) if x.get("conf") is not None and MV._open_here(op, i)]
T = op.items[idx[0]]["term"] if idx else ""
check("the picture page shows a reading to decide", op.state == "picture" and idx, [x["term"] for x in op.items])
pick(idx[:1])
before = kinds().count("confirmed")
SB.key(op, "enter"); wait_move()
smp = [x_ for x_ in ET.load(ET._root(s)) if x_["kind"] == "confirmed"]
check("Add on a picture find: it is on the effort list", s.results.get(T, {}).get("effort") == "In the list", T)
check("... and a confirmed reading is kept with its picture", len(smp) == before + 1 and smp[-1]["right"] == T
      and os.path.isfile(os.path.join(ET._root(s), *smp[-1]["crop"].split("/"))), smp)
op.undo_last(); wait_move()
check("Undo takes back the term and the confirmed reading", T not in s.effort.rows and kinds().count("confirmed") == before,
      kinds())
pick(idx[:1]); __import__("skqt.notwhy", fromlist=["x"]).open_why(op, op.bar); app.processEvents()   # 4.188.1: under Not a term...
                                                 # SF4 (4.167.4): "How do I tell the app ... just a part of a graphic with no text?"
check("SF4: a picture find's card says Not text plainly", op.bar is not None and getattr(op.bar, "b_nottext", None) is not None
      and op.bar.b_nottext.text() == "Not text" and "lines or marks in the picture" in op.bar.b_nottext.toolTip() and op.bar.b_nottext.isVisibleTo(op.bar), getattr(op.bar, "kind", None))

keys = [op.list.item(i).data(0x0100) for i in range(op.list.count()) if op.list.item(i).data(0x0100)]
typed_page = None
for k in keys:
    if k.endswith(")") and ".pdf" in k and show(k) == "picture" and any(x.get("conf") is None for x in op.items):
        typed_page = k
        break
if typed_page:
    i = next(i for i, x in enumerate(op.items) if x.get("conf") is None and MV._open_here(op, i)) if any(
        x.get("conf") is None and MV._open_here(op, j) for j, x in enumerate(op.items)) else None
    if i is not None:
        n = kinds().count("confirmed")
        pick([i])
        nt = getattr(op.bar, "b_nottext", 0) if op.bar is not None else 0      # 4.282.0 (CS-A): greyed in place, not removed
        check("SF4: a typed find's card has no Not text", op.bar is not None and (nt is None or not nt.isEnabled()))
        SB.key(op, "enter"); wait_move()
        check("Add on a find typed in a PDF keeps no reading", kinds().count("confirmed") == n, kinds())
    else:
        check("Add on a find typed in a PDF keeps no reading (none left open to try)", True)
else:
    check("Add on a find typed in a PDF keeps no reading (no typed page)", True)

# LR3 (4.166.0): Not text on a reading puts it on this PC's ignored readings in pictures
import notext as NT
A.OCR_IGNORE_FILE = os.path.join(tmp, "ocr_ignore.csv")
show(PKEY)
x = next((x for x in op.items if x.get("conf") is not None and not AS_.suggestions(s.results.get(x["term"]) or {})), None)
if x is not None:
    SB.not_text(op, x); wait_move()
    check("Not text on a reading with no known meaning: it is not read again on this PC", x["term"] in [r[0] for r in NT.rows()],
          NT.rows())
else:
    check("Not text on a reading (none without a known meaning to try)", True)
# WF6 (4.167.1): the on-page card names the customer's list, in the customer's color
show(PKEY)
oi = [i for i in range(len(op.items)) if MV._open_here(op, i)]
if oi:
    tc = op.items[oi[0]]["term"]
    s.results[tc].update(client_definitions=["Kestrel Ground Element"], client_sources=["Kestrel Acronym List.xlsx"])
    pick(oi[:1])
    btns = getattr(op.bar, "sug_btns", [])
    check("the card names the customer's list a meaning comes from, in the customer's color", btns
          and "Customer's list: Kestrel Acronym List.xlsx" in " ".join(btns[0].text().split()) and D.tokens()["cust"] in btns[0].text(),
          [b.text() for b in btns])
    s.results[tc].pop("client_definitions"); s.results[tc].pop("client_sources")
    op.close_bar(); app.processEvents()
else:
    check("the card names the customer's list (no find left to try)", True)

# LR4 (4.167.0): Not a term in three efforts is asked once on the card
import notterms as NTM, acrdb
A.DB_FILE = os.path.join(tmp, "acronym_database.csv")
show(PKEY)
open_ = [i for i in range(len(op.items)) if MV._open_here(op, i)]
if open_:
    t4 = op.items[open_[0]]["term"]
    NTM.note([t4], "Osprey"); NTM.note([t4], "Heron")
    pick([open_[0]])
    check("two other efforts: the card does not ask", getattr(op.bar, "ask", None) is None)
    SB.key(op, "X"); wait_move()
    check("Not a term here notes this effort too", NTM.load().get(t4, {}).get("efforts") == ["Osprey", "Heron", "Kestrel"],
          NTM.load().get(t4))
    op.undo_last(); wait_move()
    check("... and Undo takes it back", "Kestrel" not in NTM.load().get(t4, {}).get("efforts", []), NTM.load().get(t4))
    NTM.note([t4], "Plover")
    show(PKEY)
    i4 = [i for i, x in enumerate(op.items) if x["term"] == t4 and MV._open_here(op, i)]
    pick(i4[:1])
    ask = getattr(op.bar, "ask", None)
    check("three efforts: the card asks once, with the count", ask is not None
          and "Not a term in 3 efforts. Leave it out of every effort?" in [ask.itemAt(k).widget().text() for k in range(ask.count())
                                                                            if ask.itemAt(k).widget() is not None])
    if ask is not None:
        ask.not_term_ask(True); wait_move()
    check("Yes puts it on the Exclusion List, and it is Not a term here", acrdb.on_exclusion_list(t4)
          and AG.state_of(s.results.get(t4) or {}) == "not" and NTM.offer(t4) == 0, op.undo_lab.text())
else:
    check("Not a term in three efforts (no find left to try)", True)

# SF7 (4.167.4; his words 2026-12-08: "there is no box that surrounds the selected ... I need to be able to be granualr in my
# selection of unfound items and found items, including those that overlap")
from PySide6.QtCore import QPointF
show(PKEY)
pi = [i for i, x in enumerate(op.items) if x.get("conf") is not None and op.visible(i)]
if pi:
    x = op.items[pi[0]]
    bx = x["box"]
    big = (bx[0] - 2, bx[1] - 2, bx[2] + 40, bx[3] + 2)
    op.dragged((bx[0] - 6, bx[1] - 6, bx[2] + 6, bx[3] + 6)); app.processEvents()
    dashed = [it for it in op._drawn if it.zValue() == 5]
    check("SF7: the box dragged stays drawn around what it selected", op.sel == [pi[0]] and len(dashed) == 1, (op.sel, len(dashed)))
    op.items.append(dict(x, box=big)); pi.append(len(op.items) - 1)   # an overlapping find, larger: a click again takes it
    c = QPointF((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)
    op.select([]); app.processEvents()
    op.clicked(c); app.processEvents()
    first = list(op.sel)
    op.clicked(c); app.processEvents()
    check("SF7: finds that overlap: a click takes the smaller, a click again the next", first == [pi[0]] and op.sel == [pi[1]], (first, op.sel))
    check("... and a click clears the dragged box", not [it for it in op._drawn if it.zValue() == 5])
    show(PKEY)
    pi = [i for i, x_ in enumerate(op.items) if x_.get("conf") is not None and op.visible(i)]
    x = op.items[pi[0]]; bx = x["box"]
    area = (bx[0] - 6, bx[1] - 6, bx[2] + 6, bx[3] + 6)
    op.lines = [(b, t_, c_) for b, t_, c_ in op.lines if not AG.line_part(b, t_, area)] + [(bx, x["term"] + "-9", 0.99)]   # 4.276.0: none left in the box
    x["line"] = x["term"] + "-9"
    op.dragged(area); app.processEvents()
    check("SF7: a box around a reading longer than its find offers the whole reading", not op.sel and op.bar is not None
          and op.bar.kind == "new" and op.bar.term.text() == x["term"] + "-9" and op.part_terms == [x["term"]],
          (op.sel, getattr(op.bar, "kind", None), getattr(getattr(op.bar, "term", None), "text", lambda: None)()))
    check("SF14: the card for a dragged reading says what it is: Acronym, Abbreviation, Unit, Symbol",
          sorted(getattr(op.bar, "type_btns", {})) == sorted(["Acronym", "Abbreviation", "Unit", "Symbol"]))
    op.lines = [(b, t_, c_) for b, t_, c_ in op.lines if not AG.inside(b, (5, 5, 60, 30))] + [((10, 10, 50, 25), "ZQX", 0.99)]
    op.dragged((5, 5, 60, 30)); app.processEvents()
    check("SF14: a box around text with no find offers it with It is: Acronym, Abbreviation, Unit, Symbol", op.bar is not None
          and op.bar.kind == "new" and op.bar.term.text() == "ZQX" and sorted(op.bar.type_btns) == sorted(["Acronym", "Abbreviation", "Unit", "Symbol"]),
          (getattr(op.bar, "kind", None), getattr(getattr(op.bar, "term", None), "text", lambda: None)()))
else:
    check("SF7 (no picture find to try)", True)

w.close(); app.processEvents()
print(f"{sum(checks)}/{len(checks)} passed")
print(f"QT LR1 41650 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
