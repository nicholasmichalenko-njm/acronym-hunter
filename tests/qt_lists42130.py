"""4.213.0 offscreen (AM4, his comments on the Acronyms mockup 2026-12-16 18:03-18:28 MT, his card OK 23:20 MT "OK, build
AM3 and AM4 first"). Lists: the tab is named Lists (C1); no view switch (C32, C33); a Volume row with counts and a
Volumes column (C34, his pick "Volume row plus a Volumes column"); each type tag its own colour (C35); the row's menu is
Edit..., Change type..., Send back to Decide, Add to database (one tick per database), the Author Review toggle and Find
in the documents (C15 to C23); a double-click opens the Meanings window (C15); Add a term searches the documents and a
term not in them is "Added by hand. Not found in the scanned documents" (C9); the page beside the list drags and
collapses (C24). Fictional content (the Kestrel program)."""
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
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrtag as TG, acrlistbar as LB, meanpick as MP
import acrreview as AR
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    wr.writerow(["KGS", "Kestrel Ground Station", "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_lists.docx")
d = Document()
d.add_paragraph("The KGS team tests the KQZ panel and the KLMB link. The PNTR mast stands by the KGS hut.")
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
ALL = ["KGS", "KQZ", "KLMB"]
check("the scan found the terms", set(ALL) <= set(s.results), sorted(s.results))
s.add(ALL)
s.list_definition("KGS", "Kestrel Ground Station")
s.effort.rows["KGS"]["Used in volumes"] = "Kestrel Technical; Kestrel Cost"
s.effort.rows["KQZ"]["Used in volumes"] = "Kestrel Technical"
s.effort.save()
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
lp.fill(); app.processEvents()

# ---- C1: the tab is Lists
names = [w.page_tabs.tabText(i).split(" (")[0] for i in range(w.page_tabs.count())]
check("C1: the tabs read Decide, Lists, First use (4.230.0: Changes gone)", names[:3] == ["Decide", "Lists", "First use"], names)

# ---- C32, C33: no view switch
check("C32, C33: no The effort's list / Lists to submit switch", not lp.b_list.isVisibleTo(w) and not lp.b_submit.isVisibleTo(w))

# ---- C34: the Volume row and the Volumes column
vb = [b.text() for b in lp.vol_buttons]
check("C34: a Volume row: All volumes, each volume, In no volume, with counts",
      vb == ["All volumes (3)", "Kestrel Cost (1)", "Kestrel Technical (2)", "In no volume (1)"], vb)
check("... All volumes is picked to start", lp.vol_buttons[0].isChecked() and sorted(lp.terms) == sorted(ALL), lp.terms)
lp.vol_buttons[2].click(); app.processEvents()
check("a volume shows only the terms it uses", sorted(lp.terms) == ["KGS", "KQZ"], lp.terms)
lp.vol_buttons[3].click(); app.processEvents()
check("In no volume shows the terms no volume uses", lp.terms == ["KLMB"], lp.terms)
lp.vol_buttons[0].click(); app.processEvents()
heads = [lp.table.horizontalHeaderItem(i).text() for i in range(lp.table.columnCount())]
check("a Volumes column", "Volumes" in heads, heads)
vc = heads.index("Volumes")
check("... each row lists its volumes", lp.table.item(lp.terms.index("KGS"), vc).text() == "Kestrel Technical; Kestrel Cost"
      and not lp.table.isColumnHidden(vc), lp.table.item(lp.terms.index("KGS"), vc).text())

# ---- C35: each type its own colour
cols = {t: TG.colors(True, dark=False, text=t)[1] for t in ("Acro", "Abb", "Unit", "Sym")}
check("C35: Acro, Abb, Unit and Sym each have their own colour", len(set(cols.values())) == 4, cols)
check("... the same colours in the dark look, and the letters read on them",
      len({TG.colors(True, dark=True, text=t)[1] for t in cols}) == 4
      and all(TG.contrast(*TG.colors(True, dark=dk, text=t)) >= 4.5 for t in cols for dk in (False, True)))
check("... an outline (no definition yet) is drawn in the type's colour",
      all(TG.edge(t, False, dark=False) == cols[t] for t in cols))

# ---- C15 to C23: the row's menu
lp.select(["KQZ"]); app.processEvents()
acts = [x for x, _f in LB.row_actions(lp)]
check("the row's menu: Edit..., Change type..., Correct the term... (4.248.0, TF-A), Send back to Decide, Add to database, Tag: Author Review, Find in the documents",
      acts == ["Edit...", "Change type...", "Correct the term...", "Send back to Decide", "Add to database", "Tag: Author Review", "Find in the documents"], acts)
m = LB.build_menu(lp)
sub = next((a.menu() for a in m.actions() if a.text() == "Add to database"), None)
check("C21: Add to database opens a menu with a tick box for each database", sub is not None
      and [(a.text(), a.isCheckable()) for a in sub.actions()] == [("My database (this PC)", True)],
      [(a.text(), a.isCheckable()) for a in sub.actions()] if sub else None)
lp.select(["KGS"]); app.processEvents()
sub = next(a.menu() for a in LB.build_menu(lp).actions() if a.text() == "Add to database")
check("... ticked when the term is in that database already", sub.actions()[0].isChecked())
lp.select(["KQZ"]); app.processEvents()
dict(LB.row_actions(lp))["Tag: Author Review"](); app.processEvents()
check("C22: Tag: Author Review tags the term", AR.is_marked(w.ws, "KQZ"))
acts = [x for x, _f in LB.row_actions(lp)]
check("... and the item becomes Remove tag for Author Review", "Remove tag for Author Review" in acts and "Tag: Author Review" not in acts, acts)
dict(LB.row_actions(lp))["Remove tag for Author Review"](); app.processEvents()
check("... which takes the tag off", not AR.is_marked(w.ws, "KQZ"))

# ---- C15: Edit... and a double-click open the Meanings window
lp.meanpick = None
dict(LB.row_actions(lp))["Edit..."](); app.processEvents()
check("C15: Edit... opens the Meanings window", isinstance(getattr(lp, "meanpick", None), MP.Window) and lp.meanpick.term == "KQZ")
lp.meanpick.reject(); lp.meanpick = None
r = lp.terms.index("KGS")
lp.table.cellDoubleClicked.emit(r, 0); app.processEvents()
check("... and so does a double-click on the term", isinstance(lp.meanpick, MP.Window) and lp.meanpick.term == "KGS")
lp.meanpick.reject(); lp.meanpick = None
lp.table.cellDoubleClicked.emit(r, 1); app.processEvents()
check("... or on its definition", isinstance(lp.meanpick, MP.Window) and lp.meanpick.term == "KGS")
lp.meanpick.reject()

# ---- C18: Send back to Decide
lp.select(["KLMB"]); app.processEvents()
dict(LB.row_actions(lp))["Send back to Decide"](); app.processEvents()
check("C18: Send back to Decide takes the term off the list", "KLMB" not in lp.terms and "KLMB" not in s.effort.rows, lp.terms)
check("... and it is left to decide again", "KLMB" in s.results and not (s.results["KLMB"].get("effort")), s.results.get("KLMB"))

# ---- C9: Add a term searches the documents
LB.add_term(lp, term="PNTR", definition="Pointer mast", to=["results", "list"]); app.processEvents()
fc = heads.index("Found in")
check("C9: a term added by hand that the documents hold is found in them", (s.results["PNTR"].get("locations") or [])
      and lp.table.item(lp.terms.index("PNTR"), fc).text() != LB.NOT_FOUND, s.results["PNTR"])
LB.add_term(lp, term="ZQXV", definition="Zone Query Vector", to=["results", "list"]); app.processEvents()
check("... one they do not hold says: Added by hand. Not found in the scanned documents",
      LB.NOT_FOUND == "Added by hand. Not found in the scanned documents"
      and lp.table.item(lp.terms.index("ZQXV"), fc).text() == LB.NOT_FOUND, lp.table.item(lp.terms.index("ZQXV"), fc).text())

# ---- C9: Find in the documents, for one or several terms, in the preview
lp.select(["KQZ", "ZQXV"]); app.processEvents()
said = dict(LB.row_actions(lp))["Find in the documents"]()
app.processEvents()
check("Find in the documents shows the places in the page beside the list", lp.where_view is not None and lp.where_view.isVisibleTo(w), said)
check("... and says for each term what was found", "KQZ" in said and "ZQXV" in said, said)

# ---- with 4.211.1 (UO-B): a Written out term keeps Put back in the list; its mark is not a volume
s.effort.rows["KQZ"]["Status"] = E.WRITTEN; s.effort.rows["KQZ"]["Used in volumes"] = "Written out in Kestrel Technical"
lp.f_status.setCurrentText("All statuses"); lp.fill(); app.processEvents()
check("a Written out mark is not a volume on the Volume row", not any(b.text().startswith("Written out") for b in lp.vol_buttons),
      [b.text() for b in lp.vol_buttons])
lp.select(["KQZ"]); app.processEvents()
check("a Written out term has Put back in the list on its row", "Put back in the list" in [x for x, _f in LB.row_actions(lp)])
dict(LB.row_actions(lp))["Put back in the list"](); app.processEvents()
check("... which puts it back", s.effort.rows["KQZ"]["Status"] == E.IN, s.effort.rows["KQZ"]["Status"])
lp.select(["KGS"]); app.processEvents()
check("... a term in the list has no Put back", "Put back in the list" not in [x for x, _f in LB.row_actions(lp)])

# ---- C24: the page beside the list drags and collapses
check("C24: the page beside the list can be dragged wider or narrower", lp.split.count() == 2 and lp.split.handle(1).isEnabled())
b = lp.b_side
check("... and a button hides it", isinstance(b, QPushButton) and b.text() == "Hide the page" and b.isVisibleTo(w), b.text())
b.click(); app.processEvents()
check("... hidden, the list takes the room; the button shows it again", lp.split.sizes()[1] == 0 and b.text() == "Show the page", (lp.split.sizes(), b.text()))
b.click(); app.processEvents()
check("... shown again", lp.split.sizes()[1] > 0 and b.text() == "Hide the page", lp.split.sizes())

print(f"QT LISTS 42130 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
