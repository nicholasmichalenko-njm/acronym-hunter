"""4.348.0 (HP-C, open item 271; his card 2026-12-24 12:43 MT, "Should the app use matching phrases elsewhere in the
document as evidence when you add a term?": "Yes, to clear and to hold"): the list's own meaning written anywhere in a
document clears it; a different phrase whose first letters match the term holds it once there. No window.
Fictional content (the Kestrel program)."""
import copy, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docx
import app_gui as A
import effort as E
import workspace as W
import acrdoubt as DB
import acrpages as AG
import acrphrase as PH
from acrsession import AcronymSession
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- the match
def says(term, *text, known=()):
    """What the passages say for the term: (the phrases that can hold it, the ones that only clear it)."""
    rows = PH.of([(f"K.docx (p.{i})", t) for i, t in enumerate(text, 1)], {term: list(known)}).get(term, [])
    return [r["definition"] for r in rows if r["sure"]], [r["definition"] for r in rows if not r["sure"]]


check("a phrase written with capitals", says("PDR", "Mount the Payload Data Recorder on the deck.") == (["Payload Data Recorder"], []))
check("... in lower case, when the document says it twice, as a thing",
      says("PDR", "The payload data recorder is on the deck.", "Test the payload data recorder.") == (["payload data recorder"], []))
check("... in lower case and only once, it may be chance: it holds nothing", says("PDR", "The payload data recorder is on the deck.") == ([], ["payload data recorder"]))
check("ordinary words in a row are no meaning", says("ITP", "It is the plan. It takes part in that phase, if the pilot asks.")[0] == [])
check("a small word inside is skipped, or stands for its letter", says("CDR", "The Chief of Data Records signs.")[0] == ["Chief of Data Records"]
      and says("SOW", "See the Scope of Work.")[0] == ["Scope of Work"] and says("DoD", "The Department of Defense pays.")[0] == ["Department of Defense"])
check("... and it does not begin or end on one", says("OPS", "Of Payload Systems, and The Power Site Of")[0] == [])
check("inside one sentence", says("PDR", "This is the Payload. Data Recorder parts ship.") == ([], [])
      and says("PDR", "PAYLOAD\nData Recorder parts ship.") == ([], []))
check("... a line of a page that runs on is the same sentence",
      says("PDR", "The team will mount and then test and check the Payload Data\nRecorder on the deck.")[0] == ["Payload Data Recorder"])
check("hyphens, & and a comma list", says("BIT", "Run the Built-In Test.")[0] == ["Built-In Test"]
      and says("TT&C", "The Telemetry, Tracking, and Command link.")[0] == ["Telemetry, Tracking, and Command"]
      and says("FTS", "The Fault & Trend Summary.")[0] == ["Fault & Trend Summary"] and says("FATS", "The Fault & Trend Summary.")[0] == ["Fault & Trend Summary"])
check("two letters are mostly chance: never", says("PM", "The Program Manager signs. The Program Manager reads.") == ([], []))
check("a phrase beside another term is that one's meaning", says("PDR", "The Payload Data Recorder (PDRX) ships.") == ([], [])
      and says("PDR", "The PRX (Payload Data Recorder) ships.") == ([], []))
check("part of an owner's name, or another term inside, is no meaning", says("MOC", "Misspelling of CDRL is common.") == ([], [])
      and says("ESD", "The Effort's Shared Data page. The Effort's Shared Data page.")[0] == [])
check("a meaning the term is known by is found though its letters do not match",
      says("CONOPS", "The concept of operations is new.", known=["Concept of Operations"]) == ([], ["Concept of Operations"]))
got = PH.of([("K.docx (p.1)", "Nothing here."), ("K.docx (p.3)", "The Payload Data Recorder. A Payload Data Recorder.")], {"PDR": []})
check("kept once, with its first place", [(r["definition"], r["where"]) for r in got["PDR"]] == [("Payload Data Recorder", "K.docx (p.3)")], got)

# ---- in an effort
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as f:
    f.write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\n"
            "KQV,Kestrel Quality Vault,Acronym,Include\nKQV,Kestrel Quick Vehicle,Acronym,Include\n")
PRE, PAY = "Preliminary Design Review", "Payload Data Recorder"


def word(name, *secs):
    p = os.path.join(tmp, name)
    d = docx.Document()
    for h, t in secs:
        d.add_heading(h, 1); d.add_paragraph(t)
    d.save(p)
    return p


n = [0]


def session(name=None):
    if name is None:
        n[0] += 1; name = f"Kestrel{n[0]}"
    root = os.path.join(tmp, name); os.makedirs(root, exist_ok=True)
    lst = os.path.join(root, "List.xlsx")
    if not os.path.exists(lst):
        L = E.EffortList(lst, name); L.pending = True; L.save()
    s = AcronymSession(W.Workspace(os.path.join(root, "ws"), name), lst, {}, {})
    s.restore()
    return s


def held(s, t=None):
    return sorted((h["doc"].split("_")[1].split(".")[0], k.split(chr(39))[1][0], h["why"]) for (k, x), h in DB.holds(s).items() if t in (None, x))


def one(s):
    return next(iter(DB.holds(s).values()), {})


BOX = word("Kestrel_Box.docx", ("1. USE", "The PDR stores frames."), ("2. PARTS", "The PDR has two ports."), ("3. MOUNT", "Mount the Payload Data Recorder first."))
s = session(); s.scan([BOX]); s.add(["PDR"], PRE)
h = one(s)
check("a different phrase holds the term once in that document, at its first place", held(s) == [("Box", "1", "phrase")], held(s))
check("... and says which, with its place", h.get("line") == "This document also says Payload Data Recorder (under 3. MOUNT)"
      and "3. MOUNT" in h.get("tip", "") and PAY in h.get("tip", ""), h)
check("... filled in for Keep Both", h.get("other") == PAY and not h.get("listed") and h.get("id") is None, h)
back = DB.answer(s, h["key"], "PDR", "same")
check("Same Meaning settles the document", held(s) == [] and s.effort.rows["PDR"]["Definition"] == PRE)
s.scan([BOX])
check("... and Scan again does not ask again", held(s) == [], held(s))
word("Kestrel_Box.docx", ("1. USE", "The PDR stores frames."), ("3. MOUNT", "Mount the Pressure Drop Ratio gauge first."))
s.scan([BOX])
check("... until the document says something else", held(s) == [("Box", "1", "phrase")] and one(s)["other"] == "Pressure Drop Ratio", DB.holds(s))
word("Kestrel_Box.docx", ("1. USE", "The PDR stores frames."), ("2. PARTS", "The PDR has two ports."), ("3. MOUNT", "Mount the Payload Data Recorder first."))
s = session(); s.scan([BOX]); s.add(["PDR"], PRE)
back = DB.answer(s, one(s)["key"], "PDR", "both", "Payload Data Recorder Unit")
check("Keep Both takes the phrase as he corrected it", s.effort.rows["PDR"]["Definition"] == f"{PRE}; {PAY} Unit" and held(s) == [], (s.effort.rows["PDR"]["Definition"], held(s)))
check("... and the document is under it", DB.for_doc(s, "PDR", "Kestrel_Box.docx").startswith(f"{PAY} Unit"))
back()
check("Undo holds it again", held(s) == [("Box", "1", "phrase")] and s.effort.rows["PDR"]["Definition"] == PRE)

QUI = word("Kestrel_Memo.docx", ("1. NOTE", "The KQV is ready."), ("2. NEXT", "Move the kestrel quality vault today."))
s = session(); s.scan([QUI]); s.add(["KQV"], "Kestrel Quality Vault")
check("the list's own meaning, written anywhere, clears several known meanings", held(s) == [], held(s))
s = session(); s.scan([QUI]); s.add(["KQV"], "Kestrel Quick Vehicle")
check("... another meaning written once in small letters does not", held(s) == [("Memo", "1", "several")], held(s))
TWO = word("Kestrel_Two.docx", ("1. NOTE", "The PDR is ready. The Preliminary Design Review is done."), ("2. NEXT", "The Payload Data Recorder is on."))
s = session(); s.scan([TWO]); s.add(["PDR"], PRE)
check("the list's meaning and another phrase, neither beside the term: settled", held(s) == [], held(s))
SPL = word("Kestrel_Spl.docx", ("1. NOTE", "The Preliminary Design Review (PDR) is done."), ("2. NEXT", "The Payload Data Recorder is on."))
s = session(); s.scan([SPL]); s.add(["PDR"], PRE)
check("a meaning spelled out beside the term outranks a phrase", held(s) == [], held(s))
s = session(); s.scan([SPL]); s.add(["PDR"], PAY)
check("... both ways: the phrase does not clear a document that spells out the other", held(s) == [("Spl", "1", "spelled")], held(s))
s = session(); s.scan([BOX, SPL]); s.add(["PDR"], f"{PRE}; {PAY}")
check("a phrase never picks the document's meaning", DB.meaning_of(s, "PDR", "Kestrel_Box.docx") == "" and held(s) == [], (DB.meaning_of(s, "PDR", "Kestrel_Box.docx"), held(s)))

NONE = word("Kestrel_None.docx", ("1. NOTE", "The PDR is ready."))
s.scan([BOX, SPL, NONE]); k = next(iter(DB.holds(s)))[0]; DB.answer(s, k, "PDR", "same")
check("settled with none of the list's meanings said: none is taken as the document's", held(s) == [] and DB.meaning_of(s, "PDR", "Kestrel_None.docx") == "", held(s))

# ---- added from a place
s = session(); s.scan([BOX]); s.add(["PDR"], PRE)
k = {x.split(chr(39))[1][0]: AG.place_of(x) for x in s.results["PDR"]["locations"]}
DB.added(s, ["PDR"], k["2"])
check("added from a page that does not show the phrase: still held", held(s) == [("Box", "1", "phrase")], held(s))
SEE = word("Kestrel_See.docx", ("1. USE", "The PDR stores frames. Mount the Payload Data Recorder first."))
s = session(); s.scan([SEE]); s.add(["PDR"], PRE); DB.added(s, ["PDR"], AG.place_of(s.results["PDR"]["locations"][0]))
check("... from the page that shows it: that Add is the answer", held(s) == [], held(s))

# ---- terms on a list before 4.348.0
s = session(); s.scan([BOX]); s.add(["PDR"], PRE); s.flush(); s.save_now()
s._held_store = {"PDR": {"Kestrel_Box.docx": {"seen": None}}}; DB._save(s); s.scan([BOX])
check("a term already on the list is not reopened", held(s) == [], held(s))

# ---- the phrases go with the document
import acrcarry as AC
import acrdocpart as DP
import draftrename as DR
import draftvols as DV
s = session(); s.scan([BOX, SPL])
r = s.results["PDR"]
check("each document keeps its own phrase", {x["where"].split(" (")[0] for x in r["phrases"]} == {"Kestrel_Box.docx", "Kestrel_Spl.docx"}, r["phrases"])
part = DP.part(s, s.ws, ["Kestrel_Box.docx"])
check("a document's part holds only its own", [x["where"].split(" (")[0] for x in part["results"]["PDR"]["phrases"]] == ["Kestrel_Box.docx"], part["results"]["PDR"])
o = {"PDR": {"locations": ["Kestrel_SOW.docx (p.1)"]}}
AC.lay_finds(o, {"PDR": copy.deepcopy(r), "KQV": {"locations": ["Kestrel_Box.docx (p.1)"], "phrases": [{"definition": "Kestrel Quick Vehicle", "where": "Kestrel_Box.docx (p.1)", "sure": 1}]}},
             {"Kestrel_Box.docx": "Kestrel_Box2.docx"})
check("moved into an effort, under its new name", any(x["where"].startswith("Kestrel_Box2.docx") for x in o["PDR"].get("phrases", []))
      and o["KQV"]["phrases"][0]["where"].startswith("Kestrel_Box2.docx"), o)
where = DV.places(BOX, "Volume 1", ["PDR"])
check("a draft's phrases are read with its places", [(x["definition"], x["where"].split(" | ")[0]) for x in where.phrases.get("PDR", [])]
      == [(PAY, "From our drafts: Volume 1")], getattr(where, "phrases", None))
s = session()
DV.send_unlisted(s, "Technical", {"findings": [{"term": "PDR", "kind": "unlisted"}], "unlisted_use": {"PDR": 2}}, path=BOX)
s.add(["PDR"], PRE)
check("... and hold the term once in that draft", [(h["doc"], h["why"]) for h in DB.holds(s).values()] == [("From our drafts: Technical", "phrase")], DB.holds(s))
d = {"PDR": {"locations": ["From our drafts: Volume 1"], "from_drafts": ["Volume 1"], "phrases": [{"definition": PAY, "where": "From our drafts: Volume 1", "sure": 1}]}}
DR.finds(d, {}, "Volume 1", "Technical")
check("a renamed volume keeps them", d["PDR"]["phrases"][0]["where"] == "From our drafts: Technical", d)

print(f"TEST held phrases {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
