"""4.187.2 (OV4; open item 151, his "proceed with recommended", 2026-12-13 17:06 MT) offscreen: a row deleted in Excel
is held; the Calendar card on Overview says how many wait for the proposal manager and opens the list; the proposal
manager has Put back (the main button) and Remove; anyone else sees the list and is told who decides. Fictional data only."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import openpyxl
import effort as E, effortbook as EB, effortbookhold as EH, effortrec as R
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QDialog.exec = lambda self: 0
from skqt import design as theme, effortbookview as BV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel")
L.client = "Osprey Space Command"; L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
vis = lambda b: b.isVisibleTo(w)
BOOK = EB.book_path(LIST, "Kestrel")
w.open_effort("Kestrel"); app.processEvents()
rec = R.Record(w.ws.root)
t1 = rec.add_task("Chase the past performance forms", owner="J. Garcia")
t2 = rec.add_task("Book the review room", owner="Pat Lee")
for _ in range(4):
    BV.tick(w)
w.go("home"); app.processEvents()
line = w.home_page.calfiles.book_line
check("nothing held: no line for it", not vis(line.b_held))


def drop(wb):
    s = wb["Tasks"]
    h = [c.value for c in s[1]]
    for r in reversed(list(s.iter_rows(min_row=2))):
        if r[h.index("ID")].value in (t1, t2):
            s.delete_rows(r[0].row)


wb = openpyxl.load_workbook(BOOK); drop(wb); wb.properties.lastModifiedBy = "Ana Ruiz"; wb.save(BOOK); wb.close()
BV.tick(w); app.processEvents()
check("the Calendar card says what waits", vis(line.b_held) and line.b_held.text() == "2 rows deleted in Excel are waiting for the proposal manager",
      line.b_held.text())
check("... and the tasks are still in the effort", {t1, t2} <= {t["id"] for t in R.Record(w.ws.root).data["tasks"]})
real_profile = w.profile
w.profile = lambda: ("Author", "effort")
d = BV.open_held(w)
check("anyone else sees the list and cannot put back or remove", d.table.rowCount() == 2 and not d.b_back.isEnabled()
      and not d.b_remove.isEnabled() and "Only the proposal manager" in d.note.text(), d.note.text())
w.profile = real_profile
d = BV.open_held(w)
check("the proposal manager has Put back (the main button) and Remove", d.b_back.isEnabled() and d.b_remove.isEnabled()
      and d.b_back.text() == "Put back" and d.b_back.property("kind") == "primary" and d.b_remove.text() == "Remove")
rows = [d.table.item(i, 1).text() for i in range(d.table.rowCount())]
check("each row says its tab, what it was, who saved the workbook and when", [d.table.item(i, 0).text() for i in range(2)] == ["Tasks", "Tasks"]
      and "Chase the past performance forms" in rows and d.table.item(0, 2).text() == "Ana Ruiz" and d.table.item(0, 3).text(), rows)
i = rows.index("Chase the past performance forms") if "Chase the past performance forms" in rows else 0
d.table.selectRow(i); d.b_back.click(); app.processEvents()
for _ in range(3):
    BV.tick(w)


def tasks():
    wb = openpyxl.load_workbook(BOOK); s = wb["Tasks"]; h = [c.value for c in s[1]]
    out = [r[h.index("ID")] for r in s.iter_rows(min_row=2, values_only=True)]
    wb.close()
    return out


check("Put back: the task is in the workbook again", t1 in tasks() and t2 not in tasks(), tasks())
check("... and the line counts one", line.b_held.text() == "1 row deleted in Excel is waiting for the proposal manager", line.b_held.text())
d = BV.open_held(w)
d.table.selectRow(0); d.b_remove.click(); app.processEvents()
check("Remove: the task leaves the effort", not any(t["id"] == t2 for t in R.Record(w.ws.root).data["tasks"]) and EH.held(R.Record(w.ws.root)) == [])
check("... and the line goes", not vis(line.b_held))
check("the timeline says who put back and who removed", sum(1 for e in R.Record(w.ws.root).data["timeline"]
                                                             if e["text"].startswith(("Put back in the effort's workbook", "Removed, as it was"))) == 2)
print(f"QT EFFORTBOOKHOLD 41872 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
