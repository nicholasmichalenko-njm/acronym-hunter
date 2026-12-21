"""4.269.0 (MC1, open item 214; his words 2026-12-20 17:46 MT: "Does this process still work if the app is open too? ...
Does the app update right away too? Also can the entry say added from Macro."): with the app open, a capture the macros
wrote comes in when a page opens and when the window comes back to the front, with a note; the Formatting page shows it
marked Added from Macro; it waits while that page has changes not saved. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
import effortdata as ED, macrocapture as MC, prodrules as PRL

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
DATA = ED.folder(LIST); os.makedirs(DATA, exist_ok=True)
SAID = []
w.toast = lambda t: SAID.append(t)


def put(kind, added):
    with open(os.path.join(DATA, MC.FILES[kind]), "w", encoding="utf-8") as f:
        json.dump({"format": 1, "added": added}, f)


def banned():
    return {b["find"]: b for b in PRL.load(cfg)["company"]["terms"]["banned"]}


def to_front():
    w.changeEvent(QEvent(QEvent.Type.ActivationChange)); app.processEvents()


put("phrases", [{"phrase": "game-changing", "level": "Banned", "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:00:00"}])
w.go("home"); app.processEvents()
check("opening a page takes the capture in, with a note", "game-changing" in banned() and SAID[-1:] == ["1 added from Macro: game-changing."], SAID)
put("phrases", [{"phrase": "game-changing", "at": "2026-12-21 09:00:00"},
                {"phrase": "best-in-breed", "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:05:00"}])
w.isActiveWindow = lambda: True
to_front()
check("the window coming back to the front takes in a later capture", "best-in-breed" in banned() and SAID[-1] == "1 added from Macro: best-in-breed.", SAID)
n = len(SAID)
to_front()
check("... and says nothing when nothing is new", len(SAID) == n)

w.go("prodstd"); app.processEvents()
pg = w.prodstd_page
pg.dirty = True
put("phrases", [{"phrase": "synergize", "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:20:00"}])
to_front()
check("while the Formatting page has changes not saved, a capture waits", "synergize" not in banned())
pg.dirty = False
to_front()
check("... and comes in once they are saved", "synergize" in banned())
cols = [c[1] for c in pg.tables["banned"]["cols"]]
check("Words to avoid and fix has an Added from column", "Added from" in cols, cols)
check("... and the Styles and Heading numbering tables too", "Added from" in [c[1] for c in pg.tables["styledefs"]["cols"]]
      and "Added from" in [c[1] for c in pg.tables["heading_levels"]["cols"]])
check("the entry says Added from Macro with its document and date", banned()["synergize"].get("added") == "Added from Macro, Kestrel Draft 2.docx, 2026-12-21")

w.close()
print(f"QT MC1 CAPTURE {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
