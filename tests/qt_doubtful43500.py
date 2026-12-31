"""4.350.0 offscreen (HP-D, open item 271; his card 2026-12-24 15:25 MT: "A Doubtful filter, hardest first"): Decide's Filter > Show >
Doubtful lists only the terms with a place held, by reason, the least sure picture reading first. No percentage. Fictional content."""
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
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
import acrdoubt as DB
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\n"
             "KQV,Kestrel Quality Vault,Acronym,Include\nKQV,Kestrel Quick Vehicle,Acronym,Include\nKQV,Kestrel Quiet Valve,Acronym,Include\n")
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


SOW = make("Kestrel_A_SOW.docx", [("1. SCOPE", "The Preliminary Design Review (PDR) is held first. The KTX runs."), ("2. PLAN", "The KTX and the KRM run daily."), ("3. END", "The KQV closes.")])
ICD = make("Kestrel_B_ICD.docx", [("1. BOX", "The PDR stores frames. The Payload Data Recorder (PDR) has two ports."), ("2. PARTS", "The KQV is stored. The KRM and the KTX are read.")])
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


s = scan([SOW, ICD])
from skqt import acrdecidetab as DT, acrfilter as FI, acrlayout as AL

names = [ap.show_box.itemText(i) for i in range(ap.show_box.count())]
check("Show has Doubtful, after To decide's kinds", any(x.startswith("Show: Doubtful") for x in names), names)
k = ap.show_box.findData(AL.DOUBT)


def doubtful():
    FI._pick_show(ap, ap.show_box.findData(AL.DOUBT)); app.processEvents()
    return list(ap.terms)


check("nothing on the list yet: none is in doubt, and the page says so", doubtful() == [] and ap.showing.text().startswith("Nothing left in doubt") and ap.showing.isVisibleTo(ap), (ap.terms, ap.showing.text()))
FI.back(ap); app.processEvents()
check("Back shows every term to decide again", len(ap.terms) >= 4, ap.terms)
sow = s.results["PDR"]["locations"]
s.add(["PDR"], "Preliminary Design Review"); DB.added(s, ["PDR"], DB.AG.place_of(next(x for x in sow if "SOW" in x)))
s.add(["KQV"], "Kestrel Quality Vault"); DB.added(s, ["KQV"], DB.AG.place_of(next(x for x in s.results["KQV"]["locations"] if "SOW" in x)))
s.add(["KTX"], "Kestrel Transfer"); s.add(["KRM"], "Kestrel Relay Mode")
DB.added(s, ["KTX", "KRM"], DB.AG.place_of(next(x for x in s.results["KTX"]["locations"] if "PLAN" in x)))
for t, c in (("KTX", 0.62), ("KRM", 0.31)):
    s.results[t]["read_conf"] = {x: [c, f"{t} line"] for x in s.results[t]["locations"] if "ICD" in x}
ap.fill(); app.processEvents()
check("four are held", set(DB.terms(s)) == {"PDR", "KQV", "KTX", "KRM"}, DB.holds(s))
got = doubtful()
check("Doubtful: only those, by reason, the least sure reading first", got == ["KRM", "KTX", "PDR", "KQV"], got)
said = [ap.table.item(i, 5).text() for i in range(len(got))]
check("... each row says why, and no percentage", said[0] == said[1] == DB.READ and said[2] == "Spelled out here as Payload Data Recorder" and said[3] == DB.SEVERAL and not any("%" in x or "0." in x for x in said), said)
check("... in a column that is seen, with the Term, and has the room", not ap.table.isColumnHidden(5) and ap.table.horizontalHeaderItem(5).text() == "Why" and ap.table.isColumnHidden(2)
      and ap.table.columnWidth(5) > ap.table.columnWidth(0), (ap.table.columnWidth(0), ap.table.columnWidth(5)))
tall = ap.table.rowHeight(2)
check("... a reason longer than its column wraps, and the row is as tall as it (D48, 6)", tall >= ap.table.fontMetrics().height() * 2, (tall, ap.table.columnWidth(5)))
check("... the Filter button and the count say it", ap.b_filter.text() == "Filter: Doubtful" and any(ap.show_box.itemText(i) == "Show: Doubtful (4)" for i in range(ap.show_box.count())), ap.b_filter.text())
m = FI.menu(ap)
check("... it is ticked in the menu", [a.text() for a in m.sub_show.actions() if a.isChecked()] == ["Doubtful (4)"], [a.text() for a in m.sub_show.actions()])
DT.go_term(ap, "KRM"); app.processEvents()
check("a click opens the place in doubt, with its card", "ICD" in op.key and op.bar is not None and op.bar.held["why"] == "read", op.key)
op.bar.main.click(); app.processEvents()
check("one answered leaves the list", ap.terms == ["KTX", "PDR", "KQV"], ap.terms)
from skqt import acrextras as AX, acrmove as MV
check("... and the next hardest is opened", op.bar is not None and op.bar.terms == ["KTX"] and op.bar.held is not None, op.bar and op.bar.terms)
MV.undo_last(op); app.processEvents()
check("... Undo brings it back, first", ap.terms and ap.terms[0] == "KRM", ap.terms)
DT.go_term(ap, "KRM"); DT.next_to_decide(ap); app.processEvents()
check("Next to Decide goes down the list", op.bar.terms == ["KTX"], op.bar.terms)
MV.skip(op); app.processEvents()
check("... and one skipped goes on to the next", op.bar.terms == ["PDR"], op.bar and op.bar.terms)
op.bar.keys["1"](); op.bar.main.click(); app.processEvents()
check("... after PDR, KQV; what was skipped is not opened again", op.bar.terms == ["KQV"], op.bar and op.bar.terms)
MV.undo_last(op); app.processEvents()
AX.sort_by(ap, 0); app.processEvents()
check("a heading clicked still sorts by it", ap.terms == sorted(ap.terms, key=str.casefold), ap.terms)
AX.sort_by(ap, 5); app.processEvents()
check("... and Status goes back to hardest first", ap.terms == ["KRM", "KTX", "PDR", "KQV"], ap.terms)
if os.environ.get("SHOT"):
    w.grab().save(os.path.join(os.environ["SHOT"], "doubtful.png"))
FI.back(ap); app.processEvents()
check("Back: the usual columns", ap.table.isColumnHidden(5) and ap.table.horizontalHeaderItem(5).text() == "Status" and not ap.table.isColumnHidden(2))
check("... and the usual words in Status", "place" in ap.table.item(ap.terms.index("PDR"), 5).text(), ap.terms)
FI.back(ap); app.processEvents()
check("Back: the rows are their usual height again", all(ap.table.rowHeight(i) == ap.table.verticalHeader().defaultSectionSize() for i in range(ap.table.rowCount())))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
