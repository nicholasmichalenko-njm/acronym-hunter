"""4.183.0 (ER3) offscreen: opening an effort carries its Effort List over; the Acronyms page's Open in Excel opens
the Acronyms tab of the effort's workbook; a term typed there is on the session's list after the tick; a customer's
list added in the app is a tab, and one whose tab is taken out in Excel is held until its tab is put back or it is
removed. Fictional data only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "data")
import openpyxl
import effort as E, effortbook as EB
from PySide6.QtWidgets import QApplication, QMessageBox, QListWidget
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
from skqt import design as theme, effortbookview as BV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.add_or_update("GCS", Definition="Ground Control Station"); L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
opened = []
import skqt.teamlibview as TLV
TLV._open = lambda p: (opened.append(p), p)[1]
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
BOOK = EB.book_path(LIST, "Kestrel")
BV.tick(w); app.processEvents()
check("opening the effort carries its Effort List over and writes the Acronyms tab",
      not os.path.isfile(LIST) and os.path.isfile(E.app_copy(LIST)) and "Acronyms" in openpyxl.load_workbook(BOOK).sheetnames)
check("the effort is open under the same name, with its term", w.effort_name == "Kestrel" and w.effort_path == LIST)

n = [0]


def edit(fn, by="Ana Ruiz"):
    wb = openpyxl.load_workbook(BOOK); fn(wb); wb.properties.lastModifiedBy = by; wb.save(BOOK); wb.close()
    n[0] += 2; os.utime(BOOK, (time.time() + n[0], time.time() + n[0]))


w.go("acronyms"); app.processEvents()
ap = w.acronym_page
s = ap.session
check("the Acronyms page holds the list, read from the app's copy", s is not None and s.effort is not None and "GCS" in s.effort.rows)
from skqt import effortlistextras as LX
n0 = len(opened)
check("Open in Excel on the list opens the effort's workbook and names the Acronyms tab",
      LX.open_in_excel(w.acrlist_page) is True and len(opened) == n0 + 1 and os.path.normcase(opened[-1]) == os.path.normcase(BOOK)
      and "Acronyms tab" in w.statusBar().currentMessage(), (opened[-1:], w.statusBar().currentMessage()))
edit(lambda wb: wb["Acronyms"].append([None, "SATCOM", "Satellite Communications"]))
said = BV.tick(w); app.processEvents()
check("a term typed in the workbook is on the page's list after the tick", "SATCOM" in s.effort.rows
      and s.effort.rows["SATCOM"]["Definition"] == "Satellite Communications", list(s.effort.rows))
check("... and the status line says so", any("acronyms: 1 added" in x for x in said), said)
s.effort.add_or_update("TLM", Definition="Telemetry"); s.list_unsaved = True
BV.tick(w); app.processEvents()
wb = openpyxl.load_workbook(BOOK); terms = [r[1] for r in wb["Acronyms"].iter_rows(min_row=2, values_only=True)]; wb.close()
check("a decision not yet written is written before the workbook is read, and reaches the tab", "TLM" in terms and "SATCOM" in terms, terms)

got = ap.client_lists(paste=("Kestrel PWS", "OCS - Operational Control System\nSCN - Satellite Control Network"))
BV.tick(w); app.processEvents()
lists = w.ws.get("client_lists")
check("a customer's list added in the app is a tab of the workbook", len(lists) == 1 and lists[0].get("tab") == "Customer list Kestrel PWS"
      and "Customer list Kestrel PWS" in openpyxl.load_workbook(BOOK).sheetnames, lists)
edit(lambda wb: wb["Customer list Kestrel PWS"].append(["AFSCN", "Air Force Satellite Control Network"]))
BV.tick(w); app.processEvents()
check("a term added on the customer's tab reaches the session's lists", any(r[0] == "AFSCN" for r in s.client_lists[0]["rows"]), s.client_lists)
edit(lambda wb: wb.remove(wb["Customer list Kestrel PWS"]))
said = BV.tick(w); app.processEvents()
check("the tab taken out in Excel: the list is held and still used", s.client_lists[0].get("held") is True and any("taken out" in x for x in said), said)
dlg = ap.client_lists(run=False)
lw = dlg.findChild(QListWidget)
check("Customer's lists... says so on the list's line", "taken out of the effort's workbook" in lw.item(0).text(), lw.item(0).text())
from PySide6.QtWidgets import QPushButton
btns = {b.text(): b for b in dlg.findChildren(QPushButton)}
check("... and has Put its tab back beside Remove", "Put its tab back" in btns and "Remove" in btns, list(btns))
lw.setCurrentRow(0); btns["Put its tab back"].click(); app.processEvents()
BV.tick(w); app.processEvents(); BV.tick(w); app.processEvents()
check("Put its tab back writes the tab again", "Customer list Kestrel PWS" in openpyxl.load_workbook(BOOK).sheetnames
      and not w.ws.get("client_lists")[0].get("held"))
ap.client_lists(remove=0)
BV.tick(w); app.processEvents(); BV.tick(w); app.processEvents()
check("Remove takes the list and its tab out", w.ws.get("client_lists") == [] and "Customer list Kestrel PWS" not in openpyxl.load_workbook(BOOK).sheetnames,
      w.ws.get("client_lists"))
w.close()
print(f"QT EFFORTBOOK 41830 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
