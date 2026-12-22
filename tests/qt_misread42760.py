"""MR-A (4.276.0, open item 219; claude/stationkeeper-acronyms-direction.md, "Misread: one click to ignore a read that is
wrong"; his words 2026-12-21 15:53 MT: "I agree with the misread ignore"; his cards 15:55 MT: "Ignore it, keep the
picture", "First on the Never a term row"). Offscreen: Misread is first on the card's Never a term row, only for a find
read from a picture; one click marks it Not a term in this effort, puts nothing on a shared list or this PC's misread
fixes, and keeps its picture as a misread line with the right text blank; Undo takes both back. While Edit the find has
text, Misread, Ordinary word and the Exclusion lists wait. Where training data may not be kept, the find is still marked
and nothing is kept. The Kestrel set and invented readings."""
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


def misreads():
    return [x_ for x_ in ET.load(ET._root(s)) if x_["kind"] == "misread"]


def fixes_text():
    return open(A.OCR_FIXES_FILE, encoding="utf-8").read() if os.path.isfile(A.OCR_FIXES_FILE) else ""


from skqt import notwhy as NW, decidecard as DD
show(PKEY)
idx = [i for i, x in enumerate(op.items) if x.get("conf") is not None and MV._open_here(op, i)]
T = op.items[idx[0]]["term"] if idx else ""
check("the picture page shows a reading to decide", op.state == "picture" and idx, [x["term"] for x in op.items])
b = pick(idx[:1])
keys = list(getattr(b, "why", {}))
never = [k for k in keys if k in ("misread", "ordinary", "excl_effort", "excl_every", "nottext")]
check("Misread is on the card, first on the Never a term row", never[:1] == ["misread"] and b.why["misread"].text() == "Misread",
      never)
check("... its hover tip names it and says what it does (CS-A)", b.why["misread"].toolTip() == "Misread: " + NW.SAYS["misread"][1]
      and "Training library" in b.why["misread"].toolTip(), b.why["misread"].toolTip())

# (d) while Edit the find has text, Misread, Ordinary word and both Exclusion lists wait
b.cand.setText("TURNBUCKLE"); app.processEvents()
waiting = {k: b.why[k].isEnabled() for k in ("misread", "ordinary", "excl_every", "doc") if k in b.why}
check("a fix typed in Edit the find: Misread, Ordinary word, Exclusion list and This document wait",
      waiting and not any(waiting.values()), waiting)
check("... and say why in their hover tip", "Fix and" in b.why["ordinary"].toolTip(), b.why["ordinary"].toolTip())
b.cand.setText(T); app.processEvents()
check("the box back to what was read: they can be pressed again",
      all(b.why[k].isEnabled() for k in ("misread", "ordinary", "excl_every"))
      and b.why["ordinary"].toolTip() == "Ordinary word: " + NW.SAYS["ordinary"][1], b.why["ordinary"].toolTip())

before_fix, before = fixes_text(), len(misreads())
b.why["misread"].click(); app.processEvents()
r = s.results.get(T) or {}
got = misreads()
check("Misread: Not a term in this effort", r.get("effort") == "Not a term", r.get("effort"))
import exclusionlists as XL, notext as NTX
check("... on no shared list (no Ordinary Words or Exclusion list row, not Not text, no misread fix on this PC)",
      XL.where_left_out(T, s) is None and not any(T in str(row) for row in NTX.rows()) and fixes_text() == before_fix,
      (XL.where_left_out(T, s), NTX.rows(), fixes_text()))
check("... its picture kept as a misread line with the right text blank", len(got) == before + 1 and got[-1]["read"] == T
      and got[-1]["right"] == "" and got[-1]["crop"] and os.path.isfile(os.path.join(ET._root(s), *got[-1]["crop"].split("/"))), got)
import trainlib as TLB
line = op.undo["line"] if op.undo else ""
check("... the line says so", line == f"{T}: misread, ignored in this effort. Its picture is in the Training library.", line)
check("... a blank right text teaches nothing yet", ET.to_lines(got[-1:], os.path.join(ET._root(s), ET.CROPS), save=lambda *a: 1/0) == 0)
op.undo_last(); app.processEvents()
r = s.results.get(T) or {}
check("Undo: the mark and the picture are taken back", r.get("effort") != "Not a term" and len(misreads()) == before,
      (r.get("effort"), misreads()))

# (b) where training data may not be kept, the find is still marked and nothing is kept
import secure
was_ok = secure.training_ok
secure.training_ok = lambda: False
b = pick([i for i, x in enumerate(op.items) if x.get("term") == T][:1])
b.why["misread"].click(); app.processEvents()
line = op.undo["line"] if op.undo else ""
check("no training data allowed: marked, nothing kept, the line says only the mark",
      (s.results.get(T) or {}).get("effort") == "Not a term" and len(misreads()) == before
      and line == f"{T}: misread, ignored in this effort.", (line, misreads()))
op.undo_last(); app.processEvents()
secure.training_ok = was_ok

# a find typed in a document has no misread
keys_ = [op.list.item(i).data(0x0100) for i in range(op.list.count()) if op.list.item(i).data(0x0100)]
typed = next((k for k in keys_ if ".docx" in k and "image" not in k), None)   # typed text, not a picture inside the docx (read on the PC)
if typed:
    show(typed)
    j = [i for i, x in enumerate(op.items) if x.get("conf") is None and MV._open_here(op, i)]
    b = pick(j[:1]) if j else None
    check("a find typed in a document: Misread greyed in its place (CS-A), saying why", b is not None
          and not b.why["misread"].isEnabled() and "picture" in b.why["misread"].toolTip(), typed)
else:
    check("a document page to look at", False, keys_)

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
