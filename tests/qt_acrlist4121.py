"""4.121.0 (AC1 of claude/stationkeeper-acronyms-direction.md), offscreen, on a two-volume fictional effort: Acronyms has
Head start, Our drafts and The list; The list's main button is In our drafts; Found in marks each term Customer, Our text,
Our figure, with its volumes; a term our drafts do not use is a known meaning, in grey; the filters Only in the customer's
documents, Only in figures and Meanings differ; a volume checked again no longer marks a term its draft dropped; Shred's
menu has no acronym group; Drafts keeps a link. Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, docxw, draftvols as DV, acrmore as AM
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n"
                                                 "Volume II Management\n2.1 Management Plan")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()

def file_drafts():
    """4.174.0 (DH5; his card D2, 2026-12-10): the Word file in a volume's folder is not read; File as the next draft
    keeps it on Documents first, as the offer's button does."""
    import draftoffer as DO
    return DO.file_all(w.ws, getattr(w.review, "M", None))



def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page)
M = w.review.M
vols = DV.volumes(M)
ap = w.acronym_page
w.go("acronyms"); app.processEvents()
s = ap.session
check("the effort's acronym session", s is not None)
AM.add_manual(s, "KPO", "Acronym", "Kestrel Program Office", "", ("results", "list"))
from skqt.acrlayout import list_entries
check("KPO is in the list", ("KPO", "Kestrel Program Office") in list_entries(s), list_entries(s))

F1, F2 = os.path.join(tmp, "lib1"), os.path.join(tmp, "lib2"); os.makedirs(F1); os.makedirs(F2)
d1 = docxw.Doc(); d1.heading(vols[0], 1); d1.heading("1.1 Technical Approach", 2)
d1.rich([("The KPO reviews each design. The Kestrel Program Office (KPO) leads the work. The ZQX bench runs nightly.", None)])
p1 = os.path.join(F1, "Tech.docx"); d1.save(p1)
d2 = docxw.Doc(); d2.heading(vols[1], 1); d2.heading("2.1 Management Plan", 2)
d2.rich([("The ZQX bench and the WVR log are kept weekly.", None)])
p2 = os.path.join(F2, "Mgmt.docx"); d2.save(p2)
DV.set_folder(w.ws, vols[0], F1); DV.set_folder(w.ws, vols[1], F2)


import acrfound as FD
from skqt import shredmenu as SM
check("Shred's menu has no acronym group (his card, 2026-12-04 23:58 MT)", all(g[0] != "acronyms" for g in SM.groups())
      and "acronym" not in SM.WHAT, [g[0] for g in SM.groups()])
s.results["KPO"]["customer_definitions"] = ["Kestrel Program Office"]
s.results["KPO"]["locations"] = ["SOW.pdf (Page 3)", "Section_L_print.pdf (Page 1)", "From our drafts: Tech | section '1.1'"]   # 4.187.9
AM.add_manual(s, "KNX", "Acronym", "", "", ("results", "list"))       # 4.187.9: in the list with no definition yet
AM.add_manual(s, "KHS", "Acronym", "Kestrel Habitat System", "", ("results", "list"))
s.results["KHS"]["customer_definitions"] = ["Kestrel Habitat System"]
AM.add_manual(s, "KDL", "Acronym", "Kestrel Data Link", "", ("results", "list"))
s.results["KDL"]["customer_definitions"] = ["Kestrel Downlink"]
pg = w.draftacr_page
w.go("draftacr"); app.processEvents()
file_drafts(); rows = pg.check(); app.processEvents()
FD.record(w.ws, vols[1], {"use": {}, "figures": {"use": {"KDL": 2}, "where": {"KDL": ["Figure 2-1"]}}})
w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
check("4.169.0 (NT1): Acronyms: Decide, List, Changes, First use", w._tab_keys == ["acronyms", "acrlist", "acrchanges", "draftacr"]
      and w.stack.currentWidget() is lp,
      w._tab_keys)
check("The list's main button is Export the list... (4.143.0, TP2; was In our drafts)", lp.bar.main is not None and lp.bar.main.text() == "Export the list...",
      lp.bar.main.text() if lp.bar.main else None)
lp.fill(); app.processEvents()
col = FD_COL = lp.table.horizontalHeader().model().headerData(4, __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.Horizontal)
def found(t):
    return lp.table.item(lp.terms.index(t), 4).text() if t in lp.terms else None
DOCS = lambda t: ", ".join(FD.docs_of(s, t)) or "Customer"      # 4.187.9: the customer's documents by name
check("4.187.9: Found in names the customer's documents, not Customer", all(n.endswith(".pdf") for n in FD.docs_of(s, "KPO"))
      and FD.docs_of(s, "KPO") and not found("KPO").startswith("Customer"), (FD.docs_of(s, "KPO"), found("KPO")))
check("Found in: the documents and Our text, with the volume", found("KPO") == f"{DOCS('KPO')} · Our text ({vols[0]}: 2)", found("KPO"))
check("... Our figure, with the figure's name", found("KDL") == f"{DOCS('KDL')} · Our figure ({vols[1]}: Figure 2-1)", found("KDL"))
check("... a head-start term our drafts do not use: its documents only", found("KHS") == DOCS("KHS"), found("KHS"))
from skqt import design as D
grey = D.color("faint").name()
check("a known meaning is grey", lp.table.item(lp.terms.index("KHS"), 1).foreground().color().name() == grey
      and lp.table.item(lp.terms.index("KPO"), 1).foreground().color().name() != grey)
lp.f_found.setCurrentText("Only in the customer's documents"); app.processEvents()
check("filter: Only in the customer's documents", lp.terms == ["KHS"], lp.terms)
lp.f_found.setCurrentText("Only in figures"); app.processEvents()
check("filter: Only in figures", lp.terms == ["KDL"], lp.terms)
lp.f_found.setCurrentText("Meanings differ"); app.processEvents()
check("filter: Meanings differ (the customer's meaning is not the list's)", lp.terms == ["KDL"], lp.terms)
lp.f_found.setCurrentIndex(0); app.processEvents()
d1 = docxw.Doc(); d1.heading(vols[0], 1); d1.heading("1.1 Technical Approach", 2)
d1.rich([("The design is reviewed weekly.", None)])
d1.save(p1)
w.go("draftacr"); app.processEvents(); file_drafts(); pg.check(); w.go("acrlist"); app.processEvents(); lp.fill()
check("checked again: a term the draft dropped is no longer marked for it", found("KPO") == DOCS("KPO"), found("KPO"))
check("... each volume's check replaces its own marks (no figure uses KDL in the second volume's draft)", found("KDL") == DOCS("KDL"), found("KDL"))
# 4.187.9 (his words, 2026-12-14 14:26 MT): rows with no definition yet or for author review carry a color, in the legend
import acrreview as AR
from skqt import effortlistpage as ELP
lp.f_status.setCurrentIndex(1); app.processEvents()
nodef = [t for t in lp.terms if lp.status_of(lp.L.rows[t]) == ELP.NODEF]
withdef = [t for t in lp.terms if lp.status_of(lp.L.rows[t]) != ELP.NODEF and lp.L.rows[t]["Status"] == "In the list"]
AR.mark(w.ws, withdef[0], "check"); lp.fill(); app.processEvents()
bg = lambda t: lp.table.item(lp.terms.index(t), 1).background().color()
check("a row with no definition yet is yellow", nodef and bg(nodef[0]).getRgb()[:3] == ELP.ROWFILL[ELP.NODEF], (nodef, nodef and bg(nodef[0]).getRgb()))
check("a row for author review is purple", bg(withdef[0]).getRgb()[:3] == ELP.ROWFILL[ELP.REVIEW], bg(withdef[0]).getRgb())
plain = [t for t in withdef[1:] if t not in AR.marked(w.ws)]
check("... a row with a definition and no mark has no color", not plain or bg(plain[0]).alpha() == 0 or bg(plain[0]).getRgb()[:3] not in ELP.ROWFILL.values(), plain)
from PySide6.QtWidgets import QLabel as _QL
words = [x.text() for x in lp.findChildren(_QL)]
check("the legend names both colors", "no definition yet" in words and "for author review" in words)
check("Notes is hidden: the colors say it", lp.table.isColumnHidden(__import__("skqt.effortlistpage", fromlist=["x"]).COLS.index("Notes")))
# 4.187.9 (his card, 14:36 MT: "One Show menu and Search"): no other menus in the row
from PySide6.QtWidgets import QComboBox as _QC
from skqt import acrwords as W_
shown_menus = [c for c in lp.findChildren(_QC) if c.isVisibleTo(lp) and c is not lp.scope and c is not lp.doc_box]   # 4.214.0 (DP1): his card "Decide and Lists both" adds the Document chooser
check("one Show menu: the kind, where found and submission menus are gone", shown_menus == [lp.f_status], [c.currentText() for c in shown_menus])
texts = [lp.f_status.itemText(i) for i in range(lp.f_status.count())]
check("... Show holds the kinds, where found and the submission choices", "Acronyms" in texts and "Only in figures" in texts
      and "Used in the submission volumes" in texts, texts)
lp.f_status.setCurrentText(W_.shown("Added to effort list")); lp.f_found.setCurrentText("Meanings differ"); app.processEvents(); want = list(lp.terms)
lp.f_found.setCurrentIndex(0); lp.f_status.setCurrentText("Meanings differ"); app.processEvents()
check("... a Show choice of where found filters as its menu did", want and lp.terms == want and lp.f_found.currentText() == "Meanings differ", (want, lp.terms))
lp.f_status.setCurrentIndex(lp.f_status.findText("Acronyms")); app.processEvents()
check("... Acronyms shows the acronyms added", lp.terms and all(lp.L.rows[t].get("Type", "").startswith("Acronym") for t in lp.terms)
      and lp.f_found.currentIndex() == 0, lp.terms)
lp.f_status.setCurrentIndex(0); app.processEvents()
check("Drafts > Status keeps a link to Acronyms in the drafts", w.draftstatus_page.bar.action("Acronyms in the drafts") is not None
      if hasattr(w, "draftstatus_page") else w.pages["drafts"].bar.action("Acronyms in the drafts") is not None)
w.close()
n = sum(checks)
print(f"QT ACRLIST 4121 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
