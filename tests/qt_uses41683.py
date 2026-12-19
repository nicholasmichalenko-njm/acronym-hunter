"""4.168.3 offscreen. NU1 (Nicholas 2026-12-09 11:29 MT: "the page back and forward buttons make no sense in the list
view where I really just want to see where the item I'm reviewing is used throughout the document(s)"; 12:58 MT:
"knowing where it was found section wise and page wise could be helpful"): List's preview steps through the term's
uses across the files and says which and where; Show where it was found is off the row. SR1 (12:48 MT: "a place to
type in and search for a candidate found ... a separate option to search the doc for that specific thing typed. Case
sensitive"): Decide's box narrows the results by the term exactly as typed, and Search the documents opens every
place that holds it. Fictional content (the Kestrel program)."""
import csv, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication, QCheckBox, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrtag as TG, acrdefineui as DU, acrlistbar as LB, effortlistpage as ELP
import acrreview as AR, acrflags as FL
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, parts):
    d = Document()
    for h, text in parts:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


a = make("Kestrel_A.docx", [("1. Development", "The KDEV team and the Kdev lead meet with the KGS crew."),
                            ("2. Ground", "The KGS mast is kept by the development team. KDEV plans follow.")])
b = make("Kestrel_B.docx", [("1. Site", "A KGS survey is done by the KDEV group.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
ap.scan([a, b])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
check("the scan found the terms", {"KGS", "KDEV"} <= set(s.results), sorted(s.results))

# ---- SR1 on Decide
from skqt import acrseekui as SU, acruses as US
check("Search the documents is beside the box, off until something is typed", ap.b_seek.text() == "Search the documents" and not ap.b_seek.isEnabled()
      and not ap.b_seek.isHidden() and ap.b_seek.parent() is ap.f_search.parent(), (ap.b_seek.text(), ap.b_seek.isEnabled()))
ap.f_search.setText("KDEV"); ap.fill(); app.processEvents()
check("the box narrows the results by the term exactly as typed: KDEV, not Kdev", ap.terms == ["KDEV"] and ap.b_seek.isEnabled(), ap.terms)
ap.f_search.setText("Kdev"); ap.fill(); app.processEvents()
check("... Kdev does not show KDEV (capitals count for the term)", ap.terms == [], ap.terms)
dlg = SU.search(ap, run=False)
check("Search the documents: Kdev is written once", dlg is not None and dlg.said == "Kdev is written 1 time in 1 passage of the files read.", dlg and dlg.said)
dlg = SU.search(ap, "KDEV", run=False); app.processEvents()
check("KDEV: three passages in two files, opened in the preview", dlg.said == "KDEV is written 3 times in 3 passages of the files read."
      and len(dlg.view.locs) == 3, (dlg.said, dlg.view.locs))
check("... which says the first place by file and section", dlg.view.where.text() == "1 of 3: Kestrel_A.docx, 1. Development", dlg.view.where.text())
dlg.view.step(1); app.processEvents()
check("... Next use goes on to the next place", dlg.view.where.text() == "2 of 3: Kestrel_A.docx, 2. Ground", dlg.view.where.text())
dlg.view.step(1); app.processEvents()
check("... and across to the next file", dlg.view.where.text() == "3 of 3: Kestrel_B.docx, 1. Site", dlg.view.where.text())
check("words that are no term: development team", SU.search(ap, "development team", run=False).view.where.text() == "1 of 1: 2. Ground")
check("nothing written so: no window, and the line says why", SU.search(ap, "KQQQ", run=False) is None
      and ap.seek_said == "KQQQ is not written in the files read (capitals count; words inside pictures are not searched).", ap.seek_said)
ap.f_search.setText(""); ap.fill(); app.processEvents()

# ---- NU1 on List
s.add(["KGS", "KDEV"])
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
lp.select(["KGS"]); app.processEvents()
fv = lp.where_view
check("List's preview: Previous use and Next use", fv is not None and fv.b_fprev.text() == "Previous use" and fv.b_fnext.text() == "Next use")
check("... Page back and forward and the place buttons are put away", all(x.isHidden() for x in (fv.b_pprev, fv.b_pnext, fv.b_prev, fv.b_next)))
check("... it says which use of how many, with the file and the section", fv.where.text() == "1 of 3: Kestrel_A.docx, 1. Development", fv.where.text())
fv.step(1); app.processEvents(); fv.step(1); app.processEvents()
check("... Next use twice: the other file", fv.where.text() == "3 of 3: Kestrel_B.docx, 1. Site" and all(x.isHidden() for x in (fv.b_pprev, fv.b_prev)), fv.where.text())
fv.step(-1); app.processEvents()
check("... Previous use goes back", fv.where.text() == "2 of 3: Kestrel_A.docx, 2. Ground", fv.where.text())
check("Show where it was found is off the row's menu (the preview says it)", "Show where it was found" not in [x for x, _f in LB.row_actions(lp)])
# ---- VS1 on Decide: the type tag before each term in Everything found, hollow until defined
dg = ap.table.itemDelegateForColumn(0)
check("VS1: Decide's list draws the type tag before the term", isinstance(dg, TG.TermTags))
s.list_definition("KGS", "Kestrel Ground Station")
row_of = lambda t: next(i for i in range(ap.table.rowCount()) if ap.table.item(i, 0).text() == t)
w.go("acronyms"); ap.f_status.setCurrentIndex(0); ap.fill(); app.processEvents()   # 4.169.0 (NT1a): Decide opens on To decide; every status here
check("... filled for a term with a definition, hollow for one with none", dg.tag(ap.table.model().index(row_of("KGS"), 0)) == ("Acro", True)
      and dg.tag(ap.table.model().index(row_of("KDEV"), 0)) == ("Acro", False),
      (dg.tag(ap.table.model().index(row_of("KGS"), 0)), dg.tag(ap.table.model().index(row_of("KDEV"), 0))))
# ---- 4.168.4: Head start's list reads the term, how often, and its decided definition (his words, 14:49 MT)
from skqt import acrlayout as AL
shown_cols = [ap.table.horizontalHeaderItem(c).text() for c in range(ap.table.columnCount()) if not ap.table.isColumnHidden(c)]
check("Head start's list opens on Term, Count and Definition", AL.LIST_COLS == (0, 2, 6) and shown_cols == ["Term", "Count", "Definition"], shown_cols)
check("a decided term shows the definition it was added with", ap.table.item(row_of("KGS"), 6).text() == "Kestrel Ground Station", ap.table.item(row_of("KGS"), 6).text())
import acrsay as SAYX
check("a term not decided yet shows none, even with a meaning known", SAYX.decided_definition(s, "KZZ", {"effort": "", "selected_definition": "A meaning only known"}) == ""
      and SAYX.decided_definition(s, "KZZ", {"effort": "Not a term", "selected_definition": "x"}) == "")
check("a term in the list with no definition says so", ap.table.item(row_of("KDEV"), 6).text() == "No definition on record", ap.table.item(row_of("KDEV"), 6).text())
check("the count says how often it is found", ap.table.item(row_of("KGS"), 2).text() == str(s.results["KGS"]["count"]))
n = sum(checks)
print(f"QT USES 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
