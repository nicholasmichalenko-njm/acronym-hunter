"""4.144.3: drafts are read without a response structure (Nicholas 2026-12-07: "Drafts are really just the documents we
place in there as drafts. If it notices a discrepancy against the response structure, fine, but it shouldn't be stopping
me"). Offscreen, on an effort with no response structure: Read the drafts with no drafts says so plainly (never "build
the response structure first"); Volume folders offers one folder for the drafts; every Word file in it is read by its
own headings and the line says why; Read another file... reads one file; Acronyms > Our drafts checks the same files.
Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, setupread as SR, docxw, draftvols as DV
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
M = getattr(w.review, "M", None) if getattr(w, "review", None) is not None else None
check("the effort has no response structure", M is None or not M.outline)
check("with no structure, the drafts have one folder", DV.volumes(M) == [DV.LOOSE])


def draft(path, heads, words):
    doc = docxw.Doc()
    for h in heads:
        doc.heading(h, 1)
        doc.rich([(" ".join(["kestrel"] * words), None)])
    doc.save(path)
    return path


w.go("drafts"); app.processEvents()
pg = w.drafts_page
rows = pg.read_all(); app.processEvents()
said = pg.sum.text()
check("Read the drafts with no drafts is not stopped for the structure", rows is not None and "structure first" not in said, said)
check("... and says plainly there are no drafts yet", said.startswith("No drafts on Documents yet"), said)
check("... the table says the folder is not set", pg.v_table.rowCount() == 1 and "No draft yet" in pg.v_table.item(0, 1).text())

F = os.path.join(tmp, "drafts"); os.makedirs(F)
a = draft(os.path.join(F, "Thermal approach.docx"), ["Thermal Approach", "Risk"], 60)
b = draft(os.path.join(F, "Plan.docx"), ["Management Plan"], 0)
open(os.path.join(F, "~$Plan.docx"), "wb").write(b"lock")
got = pg.edit_folders({DV.LOOSE: F})
check("Volume folders keeps the drafts' folder with no structure", got == {DV.LOOSE: F})
import draftoffer as DO
check("4.174.0 (DH5): ... every Word file in it is offered to Documents, lock files left out; none is read from the folder",
      sorted(os.path.basename(o["path"]) for o in DO.offers(w.ws, M)) == ["Plan.docx", "Thermal approach.docx"]
      and not any(d["file"] for d in DV.drafts(w.ws, M)) and pg.offer.isVisible())
check("... File as the next draft: each is a draft on Documents", pg.offer.file() == 2
      and sorted(os.path.basename(d["file"]) for d in DV.drafts(w.ws, M)) == ["Plan.docx", "Thermal approach.docx"])
rows = pg.read_all(); app.processEvents()
by = {os.path.basename(r["file"]): r for r in rows}
check("Read the drafts reads each by its own headings", set(by) == {"Plan.docx", "Thermal approach.docx"}
      and all(r["rep"] and r["rep"].get("own") for r in rows), [(r["file"], r["said"]) for r in rows])
ta = {s["section"]: s for s in by["Thermal approach.docx"]["rep"]["sections"]}
check("... its headings are its sections, with their words", set(ta) == {"Thermal Approach", "Risk"}
      and ta["Risk"]["words"] == 60 and ta["Risk"]["status"] == "Under way", ta)
check("... a heading with no words is Not started", by["Plan.docx"]["rep"]["sections"][0]["status"] == "Not started")
check("... the line says why it was read that way", "no response structure yet" in by["Plan.docx"]["said"].lower(), by["Plan.docx"]["said"])
pg.v_table.setCurrentCell(rows.index(by["Thermal approach.docx"]), 0); app.processEvents()
check("a draft clicked shows its sections", pg.s_table.rowCount() == 2, pg.s_table.rowCount())
one = draft(os.path.join(tmp, "elsewhere.docx"), ["Past Performance"], 10)
rep = pg.read_other(one)
check("Read another file... reads one file with no structure", rep is not None and rep.get("own")
      and rep["sections"][0]["section"] == "Past Performance", pg.sum.text())

w.go("draftacr"); app.processEvents()
ap = w.draftacr_page if hasattr(w, "draftacr_page") else None
if ap is None:
    for i in range(w.stack.count()):
        if type(w.stack.widget(i)).__name__ == "DraftAcrPage":
            ap = w.stack.widget(i)
ap.rows = []
res = ap.check(); app.processEvents()
check("Acronyms > Our drafts checks the drafts with no structure", res is not None and "structure first" not in ap.said.text()
      and sorted(os.path.basename(r["file"]) for r in res) == ["Plan.docx", "Thermal approach.docx"], ap.said.text())
pg.edit_folders({DV.LOOSE: ""}); ap.rows = []
res = ap.check(); app.processEvents()
check("4.174.0 (DH5): ... with the folder no longer set, the drafts filed on Documents are still the drafts",
      sorted(os.path.basename(r["file"]) for r in res) == ["Plan.docx", "Thermal approach.docx"], ap.said.text())
w.close()
n = sum(checks)
print(f"QT DRAFTS 41443 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
