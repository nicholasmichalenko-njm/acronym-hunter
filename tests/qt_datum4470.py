"""4.47.0 offscreen, UX decisions 36 and 59; 4.336.0 (GM-3; his card 2026-12-23 18:24 MT: "Drop the name and badge, keep
sharing"): the top bar says nothing about the Global version until a newer one is ready to take. Then one mark says so on
every page, and opens one small panel: what will change, before anything happens, and Use It Now. Connecting is in
Settings, and a folder that already holds a version is taken at once. Two fictional PCs and one folder."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import datum as DT, globalfile as GX, globalfolder as GF, globalstd as GS
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, datummark as DM
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


other = os.path.join(tmp, "other pc", "config"); os.makedirs(other)          # the PC of someone who keeps Global
F = os.path.join(tmp, "Shared", "Global"); os.makedirs(F)
with open(os.path.join(other, "rules.json"), "w") as f:
    json.dump({"rules": {"RU1": {"on": True}}}, f)
GF.update(other, F, by="Ada", note="The first set")
GX.write(F, 1)

cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
vis = lambda b: b.isVisibleTo(w)
mk = w.datum_mark
check("no Global version: nothing in the top bar", not vis(mk) and "Datum" not in w.windowTitle(), mk._plain)
said = DM.connect_file(w, os.path.join(F, GX.file_name(1))); app.processEvents()
check("Connect from a file takes it, and says so", GS.state(cfg)["version"] == 1 and "Global version 1" in said, said)
check("... the top bar still says nothing; the window's title carries the number", not vis(mk) and "Global version 1" in w.windowTitle(), w.windowTitle())

with open(os.path.join(other, "rules.json"), "w") as f:
    json.dump({"rules": {"RU1": {"on": False}}}, f)
GF.update(other, F, by="Ada", note="Rule 1 off")
GF.set_folder(F); w.title(); app.processEvents()
check("a newer one in the connected folder: the mark says so", vis(mk) and mk._plain == "Global version 2 is ready", mk._plain)
seen = []
for page in ("settings", "efforts", "tools", "home"):
    w.go(page); app.processEvents(); seen.append(vis(mk))
check("... on every page", all(seen), seen)
p = DM.open_panel(w); app.processEvents()
rows = [r.text() for r in p.rows]
check("the panel says what this PC is on, what will change in counts, and that the person's work is not touched",
      rows[0] == "This PC is on Global version 1." and rows[1].startswith("1 part will change: ") and rows[-1] == DT.NOT_TOUCHED and p.main.text() == "Use it now", (rows, p.main.text()))
check("... and nothing has happened yet", GS.state(cfg)["version"] == 1)
p.take(); app.processEvents()
check("Use it now takes it, and the mark is gone", GS.state(cfg)["version"] == 2 and not vis(mk) and "Global version 2" in w.windowTitle(), mk._plain)

cfg3 = os.path.join(tmp, "cfg3"); os.makedirs(cfg3); GF.set_folder("")
w3 = MainWindow(app, cfg3, A.APP_VERSION); w3.show(); app.processEvents()
import skqt.globalview as GV
from PySide6.QtWidgets import QFileDialog
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: F)
w3.settings_page.gs_link.click(); app.processEvents()
check("Settings > Connect to a folder takes what the folder holds at once", GF.folder() == F and GS.state(cfg3)["version"] == 2, GS.state(cfg3))
words = [x.text() for x in w3.settings_page.findChildren(QLabel)] + [x.text() + x.toolTip() for x in w3.settings_page.findChildren(QPushButton)]
check("Settings never says Datum", not [x for x in words if "Datum" in x], [x for x in words if "Datum" in x])
k = sum(checks)
print(f"QT DATUM 4470 {'PASS' if k == len(checks) and checks else 'FAIL'} ({k}/{len(checks)})")
sys.exit(0 if checks and k == len(checks) else 1)
