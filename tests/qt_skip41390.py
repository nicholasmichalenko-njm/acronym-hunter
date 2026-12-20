"""4.139.0 offscreen: Leave out always (SK1). Nicholas 2026-12-06 21:39 MT: "I'd like to be able to add them to a list of regularly
skipped yet legit candidates so they don't appear again when reviewing drafts for candidates each draft." Fictional
content (the Kestrel program)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import QCoreApplication, QEvent, QPointF
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrlayout as AL, skipui as SU, acrdecide as DC
import acrpage as P, acrskip as SK, acrfix as F
from PySide6.QtWidgets import QPushButton

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d0 = os.path.join(tmp, "Kestrel"); os.makedirs(d0)
L = E.EffortList(os.path.join(d0, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
S = os.path.join(A.BASE_DIR, "test_samples")
ap.scan([os.path.join(S, "Kestrel_Program_Manual.pdf")])
while ap.worker is not None and ap.worker.isRunning():
    app.processEvents()
app.processEvents()
s = ap.session
ap.tabs.setCurrentIndex(1); app.processEvents()


def settle():
    for _ in range(3):
        app.processEvents(); QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


def todo():
    return [t for t in ap.terms if P.passes(s.results[t], "To decide", AL.kind_of(s.results[t]))]


AL.pick_count(ap, "To decide"); settle()
first = todo()
t0 = first[0]
ap.select(t0); settle()
b = [x for x in ap.card_area.findChildren(QPushButton) if x.text() == "Add to exclusion list" and not x.isHidden()]
check("4.189.0 (EL2): the card has Add to exclusion list beside Not a term (it was Leave out always)",
      len(b) == 1 and b[0].toolTip().startswith("Never offered again"), [x.text() for x in ap.card_area.findChildren(QPushButton)])
m = SU.ask(ap, [t0], b[0], run=False)
acts = [a.text() for a in m.actions()]
check("... it asks which list: Every effort only, when the effort has no workbook of its own; then Ordinary word (4.233.0)",
      acts == ["Every effort", "", "Ordinary word"], acts)
next(a for a in m.actions() if a.text() == "Every effort").trigger(); settle()
check("the term is on the list, kept in Exclusion Lists.xlsx (4.188.0)", t0 in SK.terms() and os.path.isfile(__import__("exclusionlists").path()))
check("... it is Left out always, not To decide, not Not a term", s.results[t0].get("status") == SK.SKIPPED and t0 not in todo()
      and not s.results[t0].get("excluded") and s.results[t0].get("effort") != "Not a term")
check("... and the card moved on to another term", ap.current() != t0, ap.current())
ap.f_status.setCurrentText("Excluded"); settle()
check("the Excluded filter lists it (4.192.0, EL3: was Left out always)", ap.terms == [t0], ap.terms)
ap.select(t0); settle()
b = [x for x in ap.card_area.findChildren(QPushButton) if x.text() == "Take off exclusion list" and not x.isHidden()]
check("its card offers Take off exclusion list", len(b) == 1)
ap.f_status.setCurrentIndex(0); settle()
# a new scan keeps it skipped (every scan reads the list)
ap.scan([os.path.join(S, "Kestrel_Program_Manual.pdf")])
while ap.worker is not None and ap.worker.isRunning():
    app.processEvents()
settle(); s = ap.session
check("a new scan keeps it Left out always", s.results[t0].get("skipped_always") and t0 not in todo())
SU.take_off(ap, [t0]); settle()
check("Take off Left out always: to decide again, as it was", t0 not in SK.terms() and not s.results[t0].get("skipped_always")
      and s.results[t0].get("status") != SK.SKIPPED and t0 in todo(), s.results[t0].get("status"))
# a term already decided keeps its decision
s.results[t0]["effort"] = "In the list"
SK.add(t0); SK.apply(s.results)
check("a term already in the effort's list keeps its decision", not s.results[t0].get("skipped_always"))
SK.remove(t0); s.results[t0].pop("effort", None); SK.apply(s.results)
# the page's card
class FakeOp:
    def __init__(self):
        self.session, self.said = s, []

    def decided(self, msg, undo=None, line=None, move=True):
        self.said.append(line); self.undo = undo
        return line


class FakeCard:
    terms = [first[1]]


op = FakeOp()
line = DC.exclude(op, FakeCard(), "every")
check("4.189.0 (EL2): Add to exclusion list, Every effort, on the page's card: on the list, and it says so",
      first[1] in SK.terms() and "shared Exclusion Lists" in line, line)
op.undo()
check("... Undo takes it off again", first[1] not in SK.terms() and not s.results[first[1]].get("skipped_always"))
# our drafts: a term on the list is not said as Not in the list
DOC = os.path.join(S, "Kestrel_Technical_Volume.docx")
rep = F.check(DOC, [])
un = [f["term"] for f in rep["findings"] if f["kind"] == "unlisted"]
SK.add(un[0])
rep2 = F.check(DOC, [])
check("a draft check does not say a Left out always term is Not in the list", un[0] not in [f["term"] for f in rep2["findings"] if f["kind"] == "unlisted"]
      and len([f for f in rep2["findings"] if f["kind"] == "unlisted"]) == len(un) - 1, un[:3])
import draftvols as DV
n0 = len(s.results)
DV.send_unlisted(s, "Volume 2", {"findings": [{"kind": "unlisted", "term": un[0], "where": ""}]})
check("... nor sent back to decide", un[0] not in s.results or not s.results[un[0]].get("from_drafts"), len(s.results) - n0)
SK.remove(un[0])
from skqt.acrdrafts import DraftsCheck
win = DraftsCheck(ap, DOC); settle()
check("4.169.0 (NT4): First use lists no Not in the list finding (such a term is decided on Decide, where Leave out always is)",
      win.report is not None and not any(f["kind"] == "unlisted" for f in win.rows) and "Not in the list" not in win.count_btns
      and not hasattr(SU, "from_drafts"), [f["kind"] for f in win.rows])
# 4.168.2 (LO2; his answer T18, 2026-12-09: "No new tab, a Show choice and a list"): Show: Left out always on Decide
from skqt import acrlayout as AL
ap.session.apply_effort() if hasattr(ap.session, "apply_effort") else None
i = ap.show_box.findData(AL.LEFT)
check("LO2: Decide's Show list has Excluded (4.192.0, EL3: was Left out always)", i >= 0 and ap.show_box.itemText(i) == "Show: Excluded", [ap.show_box.itemText(k) for k in range(ap.show_box.count())])
tk = next(t for t, d in sorted(ap.session.results.items()) if not d.get("effort") and not d.get("excluded") and not str(t).startswith("["))
SK.add(tk)
left = AL.show(ap, AL.LEFT); settle()
check("... it lists the terms left out always, and only them", left and set(left) == {t for t, d in ap.session.results.items() if d.get("skipped_always")}
      and set(ap.terms) == set(left), (left, ap.terms))
AL.show(ap, None); settle()
check("... Show: every term brings the rest back", len(ap.terms) > len(left), (len(ap.terms), len(left)))
k = sum(checks)
print(f"{k}/{len(checks)} passed")
sys.exit(0 if k == len(checks) else 1)
