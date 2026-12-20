"""4.187.0 (ER6) offscreen: the open effort's workbook gains the Overview tabs; a Customer typed on its Effort tab goes
into the effort's list and the effort registry; a data call typed on its Data calls tab shows on the open Data calls page
after the tick; while the effort's list cannot be saved, a typed Customer waits and is said. Fictional data only."""
import os, sys, tempfile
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
import effort as E, effortbook as EB, effortbookfile as EF, effortrec as R, datacalls as DC
from PySide6.QtWidgets import QApplication, QMessageBox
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
L = E.EffortList(LIST, "Kestrel"); L.client = "Kestrel Range Office"; L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, client="Kestrel Range Office")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
BOOK = EB.book_path(LIST, "Kestrel")
BV.tick(w); app.processEvents()
names = openpyxl.load_workbook(BOOK).sheetnames
check("the effort's workbook is written with the Overview tabs",
      {"Customer", "Customer people", "Effort Response Team", "Data calls", "Customer Q&A", "Deliverables", "Wall of Truth"} <= set(names), names)


def edit(fn, by="Ana Ruiz"):
    wb = openpyxl.load_workbook(BOOK); fn(wb); wb.properties.lastModifiedBy = by; wb.save(BOOK); wb.close()


def set_fact(fact, value):
    def fn(wb):
        for r in wb["Effort"].iter_rows(min_row=2):
            if r[0].value == fact:
                r[1].value = value
    return fn


edit(set_fact(EF.CUSTOMER, "Kestrel Range Office (North)"))
said = BV.tick(w); app.processEvents()
L2 = E.EffortList(LIST, "Kestrel").load()
check("a Customer typed on the Effort tab goes into the effort's list", L2.client == "Kestrel Range Office (North)", L2.client)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
got = reg.get("Kestrel") or {}
check("... and the effort registry", got.get("client") == "Kestrel Range Office (North)", got)
check("... and the status line says so", any("customer kestrel range office (north)" in s.casefold() for s in said), said)
BV.tick(w); app.processEvents()
check("... and the Effort tab keeps it", any(r[0] == EF.CUSTOMER and r[1] == "Kestrel Range Office (North)"
                                             for r in openpyxl.load_workbook(BOOK)["Effort"].iter_rows(values_only=True)))

w.go("datacalls"); app.processEvents()
dp = w.datacalls_page
edit(lambda wb: wb["Data calls"].append([None, None, "Org chart for the transition team"]))
said = BV.tick(w); app.processEvents()
check("a data call typed in the workbook is in the effort after the tick",
      any(c["question"] == "Org chart for the transition team" for c in DC.items(R.Record(w.ws.root))))
texts = [dp.table.item(r, c).text() for r in range(dp.table.rowCount()) for c in range(dp.table.columnCount()) if dp.table.item(r, c)]
check("... and the open Data calls page shows it", any("Org chart" in t for t in texts), texts)

real = E.EffortList.save
E.EffortList.save = lambda self, *a, **k: (_ for _ in ()).throw(PermissionError("open in Excel"))
edit(set_fact(EF.CUSTOMER, "Kestrel Range Office (South)"))
said = BV.tick(w); app.processEvents()
E.EffortList.save = real
check("while the effort's list cannot be saved, the typed Customer waits in the workbook and it is said",
      any(r[0] == EF.CUSTOMER and r[1] == "Kestrel Range Office (South)" for r in openpyxl.load_workbook(BOOK)["Effort"].iter_rows(values_only=True))
      and said, said)
w.close()
print(f"QT EFFORTBOOK 41870 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
