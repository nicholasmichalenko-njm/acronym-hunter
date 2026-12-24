"""4.338.0 offscreen (Nicholas 2026-12-23 21:56 MT: "The folder structure for efforts and programs is completely different ...
For programs, I need at least a folder for each program and may need subfolders but not always ... I don't want to ... have
the wrong folder structures for each"). An effort has the numbered folders; a program has Program Documents, with subfolders
only where he makes them. Neither side is ever offered, or given, a folder of the other. Fictional (Heron, Osprey, Kite)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import docfolders as F, docintake as DI, docxw, programs as PG
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
hangguard.arm("QT PROGRAM FOLDERS 43380", 300)
from skqt import adddocs as AD, design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


IN = os.path.join(tmp, "in"); os.makedirs(IN)


def docx(name, lines):
    p = os.path.join(IN, name); d = docxw.Doc()
    for x in lines:
        d.para(x)
    d.save(p)
    return p


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
import roleaccess as _RA
for _k in _RA.PREVIEW:                       # Fix a Copy is a Preview tool
    _RA.set_preview(cfg, _k, True)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=8):
    for _ in range(n):
        app.processEvents()


def effort(n):
    w.settings_page.new_effort({"name": n, "path": os.path.join(tmp, "Efforts", n, n + "_Effort_List.xlsx"), "first_use": "volume"}); pump()


def put(path, kind, place):
    pg = w.library_page; pg.refresh()
    plan = DI.plan(pg.lib, [path], DI.read); d = AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), place)
    if kind:
        d.rows[0]["typ"].pick(kind)
    p = d.result_plan(); made = DI.apply(pg.lib, p, pg._customer_dir()); pg._plan = p; pg.refresh(); AD.finish(pg, p, made); pg.refresh(); pump()
    return pg.lib.doc(made[0][0]["id"])



from skqt import doctree as DTR, movedoc as MD
DOCS = PG.DOCS


def there(m, to):
    m.to.setCurrentIndex(m.to.findData(to))
    return [m.folder.itemData(k) for k in range(m.folder.count())] if not m.folder.isHidden() else m.fixed.text()


def go(n):
    w.open_effort(n); pump(12); w.go("library"); pump()
    return w.library_page


D0 = os.environ["SK_DATA_DIR"]
effort("Heron")
for n in ("Osprey", "Kite"):
    PG.create(w.efforts, D0, n)
w.fill_efforts()
numbered = [p for p in F.places(go("Heron").lib) if p[:2].isdigit()]
TOP = put(docx("Top Draft.docx", ["The draft."]), None, "01_Proposal")
check("an effort has the numbered folders", len(numbered) >= 11 and "01_Proposal" in numbered, numbered)
pg = go("Osprey")
check("a program starts with Program Documents alone", F.places(pg.lib) == [DOCS], F.places(pg.lib))
ECN = put(docx("ECN Report.docx", ["The change."]), None, DOCS)
m = MD.MoveTo(pg, [pg.lib.doc(ECN["id"])])
check("a program with no subfolder: Program Documents is said, no folder asked", there(m, MD.HERE) == there(m, "Kite") == DOCS,
      (there(m, MD.HERE), there(m, "Kite")))
got = DTR.new_folder(pg, "Reports", "")
check("a new folder in a program is made in Program Documents", got == DOCS + "/Reports" and F.places(pg.lib) == [DOCS, DOCS + "/Reports"], F.places(pg.lib))
m = MD.MoveTo(pg, [pg.lib.doc(ECN["id"])])
check("with a subfolder, Move To offers it, and nothing loose beside Program Documents", there(m, MD.HERE) == [DOCS, DOCS + "/Reports"], there(m, MD.HERE))
check("... a folder's own choices too", DTR.choices(pg) == [DOCS, DOCS + "/Reports"], DTR.choices(pg))
DTR.move_to(pg, "", [ECN["id"]])
check("a document let go on the program itself stays in Program Documents", F.place_of(pg.lib, pg.lib.doc(ECN["id"])) == DOCS, F.place_of(pg.lib, pg.lib.doc(ECN["id"])))
check("from a program to an effort: that effort's folders, none of the program's", "01_Proposal" in there(m, "Heron") and not any(DOCS in p for p in there(m, "Heron")), there(m, "Heron"))

pg = go("Heron")
m = MD.MoveTo(pg, [pg.lib.doc(TOP["id"])])
check("from an effort to a program with a subfolder: it is offered, Program Documents first", there(m, "Osprey") == [DOCS, DOCS + "/Reports"]
      and m.folder.currentData() == DOCS, there(m, "Osprey"))
m.folder.setCurrentIndex(1); a = m.answer()
check("... and to one with none, Program Documents is said", there(m, "Kite") == DOCS, there(m, "Kite"))
check("moved: it lands in the subfolder picked", MD.run(pg, [TOP["id"]], a) == 1)
pg = go("Osprey"); d = next((x for x in pg.lib.all if x["name"].startswith("Top")), None)
check("... and the program got no folder of the effort's", d and F.place_of(pg.lib, d) == DOCS + "/Reports" and F.places(pg.lib) == [DOCS, DOCS + "/Reports"],
      (d and F.place_of(pg.lib, d), F.places(pg.lib)))
check("a folder the program does not have is never made by a move", MD.run(pg, [ECN["id"]], {"into": "Kite", "place": "01_Proposal"}) == 1
      and F.places(go("Kite").lib) == [DOCS], F.places(w.library_page.lib))
w.close()
print(f"QT PROGRAM FOLDERS 43380 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
