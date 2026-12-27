"""4.356.0 (open item D58: 11 and 15), offscreen: work on a draft in Copy Review, then the effort closed at once. The place kept had
no draft, so Overview said "You stopped here today" on Technical Edit beside a button that said Open and opened Section L. The
place names the draft worked on, its row says Continue, and the button opens that draft. Fictional content."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import docversions as DV, docxw, donelist as DL, effort as E, effortdata as ED, standboard as SB, toollists as TL, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib = DV.Library(ws.p("documents")); files, ids = {}, {}
c, _ = lib.add(docx("Section L.docx", "The Offeror shall describe its approach."), [{"x": "The Offeror shall describe its approach."}], role="matrix")
for n, v in (("I", "Volume I technical & cost"), ("II", "Volume II Management")):
    files[n] = docx(f"Kestrel {v} Draft 1.docx", f"The KTV flies {n}.")
    d, _ = lib.add(files[n], [{"x": f"The KTV flies {n}."}], role="reference", category="ours", draft=True)
    d["draft"], d["volume"] = True, v; ids[n] = d["id"]
lib.save(); TL.add(ws, "shred", [c["id"]])

from skqt import mainwin as MW, modes
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
pg = w.techedit_page


def on(n):
    w.go("techedit"); app.processEvents()
    i = next(i for i in range(pg.draft.count()) if WR.where(w.ws, str(pg.draft.itemData(i) or ""))["doc"] == ids[n])
    pg.draft.setCurrentIndex(i); app.processEvents()


def me():
    return w.finish_line.me() or __import__("sincelast").me()


on("II")
w.finish_line.soon()
w.close_effort(asked=True); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
stop = SB.stopped(w.ws, me())
check("closed at once: the place kept names the draft worked on", stop and stop["job"] == "techedit" and stop.get("doc") == ids["II"], stop)
w.go("overview"); app.processEvents()
S = w.overview_page.stand
check("the job's button is the orange one and says Continue", S.rows["techedit"].btn.text() == "Continue", S.rows["techedit"].btn.text())
S.rows["techedit"].btn.click(); app.processEvents()
check("it opens that draft", w.stack.currentWidget() is pg and WR.where(w.ws, str(pg.draft.currentData()))["doc"] == ids["II"], pg.draft.currentData())

# the draft worked on, not the one looked at after it
on("I"); w.finish_line.soon()
pg.draft.setCurrentIndex(next(i for i in range(pg.draft.count()) if WR.where(w.ws, str(pg.draft.itemData(i) or ""))["doc"] == ids["II"]))
w.finish_line.flush()
check("another draft looked at before the place is kept: still the one worked on", SB.stopped(w.ws, me()).get("doc") == ids["I"], SB.stopped(w.ws, me()))

# a place kept by an earlier version has no draft: the button beside the words still says Continue
SB.worked(w.ws, me(), {"job": "techedit"})
w.go("overview"); app.processEvents(); w.overview_page.refresh(); app.processEvents()
r = S.rows["techedit"]
check("beside You stopped here the button says Continue", r.says.text().startswith("You stopped here") and r.btn.text() == "Continue", (r.says.text(), r.btn.text()))

print(f"QT BOARD STOP 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
