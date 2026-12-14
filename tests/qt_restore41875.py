"""4.187.5 (Matrix walk 1, item 12; MX4): a backup put back is the backup. Putting a package back closes the effort first,
and closing backs it up when anything changed: that wrote the backup's own file again (the same day's package and the
latest) with the work since, so what was put back was today's work and nothing went back. Now the package is copied
aside before the effort closes and the copy is what is put back. Fictional data only (the Kestrel set)."""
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

pkg = next(p for p in w.safety.points() if p["kind"] == "package" and " - latest" not in p["path"])
w.safety.done_sig = None                      # something changed since the backup: closing backs it up again
check("the task added after the backup is there", "Draft the transition plan" in titles(), titles())
check("the backup is put back", w.safety.restore(pkg)); app.processEvents()
BV.tick(w); BV.tick(w, force=True)
check("the effort is as it was at the backup: the later task is gone", titles() == ["Collect past performance write-ups"], titles())
check("the work since is still kept: closing backed it up (the latest package)",
      any(" - latest" in p["path"] for p in w.safety.points() if p["kind"] == "package"))

w.close(); app.processEvents()
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
