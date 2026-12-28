"""4.214.0 offscreen (DP1; his words 2026-12-17 12:16 MT: "I need to be able to see the acronyms by document. The left
panel is too narrow and there is no way to switch between docs for acronyms soni can just see those in a single
document"; his card pick "Decide and Lists both"). Decide and Lists each have a Document chooser (All documents, then
each file, with counts) that narrows the list (and Decide's page) to one file; Decide's term list opens wider and keeps
its dragged width. Fictional content (the Kestrel program)."""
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
from skqt import acrdocpick as DP, acrdecidetab as DT, modes as MO
import acrpages as AG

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
docs = []
for name, text in (("Kestrel_alpha.docx", "The KGS team tests the KQZ panel by the KGS hut."),
                   ("Kestrel_bravo.docx", "The KLMB link reaches the KGS mast and the PNTR beacon.")):
    p = os.path.join(tmp, name); d = Document(); d.add_paragraph(text); d.save(p); docs.append(p)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan(docs)
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
app.processEvents()
s = ap.session
check("the scan found the terms", {"KGS", "KQZ", "KLMB"} <= set(s.results), sorted(s.results))

# ---- Decide: the Document chooser
box = ap.showing_box
DT.fill_showing(ap); app.processEvents()
items = [(box.itemText(i), box.itemData(i)) for i in range(box.count())]
check("Decide: no drop-down over the list; the Document chooser is under Filter on the bar (4.292.0)", not box.isVisibleTo(w) and ap.b_filter.isVisibleTo(w), items)
check("Decide: All documents first, then each file (then Select a Document..., 4.235.0)", [d for _t, d in items] == ["", "Kestrel_alpha.docx", "Kestrel_bravo.docx", "+add"], items)
check("Decide: each item says how many terms", all(t.endswith(")") and "(" in t for t, d in items if d != "+add"), items)
ap.f_status.setCurrentText(__import__("skqt.acrwords", fromlist=["x"]).shown("All statuses")) if ap.f_status.findText("All statuses") >= 0 else None
box.setCurrentIndex(box.findData("Kestrel_alpha.docx")); app.processEvents()
ap.fill(); app.processEvents()
check("Decide: alpha holds KGS and KQZ", {"KGS", "KQZ"} <= set(ap.terms), ap.terms)
check("Decide: alpha leaves out KLMB", "KLMB" not in ap.terms, ap.terms)
pg = DT.pages(ap, AG.pages(s.results))
check("Decide: the page beside the list holds alpha's pages only", pg and all(p["name"] == "Kestrel_alpha.docx" for p in pg), [p["name"] for p in pg])
box.setCurrentIndex(box.findData("Kestrel_bravo.docx")); app.processEvents()
check("Decide: bravo holds KLMB, not KQZ", "KLMB" in ap.terms and "KQZ" not in ap.terms, ap.terms)
box.setCurrentIndex(0); app.processEvents()
check("Decide: All documents shows them all", {"KGS", "KQZ", "KLMB"} <= set(ap.terms), ap.terms)

# ---- Decide: the wider term list, kept as dragged
sp = ap.decide_split
check("Decide: the term list opens at 320, the page with the most room (I1, his pick 2026-12-27; 520 before)",
      DP.list_width() == 320 and sp.sizes()[0] == 320 and ap.onpage.width() > 2 * sp.sizes()[0], (DP.list_width(), sp.sizes()))
sp.setSizes([610, 800]); sp.splitterMoved.emit(610, 1); app.processEvents()
t0 = time.time()
while MO.settings().get(DP.LIST_KEY) is None and time.time() - t0 < 3:
    app.processEvents(); time.sleep(0.05)
check("Decide: the dragged width is kept", int(MO.settings().get(DP.LIST_KEY) or 0) == sp.sizes()[0], (MO.settings().get(DP.LIST_KEY), sp.sizes()))

# ---- 4.292.0: the list narrower, the legend over both (his words 2026-12-21 19:35 MT)
sp.setSizes([10, 3000]); app.processEvents()
check("Decide: the list drags much narrower than before (was 359 at least)", sp.sizes()[0] <= 200, sp.sizes())
check("Decide: nothing over the list is cut off when it is narrow", all(x.mapTo(ap.decide_list, x.rect().topRight()).x()
      <= ap.decide_list.width() for x in (ap.showing, ap.table) if x.isVisibleTo(w)) and ap.table.y() <= 2, ap.table.geometry())
check("Decide: the list and the page start right under the bar; the color key is on its button (4.310.0)", sp.y() <= 2, sp.geometry())
MO.save(**{DP.LIST_KEY: 150})
check("Decide: a narrow width is kept for next time", DP.list_width() == 150, DP.list_width())
# ---- I1 (4.364.0; his pick 2026-12-27): "a divider that stays where you put it"
def drag(to):
    sp.setSizes([to, sum(sp.sizes()) - to]); sp.splitterMoved.emit(sp.sizes()[0], 1); app.processEvents()


def spin(n=8):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


drag(420); at = sp.sizes()[0]
w.resize(1024, 700); spin()
small = sp.sizes()[0]
w.resize(1500, 950); spin()
check("I1: a small window and back, and the divider is where it was put", sp.sizes()[0] == at == 420, (at, small, sp.sizes()))
w.go("home"); spin(); w.go("acronyms"); spin()
check("... and after another page", sp.sizes()[0] == at, sp.sizes())
w.resize(1024, 700); spin(); time.sleep(0.7); spin()
check("... a window made small is not taken for a drag", DP.list_width() == at, DP.list_width())
w.resize(1500, 950); spin()

# ---- Lists: the Document chooser
s.add(["KGS", "KQZ", "KLMB"])
s.effort.rows["KQZ"]["Used in volumes"] = "Kestrel Technical"
s.effort.save()
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
lp.fill(); app.processEvents()
lb = lp.doc_box
litems = [(lb.itemText(i), lb.itemData(i)) for i in range(lb.count())]
check("Lists: the Document chooser shows on the Volume row", lb.isVisibleTo(w) and lp.vol_row.isAncestorOf(lb), litems)
check("Lists: All documents (3), alpha (2), bravo (2)", [t for t, _d in litems] == ["All documents (3)", "Kestrel_alpha.docx (2)", "Kestrel_bravo.docx (2)"], litems)
lb.setCurrentIndex(lb.findData("Kestrel_bravo.docx")); app.processEvents()
check("Lists: bravo lists KGS and KLMB only", sorted(lp.terms) == ["KGS", "KLMB"], lp.terms)
lp.vol_pick = "Kestrel Technical"; lp.fill(); app.processEvents()
check("Lists: the volume and the document narrow together", lp.terms == [], lp.terms)
lp.vol_pick = "All volumes"; lb.setCurrentIndex(0); app.processEvents()
check("Lists: All documents lists them all", sorted(lp.terms) == ["KGS", "KLMB", "KQZ"], lp.terms)
check("words: a draft is named Our draft", DP.shown("From our drafts: Technical Volume") == "Our draft: Technical Volume")

w.go("acronyms"); spin()
drag(260); w.close(); app.processEvents()
check("I1: closing right after a drag still keeps it", DP.list_width() == 260, DP.list_width())
print(f"{sum(checks)} of {len(checks)} passed")
sys.exit(0 if all(checks) else 1)
