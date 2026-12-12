"""4.185.0 (ER5, first release) in Qt, offscreen: the matrix workbook is read live. A cell changed in Excel shows in the
window within a tick, with nothing to save; a row typed in Excel is a requirement and its ID is written back; a row
deleted in Excel waits on the Matrix page with Remove from the matrix and Put back; a change made here and one made
in Excel at the same time are both kept, with no question; Open in Excel is in the Matrix page's bar. Fictional data
only."""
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
A.LOG_DIR = os.path.join(tmp, "logs")
import openpyxl
import compliance as C, effort as E, workspace as W, matrixlive as ML
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, matrixliveview as MLV, effortbookview as EV, matrixsave as MS
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Efforts", "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
M0 = C.Matrix(os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"), "Kestrel")
M0.items = C.extract([("Section L.docx", [("Page 1", "The Offeror shall describe the thermal design. The Offeror shall provide the schedule. "
                                                     "The Offeror shall list the key staff. The Offeror shall submit a risk plan.")])])
for it in M0.items:
    it["decision"] = "Keep"
M0.save()
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("compliance_path", M0.path)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
app.processEvents()
M = w.review.M
IDS = [it["id"] for it in M.items]


def pump(secs=0.05):
    t = time.time()
    while time.time() - t < secs:
        app.processEvents(); time.sleep(0.01)


def settle():
    """Everything waiting to be written is written."""
    for _n in range(200):
        MS.settle(w)
        if not w.review.M.pending:
            break
        w.save_now(); pump()
    return not w.review.M.pending


def excel(fn, by="R. Diaz"):
    """A person changes the workbook in Excel and saves."""
    time.sleep(1.1)                                  # a later time on the file, as a real save has
    wb = openpyxl.load_workbook(M.path)
    fn(wb)
    wb.properties.lastModifiedBy = by
    wb.save(M.path); wb.close()


def col(ws, name):
    return [c.value for c in ws[1]].index(name) + 1


def sheet_ids():
    wb = openpyxl.load_workbook(M.path, read_only=True)
    try:
        return [r[0] for r in wb[ML.SHEET].iter_rows(min_row=2, values_only=True) if r and r[6]]
    finally:
        wb.close()


check("opening the effort keeps the reading to compare with", len(IDS) == 4 and set(ML.load_base(w.ws.root)["rows"]) == set(IDS))
w.go("matrix"); app.processEvents()
pg = w.matrix_page
check("Open in Excel is in the Matrix page's bar, and the bar is within its five", any(b.text() == MLV.EXCEL for b in pg.bar.commands) and len(pg.bar.commands) <= 5,
      [b.text() for b in pg.bar.commands])
check("... it opens the matrix workbook and says how to add a requirement", MLV.open_book(w) == M.path and "first empty row" in w.statusBar().currentMessage())
check("with nothing waiting the line is hidden", not pg.live_line.isVisible())

# a cell changed in Excel
excel(lambda wb: setattr(wb[ML.SHEET].cell(row=2, column=col(wb[ML.SHEET], "Notes")), "value", "Ask about the test range"))
said = EV.tick(w)
check("a note typed in Excel is in the matrix at the next tick", w.review.M.items[0]["notes"] == "Ask about the test range", said)
check("... the status line says so", "1 cell changed in Excel" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
check("... nothing is left to save: the workbook already says it", not w.review.M.pending)
check("... and the next tick reads nothing", MLV.tick(w) == [])
check("Undo takes it back", w.undo_here() == "what was read from the matrix workbook" and w.review.M.items[0]["notes"] == "")
settle()

# a row typed in Excel
def f(wb):
    ws = wb[ML.SHEET]
    ws.cell(row=ws.max_row + 1, column=col(ws, "Requirement")).value = "The Offeror shall name a transition lead."
excel(f)
EV.tick(w)
new = w.review.M.items[-1]
check("a row typed in Excel is a requirement typed by a person", len(w.review.M.items) == 5 and new["id"] == "TYPED-01" and new["decision"] == "Keep"
      and new["file"] == ML.TYPED and new["loc"].startswith("typed in Excel by R. Diaz"), new)
check("... and the workbook is written with its ID", settle() and sheet_ids()[-1] == "TYPED-01", sheet_ids())
check("... once", MLV.tick(w) == [] and len(w.review.M.items) == 5)

# a row deleted in Excel
def f(wb):
    ws = wb[ML.SHEET]
    ws.delete_rows(3)
    ws.cell(row=2, column=col(ws, "Decision")).value = "Perhaps"
excel(f)
EV.tick(w)
check("a row deleted in Excel stays in the matrix, held", len(w.review.M.items) == 5 and [x[0] for x in ML.held(w.review.M)] == [IDS[1]])
check("... the status line says nothing is left out", "until you confirm" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
check("... a Decision the app does not know is not used", w.review.M.items[0]["decision"] == "Keep" and MLV.unused(w)[0][1:3] == ("Decision", "Perhaps"), MLV.unused(w))
app.processEvents()
check("the Matrix page says one row waits and one cell could not be used", pg.live_line.isVisible() and pg.live_line.b_held.text() == "1 row or heading removed in Excel waits for you"
      and pg.live_line.b_unused.text() == "1 cell or row in the matrix workbook could not be used", (pg.live_line.b_held.text(), pg.live_line.b_unused.text()))
settle()
wb = openpyxl.load_workbook(M.path)
check("the workbook keeps it on the Removed in Excel tab", ML.HELD_SHEET in wb.sheetnames and wb[ML.HELD_SHEET].cell(row=2, column=4).value == IDS[1]
      and IDS[1] not in sheet_ids() and wb.properties.lastModifiedBy == ML.APP)
wb.close()
d = MLV.open_unused(w, run=False)
check("the list of cells not used names the row, the column and what it accepts", d.table.rowCount() == 1 and d.table.item(0, 1).text() == "Decision"
      and "Keep, Context, Customer or Drop" in d.table.item(0, 3).text())
d = MLV.open_held(w, run=False)
check("the list of rows that wait has the row, who saved the workbook and both answers", d.table.rowCount() == 1 and d.table.item(0, 1).text() == IDS[1]
      and d.table.item(0, 4).text() == "R. Diaz" and d.b_remove.isEnabled() and d.b_back.isEnabled() and "Nothing has been left out" in d.note.text())
d.act(False)
check("Put back: the row is in the matrix as before", not ML.held(w.review.M) and len(w.review.M.items) == 5)
check("... and on the Compliance Matrix tab again", settle() and IDS[1] in sheet_ids())
app.processEvents()
excel(lambda wb: wb[ML.SHEET].delete_rows(3))
EV.tick(w)
d = MLV.open_held(w, run=False)
d.act(True)
check("Remove from the matrix: the row is gone", len(w.review.M.items) == 4 and all(it["id"] != IDS[1] for it in w.review.M.items))
check("... Undo brings it back, still waiting", w.undo_here() == "removing what was deleted in Excel" and [x[0] for x in ML.held(w.review.M)] == [IDS[1]])
MLV.answer(w, [IDS[1]], True)
settle()
wb = openpyxl.load_workbook(M.path)
check("... and the workbook has it on neither tab", ML.HELD_SHEET not in wb.sheetnames and IDS[1] not in sheet_ids())
wb.close()
app.processEvents()
check("with nothing waiting the line is hidden again", not pg.live_line.b_held.isVisible())

# changed here and in Excel at the same time: no question, both kept
asked = []
w.safety.conflict_answer = None
import skqt.safety as SF
SF.QMessageBox.exec = lambda self: asked.append(1)
excel(lambda wb: setattr(wb[ML.SHEET].cell(row=2, column=col(wb[ML.SHEET], "Notes")), "value", "From Excel"))
w.review.M.items[2]["notes"] = "From the app"; w.changed()
n0 = len(w.ws.backups("matrix"))
w.save_now()
L = C.Matrix(M.path, "Kestrel").load()
check("a change here and one in Excel before the save: both are in the workbook, and nobody is asked",
      not asked and L.items[0]["notes"] == "From Excel" and L.items[2]["notes"] == "From the app" and w.review.M.items[0]["notes"] == "From Excel",
      (asked, L.items[0]["notes"], L.items[2]["notes"]))
check("... the workbook as Excel left it is kept as a dated copy", len(w.ws.backups("matrix")) == n0 + 1)

# deleted in Excel while the app was closed
w.close_effort(); app.processEvents()
excel(lambda wb: wb[ML.SHEET].delete_rows(2))
w.open_effort("Kestrel"); app.processEvents()
check("a row deleted in Excel while Stationkeeper was closed is held when the effort opens", [x[0] for x in ML.held(w.review.M)] == [IDS[0]]
      and ML.held(w.review.M)[0][4] == "R. Diaz", ML.held(w.review.M))
w.go("matrix"); app.processEvents()
check("... and the Matrix page says it waits", w.matrix_page.live_line.b_held.isVisible())
check("... and written to the Removed in Excel tab", settle() and ML.HELD_SHEET in openpyxl.load_workbook(M.path, read_only=True).sheetnames)

# 4.186.0: the Outline tab, read in the same tick
import outlinelive as OL, setupdoc as SD, outline_ops as O
O.add(w.review.M, "Approach"); O.add(w.review.M, "Staffing"); w.changed(); settle()
def f(wb):
    ws = wb[OL.SHEET]
    ws.cell(row=2, column=col(ws, "Author")).value = "Pat Lee"
    ws.cell(row=ws.max_row + 1, column=2).value = "Risk"
    ws.delete_rows(3)
excel(f)
EV.tick(w)
Mx = w.review.M
check("the Outline tab is read with the matrix: an author typed there is the section's lead, a typed title is a heading",
      SD.section_people(Mx, "1 Approach")["lead"] == "Pat Lee" and [C.outline_label(o) for o in Mx.outline] == ["1 Approach", "2 Risk", "3 Staffing"],
      [C.outline_label(o) for o in Mx.outline])
check("... a heading deleted there waits with the rows that wait", [x[1:3] for x in MLV.waiting(w)][-1] == ("Heading", "3 Staffing") and MLV.waiting(w)[-1][4].endswith("by R. Diaz"), MLV.waiting(w))
vers = os.path.join(ED, "Outline Versions")
check("... the outline as it was is kept as a dated copy of the tab", os.path.isdir(vers) and any(" Outline 20" in f for f in os.listdir(vers)), os.listdir(ED))
hid = [x[0] for x in MLV.waiting(w) if x[1] == "Heading"]
MLV.answer(w, hid, False)
check("... Put back takes the heading off the list", not [x for x in MLV.waiting(w) if x[1] == "Heading"] and len(Mx.outline) == 3)
settle()
check("... and the next tick reads nothing", MLV.tick(w) == [])

# a workbook that cannot be read now
excel(lambda wb: None)
open(M.path, "wb").write(b"half written by a sync tool")
check("a workbook that cannot be read now is left for the next tick, and the matrix is untouched", MLV.tick(w) == [] and len(w.review.M.items) == 4)
w.review.M.pending = False
w.close(); app.processEvents()
print(f"{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
