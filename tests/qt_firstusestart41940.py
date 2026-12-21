"""4.194.0 (FU2), offscreen: Acronyms > First use says where first use is counted from (his answer FUD2 of 2026-12-14,
"First Heading 1, shown and movable"): Counted from: the first Heading 1; a finding's right-click Count first use from
here, and Count from another paragraph... on the line, keep the start for the volume by its words and read the draft
again; Back to the first Heading 1 takes it back. A cover's spelled-out form is never the first use. Fictional content."""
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
import effort as E, workspace as W, office_pdf as OP, docxw, draftvols as DV, acrmore as AM
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n"
                                                 "Volume II Management\n2.1 Management Plan")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()

def file_drafts():
    """4.174.0 (DH5; his card D2, 2026-12-10): the Word file in a volume's folder is not read; File as the next draft
    keeps it on Documents first, as the offer's button does."""
    import draftoffer as DO
    return DO.file_all(w.ws, getattr(w.review, "M", None))



def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
__import__("firstusestart").put_need(w.ws, 2)   # FT-A (4.232.0): this test holds a term used twice to first use, as before
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page)
M = w.review.M
vols = DV.volumes(M)
ap = w.acronym_page
w.go("acronyms"); app.processEvents()
s = ap.session
check("the effort's acronym session", s is not None)
AM.add_manual(s, "KPO", "Acronym", "Kestrel Program Office", "", ("results", "list"))
from skqt.acrlayout import list_entries
check("KPO is in the list", ("KPO", "Kestrel Program Office") in list_entries(s), list_entries(s))

import firstusestart as FS
F1 = os.path.join(tmp, "lib1"); os.makedirs(F1)
F2 = os.path.join(tmp, "lib2"); os.makedirs(F2)
d1 = docxw.Doc()
d1.para("Prepared for the Kestrel Program Office (KPO)")                     # the cover
d1.heading(vols[0], 1); d1.heading("1.1 Technical Approach", 2)
d1.para("The KPO reviews each design.")
d1.para("The Kestrel Program Office (KPO) leads the work.")
p1 = os.path.join(F1, "Tech.docx"); d1.save(p1)
d2 = docxw.Doc(); d2.heading(vols[1], 1); d2.para("The KPO plans.")
p2 = os.path.join(F2, "Mgmt.docx"); d2.save(p2)
DV.set_folder(w.ws, vols[0], F1); DV.set_folder(w.ws, vols[1], F2)
w.go("draftacr"); app.processEvents()
pg = w.draftacr_page
file_drafts(); pg.check(); app.processEvents()
pg.table.selectRow(0); rv = pg.fix(); app.processEvents()
kinds = lambda: sorted(f["kind"] for f in rv.report["findings"] if f["term"] == "KPO")
check("the cover's spelled-out KPO does not count: the body's first KPO is used before it is spelled out", kinds() == ["before"],
      rv.report["findings"])
check("Counted from: the first Heading 1, on the line above the findings", rv.counted.isVisibleTo(w)
      and f'Counted from: "{vols[0]}"' in rv.counted.text() and "Count from another paragraph..." in rv.counted.text()
      and "Back to the first Heading 1" not in rv.counted.text(), rv.counted.text())
check("4.250.0 (AM5, his C40): a finding's right-click no longer offers Count first use from here", "Count first use from here" not in [a for a, _f in rv.row_actions()])
cover = next(i for i, (_n, t) in enumerate(FS.choices(p1)) if t.startswith("Prepared for"))
rv.move_start(pick=cover); app.processEvents()
check("Count from another paragraph...: kept for the volume by its words", FS.get(w.ws, vols[0]) == "Prepared for the Kestrel Program Office (KPO)"
      and FS.get(w.ws, vols[1]) is None, FS.get(w.ws, vols[0]))
check("... the draft is read again from there: the cover spells it out, the body's spelling is spelled out again",
      kinds() == ["again"] and rv.report["start"]["how"] == "chosen", rv.report["findings"])
check("... the volume's counts follow", [pg.table.item(0, c).text() for c in (2, 3)] == ["0", "1"],
      [pg.table.item(0, c).text() for c in (2, 3)])
check("... the line says so and offers the way back", 'Counted from: "Prepared for the Kestrel Program Office (KPO)"' in rv.counted.text()
      and "Back to the first Heading 1" in rv.counted.text(), rv.counted.text())
rv.set_start(None); app.processEvents()
check("Back to the first Heading 1", FS.get(w.ws, vols[0]) is None and kinds() == ["before"]
      and rv.report["start"]["how"] == "heading1", rv.report["start"])
rv.select(0); f = rv.current()
rv.start_here(); app.processEvents()
check("Count first use from here: the finding's paragraph", FS.get(w.ws, vols[0]) == "The KPO reviews each design."
      and rv.report["start"]["words"] == "The KPO reviews each design.", (f, FS.get(w.ws, vols[0])))
w.close()
n = sum(checks)
print(f"QT FIRST USE START 4194 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
