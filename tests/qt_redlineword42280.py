"""4.228.0 offscreen (Nicholas 2026-12-18 19:29 MT: "I click on redlines, and it tells me to go to a document. Selecting a
document when going to documents doesn't actually do anything, but if I'm going to the redlines, it should be populating
a list already from the document, for any document that's listed for redlines"). Redlining listed only PDFs and pictures
marked To redline, so a Word file marked To redline was left off, the page said no document was marked, and Documents'
Prepare for redline marked the file and landed on that empty page. Now every document marked To redline is a row: a Word
file's Prepare makes a dated working copy in the effort's Redlines folder (the file itself is not changed); a marked
document whose file is not on this PC is listed and says so. Fictional content (Kestrel)."""
import datetime, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docintake as DI, docversions as DV, effort as E, workspace as W, redlineprep as RP, redlinecopy as RCP
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, redlinechoose as RC, usedfor as UF
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
SAMP = os.path.join(A.BASE_DIR, "test_samples")
PL = os.path.join(CD, "Kestrel_Section_L.pdf"); shutil.copy2(os.path.join(SAMP, "rfp_walk", "Section_L_print.pdf"), PL)
PW = os.path.join(CD, "Kestrel_Terms.docx"); shutil.copy2(os.path.join(SAMP, "rfp_walk", "Section_L.docx"), PW)
PW2 = os.path.join(CD, "Kestrel_Design_Note.docx"); shutil.copy2(os.path.join(SAMP, "Kestrel_Design_Note.docx"), PW2)
PG = os.path.join(CD, "Kestrel_Gone.docx"); shutil.copy2(os.path.join(SAMP, "Kestrel_Design_Note.docx"), PG)
lib0 = DV.Library(ws.p("documents")).load()
lib0.add(PL, DI.read(PL), doc_name="Section L", role="matrix", initial="L", dtype="Section L")
dW = lib0.add(PW, DI.read(PW), doc_name="Terms", role="reference")[0]["id"]
dW2 = lib0.add(PW2, DI.read(PW2), doc_name="Design note", role="reference")[0]["id"]
dG = lib0.add(PG, DI.read(PG), doc_name="Old terms", role="reference")[0]["id"]
lib0 = DV.Library(ws.p("documents")).load()
lib0.set_returns(dW, ["redline"]); lib0.set_returns(dG, ["redline"])
os.remove(PG)
before = open(PW, "rb").read()

lib = DV.Library(ws.p("documents")).load()
got = RP.sources(lib)
check("a Word file marked To redline is a source", [r[0] for r in got if r[0] == dW] == [dW] and
      next(r for r in got if r[0] == dW)[3] == "word", got)
check("a marked document whose file is not on this PC is listed too, with no path", any(r[0] == dG and r[3] == "missing" for r in got), got)
check("what is not marked is still left out", all(r[0] not in (dW2,) for r in got), got)

app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
w.go("redline"); app.processEvents()
pg = w.redline_page
names = [pg.table.item(r, 0).text() for r in range(pg.table.rowCount())]
check("Redlining lists the marked Word file at once, not the empty page", "Terms" in names and pg.table.isVisibleTo(w)
      and not pg.empty.isVisibleTo(w), names)
check("... on one page with no tabs (4.354.0)", w._tab_keys == [], w._tab_keys)
rG = next(i for i, r in enumerate(pg.rows) if r[0] == dG)
check("the document whose file is gone says so", "not on this PC" in pg.table.item(rG, 2).text(), pg.table.item(rG, 2).text())
check("... and Prepare on it says so, making nothing", pg.prepare(rG) is None and "not on this PC" in w.statusBar().currentMessage(), w.statusBar().currentMessage())

rW = next(i for i, r in enumerate(pg.rows) if r[0] == dW)
out = pg.prepare(rW); app.processEvents()
check("Prepare on the Word file makes a dated working copy in the effort's Redlines folder", out and os.path.isfile(out)
      and os.path.basename(out) == f"Kestrel_Terms - redline copy - {datetime.date.today().isoformat()}.docx", out)
check("... the file itself is not changed", open(PW, "rb").read() == before)
check("... the copy is the same Word file", out and open(out, "rb").read() == before)
check("... and the row says it is prepared", pg.table.item(rW, 2).text().startswith("Prepared"), pg.table.item(rW, 2).text())
check("... the copy knows its source", (RCP.sidecar(out) or {}).get("source") == "Kestrel_Terms.docx", RCP.sidecar(out))
with open(out, "ab") as f:
    f.write(b"marked up")                                 # his markup in the working copy
again = pg.prepare(rW); app.processEvents()
check("Prepare again never writes over a working copy: a new one beside it", again and again != out and os.path.isfile(again)
      and open(out, "rb").read().endswith(b"marked up") and again.endswith(" (2).docx"), again)
check("... and the row reads the newest", RP.state(os.path.dirname(out), PW)["copy"] == again)
cp = w.rcheck_page if hasattr(w, "rcheck_page") else None
if cp is not None:
    cp.refresh()
    check("Check lists the working copy", cp.copy.findData(out) >= 0)
    check("... and Check the copy says a Word copy holds every word, pointing to the returned redline",
          cp.check_copy(out) is None and "returned redline" in w.statusBar().currentMessage(), w.statusBar().currentMessage())

rows = RC.candidates(w)
check("Select a Document... offers an unmarked Word file", dW2 in [r[0] for r in rows], rows)

w.go("library"); app.processEvents()
lp = w.library_page; lp.refresh(); app.processEvents()
UF.toggle(lp, "redline", ids=[dW2]); w.go("redline"); ok = pg.select(dW2); app.processEvents()
check("a Word file marked Redline to return on Documents is a row on Redlining", ok and w.stack.currentWidget() is pg
      and pg.rows[pg.table.currentRow()][0] == dW2, (ok, pg.table.currentRow()))
w.close()
print(f"REDLINE WORD 42280 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
