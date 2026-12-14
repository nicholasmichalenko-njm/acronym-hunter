"""4.187.1 (claude/stationkeeper-overview-direction.md, "Walk 1", OV3): a backup put back is the effort as it was. The
backup package does not hold the effort's workbook, so the next reading took the newer workbook's rows as typed in Excel
and undid the restore. Now the workbook is set aside as a dated copy beside it and written again from the effort as put
back; while Excel has it open nothing is put back, and that is said. Fictional data only (the Kestrel set)."""
import glob, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
import app_gui as A
import effort as E, effortbook as EB, effortrec as RR, workspace as W
import openpyxl
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
QDialog.exec = lambda self: QDialog.Rejected
from skqt import design as theme, modes, effortbookview as BV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Efforts", "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel")
app = QApplication([]); theme.apply(app)
modes.save(my_name="")
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
said = []
_status = w.status
w.status = lambda t, *a, **k: (said.append(t), _status(t, *a, **k))[1]
rec = lambda: RR.Record(w.ws.root)
book = lambda: EB.book_path(w.effort_path, w.effort_name)


def book_tasks():
    wb = openpyxl.load_workbook(book()); rows = list(wb["Tasks"].iter_rows(values_only=True)); wb.close()
    return [x[1] for x in rows[1:] if any(v not in (None, "") for v in x)]


titles = lambda: [t["title"] for t in rec().tasks()]
BV.tick(w, force=True)
rec().add_task("Collect past performance write-ups", owner="Dana Ruiz", due="2027-01-05"); BV.tick(w)
w.safety.test_dir = os.path.join(tmp, "Backups"); os.makedirs(w.safety.test_dir)
check("a backup is made", w.safety.backup_now(wait=True, force=True))
pkg = next(p for p in w.safety.points() if p["kind"] == "package")
rec().add_task("Draft the transition plan", owner="Lee Park", due="2027-01-08"); BV.tick(w)
check("the task added after the backup is in the workbook", "Draft the transition plan" in book_tasks(), book_tasks())

# while Excel has the workbook open, nothing is put back
held = open(book(), "rb")
said.clear()
check("while the workbook is open in Excel the backup is not put back", not w.safety.restore(pkg)
      and "Draft the transition plan" in titles(), titles())
check("... and that is said", said and "open in Excel" in said[-1], said)
held.close()

import zipfile, json
z = zipfile.ZipFile(pkg["path"]); rn = [n for n in z.namelist() if n.endswith("record.json")]
check("the backup holds the effort as it was", [[t["title"] for t in json.loads(z.read(n)).get("tasks", [])] for n in rn] == [["Collect past performance write-ups"]])
check("the backup is put back", w.safety.restore(pkg)); app.processEvents()
BV.tick(w); BV.tick(w, force=True)
check("the effort is as it was at the backup: the later task is gone", titles() == ["Collect past performance write-ups"], titles())
check("... and the workbook is written again from it", book_tasks() == ["Collect past performance write-ups"], book_tasks())
aside = [p for p in glob.glob(os.path.join(ED, "*.xlsx")) if "before" in os.path.basename(p)]
check("the workbook as it was is kept beside it as a dated copy", len(aside) == 1, glob.glob(os.path.join(ED, "*")))
if aside:
    wb = openpyxl.load_workbook(aside[0]); rows = list(wb["Tasks"].iter_rows(values_only=True)); wb.close()
    check("... holding the later task", any(x[1] == "Draft the transition plan" for x in rows[1:]), rows)

w.close(); app.processEvents()
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
