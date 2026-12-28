"""4.355.0 (LU-1, open item 277), offscreen: Facts and Numbers is Technical Editing's fourth tab, on for everyone; Check
the drafts reads each volume's newest draft on Documents, lists the disagreements, and apart from them, under To Look At,
the places that give two numbers; when all agree it says what was checked and names a fact found in no draft."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt_facts4355"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw, draftvols as DV, effortfolders as EF, menufocus as MF, roleaccess as RA
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, menudef as MD
from skqt.helpcenter import Finder
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def draft(name, *paras):
    d = docxw.Doc(); d.heading("Approach", 2)
    for p in paras:
        d.para(p)
    path = os.path.join(tmp, name); d.save(path)
    return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Osprey"); f.saved.choose(tmp); f.create(); app.processEvents()

# where it is
check("Technical Editing's tabs: Copy Review, Style Sheet, Readability, Facts and Numbers", MD.TABS["techedit"][-1] == ("truth", "Facts and Numbers")
      and len(MD.TABS["techedit"]) == 4 and "truth" not in dict(MD.TABS["drafts"]), MD.TABS["techedit"])
w.go("techedit"); app.processEvents()
check("... with no setting", [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())] == ["Copy Review", "Style Sheet", "Readability", "Facts and Numbers"],
      [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())])
w.page_tabs.setCurrentIndex(3); app.processEvents()
check("the tab opens the page, and the menu lights Technical Editing", w.stack.currentWidget() is w.truth_page and w.step_btns["techedit"].isChecked())
check("every role opens it", all(RA.allowed(p, "truth") for p in RA.PROFILES), [p for p in RA.PROFILES if not RA.allowed(p, "truth")])
pages = {e[3][1]: e[1] for e in Finder(w).entries if e[0] == "Page"}
check("Ctrl+K lists it as Facts and Numbers", pages.get("truth") == "Technical Editing > Facts and Numbers", pages.get("truth"))
check("the pinned strip stays set aside", "truth" not in MF.hidden({}) and w.home_page.set_strip("truth", True) is False)
check("the Settings line does not call it a page set aside", "Wall of Truth, Data calls" not in MF.names())

# the check
pg = w.truth_page
pg.truth_dialog(None, {"label": "Cargo capacity", "kind": "Number", "value": "3,500 kg", "context": "cargo capacity"})
pg.truth_dialog(None, {"label": "Sites", "kind": "Number", "value": "4", "context": "sites"})
pg.ignore(); app.processEvents()
check("Right as Written before any check leaves the line alone", pg.summary.text() == "Not checked yet.", pg.summary.text())
S = [{"s": "1", "t": "Approach", "x": "Kestrel."}]
lib = DV._library(w.ws)
d, _v = lib.add(draft("one.docx", "Our cargo capacity is 3,300 kg."), S, doc_name="Technical", category="ours", draft=True)
d["draft"] = True; d["volume"] = "Volume I"
lib.add(draft("two.docx", "The vehicle offers 3,800 kg of pressurized cargo capacity, above the 3,500 kg threshold."), S, doc_id=d["id"]); lib.save()
WP = type(pg)
got = pg.check(); app.processEvents()
check("only the newest draft of the volume on Documents is read", {x["volume"] for x in got} == {"Volume I"} and len(got) == 1, got)
check("... two numbers in one sentence are listed under To Look At, not as a disagreement", pg.found.rowCount() == 0
      and pg.look.rowCount() == 1 and pg.look_box.isVisibleTo(pg) and "1 place to look at" in pg.summary.text(), pg.summary.text())
check("... and a fact in no draft is named", "In no draft: Sites" in pg.summary.text(), pg.summary.text())
check("... the files read are in the line's tip", "two.docx" in pg.summary.toolTip() and "one.docx" not in pg.summary.toolTip(), pg.summary.toolTip())
pg.look.selectRow(0); pg.ignore(); app.processEvents()
check("Right as Written takes it off, now and next time", pg.look.rowCount() == 0 and pg.check() == [] and not pg.look_box.isVisibleTo(pg))
check("all agree: how many drafts and facts were checked", pg.summary.text().startswith("Every draft agrees: 1 draft and 2 facts checked."), pg.summary.text())
vdir = EF.folder(w.effort_path, "volumes")
os.replace(draft("x.docx", "Our cargo capacity is 3,200 kg."), os.path.join(vdir, "Volume II.docx"))
open(os.path.join(vdir, "Volume III.docx"), "wb").write(b"damaged")
got = pg.check(); app.processEvents()
check("a Word file in the Volumes folder is read too", [(x["volume"], x["found"]) for x in got] == [("Volume II", "3,200")] and pg.found.rowCount() == 1, got)
check("... and one that could not be read is said", "Could not read: Volume III" in pg.summary.text() and "1 place disagrees" in pg.summary.text(), pg.summary.text())
said = [WP.said(0, 0, {"read": r, "unread": ["Volume III"], "facts": 2, "absent": []}) for r in (["a", "b"], ["a"], [])]
check("4.356.0 (D73): with a draft unread it is named first, and the drafts read are said to agree, not every draft", said ==
      ["Could not read: Volume III. The 2 drafts read agree: 2 drafts and 2 facts checked.",
       "Could not read: Volume III. The 1 draft read agrees: 1 draft and 2 facts checked.",
       "Could not read: Volume III. 0 drafts and 2 facts checked."], said)
pg.check([]); pg.ignore(); app.processEvents()
check("after a check that finds no drafts, Right as Written does not bring back the old counts", "checked" not in pg.summary.text()
      and "Volume III" not in pg.summary.text() and "No drafts yet" in pg.summary.text() and pg.summary.toolTip() == "", (pg.summary.text(), pg.summary.toolTip()))
w.go("assign"); app.processEvents()
w.close()
n = sum(checks)
print(f"QT FACTS AND NUMBERS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
