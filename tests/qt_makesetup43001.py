"""4.300.1 Make the Setup, offscreen, by its buttons: Make the setup on Setup opens Ready to make, and Make (or Make
anyway) writes a template and a setup per volume; Cancel writes nothing. The other tests call make_on_templates with
go=True, so they never pressed the window's own button. Fictional content (Kestrel)."""
import os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, setupmake as SM, setuptemplate as ST, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt.setuppage import MakeDialog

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
M = SM.start(os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"), "Kestrel",
             "Volume I Technical\n1.1 Technical Approach\nVolume II Management\n2.1 Program Management")
w.set_matrix(M, new=True); w.go("setups"); app.processEvents()
sp = w.setups_page
errors = []                                                      # what the person would see as "hit a problem"
sys.excepthook = lambda t, e, tb: errors.append(f"{t.__name__}: {e}")


def press(which):
    """Press Make the setup on the page, then this button in the window it opens. Returns (the button's words, files)."""
    errors.clear(); w.setup_page.last_made = None
    seen = []

    def answer():
        d = QApplication.activeModalWidget()
        if isinstance(d, MakeDialog):
            b = d.findChild(QDialogButtonBox).button(which)
            seen.append(b.text()); b.click()
        elif d is not None:                                      # any other window: do not hang the test
            seen.append(type(d).__name__); d.close()
    QTimer.singleShot(300, answer)
    sp.b_make.click(); app.processEvents()
    return seen, w.setup_page.last_made


def written(made):
    return bool(made) and len(made) == 2 and all(os.path.isfile(x["setup"]) and os.path.isfile(x["template"]) for x in made)


seen, made = press(QDialogButtonBox.Cancel)
check("Cancel in Ready to make writes nothing", seen and not made and not errors, (seen, made, errors))

ready = ST.ready
ST.ready = lambda M, rec: [(False, "Every section has pages", 2)]
seen, made = press(QDialogButtonBox.Ok)
check("Make Anyway, with a line still open, writes a template and a setup per volume",
      [s.lower() for s in seen] == ["make anyway"] and written(made) and not errors, (seen, made, errors))

ST.ready = lambda M, rec: [(True, "Every section has pages", 0)]
import skqt.datummark as DM
row = DM.ready_row
DM.ready_row = lambda host: (True, "Nothing marked", 0)
seen, made = press(QDialogButtonBox.Ok)
check("Make, with nothing open, writes them too", seen == ["Make"] and written(made) and not errors, (seen, made, errors))
ST.ready, DM.ready_row = ready, row

# The cause: PySide6 has Accepted and Rejected on the class, not on a window made from it (d.Accepted raises)
bad = []
for folder in (ROOT, os.path.join(ROOT, "skqt")):
    for f in sorted(os.listdir(folder)):
        if f.endswith(".py"):
            with open(os.path.join(folder, f), encoding="utf-8") as fh:
                bad += [f"{f}:{i}" for i, line in enumerate(fh, 1) if re.search(r"\b[a-z]\w*\.(Accepted|Rejected)\b", line)]
check("no window is asked for Accepted or Rejected itself", not bad, bad)

# 4.372.0: Changes only, while that file is open in Word: said in the status bar, no "hit a problem", nothing counted as handed over
import docxw, setupdoc as SD
errors.clear(); w.setup_page.export(folder=tempfile.mkdtemp(dir=tmp))
M = w.review.M
_changes, SD.changes_since_last = SD.changes_since_last, lambda m: [("1.1 Technical Approach", "Added", "x", "Kestrel text")]
said, _status = [], w.status
w.status = lambda t, *a, **k: said.append(t)
before = dict(SD.setup_of(M)["exports"][-1])
_save = docxw.Doc.save


def locked(self, path):
    raise PermissionError(13, "Permission denied")


docxw.Doc.save = locked
got = "raised"
try:
    got = w.setup_page.export_changes(os.path.join(tmp, "changes.docx"))
except PermissionError:
    pass
finally:
    docxw.Doc.save = _save; w.status = _status; SD.changes_since_last = _changes
check("Changes only with the file open in Word: says to close it", got is None and any("open in Word" in t for t in said), (got, said))
check("... and the changes are still there to export", SD.setup_of(M)["exports"][-1] == before)

w.close()
n = sum(checks)
print(f"QT MAKE SETUP {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
