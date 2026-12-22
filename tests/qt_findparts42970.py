"""FP-A (4.297.0) offscreen: a tab for each part of a find on the Decision Card (his words 2026-12-22 15:21 MT: "I want to be
able to pick what I want to add it to the list but I want to assign the full find as not a term or something [...] being
able to do more than one assignment to finds or parts of finds"; his card 15:35 MT: "One card, a tab for each part").
Invented terms, fictional file."""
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


SOW = make("Kestrel_Parts_SOW.docx", [
    ("1. SCOPE", "The contractor shall mount the QXH-MLV bracket beside the rack. The ZQPM unit is tested."),
    ("2. DELIVERY", "The QXH-MLV bracket ships with one cable. The JovMon rack follows."),
    ("3. POWER", "Jov runs on its own supply. One MLV is spare and the KTVX link is up.")])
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


import acrlater as LT
import acrsought as SO
from skqt import cardmin as CM, acrdecide as DC, decidecard as DD


def tabs():
    return [b.text() for b in getattr(op.bar, "tab_btns", {}).values()] if op.bar is not None else None


def lit():
    return op.bar.terms[0] if op.bar is not None else None


def tab(t):
    op.bar.tab_btns[t].click(); app.processEvents()
    return op.bar


def add():
    op.bar.main.click(); app.processEvents(); op.wait(); app.processEvents()


def boxed():
    return sorted((x["term"], AG.state_of(s.results[x["term"]])) for x in op.items if not x.get("behind") and not x.get("tabspot"))


# ---- the tabs
check("the parts of a find: split at a space, / and -, each with a letter; an ordinary word is no part", KP.split_pieces("LH MLG") == ["LH", "MLG"]
      and KP.split_pieces("ZFT/ZOT") == ["ZFT", "ZOT"] and KP.split_pieces("KTVX-8") == ["KTVX"] and KP.split_pieces("ZQPM") == []
      and KP.split_pieces("MLG load") == ["MLG"], (KP.split_pieces("LH MLG"), KP.split_pieces("MLG load")))
show("SCOPE"); b = pick("ZQPM")
check("a find with no parts shows no tabs", b is not None and not getattr(b, "tab_btns", None))
found = set(s.results)
b = pick("QXH-MLV")
check("a tab for each part, the full find, and + Part", tabs() == ["QXH", "MLV", "QXH-MLV  full"] and b.b_part.text() == "+ Part", tabs())
check("the full find is lit first", lit() == "QXH-MLV" and "QXH-MLV" in b.tab_says.text() and "3 of 3" in b.tab_says.text(), b.tab_says.text())
check("the tick boxes under Add are gone", not hasattr(b, "whole_box") or b.whole_box is None)
b = tab("MLV")
check("MLV lit: the card works on MLV, titled by the full find", lit() == "MLV" and "Deciding" in b.tab_says.text() and "2 of 3" in b.tab_says.text()
      and "QXH-MLV" in b.title.text(), (lit(), b.tab_says.text(), b.title.text()))
check("... looking at a part makes no find of it", not [t for t, d in s.results.items() if t not in found and AG._real(t, d)])
op.select([]); app.processEvents()
check("... and leaving it leaves nothing behind", set(s.results) == found, sorted(set(s.results) ^ found))

# ---- MLV added, the full find Not a term, QXH left
pick("QXH-MLV"); n0 = len(ap.session.results)
b = tab("MLV"); b.typed.setText("Kestrel Main Lift Valve"); b.typed.textEdited.emit(b.typed.text()); add()
check("MLV is In the list with its meaning", state("MLV") == "list" and s.effort.rows["MLV"]["Definition"] == "Kestrel Main Lift Valve")
check("... found at all three places at once, no scan", len(s.results["MLV"]["locations"]) == 3, s.results["MLV"]["locations"])
check("... then QXH, the next unanswered part, is lit", lit() == "QXH" and tabs()[1] == "\u2713 MLV  Added", (lit(), tabs()))
b = tab("QXH-MLV")
check("... it is the find selected on the page, once", [x["term"] for x in op.items if x.get("tabspot")] == ["QXH-MLV"]
      and op.items[op.sel[0]]["term"] == "QXH-MLV", [(x["term"], x.get("tabspot")) for x in op.items])
check("the full find has no answer yet", tabs()[2] == "QXH-MLV  full" and state("QXH-MLV") == "decide", tabs())
b.why["effort"].click(); app.processEvents(); op.wait(); app.processEvents()
check("the full find is Not a term, MLV stays In the list", (state("QXH-MLV"), state("MLV")) == ("not", "list"), (state("QXH-MLV"), state("MLV")))
check("... QXH was never answered: no find of its own", "QXH" not in s.results)
check("... and the card goes to the next find", lit() == "ZQPM", lit())
check("MLV is boxed inside QXH-MLV", ("MLV", "list") in boxed() and "QXH-MLV" not in [t for t, _s in boxed()], boxed())
show("POWER")
check("MLV is boxed where it stands alone", ("MLV", "list") in boxed(), boxed())
show("SCOPE"); b = pick("MLV")
check("a decided part opens its find's tabs again, its answers on them", tabs() == ["QXH", "\u2713 MLV  Added", "\u2713 QXH-MLV  Not a term"], tabs())

# ---- Undo of each, back on the tab it was
op.undo_last(); app.processEvents()
check("Undo: the full find has its answer taken back, MLV stays", (state("QXH-MLV"), state("MLV")) != ("not", "list")
      and state("MLV") == "list" and lit() == "QXH-MLV", (state("QXH-MLV"), state("MLV"), lit()))
b = tab("QXH-MLV"); b.why["effort"].click(); app.processEvents(); op.wait(); app.processEvents()
s = scan([SOW])
check("both hold after Scan again", (state("QXH-MLV"), state("MLV")) == ("not", "list"), (state("QXH-MLV"), state("MLV")))
check("... MLV still at its three places", len(s.results["MLV"]["locations"]) == 3)

# ---- a part added, the full find left: tied to it, not offered again; Undo takes the lot back
s.set_status(["QXH-MLV"], "Not a term"); s.list_remove(["QXH-MLV"]); s.list_remove(["MLV"])
s.rules_extra = {}; s.forms = {}
s = scan([SOW]); show("SCOPE")
before = (sorted(s.results), dict(s.forms), dict(s.rules_extra))
b = pick("QXH-MLV"); tab("QXH"); add()
check("QXH added first: the full find is tied to it", state("QXH-MLV") == "tied" and s.forms.get("QXH-MLV") == "QXH", state("QXH-MLV"))
check("... MLV is lit next", lit() == "MLV", lit())
op.undo_last(); app.processEvents()
check("Undo takes it all back, on the QXH tab", (sorted(s.results and [t for t, d in s.results.items() if not d.get("tab")]), dict(s.forms), dict(s.rules_extra)) == before
      and lit() == "QXH" and "QXH" not in s.effort.rows, (s.forms, s.rules_extra, lit()))
tab("QXH"); add(); add()
check("both parts added: the full find is lit last", lit() == "QXH-MLV" and {"QXH", "MLV"} <= set(s.effort.rows), (lit(), sorted(s.effort.rows)))
pick("ZQPM")
check("... left unanswered, it stays tied to QXH and is not to decide", state("QXH-MLV") == "tied", state("QXH-MLV"))
b = pick("QXH"); tab("QXH-MLV"); add()
check("the full find can be added as well", state("QXH-MLV") == "list" and "QXH-MLV" not in s.forms, state("QXH-MLV"))
show("SCOPE")
check("... and takes its spot, as a term on the list does", ("QXH-MLV", "list") in boxed() and "QXH" not in [t for t, _s in boxed()], boxed())

# ---- Pick letters keeps a part of a find with no marks; the full find can then be Not a term
show("DELIVERY"); b = pick("JovMon")
check("JovMon has no tabs (no parts)", b is not None and not getattr(b, "tab_btns", None))
KB.open_pieces(op, b, "JovMon"); b.keep_typed.setText("Jov"); app.processEvents(); b.keep_main.click(); app.processEvents()
check("Jov kept: its card has tabs, JovMon Kept as Jov", lit() == "Jov" and tabs() == ["Jov", "\u2713 JovMon  Kept as Jov"], (lit(), tabs()))
b = tab("JovMon"); b.why["effort"].click(); app.processEvents(); op.wait(); app.processEvents()
check("JovMon is Not a term and Jov is next to decide", state("JovMon") == "not" and state("Jov") == "decide" and lit() == "Jov", (state("JovMon"), state("Jov"), lit()))
add()
check("Jov In the list, JovMon Not a term", (state("Jov"), state("JovMon")) == ("list", "not"))
show("POWER")
check("Jov is boxed on the page where it stands alone", ("Jov", "list") in boxed(), boxed())
s = scan([SOW])
check("... both hold after Scan again", (state("Jov"), state("JovMon")) == ("list", "not"), (state("Jov"), state("JovMon")))

# ---- + Part
s.list_remove(["QXH-MLV"]); s.list_remove(["QXH"]); s.list_remove(["MLV"]); s.rules_extra = {}; s.forms = {}
s = scan([SOW]); show("SCOPE"); b = pick("QXH-MLV"); b.b_part.click(); app.processEvents()
b.keep_typed.setText("XH-M"); app.processEvents()
check("+ Part opens Pick letters to open a tab, not to keep", b.keep_main.text() == "Decide XH-M" and not b.keep_each.isVisible(), b.keep_main.text())
b.keep_main.click(); app.processEvents()
check("... the part has its tab, lit", lit() == "XH-M" and tabs()[2] == "XH-M" and state("QXH-MLV") == "decide", (lit(), tabs()))

# ---- author review and the Quick Bar
b = tab("MLV"); b.typed.setText(""); DC.press(op, b, "later", "author"); app.processEvents()
check("a part marked for Author review is a find to decide, marked", "MLV" in LT.marks(s) and state("MLV") == "decide" and not s.results["MLV"].get("tab"))
check("... its tab says so", any(t.startswith("\u2713 MLV") for t in tabs() or []), tabs())
op.undo_last(); app.processEvents()
check("... Undo takes the mark and the find off", "MLV" not in LT.marks(s) and lit() == "MLV",
      (LT.marks(s), s.results.get("MLV"), lit()))
op.select([]); app.processEvents()
check("... MLV is a find only where the scan found it", len(s.results["MLV"]["locations"]) == 1, s.results["MLV"]["locations"])
b = pick("QXH-MLV"); b = tab("MLV"); b.why["here"].click(); app.processEvents(); op.wait(); app.processEvents()
check("Not a term on this page only, on a part: still a find elsewhere", state("MLV") == "decide" and not any("SCOPE" in l for l in s.results["MLV"]["locations"])
      and len(s.results["MLV"]["locations"]) == 2, s.results["MLV"]["locations"])
op.undo_last(); app.processEvents(); op.select([]); app.processEvents()
check("... and Undo", len(s.results["MLV"]["locations"]) == 1, s.results["MLV"]["locations"])
CM.minimize(op); app.processEvents(); show("SCOPE"); b = pick("QXH-MLV")
check("the Quick Bar answers the full find", lit() == "QXH-MLV" and op.quick is not None and op.quick.isVisible())
op.quick.btns["add"].click(); app.processEvents()
check("... and goes to the next find", state("QXH-MLV") == "list" and lit() != "QXH-MLV", (state("QXH-MLV"), lit()))
CM.expand(op)

# ---- the app started after the scan: the text is read again off the window's thread
op.undo_last(); app.processEvents(); show("SCOPE"); SO.TEXTS.clear()
pick("QXH-MLV"); tab("MLV"); add()
t0 = time.time()
while len(s.results["MLV"]["locations"]) < 3 and time.time() - t0 < 30:
    app.processEvents(); time.sleep(0.02)
check("with no text in memory MLV is still found everywhere, a moment later", len(s.results["MLV"]["locations"]) == 3, s.results["MLV"]["locations"])
check("... the card open stays open", lit() == "QXH" and op.bar.isVisible(), lit())

# ---- a term typed on the card is looked for too
show("SCOPE"); op.select([]); r0 = dict(s.rules_extra)
SB.add_words(op, "KTVX link", "Acronym", "Kestrel link"); app.processEvents()
check("a term typed on the card is boxed on its other page at once", any("POWER" in l for l in s.results["KTVX link"]["locations"]),
      s.results["KTVX link"]["locations"])

# ---- a PDF page drawn before the part was a term: boxed at once on it, and on its other page
from pdfmake import make_pdf
PDF = os.path.join(tmp, "Kestrel_Parts_Annex.pdf")
make_pdf(PDF, [["The WXH-GLV bracket is mounted."], ["One GLV is spare. The ZQPM unit is near the WXH-GLV bracket."]])
s = scan([PDF])
show("p.2"); show("p.1"); b = pick("WXH-GLV"); b = tab("GLV"); DD.open_all(op, b); app.processEvents()
b.all_add.click(); app.processEvents(); op.wait(); app.processEvents()
check("every meaning's Add works on the lit tab", state("GLV") == "list")
pick("ZZZ")
check("GLV is boxed on the PDF page in view, inside WXH-GLV", any(x["term"] == "GLV" and x.get("in_find") for x in op.items), boxed())
show("p.2")
got = [x["box"] for x in op.items if x["term"] == "GLV"]
check("... and twice on the page drawn before, alone and inside the find", len(got) == 2, (len(got), boxed()))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
