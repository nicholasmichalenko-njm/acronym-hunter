"""4.256.0 (open item 150 c; open item 206, the small batch) offscreen: a data call deleted in Excel and removed by the
proposal manager can be put back. Overview > More > Rows removed in Excel... lists it; the proposal manager has Put back
(the main button); anyone else sees the list and is told who decides; with nothing removed the list says so. Fictional
data only (the Kestrel set)."""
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
import datacalls as DC, effort as E, effortbook as EB, effortbookhold as EH, effortrec as R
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
BOOK = EB.book_path(LIST, "Kestrel")
w.open_effort("Kestrel"); app.processEvents()
rec = R.Record(w.ws.root)
dc1 = DC.add(rec, "Three past performance write-ups", owner="J. Garcia")
for _ in range(4):
    BV.tick(w)
w.go("home"); app.processEvents()
more = [a.text() for a in w.home_page.bar.more_menu.actions()]
check("Overview's More holds Rows removed in Excel...", "Rows removed in Excel..." in more, more)
d = BV.open_removed(w)
check("nothing removed: the list says so", d.table.rowCount() == 0 and "Nothing" in d.note.text() and not d.b_back.isEnabled(), d.note.text())

wb = openpyxl.load_workbook(BOOK); s = wb["Data calls"]; h = [c.value for c in s[1]]
for r in reversed(list(s.iter_rows(min_row=2))):
    if r[h.index("What we need")].value == "Three past performance write-ups":
        s.delete_rows(r[0].row)
wb.properties.lastModifiedBy = "Ana Ruiz"; wb.save(BOOK); wb.close()
BV.tick(w); app.processEvents()
rec = R.Record(w.ws.root)
EH.remove(rec, 0, EB.TABS, who="Pat Lee")
check("(the data call was removed)", DC.get(R.Record(w.ws.root), dc1) is None)

real_profile = w.profile
w.profile = lambda: ("Author", "effort")
d = BV.open_removed(w)
check("anyone else sees the list and cannot put back", d.table.rowCount() == 1 and not d.b_back.isEnabled()
      and "Only the proposal manager" in d.note.text(), d.note.text())
w.profile = real_profile
d = BV.open_removed(w)
check("each row says its tab, what it was, who saved the workbook and when",
      [d.table.item(0, c).text() for c in range(3)] == ["Data calls", "Three past performance write-ups", "Ana Ruiz"] and d.table.item(0, 3).text())
check("the proposal manager has Put back, the main button", d.b_back.isEnabled() and d.b_back.text() == "Put back"
      and d.b_back.property("kind") == "primary")
d.table.selectRow(0); d.b_back.click(); app.processEvents()
check("Put back: the data call is in the effort again", (DC.get(R.Record(w.ws.root), dc1) or {}).get("owner") == "J. Garcia")
for _ in range(3):
    BV.tick(w)
wb = openpyxl.load_workbook(BOOK); s = wb["Data calls"]; h = [c.value for c in s[1]]
names = [r[h.index("What we need")] for r in s.iter_rows(min_row=2, values_only=True)]
wb.close()
check("... and in the workbook again, once", names.count("Three past performance write-ups") == 1, names)
check("... and it is not held as deleted", EH.held(R.Record(w.ws.root)) == [])
check("the list is empty again", BV.open_removed(w).table.rowCount() == 0)
print(f"QT REMOVEDBACK 42560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
