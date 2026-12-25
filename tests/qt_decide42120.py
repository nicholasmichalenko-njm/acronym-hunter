"""4.212.0 (AM3 of claude/stationkeeper-acronyms-direction.md, "Steps from his comments"; his card 2026-12-16 23:20 MT, "OK,
build AM3 and AM4 first"), offscreen, on a fictional effort. Decide is purely about deciding (C6): the title is
"Acronyms, Abbreviations, Measurements and Units" with no line under it (C12, C26); the bar is Scan again and Next to
decide (C10); Showing, Paste a picture, Add a file..., Add a term, the hint text and the pages list are gone (C2 to C4,
C9, C13, C14); the term list on the left and the page on the right show together, and a click on a term goes to its
find with the card open (C5); the card's Tag: Author Review turns into Remove tag for Author Review (C22).
Fictional content only."""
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
from skqt import mainwin as MW, acrdecidetab as DT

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
ap, lp, fp = w.acronym_page, w.acrlist_page, w.draftacr_page
from skqt import mainwin as MW, pagetitles as PT, acrdecidetab as DT, acrtopline as TL, acrtag as TG, acrlistmarks as LM
from PySide6.QtWidgets import QDialog, QPushButton


def pump(n=20):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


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
file_drafts(); __import__("pickversion").all_on(ap.host.ws); DT.read_again(ap); pump()   # 4.235.0 (NR2): picked onto the list

from skqt import acrlayout as AL
import acrlater as LT
def kids(widget):
    return [b.text() for b in widget.commands]

# ---- C12, C26: the title, no line under it
for k, _t in MW.TABS["acronyms"]:
    w.go(k); pump(3)
    check(f"{k}: titled Acronyms, Abbreviations, Measurements and Units, no line under it",
          w.page_title.text() == "Acronyms, Abbreviations, Measurements and Units" and not w.page_sub.isVisibleTo(w),
          (w.page_title.text(), w.page_sub.text()))
w.go("drafts"); pump(3)
check("4.242.0 (LF3, his card L2): no page shows a line under its title; it is the title's tooltip",
      not w.page_sub.isVisibleTo(w) and w.page_title.toolTip() != "")
w.go("acronyms"); pump(10)

# ---- C6, C10: the bar
bar = ap.decide_bar
check("Decide's bar is Scan again, Filter (4.292.0), Suggest Meanings (4.351.0), Key (4.310.0) and Next to decide (main), nothing else", [b.text() for b in bar.commands if b is not bar.main] == ["Scan again", "Filter", "Suggest Meanings", "Key"]
      and bar.main.text() == "Next to decide", kids(bar))
check("... no More, no Export", not bar.more_menu.actions() and not bar.export_menu.actions())
# ---- C2, C13, C14: what goes
check("Showing is gone; the Document chooser (4.214.0, DP1) is its one successor", ap.showing_box.itemText(0).startswith("All documents"))
check("the On the page / As a list switch is gone", not ap.tabs.isVisibleTo(w))
check("the pages list is gone", not ap.onpage.list.isVisibleTo(w) and not ap.onpage.doc_pick.isVisibleTo(w))
check("the hint text is gone", not ap.onpage.hint.isVisibleTo(w))
# ---- C5: the list and the page together
check("the term list and the page show together, side by side", ap.table.isVisibleTo(w) and ap.onpage.isVisibleTo(w)
      and ap.table.window() is w and ap.decide_split.indexOf(ap.onpage) == 1)
check("the list holds what is left to decide", "QRV" in ap.terms and AL.current_count(ap) == "To decide", ap.terms)
check("the list's Show is under Filter (4.292.0)", not ap.show_box.isVisibleTo(w) and ap.b_filter.isVisibleTo(w))
r = ap.terms.index("QRV")
ap.table.cellClicked.emit(r, 0); pump(30)
check("a click on a term goes to its find on the page, with the card open", ap.onpage.bar is not None
      and {x["term"] for x in ap.onpage.selected()} == {"QRV"}, (ap.onpage.key, ap.onpage.sel))
# ---- C22: Tag: Author Review, then Remove tag for Author Review
f = ap.onpage.bar
check("the card says Tag: Author Review", f.b_later.text() == "Tag: Author Review", f.b_later.text())
f.b_later.click(); pump(20)
check("... a press tags it for author review", LT.reason_of(s, "QRV") == "author")
ap.table.cellClicked.emit(ap.terms.index("QRV"), 0) if "QRV" in ap.terms else AL.show(ap, None)
pump(5)
if "QRV" not in ap.terms:
    AL.show(ap, None); pump(5)
ap.table.cellClicked.emit(ap.terms.index("QRV"), 0); pump(30)
f = ap.onpage.bar
check("... and then the card says Remove tag for Author Review", f is not None and f.b_later.text() == "Remove tag for Author Review",
      f.b_later.text() if f is not None else None)
f.b_later.click(); pump(20)
check("... a press takes the tag off", LT.reason_of(s, "QRV") is None)
# a term in the list tagged Author review: the tag comes off, and Undo puts the same tag back (same id, sections, sends)
import acrreview as AR
s.add(["QRV"], "Quick Response Vehicle"); fl = AR.mark(w.ws, "QRV", "Quick Response Vehicle", s.results["QRV"]["locations"])
AL.show(ap, None); pump(5)
ap.table.cellClicked.emit(ap.terms.index("QRV"), 0); pump(30)
f = ap.onpage.bar
check("a tagged term in the list: the card says Remove tag for Author Review", f is not None and f.b_later.text() == "Remove tag for Author Review",
      f.b_later.text() if f is not None else None)
f.b_later.click(); pump(20)
check("... a press takes its tag off", not AR.is_marked(w.ws, "QRV"))
ap.onpage.undo_last(); pump(10)
check("... and Undo puts the same tag back", AR.marked(w.ws).get("QRV", {}).get("id") == fl["id"], AR.marked(w.ws).get("QRV"))
AL.pick_count(ap, "To decide"); pump(5)
# ---- nothing left: still one view
s.add(["QRV"], "Quick Response Vehicle"); ap.fill(); pump(20)
check("with nothing left to decide, the list and page stay together", ap.tab_stack.currentIndex() == 0 and ap.table.isVisibleTo(w))
check("the empty page has no Add a file", not getattr(ap, "b_empty_add", None) or not ap.b_empty_add.isVisibleTo(w))

print(f"{sum(checks)}/{len(checks)} checks passed")
import hangguard   # 4.257.0: TerminateProcess on Windows; os._exit still ran the unload that crashed on close (accepted 4.217.0)
hangguard.end(0 if all(checks) else 1)
