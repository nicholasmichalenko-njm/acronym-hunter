"""KE1 offscreen: keep two parts of a find, each on its own (his words 2026-12-21 16:42 MT: "sometimes it find something
like LH MLG but I can't keep both as separate. I can only keep one at a time. I need to be able to keep both as separate
if I choose while not choosing to keep LH MLG as one"). On Pick letters..., the whole find picked keeps each part as its
own find to decide; two parts of a longer find offer Keep X and Y on their own beside Keep X-Y; the find as written is not
kept as one term; Undo takes it all back. Invented terms, fictional file."""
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
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrkeepbar as KB, acrmove as MV
import acrkeep as KP
import acrpages as AG
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- 0. the rule, with no window
check("the whole of LH MLG picked: LH and MLG, each on its own", KP.parts_each("LH MLG", [0, 2]) == ["LH", "MLG"])
check("... and of a slash or a hyphen find", KP.parts_each("QXH/MLV", [0, 2]) == ["QXH", "MLV"] and KP.parts_each("QXH-MLV", [0, 2]) == ["QXH", "MLV"])
check("... pieces side by side stay one part, so T2MDS and FY27 give no two parts", KP.parts_each("T2MDS", [0, 1, 2]) == []
      and KP.parts_each("FY27", [0, 1]) == [])
check("... a part with no letter is not a part (LH 2 MLG keeps LH and MLG)", KP.parts_each("LH 2 MLG", [0, 2, 4]) == ["LH", "MLG"])
check("... one piece picked is not two parts", KP.parts_each("LH MLG", [0]) == [] and KP.parts_each("LH MLG", []) == [])
check("... two of three: GSFC and STD of GSFC-STD-7000", KP.parts_each("GSFC-STD-7000", [0, 2]) == ["GSFC", "STD"]
      and KP.part_of("GSFC-STD-7000", [0, 2]) == "GSFC-STD")

A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


SOW = make("Kestrel_KeepEach_SOW.docx", [
    ("1. SCOPE", "The contractor shall mount the QXH-MLV bracket beside the rack. The ZWQ-PTR-12 relay is tested."),
    ("2. DELIVERY", "The QXH-MLV bracket ships with one cable.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW])
w.status = lambda text, *a, **k: None


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


def state(t):
    return AG.state_of(s.results.get(t) or {})


def open_pick(term):
    b = pick(term)
    btn = [x for x in b.findChildren(QPushButton) if x.text() == KB.PART] if b is not None else []
    if btn:
        btn[0].click(); app.processEvents()
    return b


check("the scan finds QXH-MLV as one find to decide", state("QXH-MLV") == "decide", sorted(s.results))
show("SCOPE")
b = open_pick("QXH-MLV")
check("Pick letters... opens with QXH and MLV picked (the letters in front): Keep QXH and MLV on their own, no empty Keep",
      b is not None and sorted(b.piece_btns) == [0, 2] and b.keep_main.isEnabled()
      and b.keep_main.text() == "Keep QXH and MLV on their own" and not b.keep_each.isVisible(), (b.keep_main.text() if b else None))
check("... and says what it does", "QXH and MLV are each a find to decide" in b.keep_says.text()
      and "QXH-MLV is not kept as one term" in b.keep_says.text(), b.keep_says.text())
b.piece_btns[2].click(); app.processEvents()
check("MLV left out: Keep QXH, as before", b.keep_main.text() == "Keep QXH" and not b.keep_each.isVisible(), b.keep_main.text())
b.piece_btns[2].click(); app.processEvents()
b.keep_typed.setText("MLV"); app.processEvents()
check("a typed part still wins: Keep MLV", b.keep_main.text() == "Keep MLV", b.keep_main.text())
b.keep_typed.setText(""); app.processEvents()
was = (dict(s.forms), set(s.results))
SB.key(op, "enter"); app.processEvents()
check("Enter: QXH and MLV are each a find to decide", "MLV" in s.results and state("QXH") == "decide" and state("MLV") == "decide",
      (state("QXH"), state("MLV")))
check("... QXH-MLV is not kept as one term and is not offered again", state("QXH-MLV") == "tied" and "QXH-MLV" not in s.effort.rows)
check("... both are found where QXH-MLV is, on both pages", len(s.results["QXH"]["locations"]) == 2
      and sorted(s.results["MLV"]["locations"]) == sorted(s.results["QXH-MLV"]["locations"]),
      (s.results["QXH"].get("locations"), s.results["MLV"].get("locations")))
check("... one line with Undo says what happened", "QXH and MLV are kept from QXH-MLV, each on its own" in op.undo_lab.text(),
      op.undo_lab.text())
check("... a card opens to decide the first part", op.bar is not None and op.bar.kind == "decide" and op.bar.terms[0] in ("QXH", "MLV"),
      (op.bar.kind if op.bar else None))
op.undo_last(); app.processEvents()
check("Undo: QXH-MLV is its own find again; QXH and MLV are gone", (dict(s.forms), set(s.results)) == was and state("QXH-MLV") == "decide",
      (s.forms, sorted(set(s.results) ^ was[1])))

# ---- two parts of a longer find: Keep ZWQ-PTR as before, or each on its own
b = pick("ZWQ")                                          # the scan finds ZWQ and PTR inside it: the longer find sits behind
if b is not None:
    KB.open_pieces(op, b, "ZWQ-PTR-12"); app.processEvents()
check("ZWQ-PTR-12: the letters in front picked, Keep ZWQ-PTR, and Keep ZWQ and PTR on their own beside it",
      b is not None and b.keep_main.text() == "Keep ZWQ-PTR" and b.keep_each.isVisible()
      and b.keep_each.text() == "Keep ZWQ and PTR on their own", (b.keep_main.text(), b.keep_each.text()) if b else None)
b.keep_each.click(); app.processEvents()
check("... on their own: ZWQ and PTR each to decide, ZWQ-PTR-12 not offered again", "PTR" in s.results and state("ZWQ") == "decide" and state("PTR") == "decide"
      and state("ZWQ-PTR-12") == "tied" and "ZWQ-PTR" not in s.results, sorted(s.results))
d = op.bar
if d is not None and d.kind == "decide":
    SB.key(op, "enter"); app.processEvents(); op.wait(); app.processEvents()
check("deciding one part leaves the other to decide", sorted(state(t) for t in ("ZWQ", "PTR")) == ["decide", "list"],
      (state("ZWQ"), state("PTR")))

# ---- the space find of his photo (a picture find), at the session level
s.results["LH MLG"] = dict(s.results["QXH-MLV"], locations=list(s.results["QXH-MLV"]["locations"]), status="Needs Review")
kept, back = KP.keep_each(s, "LH MLG", KP.parts_each("LH MLG", [0, 2]))
check("LH MLG: LH and MLG each a find to decide, LH MLG not kept as one", kept == ["LH", "MLG"] and state("LH") == "decide"
      and state("MLG") == "decide" and state("LH MLG") == "tied", (kept, state("LH"), state("MLG"), state("LH MLG")))
s.save()
s = scan([SOW])
check("... MLG is still a find to decide after a scan", state("MLG") == "decide", state("MLG"))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
