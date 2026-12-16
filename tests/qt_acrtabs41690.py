"""4.169.0 (NT1, NT1a, NT2, NT3, NT4, NT5, NT5a of claude/stationkeeper-acronyms-direction.md, "The Acronyms tabs,
rethought by the steps of the job"; his "Build the new tabs", 2026-12-09), offscreen, on a fictional effort. The tabs
are Decide, List, Changes, First use, each with its one-line purpose. Decide shows what is left to decide, with one
Showing chooser and one Read again, and no More. A line across the top holds Customer's lists (this effort) and My
database (this PC), each with Add a file. List holds the effort's terms: Export the list..., Add a term, Open in
Excel; Import a list is gone; New and Removed since the last draft; Show: Differs from the volume's Acronyms table.
First use is a tab with Save fixes for Word. The type tags read Acro, Abb, Unit, Sym, with a legend (his words, 17:18
MT). Fictional content only."""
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
vols = DV.volumes(M)
ap, lp, fp, cp = w.acronym_page, w.acrlist_page, w.draftacr_page, w.acrchanges_page
from skqt import mainwin as MW, pagetitles as PT, acrdecidetab as DT, acrtopline as TL, acrtag as TG, acrlistmarks as LM
from PySide6.QtWidgets import QDialog, QPushButton


def pump(n=20):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


# ---- NT1: the tabs
w.go("acronyms"); pump()
check("the tabs are Decide, List, Changes, First use, in that order", MW.TABS["acronyms"] == [("acronyms", "Decide"), ("acrlist", "List"),
      ("acrchanges", "Changes"), ("draftacr", "First use")] and [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())]
      == ["Decide", "List", "Changes", "First use"], [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())])
want = {"acronyms": "Finds still to decide", "acrlist": "The terms in this effort's list"}
check("each tab has one line saying what it is for", all(PT.TITLES[k][1] == v for k, v in want.items())
      and all(PT.TITLES[k][1] and len(PT.TITLES[k][1]) < 130 for k, _t in MW.TABS["acronyms"]), [PT.TITLES[k] for k, _t in MW.TABS["acronyms"]])
check("... and one title for all four", len({PT.TITLES[k][0] for k, _t in MW.TABS["acronyms"]}) == 1)
s = ap.session
check("the effort's acronym session", s is not None)

# ---- Decide's bar: five commands, no More
bar = ap.decide_bar
check("Decide's bar: Next to decide (main), Read again, Add a file..., Paste a picture, Add a term", bar.main.text() == "Next to decide"
      and [b.text() for b in bar.commands if b is not bar.main] == ["Read again", "Add a file...", "Paste a picture", "Add a term"],
      [b.text() for b in bar.commands])
check("... with no More and no Export menu", not bar.more_menu.actions() and not bar.export_menu.actions()
      and not ap.bars.isVisibleTo(w), [a.text() for a in bar.more_menu.actions()])
check("Scan again, Check the drafts and Customer's lists... are not on Decide's bar", not {"Scan again", "Check the drafts", "Customer's lists..."}
      & {b.text() for b in bar.commands})
check("Decide's two views: On the page, As a list", [ap.tabs.tabText(i) for i in range(ap.tabs.count())] == ["On the page", "As a list"])

# ---- a draft, read by Read again
AM.add_manual(s, "KPO", "Acronym", "Kestrel Program Office", "", ("results", "list"))
AM.add_manual(s, "KGS", "Acronym", "Kestrel Ground Segment", "", ("results", "list"))
F1 = os.path.join(tmp, "lib1"); os.makedirs(F1)
p1 = os.path.join(F1, "Tech.docx")
from docx import Document


def draft(paras, table=None):
    d = Document(); d.add_heading(vols[0], 1); d.add_heading("1.1 Technical Approach", 2)
    if table:
        t = d.add_table(rows=len(table), cols=2)
        for i, r in enumerate(table):
            for j, c in enumerate(r):
                t.cell(i, j).text = c
    for text in paras:
        d.add_paragraph(text)
    d.save(p1)


draft(["The Kestrel Program Office (KPO) leads the work. The KPO meets weekly.", "The KGS links each site. The QRV bench runs nightly."],
      table=[["Acronym", "Meaning"], ["KPO", "Kestrel Program Office"], ["ZZT", "Zenith Zone Table"]])
DV.set_folder(w.ws, vols[0], F1)
import acrchecks as AK
file_drafts(); got = DT.read_again(ap); pump()
check("Read again with no customer scan kept reads the drafts at once", isinstance(got, list) and any(r["report"] is not None for r in got), got)
check("... and each reading is kept for Changes", len(AK.history(w.ws, vols[0])) == 1)
check("... a term the draft uses that is not in the list is on Decide", "QRV" in s.results and "QRV" in ap.terms, ap.terms)

# ---- NT1a: Decide shows only what is left
from skqt import acrlayout as AL
check("Decide opens on Show: To decide", AL.current_count(ap) == "To decide" and "KPO" not in ap.terms and "KGS" not in ap.terms, ap.terms)
s.add(["QRV"], "Quick Response Vehicle"); ap.fill(); pump()
check("a decided find leaves Decide", "QRV" not in ap.terms, ap.terms)
AL.show(ap, None); pump()
check("Show brings the decided ones back", {"QRV", "KPO", "KGS"} <= set(ap.terms), ap.terms)
AL.pick_count(ap, "To decide"); pump()

# ---- T7: Showing
DT.fill_showing(ap)
box = ap.showing_box
texts = [box.itemText(i) for i in range(box.count())]
check("Showing: everything, the customer's documents, our drafts, then each file", texts[:3] == [DT.EVERY, DT.CUST, DT.OURS]
      and box.isVisibleTo(w) and box.currentIndex() == 0, texts)
check("Showing passes by where a find is", DT.passes(ap, "X", {"locations": ["SOW.pdf (p.2)"]}))
box.setCurrentIndex(box.findData(DT.OURS)); pump()
check("... our drafts: a find of a draft passes, a customer's does not", DT.passes(ap, "X", {"from_drafts": [vols[0]], "locations": []})
      and not DT.passes(ap, "X", {"locations": ["SOW.pdf (p.2)"]}))
check("... and the pages follow it", all(p["name"].startswith(DV.FROM) for p in ap.onpage.shown_pages()), [p["name"] for p in ap.onpage.shown_pages()])
box.setCurrentIndex(box.findData(DT.CUST)); pump()
check("... the customer's documents: the reverse", not DT.passes(ap, "X", {"from_drafts": [vols[0]], "locations": [f"{DV.FROM}: {vols[0]}"]})
      and DT.passes(ap, "X", {"locations": ["SOW.pdf (p.2)"]}) and not ap.onpage.shown_pages(), ap.onpage.shown_pages())
box.setCurrentIndex(0); pump()
check("the page view's own document chooser is not shown (Showing does it)", not ap.onpage.doc_pick.isVisibleTo(w))
check("Show Not a term is a visible tick, not a More entry", ap.show_not_box.text() == "Show Not a term" and not ap.on_bar.isVisibleTo(w))

# ---- NT3: the line across the top
line = w.acr_topline
check("the line across the top shows on every Acronyms tab", all((w.go(k), pump(3), line.isVisibleTo(w))[2] for k, _t in MW.TABS["acronyms"]))
w.go("drafts"); pump(3)
check("... and not on another page", not line.isVisibleTo(w))
w.go("acronyms"); pump(3)
check("it says Customer's lists: 0 (this effort) and My database: N terms (this PC)", line.cust.text() == "Customer's lists: 0 (this effort)"
      and line.db.text().startswith("My database: ") and line.db.text().endswith("terms (this PC)"), (line.cust.text(), line.db.text()))
check("... each with Add a file", line.cust_add.text() == "Add a file" and line.db_add.text() == "Add a file" and line.cust_add.isVisibleTo(w))
cl = os.path.join(tmp, "Kestrel_customer_list.csv")
open(cl, "w", encoding="utf-8").write("Acronym,Definition\nKTS,Kestrel Test Stand\nKPO,Kestrel Program Office\n")
TL.add_customer(w, [cl]); pump()
check("Add a file beside Customer's lists keeps the list with the effort", len(w.ws.get("client_lists", [])) == 1
      and line.cust.text() == "Customer's lists: 1 (this effort)", (w.ws.get("client_lists", []), line.cust.text()))
db = os.path.join(tmp, "my_database.csv")
open(db, "w", encoding="utf-8").write("Term,Category,Definition,Action\nKXV,Acronym,Kestrel Crossing Vehicle,Include\nKXW,Acronym,Kestrel Crossing Wing,Include\n")
info = TL.add_database(w, db); pump()
check("Add a file beside My database runs the loader Team References runs, into the same database", bool(info) and info["rows"] == 2 and TL.db_terms() >= 2
      and {"KXV", "KXW"} <= {r[0] for r in A.read_db_rows()} and f"{TL.db_terms():,} terms" in line.db.text(), (info, line.db.text()))

# ---- NT5, NT5a: List
w.go("acrlist"); pump()
check("List's bar: Export the list... (main), Add a term, Open in Excel", lp.bar.main.text() == "Export the list..."
      and [b.text() for b in lp.bar.commands if b is not lp.bar.main] == ["Add a term", "Open in Excel"], [b.text() for b in lp.bar.commands])
check("... no More, and Import a list is gone", not lp.bar.more_menu.actions() and "Import a list..." not in lp.bar.labels()
      and not [b for b in lp.findChildren(QPushButton) if "Import" in b.text() and b.isVisibleTo(w)], lp.bar.labels())
check("List holds only terms in the effort's list", set(lp.terms) == {"KPO", "KGS", "QRV"}, lp.terms)
from skqt import acrlistbar as LB
dlg = LB.export_window(lp, run=False)
inside = [b.text() for b in dlg.findChildren(QPushButton)]
check("Lists... and Flags (Excel)... are inside Export the list... (4.174.0, DH5: Volumes... is gone; a term's volumes come from the drafts)", {"Lists...", "Flags (Excel)..."} <= set(inside) and "Volumes..." not in inside, inside)
dlg.reject()
from skqt import findrules as FR
ap.no_dialogs = True
fr = FR.window(ap, run=False)
check("Which meaning wins... is in Skipped and corrected terms", "Which meaning wins..." in [b.text() for b in fr.findChildren(QPushButton)])
fr.reject()
LB.add_term(lp, term="KTX", category="Acronym", definition="Kestrel Test Exchange", to=("results", "list")); pump()
check("Add a term on List puts the term on the effort's list", "KTX" in lp.terms, lp.terms)

# the next draft: QRV gone, ZNT new; the volume's own Acronyms table lists ZZT (not used) and not KGS (used)
draft(["The Kestrel Program Office (KPO) leads the work. The KPO meets weekly.", "The KGS links each site. The ZNT log is kept."],
      table=[["Acronym", "Meaning"], ["KPO", "Kestrel Program Office"], ["ZZT", "Zenith Zone Table"]])
file_drafts(); fp.check(); pump()
s.add(["ZNT"], "Zenith Note Trail"); pump()
w.go("acrlist"); pump(); lp.fill()
notes = {t: lp.table.item(i, lp.table.columnCount() - 1).text() for i, t in enumerate(lp.terms)}
check("List marks a term New since the last draft", LM.NEW in notes.get("ZNT", ""), notes)
check("... and Removed since the last draft", LM.REMOVED in notes.get("QRV", ""), notes)
check("... and leaves the others alone", notes.get("KPO") == "", notes)
i = lp.f_status.findText(LM.TABLEDIFF)
check("Show has Differs from the volume's Acronyms table", i >= 0)
lp.f_status.setCurrentIndex(i); pump()
notes = {t: lp.table.item(k, lp.table.columnCount() - 1).text() for k, t in enumerate(lp.terms)}
check("... it lists the terms the volume uses and its table does not hold", "KGS" in lp.terms and "not in its Acronyms table" in notes.get("KGS", "")
      and "KPO" not in lp.terms, notes)
lp.f_status.setCurrentIndex(0); pump()

# ---- NT4: First use
w.go("draftacr"); pump()
check("First use opens as a tab, with the volume's draft read", w.stack.currentWidget() is fp and fp.review.report is not None
      and fp.review.isVisibleTo(w), fp.review.path)
# UO-A (4.205.0): KGS, the first finding, is used once, so the bar's two answers say Write it out here and Keep the acronym
check("its bar (4.197.0, FU4: Save fixes for Word is gone): the main answer, the other answer, Fix all of this kind, Next first use",
      fp.bar.main.text() == "Write it out here"
      and [b.text() for b in fp.bar.commands if b is not fp.bar.main] == ["Keep the acronym", "Fix all of this kind", "Next first use"]
      and not fp.bar.more_menu.actions(), [b.text() for b in fp.bar.commands])
rv = fp.review
check("the findings, in reading order: KGS and ZNT are used once (UO-A); nothing says Not in the list here", [f["term"] for f in rv.rows] == ["KGS", "ZNT"]
      and "Not in the list" not in rv.count_btns, [(f["term"], f["kind"]) for f in rv.rows])
# 4.194.0 (FU2, design 2 OK'd 2026-12-14 21:24 MT): Count first use from here joins the right-click, last
check("a finding's right-click: its two answers, Flag for the author..., Count first use from here", [t for t, _f in rv.row_actions()]
      == ["Write it out here", "Keep the acronym", "Flag for the author...", "Count first use from here"])
rv.take(); pump()
check("Fix writes the copy and says so, with Undo the last fix and Open the copy's folder on the line", os.path.isfile(rv.copy_path())
      and "Undo the last fix" in rv.copy_line.text() and "Open the copy's folder" in rv.copy_line.text(), rv.copy_line.text())
import firstusefix as FX, json
path = FX.path(w.effort_path)                                       # 4.197.0 (FU4): written at once, no Save step
data = json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else {}
check("Fix writes first_use_fixes.json at once, with the fix", [x["term"] for x in data["volumes"][vols[0]]["findings"]
                                                                  if x["answer"] == FX.FIX] == ["KGS"], data)

# ---- the changes tab opens a term not in the list on Decide
w.go("acrchanges"); pump()
check("Changes: Go to next change (main) and Read this draft again (4.179.0, DC3)", cp.bar.main.text() == "Go to next change"
      and [b.text() for b in cp.bar.commands if b is not cp.bar.main] == ["Read this draft again"] and not cp.bar.more_menu.actions())

# ---- the tags and their legend (his words, 17:18 MT)
check("the tags read Acro, Abb, Unit, Sym", [TG.tag_of(k) for k in ("Acronym", "Abbreviation", "Unit", "Symbol", "Acronym (Candidate)", "")]
      == ["Acro", "Abb", "Unit", "Sym", "Acro", ""])
check("the legend says each tag's word, then filled and outline", [(t, f, wd) for t, f, wd in TG.LEGEND] == [("Acro", True, "Acronym"),
      ("Abb", True, "Abbreviation"), ("Unit", True, "Unit"), ("Sym", True, "Symbol"), ("Abb", True, "filled: it has a definition"),
      ("Abb", False, "outline: no definition yet")], TG.LEGEND)
w.go("acronyms"); pump()
ap.tabs.setCurrentIndex(0); pump()
sw = [x for x in ap.onpage.findChildren(TG.Swatch) if x.isVisibleTo(w)]
check("the legend is above the page, with the status key", len(sw) == 6, len(sw))
ap.tabs.setCurrentIndex(1); pump()
check("... above Decide's list", len([x for x in ap.list_w.findChildren(TG.Swatch) if x.isVisibleTo(w)]) == 6)
w.go("acrlist"); pump()
check("... and above List", len([x for x in lp.findChildren(TG.Swatch) if x.isVisibleTo(w)]) == 6)
check("a tag is wide enough for its word at this size", TG.width(app.font()) >= __import__("PySide6.QtGui", fromlist=["x"]).QFontMetrics(TG._font(app.font())).horizontalAdvance("Acro"))

print(f"QT ACRTABS41690 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
import hangguard
hangguard.end(0 if all(checks) else 1)
