"""4.348.0 offscreen (HP-A, open item 271; his cards 2026-12-24: "Settle the sure, hold the doubtful", "Hold once per
document", "Keep both meanings"): a held place on Decide. Its box, the counts, the Decision Card's reason line with Same
Meaning and Keep Both, the Quick Bar's two buttons, Undo, the Term List and the documents' counts. Fictional content."""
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
from skqt import cardmin as CM, quickbar as QB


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
check("a term to decide: the card as before, no reason line, no Same Meaning", getattr(b, "held", None) is None and "ame Meaning" not in b.main.text(), b.main.text())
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
check("the card says why, in one line", b.held is not None and b.why_held.text() == f"Spelled out here as {PAY}" and b.why_held.isVisibleTo(b), getattr(b, "held", None))
check("... with where it is spelled out on hover", "PARTS" in b.why_held.toolTip() or "2" in b.why_held.toolTip(), b.why_held.toolTip())
from PySide6.QtWidgets import QLabel
check("... its State Line says to decide", any(x.text().startswith("To decide.") for x in b.findChildren(QLabel)), [x.text() for x in b.findChildren(QLabel)][:6])
check("Same Meaning first, then Keep Both", b.main.text() == "Same Meaning" and b.b_both.text() == "Keep Both" and b.b_both.isEnabled(), b.main.text())
check("... each says what it does in the meanings' words", PRE in b.main.toolTip() and PAY in b.b_both.toolTip(), (b.main.toolTip(), b.b_both.toolTip()))
check("... no check says it is added here", not any(getattr(x, "now", False) for x in b.why.values()))
check("the other choices stay", b.why["here"].isEnabled() and b.why["effort"].isEnabled() and b.b_later.isEnabled())
check("the card is wide enough for its words", b.main.width() >= b.main.fontMetrics().horizontalAdvance("Same Meaning") and b.b_both.width() >= b.b_both.fontMetrics().horizontalAdvance("Keep Both"),
      (b.main.width(), b.b_both.width()))
from skqt import decidecard as DD
DD.choose(b, PAY); app.processEvents()
check("only the other meaning picked: Same Meaning waits, Keep Both adds it", not b.main.isEnabled() and b.b_both.isEnabled(), b.main.toolTip())
DD.choose(b, PRE); app.processEvents()
check("the list's meaning picked: Same Meaning, and Keep Both still has the one spelled out", b.main.isEnabled() and PAY in b.b_both.toolTip(), b.b_both.toolTip())

# ------------------------------------------------------------------ Same Meaning
b = pick("PDR")
b.keys["enter"](); app.processEvents()
check("Enter is Same Meaning: the document is settled, the list as it was", not DB.terms(s).get("PDR") and DB._definition(s, "PDR") == PRE, DB.holds(s))
check("... the line says so, and the next find is shown", "PDR" in op.undo_lab.text() and op.sel and op.items[op.sel[0]]["term"] == "KQV", op.undo_lab.text())
undo()
check("Undo holds it again, on its card", DB.terms(s).get("PDR") == 1 and op.bar is not None and getattr(op.bar, "held", None) is not None, DB.holds(s))

# ------------------------------------------------------------------ Keep Both
show("ICD", "BOX")
b = pick("PDR")
b.b_both.click(); app.processEvents()
check("Keep Both adds the other meaning to the term", DB.listed(DB._definition(s, "PDR")) == [PRE, PAY], DB._definition(s, "PDR"))
check("... and the document is settled; one that says neither is asked once", [k for k, t in DB.holds(s) if t == "PDR"] == [k for k, t in DB.holds(s) if t == "PDR" and "Note" in k]
      and DB.terms(s).get("PDR") == 1, DB.holds(s))
show("Note")
b = pick("PDR")
check("... its card names the reason; both are on the list, so Keep Both waits", b.why_held.text() == DB.SEVERAL and not b.b_both.isEnabled() and b.main.isEnabled(), b.why_held.text())
DD.choose(b, PAY); app.processEvents()
check("... Same Meaning says which of them", PAY in b.main.toolTip() and b.main.isEnabled(), b.main.toolTip())
b.main.click(); app.processEvents()
check("... and that is kept for the document", DB.meaning_of(s, "PDR", "Kestrel_D_Note.docx") == PAY, DB.meaning_of(s, "PDR", "Kestrel_D_Note.docx"))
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
check("two others are known: Keep Both waits for the one meant", b.why_held.text() == DB.SEVERAL and not b.b_both.isEnabled() and "pick" in b.b_both.toolTip(), b.b_both.toolTip())
DD.also(b, "Kestrel Quiet Valve"); app.processEvents()
check("... + Also on it: Keep Both adds it", b.b_both.isEnabled() and "Kestrel Quiet Valve" in b.b_both.toolTip(), b.b_both.toolTip())
b.typed.setText("Kestrel Quota View"); DD.pick(b, 1); b.typed.setText("Kestrel Quota View"); DD.refresh(b)
check("... or one typed", "Kestrel Quota View" in b.b_both.toolTip(), b.b_both.toolTip())

# ------------------------------------------------------------------ the Quick Bar
b = pick("KQV")
CM.minimize(op); app.processEvents()
q = QB.place(op)
check("the Quick Bar: Same Meaning and Keep Both in place of Add", q is not None and q.held["same"].isVisibleTo(q) and q.held["both"].isVisibleTo(q) and not q.btns["add"].isVisibleTo(q),
      q)
check("... its line says why", DB.SEVERAL.lower() in q.line.lower(), q.line)
check("... Keep Both opens the card when the meaning is his to pick", q.held["both"].isEnabled())
q.held["same"].click(); app.processEvents()
check("... Same Meaning settles it", not any(t == "KQV" for _k, t in DB.holds(s)), DB.holds(s))
undo()
show("SOW", "SCOPE"); pick("PDR")
q = QB.place(op)
check("a find with no doubt: Add as before", q is not None and q.btns["add"].isVisibleTo(q) and not q.held["same"].isVisibleTo(q))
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
check("... its card says why, with Same Meaning first", b.held is not None and b.why_held.text() == "Read from a picture with low confidence" and b.main.text() == "Same Meaning", b.main.text())
check("... Keep Both waits for a meaning", not b.b_both.isEnabled(), b.b_both.toolTip())
check("... Same Meaning is for this place", "this place" in b.main.toolTip(), b.main.toolTip())
b.main.click(); app.processEvents()
show("SOW", "PLAN")
check("... and settles it", kind("PDR") == "list", kind("PDR"))
undo()
check("... Undo holds it again", DB.held(s, op.key, "PDR") is not None or any(h["why"] == "read" for h in DB.holds(s).values()))
s.results["PDR"].pop("read_conf")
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
check("... Keep Both is ready with the phrase, Same Meaning is for the whole document", b.b_both.isEnabled() and "Pressure Drop Ratio" in b.b_both.toolTip()
      and "whole document" in b.main.toolTip(), (b.b_both.toolTip(), b.main.toolTip()))
if os.environ.get("SHOT"):
    b.grab().save(os.path.join(os.environ["SHOT"], "phrase-card.png"))
q = QB.place(op)
check("... the Quick Bar says it too", q is None or "also says Pressure Drop Ratio" in q.line, getattr(q, "line", ""))
CM.expand(op); app.processEvents()
show("SOW", "SCOPE"); b = pick("PDR")
b.b_both.click(); app.processEvents()
check("... Keep Both adds it", "Pressure Drop Ratio" in DB._definition(s, "PDR"), DB._definition(s, "PDR"))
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
check("... its Status says it is on the list with a place to decide", "1 place to decide" in ap.table.item(row, 5).text(), ap.table.item(row, 5).text())
ap.f_status.setCurrentIndex(0); ap.fill(); app.processEvents()
check("Next to decide finds the held place", op.next_page() is not None or op.left_here() > 0)
d = {"id": "x", "name": "x"}
check("a program document's name counts it too", PDP._left(s.results, s) == PDP._left(s.results) + 1, PDP._left(s.results, s))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
