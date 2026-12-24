"""4.348.0 offscreen (HP-A, open item 271; his cards 2026-12-24: "Settle the sure, hold the doubtful", "Hold once per
document", "Keep both meanings"): a held place on Decide. Its box, the counts, the Decision Card's reason line, its
meanings to pick from and the one button that says what will happen, the Quick Bar's button, Undo, the Term List and the documents' counts. Fictional content."""
import os, sys, tempfile, time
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
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
import acrdoubt as DB
import acrreview as AR
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\n"
             "KQV,Kestrel Quality Vault,Acronym,Include\nKQV,Kestrel Quick Vehicle,Acronym,Include\nKQV,Kestrel Quiet Valve,Acronym,Include\n")
PRE, PAY = "Preliminary Design Review", "Payload Data Recorder"
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


SOW = make("Kestrel_A_SOW.docx", [("1. SCOPE", f"The {PRE} (PDR) is held first."), ("2. PLAN", "The PDR closes the phase.")])
ICD = make("Kestrel_B_ICD.docx", [("1. BOX", "The PDR stores frames."), ("2. PARTS", f"The {PAY} (PDR) has two ports.")])
MEM = make("Kestrel_C_Memo.docx", [("1. NOTE", "The KQV is ready."), ("2. NEXT", "The KQV moves on.")])
TWO = make("Kestrel_D_Note.docx", [("1. LAST", "The KQV is stored. The PDR went well.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW, ICD, MEM, TWO])
from skqt import cardmin as CM, decidecard as DD, quickbar as QB


def show(doc, part=""):
    key = next(k for k in (op.list.item(i).data(0x0100) for i in range(op.list.count())) if k and doc in k and part in k)
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


def kind(term):
    return next((op.kind(x) for x in op.items if x.get("term") == term), None)


def left():
    return ap._counts["To decide"]


def undo():
    from skqt import acrmove as MV
    MV.undo_last(op); app.processEvents()


# ------------------------------------------------------------------ Add settles the sure places
show("SOW", "SCOPE")
b = pick("PDR")
check("a term to decide: the card as before, no reason line, not Assign", getattr(b, "held", None) is None and "Assign" not in b.main.text(), b.main.text())
b.main.click(); app.processEvents()
check("PDR is added with its meaning", s.results["PDR"]["effort"] == "In the list" and DB._definition(s, "PDR") == PRE, DB._definition(s, "PDR"))
show("SOW", "PLAN")
check("... the rest of the document that spells it out is settled", kind("PDR") == "list", kind("PDR"))
icd = show("ICD", "BOX")
check("... the document that spells out another meaning is held at its first place, in the To Decide color", kind("PDR") == "decide", kind("PDR"))
check("... and counts there", op.left_here() == 1, op.left_here())
show("ICD", "PARTS")
check("... its other places are not", kind("PDR") == "list", kind("PDR"))
check("the count over Decide has the held term", left() == 2, left())         # KQV and PDR
check("the pages' own count has it too", sum(p["to_decide"] for p in op.pages()) == 4, [(p["key"], p["to_decide"]) for p in op.pages()])   # KQV on 3 pages, PDR held on 1
from skqt import acrlayout as AL
bd = AL.by_document(s)
check("the board's count: one in the document held, none where it is settled", bd["Kestrel_B_ICD.docx"][0] == 1 and bd["Kestrel_A_SOW.docx"][0] == 0, bd)
from skqt import docstatus as DS, docfocus as DF, programdocpick as PDP


class _Pg:
    host = w


check("the Documents pages say it is still to decide there", DS._acros(_Pg, {"versions": [{"file": "Kestrel_B_ICD.docx"}]})[1] == 1
      and DF.term_counts(_Pg)["Kestrel_B_ICD.docx"][1] == 1 and DF.term_counts(_Pg)["Kestrel_A_SOW.docx"][1] == 0, DF.term_counts(_Pg))

# ------------------------------------------------------------------ the card of a held place
show("ICD", "BOX")
b = pick("PDR")
check("no line above says it is in the document: the tag does (his words 14:55 MT)", b.held is not None and not b.why_held.isVisibleTo(b), getattr(b, "held", None))
check("... with where it is spelled out on hover", "PARTS" in b.why_held.toolTip() or "2" in b.why_held.toolTip(), b.why_held.toolTip())
from PySide6.QtWidgets import QLabel
check("... its State Line says to decide", any(x.text().startswith("To decide.") for x in b.findChildren(QLabel)), [x.text() for x in b.findChildren(QLabel)][:6])
offers = lambda b: [x.meaning for x in b.choices_held]
tags = lambda b: [x.tag.text() for x in b.choices_held]
picked = lambda b: [x.meaning for x in b.choices_held if x.mark.isChecked()]


def take(b, mean):
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt
    QTest.mouseClick(next(x for x in b.choices_held if x.meaning == mean), Qt.LeftButton); app.processEvents()


def press(b, mean):
    take(b, mean); b.main.click(); app.processEvents()


check("it asks what the term means, with each meaning it may have (his words 2026-12-24 14:47 MT: \"very clear that the decision is to assign it to the meaning\")",
      b.asks.text() == "What does PDR mean in this document?" and offers(b) == [PRE, PAY] and all(x.isVisibleTo(b) for x in b.choices_held), offers(b))
check("... a bold tag says which is on the list (his words 14:54 MT: \"a colored tag in there that says In Effort List. Shorter text and more visible maybe bold\")",
      tags(b) == ["In Effort List", "Found in 2. PARTS"] and all(x.tag.font().bold() or "font-weight:700" in x.tag.styleSheet() for x in b.choices_held), tags(b))
from skqt import heldcard as HC
check("the place on a tag is short (his words 14:59 MT: \"What is this referring to?\")", [HC.found(x) for x in ("under 2. PLAN", "p. 3", "slide 4", "under 3.2.1 Recorder Interface Requirements", "under Recorder Interface Requirements", "")]
      == ["Found in 2. PLAN", "Found on p. 3", "Found on slide 4", "Found in 3.2.1", "Found in Text", "Found in Text"])
check("... in its own color, as the row is", D.tokens()["ok"] in b.choices_held[0].tag.styleSheet() and D.tokens()["ok_soft"] in b.choices_held[0].styleSheet() and D.tokens()["ok"] not in b.choices_held[1].tag.styleSheet()
      and D.tokens()["ok_soft"] not in b.choices_held[1].styleSheet(), b.choices_held[0].styleSheet())
check("... where a new one is from, and what it does, on hover", f"Spelled out here as {PAY}" in b.choices_held[1].toolTip() and "added" in b.choices_held[1].toolTip() and "Not on your list yet" in b.choices_held[1].toolTip() and "stays as it is" in b.choices_held[0].toolTip(), b.choices_held[1].toolTip())
check("... none is taken for him: Enter does nothing yet", not picked(b) and not b.main.isEnabled() and b.main.text() == "Pick a Meaning Above", b.main.text())
check("a meaning on the list has its Edit, as on every card", b.choices_held[0].edit is not None and b.choices_held[0].edit.isVisibleTo(b) and b.choices_held[1].edit is None)
DD.edit(op, b, b.choices_held[0], new=PRE + "s"); app.processEvents(); b = op.bar
check("... it corrects the list's meaning and the card is drawn again", DB._definition(s, "PDR") == PRE + "s" and offers(b)[0] == PRE + "s", offers(b))
DD.edit(op, b, b.choices_held[0], new=PRE); app.processEvents(); b = op.bar
take(b, PAY)
check("a new one picked: the button says it is added (his words 14:53 MT: \"the button should say add as another meaning\")", picked(b) == [PAY] and b.main.isEnabled() and b.main.text() == "Add as Another Meaning"
      and b.main.small.says == f"Adds {PAY} to PDR, used in this document", (b.main.text(), b.main.small.says))
check("... nothing is saved by the pick", DB.terms(s).get("PDR") == 1 and DB._definition(s, "PDR") == PRE)
check("... it looks picked: a thick outline, not a color of its own", "2px solid" in b.choices_held[1].styleSheet() and "2px solid" not in b.choices_held[0].styleSheet(), b.choices_held[1].styleSheet())
take(b, PRE)
check("one on the list picked instead: Assign to it, one pick at a time", picked(b) == [PRE] and b.main.text() == f"Assign to {PRE}" and b.main.small.says == "In this document", (picked(b), b.main.text(), b.main.small.says))
check("no check says it is added here", not any(getattr(x, "now", False) for x in b.why.values()))
check("the other choices stay", b.why["here"].isEnabled() and b.why["effort"].isEnabled() and b.b_later.isEnabled())


def typing(b, text):
    b.typed.setText(text); b.typed.textEdited.emit(text); app.processEvents()


LONG = "Kestrel Integrated Ground Station Preliminary Design Review and Production Readiness Board"
typing(b, LONG)
check("a meaning typed takes the pick's place: Add as Another Meaning, whole on hover", not picked(b) and b.main.text() == "Add as Another Meaning" and b.main.small.says.startswith("Adds Kestrel") and "Readiness Board" in b.main.toolTip(),
      (picked(b), b.main.text(), b.main.small.says))
typing(b, PRE.lower())
check("one typed that is on the list already is that one, not a second", picked(b) == [PRE] and b.main.text().startswith("Assign to"), (picked(b), b.main.text()))
typing(b, "")
check("... and off it again", not picked(b) and not b.main.isEnabled())

# ------------------------------------------------------------------ a meaning on the list
b = pick("PDR")
b.keys["enter"](); app.processEvents()
check("Enter waits while there are several", DB.terms(s).get("PDR") == 1)
b.keys["1"](); app.processEvents()
check("its key picks it", picked(b) == [PRE] and DB.terms(s).get("PDR") == 1)
b.keys["enter"](); app.processEvents()
check("Enter then assigns it: the document is settled, the list as it was", not DB.terms(s).get("PDR") and DB._definition(s, "PDR") == PRE, DB.holds(s))
check("... the line says so, and the next find is shown", f"PDR means {PRE} in this document" in op.undo_lab.text() and op.sel and op.items[op.sel[0]]["term"] == "KQV", op.undo_lab.text())
undo()
check("Undo holds it again, on its card", DB.terms(s).get("PDR") == 1 and op.bar is not None and getattr(op.bar, "held", None) is not None, DB.holds(s))

# ------------------------------------------------------------------ the other meaning
show("ICD", "BOX")
b = pick("PDR")
press(b, PAY)
check("a meaning not on the list is added to it, beside the one there", DB.listed(DB._definition(s, "PDR")) == [PRE, PAY], DB._definition(s, "PDR"))
check("... and the document is settled; one that says neither is asked once", [k for k, t in DB.holds(s) if t == "PDR"] == [k for k, t in DB.holds(s) if t == "PDR" and "Note" in k]
      and DB.terms(s).get("PDR") == 1, DB.holds(s))
show("Note")
b = pick("PDR")
check("... its card names the reason and offers both, none taken", b.why_held.text() == DB.SEVERAL and offers(b) == [PRE, PAY] and not b.main.isEnabled(), offers(b))
press(b, PAY)
check("... the one pressed is kept for the document", DB.meaning_of(s, "PDR", "Kestrel_D_Note.docx") == PAY and DB.listed(DB._definition(s, "PDR")) == [PRE, PAY], DB.meaning_of(s, "PDR", "Kestrel_D_Note.docx"))
undo()
show("ICD", "BOX")
DB.answer(s, next(k for k, t in DB.holds(s) if t == "PDR"), "PDR", "same")

# ------------------------------------------------------------------ several meanings known
show("Memo", "NOTE")
b = pick("KQV")
DD.choose(b, "Kestrel Quality Vault")
b.main.click(); app.processEvents()
check("Add answers for the document in view", not any("Memo" in k for k, t in DB.holds(s) if t == "KQV"), DB.holds(s))
check("... the other document is held once, with its reason", [(h["why"]) for (k, t), h in DB.holds(s).items() if t == "KQV" and "Note" in k] == ["several"], DB.holds(s))
show("Note")
b = pick("KQV")
check("a meaning only the Acronym Database has says so", tags(b)[0] == "In Effort List" and set(tags(b)[1:]) == {"In Database"}, tags(b))
check("every meaning known is offered, the list's first", b.why_held.text() == DB.SEVERAL and offers(b)[0] == "Kestrel Quality Vault"
      and set(offers(b)) == {"Kestrel Quality Vault", "Kestrel Quick Vehicle", "Kestrel Quiet Valve"}, offers(b))

# ------------------------------------------------------------------ the Quick Bar
b = pick("KQV")
CM.minimize(op); app.processEvents()
q = QB.place(op)
check("the Quick Bar: Choose Meaning in place of Add", q is not None and q.held["assign"].isVisibleTo(q) and q.held["assign"].text() == "Choose Meaning" and not q.btns["add"].isVisibleTo(q), q)
check("... its line says why", DB.SEVERAL.lower() in q.line.lower(), q.line)
q.held["assign"].click(); app.processEvents()
check("... it opens the card and takes none", any(t == "KQV" for _k, t in DB.holds(s)) and op.bar.isVisible() and len(op.bar.choices_held) == 3)
take(op.bar, "Kestrel Quick Vehicle")
CM.minimize(op); app.processEvents(); q = QB.place(op)
check("... with one picked on the card, the bar has the card's own button", q.held["assign"].text() == "Add as Another Meaning", q.held["assign"].text())
show("SOW", "SCOPE"); pick("PDR")
q = QB.place(op)
check("a find with no doubt: Add as before", q is not None and q.btns["add"].isVisibleTo(q) and not q.held["assign"].isVisibleTo(q))
CM.expand(op); app.processEvents()

# ------------------------------------------------------------------ Author review at a held place
show("Note")
b = pick("KQV")
n0 = DB._definition(s, "KQV")
b.b_later.click(); app.processEvents()
ws = s.ws
check("Author Review keeps the list's meaning, marks it and settles the place", AR.is_marked(ws, "KQV") and DB._definition(s, "KQV") == n0 and not any(t == "KQV" for _k, t in DB.holds(s)),
      (AR.is_marked(ws, "KQV"), DB._definition(s, "KQV")))
undo()
check("... Undo takes both back", not AR.is_marked(ws, "KQV") and any(t == "KQV" for _k, t in DB.holds(s)))

# ------------------------------------------------------------------ HP-B: read from a picture with low confidence
here = [x for x in s.results["PDR"]["locations"] if "SOW" in x and "PLAN" in x]
s.results["PDR"]["read_conf"] = {x: [DB.READ_SURE - 0.2, "PDR closes"] for x in here}
op.refresh() if hasattr(op, "refresh") else ap.fill(); app.processEvents()
show("SOW", "PLAN")
check("a doubtful reading is to decide at its place", kind("PDR") == "decide", kind("PDR"))
b = pick("PDR")
check("... its card says why; the list has two, so it asks what it means here", b.held is not None and b.why_held.text() == "Read from a picture with low confidence" and b.why_held.isVisibleTo(b) and b.asks.text() == "What does PDR mean at this place?", b.main.text())
row0 = dict(s.effort.rows["PDR"]); s.effort.rows["PDR"]["Definition"] = PRE
s.results["PDR"]["text_defs"], keep_defs = [], s.results["PDR"].get("text_defs")
sp0, s.results["PDR"]["spelled"] = s.results["PDR"]["spelled"], []
DB._save(s); b = pick("PDR"); op.sel = []; b = pick("PDR")
check("one possible meaning: a single button that says it, and no question", b.asks is None and not b.choices_held and b.main.isEnabled() and b.main.text() == f"Assign to {PRE}" and b.main.small.says == "At this place",
      (b.main.text(), b.main.small.says, offers(b)))
if os.environ.get("SHOT"):
    b.grab().save(os.path.join(os.environ["SHOT"], "one.png"))
CM.minimize(op); app.processEvents()
q = QB.place(op)
check("... and the Quick Bar has the same one", q.held["assign"].text() == f"Assign to {PRE}" and q.held["assign"].isVisibleTo(q), q.held["assign"].text())
if os.environ.get("SHOT"):
    q.grab().save(os.path.join(os.environ["SHOT"], "bar1.png"))
CM.expand(op); app.processEvents(); b = op.bar
b.main.click(); app.processEvents()
show("SOW", "PLAN")
check("... and settles it", kind("PDR") == "list", kind("PDR"))
undo()
check("... Undo holds it again", DB.held(s, op.key, "PDR") is not None or any(h["why"] == "read" for h in DB.holds(s).values()))
s.results["PDR"].pop("read_conf"); s.results["PDR"]["spelled"], s.results["PDR"]["text_defs"] = sp0, keep_defs or []
s.effort.rows["PDR"]["Definition"] = row0["Definition"]; DB._save(s)
ap.fill(); app.processEvents()

# ------------------------------------------------------------------ HP-C: a matching phrase elsewhere in the document
s.results["PDR"]["phrases"] = [{"definition": "Pressure Drop Ratio", "where": x, "sure": 1} for x in s.results["PDR"]["locations"] if "SOW" in x and "PLAN" in x]
said = s.results["PDR"].pop("spelled"), s.results["PDR"].pop("text_defs", None)
s.results["PDR"]["spelled"] = []
ap.fill(); app.processEvents()
show("SOW", "SCOPE")
check("a phrase elsewhere holds the document's first place", kind("PDR") == "decide", kind("PDR"))
b = pick("PDR")
check("... its card says which and where", b.held is not None and b.why_held.text().startswith("This document also says Pressure Drop Ratio (under "), b.why_held.text())
check("... its tag names the place, and the hover says why it is offered", tags(b)[2] == "Found in 2. PLAN" and "start with the letters of PDR" in b.choices_held[2].toolTip(), (tags(b), b.choices_held[2].toolTip()))
check("... it offers the phrase after the list's two, and takes none", offers(b) == [PRE, PAY, "Pressure Drop Ratio"] and not b.main.isEnabled(), offers(b))
if os.environ.get("SHOT"):
    b.grab().save(os.path.join(os.environ["SHOT"], "phrase-card.png"))
    take(b, "Pressure Drop Ratio"); b.grab().save(os.path.join(os.environ["SHOT"], "picked-new.png"))
    take(b, PAY); b.grab().save(os.path.join(os.environ["SHOT"], "picked-list.png"))
CM.minimize(op); app.processEvents()
q = QB.place(op)
if os.environ.get("SHOT"):
    q.grab().save(os.path.join(os.environ["SHOT"], "bar.png"))
check("... the Quick Bar says it too", "also says Pressure Drop Ratio" in q.line, getattr(q, "line", ""))
CM.expand(op); app.processEvents()
show("SOW", "SCOPE"); b = pick("PDR")
press(b, "Pressure Drop Ratio")
check("... adding it puts it on the list", "Pressure Drop Ratio" in DB._definition(s, "PDR"), DB._definition(s, "PDR"))
undo()
check("... Undo takes it off", "Pressure Drop Ratio" not in DB._definition(s, "PDR"), DB._definition(s, "PDR"))
s.results["PDR"].pop("phrases"); s.results["PDR"]["spelled"] = said[0]
if said[1] is not None:
    s.results["PDR"]["text_defs"] = said[1]
ap.fill(); app.processEvents()

# ------------------------------------------------------------------ the Term List and the counts
ap.f_status.setCurrentIndex(1); ap.fill(); app.processEvents()
check("the Term List's To decide has the held term", "KQV" in ap.terms, ap.terms)
row = ap.terms.index("KQV") if "KQV" in ap.terms else 0
from skqt import acrdecidetab as DT
where = next(k for k, t in DB.holds(s) if t == "KQV")
DT.go_term(ap, "KQV"); app.processEvents()
check("... a click on it goes to the place that is held, not to its first", op.key == where and op.bar is not None and op.bar.held is not None and where != DB.AG.place_of(s.results["KQV"]["locations"][0]), (op.key, where))
check("... its Status says it is on the list with a place to decide", "1 place to decide" in ap.table.item(row, 5).text(), ap.table.item(row, 5).text())
ap.f_status.setCurrentIndex(0); ap.fill(); app.processEvents()
check("Next to decide finds the held place", op.next_page() is not None or op.left_here() > 0)
d = {"id": "x", "name": "x"}
check("a program document's name counts it too", PDP._left(s.results, s) == PDP._left(s.results) + 1, PDP._left(s.results, s))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
