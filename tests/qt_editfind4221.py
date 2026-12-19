"""EF1 (4.221.0) offscreen: Edit the find on the decision card (his words 2026-12-17 15:29 MT: "Also if I have 18 SDS and
it finds SDS. I want to be able to select 18 SDS and change the find to 18 SDS. Maybe like an edit the find option where I
select the new find for that item?"). Edit the find... (was Fix the reading) takes the longer term typed or highlighted on
the page; SDS inside 18 SDS moves to it, SDS written alone stays a find of SDS, and every later read of the effort holds it
(PT-A). A misread still reads as before. Fictional (the Kestrel set) and invented terms."""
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
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrdecide as DC, decidecard as DD
import acrheld as H
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- 0. the rule, with no window
check("a longer term that holds the find as a piece (18 SDS for SDS, OC-N for OC)", DC.longer("SDS", "18 SDS")
      and DC.longer("OC", "OC-N") and DC.longer("SDS", "18SDS"))
check("... not a misreading or a word that only shares letters (SDS to SBS, SDS in SDSX)", not DC.longer("SDS", "SBS")
      and not DC.longer("SDS", "SDSX") and not DC.longer("SDS", "SDS") and not DC.longer("SDS", ""))

A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
d = docx.Document()
d.add_heading("1. SCOPE", 1)
d.add_paragraph("The pump bay holds 18 SDS beside the rack. Each SDS sheet sits in the QVRP binder.")
d.add_heading("2. DELIVERY", 1)
d.add_paragraph("The binder ships with 18 SDS and the HZQT plan.")
SOW = os.path.join(tmp, "Kestrel_Edit_SOW.docx"); d.save(SOW)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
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


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton) if b.isVisibleTo(bar)] if bar is not None else []


s = scan([SOW])
n0 = (s.results.get("SDS") or {}).get("count") or 0
check("the read finds SDS, inside 18 SDS and alone", n0 >= 3 and "18 SDS" not in s.results, s.results.get("SDS"))
show("SCOPE")
b = pick("SDS")
check("the card offers Edit the find... (was Fix the reading), with what it does on hover", b is not None
      and "Edit the find..." in labels(b) and "Fix the reading" not in labels(b) and "18 SDS" in b.b_fix.toolTip(), labels(b))
SB.key(op, "F"); app.processEvents()
check("F opens it with the find in the box", b.fix_w.isVisibleTo(b) and b.cand.text() == "SDS")
cur = op.text.textCursor()
plain = op.text.toPlainText()
at = plain.index("18 SDS")
cur.setPosition(at); cur.setPosition(at + len("18 SDS"), QTextCursor.KeepAnchor); op.text.setTextCursor(cur)
op.text_selected(); app.processEvents()
check("highlighting 18 SDS on the page puts it in the box; the card stays on the find", b.cand.text() == "18 SDS"
      and op.bar is b and b.fix_w.isVisibleTo(b), (b.cand.text(), op.bar is b))
check("... the buttons say Add 18 SDS, not Fix (it is no misreading)", b.fix_add.text() == "Add 18 SDS to effort list"
      and b.four["add"].text() == "Add to effort list", (b.fix_add.text(), b.four["add"].text()))
check("... and the line under the box says SDS alone is still found", "everywhere in this effort" in b.fix_hint.text()
      and "alone is still found" in b.fix_hint.text(), b.fix_hint.text())
b.fix_add.click(); app.processEvents()
row = (s.effort.rows.get("18 SDS") or {})
check("18 SDS is on the effort list", row.get("Status") == E.IN, row)
check("... with the two places it is written, not SDS's lone use", (s.results.get("18 SDS") or {}).get("count") == 2,
      s.results.get("18 SDS"))
check("SDS keeps its one use alone, still a find (not Not a term, not part of 18 SDS)",
      (s.results.get("SDS") or {}).get("count") == n0 - 2 and not (s.results.get("SDS") or {}).get("part_of")
      and (s.effort.rows.get("SDS") or {}).get("Status") != E.NOT, (s.results.get("SDS"), s.effort.rows.get("SDS")))
check("nothing is kept as a misread on this PC", not os.path.exists(A.OCR_FIXES_FILE)
      or "18 SDS" not in open(A.OCR_FIXES_FILE, encoding="utf-8-sig").read())
said = str(getattr(op, "said", "")) + " " + " ".join(str(x) for x in getattr(op, "lines", []) or [])
s = scan([SOW])
check("the next read holds it: 18 SDS twice, SDS once", (s.results.get("18 SDS") or {}).get("count") == 2
      and (s.results.get("SDS") or {}).get("count") == 1, (s.results.get("18 SDS"), s.results.get("SDS")))

# ---- a misreading still reads as before
show("SCOPE")
b = pick("QVRP")
SB.key(op, "F"); app.processEvents()
b.cand.setText("QVRB"); app.processEvents()
check("a misreading (QVRP to QVRB): the buttons read Fix and..., the line says the corrected read is kept",
      b.fix_add.text() == "Fix and add to effort list" and b.fix_hint.text() == DC.FIX_HINT, (b.fix_add.text(), b.fix_hint.text()))
b.fix_add.click(); app.processEvents()
check("... QVRB is listed and QVRP is Not a term, as before", (s.effort.rows.get("QVRB") or {}).get("Status") == E.IN
      and (s.effort.rows.get("QVRP") or {}).get("Status") == E.NOT, (s.effort.rows.get("QVRB"), s.effort.rows.get("QVRP")))
check("with Edit the find closed, a highlight goes back to the page as before", not DD.take_selection(op, "HZQT plan"))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
