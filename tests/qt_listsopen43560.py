"""4.356.0 (open item D58: 3, 14 and 16), offscreen, on the fictional Kestrel effort.
(3) Lists with nothing added yet, and a draft read: the tab counted the draft's finds while the page said "The acronym
list is empty" and hid them. The groups show; the empty message is only for a list with nothing to show.
(14) The Decision Card said "No meaning yet" for a term the draft itself spells out, when the reading of the filed draft
(not a scan) sent it to Decide. The draft's own meaning is offered as Found in Text, with its place.
(16) A term marked Author review before it has a meaning could not be found again: Decide's Filter has Author review, and
Lists, Show: Author review holds it. Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import acrlater as LT, acrsuggest as SG, draftvols as DV, effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT LISTS OPEN 43560", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DB_FILE = os.path.join(tmp, "My_Acronyms.xlsx")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


import docx
import acrchecks as AK

w.open_effort("Kestrel"); pump()
TV = "Technical Volume"


def draft(name, spelled):
    p = os.path.join(tmp, name)
    dd = docx.Document()
    dd.add_heading("1.1 Approach", 1)
    dd.add_paragraph(spelled)
    dd.add_paragraph("The KGS and the KNAV relay hold the KMV on its track.")
    t = dd.add_table(rows=2, cols=2)
    for c, v in zip([c for r in t.rows for c in r.cells], ("Acronym", "Meaning", "KNAV", "Kestrel Navigation")):
        c.text = v
    dd.save(p)
    return p


def term():
    return {"text": 1, "figures": [], "para": 3, "head": "1.1 Approach", "spelled_first": True, "spelled_as": []}


NEW = ("KGS", "KNAV", "KMV")
p1 = draft("Technical Volume draft 1.docx", "The Kestrel Ground Segment (KGS) links both sites.")
w.go("acronyms"); pump()
ap = w.acronym_page
s = ap.session
AK.add(w.ws, TV, {"at": "2026-12-03T10:00:00", "file": os.path.basename(p1), "figures": {}, "unread": [], "figure_info": {},
                  "terms": {t: term() for t in NEW}})
rows = {"findings": [{"term": t, "kind": "unlisted"} for t in NEW]}
DV.send_unlisted(s, TV, rows, path=p1)
ap.fill(); pump()

# --- (3) Lists ----------------------------------------------------------------------------------------------------
w.go("acrlist"); pump()
lp = w.acrlist_page
lp.fill(); pump()
tab = w.page_tabs.tabText(w._tab_keys.index("acrlist"))
check("the tab counts the draft's three finds", tab == "Lists (3)", tab)
check("the page shows them", not lp.table.isHidden() and not lp.split.isHidden() and lp.row_of("KGS") is not None
      and not lp.table.isRowHidden(lp.row_of("KGS")), (lp.table.isHidden(), lp.split.isHidden()))
check("and does not say the list is empty", lp.empty.isHidden())

# --- (14) the draft's own meaning on the card ---------------------------------------------------------------------
said = {t: [(x["definition"], x["source"]) for x in SG.suggestions(s.results[t])] for t in NEW}
check("the draft's meaning is offered as Found in Text", said["KGS"] == [("Kestrel Ground Segment", "Text")], said)
check("... and the one its own acronym table gives", said["KNAV"] == [("Kestrel Navigation", "Text")], said)
check("a term the draft never spells out has none", said["KMV"] == [], said)
p2 = draft("Technical Volume draft 2.docx", "The Kestrel Ground Station (KGS) links both sites.")
DV.send_unlisted(s, TV, rows, path=p2)
got = [x["definition"] for x in SG.suggestions(s.results["KGS"])]
check("the next draft's meaning takes its place", got == ["Kestrel Ground Station"], got)
MV = "Management Volume"
DV.send_unlisted(s, MV, rows, path=p1)
got = [x["definition"] for x in SG.suggestions(s.results["KGS"])]
check("each volume's own meaning stands", sorted(got) == ["Kestrel Ground Segment", "Kestrel Ground Station"], got)

# --- (16) Author review with no meaning ---------------------------------------------------------------------------
LT.mark(s, ["KMV"], "author")
w.go("acronyms"); pump(); ap.fill(); pump()
from skqt import acrlayout as AL
names = [ap.show_box.itemData(i) for i in range(ap.show_box.count())]
check("Decide's Filter, Show has Author review", "Author review" in names, names)
AL.show(ap, "Author review"); pump()
check("it shows the marked term alone", list(ap.terms) == ["KMV"], ap.terms)
from skqt import acrfilter as FI
FI.back(ap); pump()
w.go("acrlist"); pump()
i = lp.f_status.findText("Author review")
lp.f_status.setCurrentIndex(i); lp.fill(); pump()
seen = [t for t in lp.slots if t is not None]
check("Lists, Show: Author review holds it too", seen == ["KMV"], seen)
check("... on a page that shows it", lp.empty.isHidden() and not lp.table.isHidden())

print(f"QT LISTS OPEN 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
