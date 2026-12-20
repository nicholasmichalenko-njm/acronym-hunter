"""4.196.0 (FU3), offscreen: First use (Excel)... is inside Export the list... (one Export home; his answer FUD4 of
2026-12-14, "One workbook, two tabs"): each volume's draft read from its start, tab Acronyms and tab Units and symbols,
the answers given on First use in the status. Fictional content."""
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

import openpyxl
import firstusestart as FS, firstusefix as FX
AM.add_manual(s, "dBW", "Unit", "decibel watts", "", ("results", "list"))
F1 = os.path.join(tmp, "lib1"); os.makedirs(F1)
d1 = docxw.Doc()
d1.para("Prepared for the Kestrel Program Office (KPO)")
d1.heading(vols[0], 1)
d1.para("The KPO reviews each design at 3 dBW.")
d1.para("The Kestrel Program Office (KPO) leads the work.")
p1 = os.path.join(F1, "Tech.docx"); d1.save(p1)
DV.set_folder(w.ws, vols[0], F1)
file_drafts()
w.go("draftacr"); app.processEvents()
pg = w.draftacr_page
pg.check(); app.processEvents()
pg.table.selectRow(0); rv = pg.fix(); app.processEvents()
rv.take(next(f for f in rv.report["findings"] if f["term"] == "KPO" and f["kind"] == "before")); app.processEvents()
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
from PySide6.QtWidgets import QPushButton
from skqt import acrlistbar as LB, firstusexl as FXL
dlg = LB.export_window(lp, run=False)
check("First use (Excel)... is inside Export the list..., beside Flags (Excel)...", {"First use (Excel)...", "Flags (Excel)..."}
      <= {b.text() for b in dlg.findChildren(QPushButton)})
dlg.reject()
out = os.path.join(tmp, "First use.xlsx")
got = FXL.export(lp, out); app.processEvents()
wb = openpyxl.load_workbook(out) if got else None
check("one workbook, two tabs", wb is not None and wb.sheetnames == ["Acronyms", "Units and symbols"], got)
rows = [[c.value for c in r] for r in wb["Acronyms"].iter_rows(min_row=2)] if wb else []
kpo = [r for r in rows if r[0] == "KPO"]
check("KPO in the volume: used before it is spelled out (the cover never counts), the answer Fix waiting, its sentence",
      len(kpo) == 1 and kpo[0][2] == vols[0] and kpo[0][6] == "Used before it is spelled out; Fix waiting"
      and kpo[0][5] == "The KPO reviews each design at 3 dBW.", rows)
units = [[c.value for c in r] for r in wb["Units and symbols"].iter_rows(min_row=2)] if wb else []
check("dBW on Units and symbols, never held to first use", [u[:5] for u in units] == [["dBW", "Unit", "decibel watts", vols[0], 1]]
      and not any(r[0] == "dBW" for r in rows), units)
FS.put(w.ws, vols[0], "Prepared for the Kestrel Program Office (KPO)")
FXL.export(lp, out)
rows = [[c.value for c in r] for r in openpyxl.load_workbook(out)["Acronyms"].iter_rows(min_row=2)]
check("the volume's start is followed: counted from the cover, KPO is spelled out at first use and again later",
      [r[6] for r in rows if r[0] == "KPO"] == ["Spelled out again"], rows)
w.close()
n = sum(checks)
print(f"QT FIRST USE EXCEL 4196 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
