"""4.348.0 (HP-A, open item 271; his words 2026-12-24 02:42 MT: "I really want the tool to chip away at items found if I
add it and it's term to a list. But I think the issue is knowing if all the found items for that acronym are accurate";
his cards: "Settle the sure, hold the doubtful", "Hold once per document", "Keep both meanings"): the rules, no window.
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
import acrtextdef as TX
from acrsession import AcronymSession
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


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


SOW = word("Kestrel_SOW.docx", ("1. SCOPE", "The Preliminary Design Review (PDR) is held first."), ("2. PLAN", "The PDR closes the phase."))
ICD = word("Kestrel_ICD.docx", ("1. BOX", "The PDR stores frames."), ("2. PARTS", "The Payload Data Recorder (PDR) has two ports."),
           ("3. POWER", "The PDR draws little."))
MIX = word("Kestrel_Plan.docx", ("1. REVIEWS", "The Preliminary Design Review (PDR) is first."), ("2. BOXES", "The Payload Data Recorder (PDR) is mounted."),
           ("3. MORE", "The PDR is checked."), ("4. SPARES", "A second Payload Data Recorder (PDR) ships."))
QUI = word("Kestrel_Memo.docx", ("1. NOTE", "The PDR went well. The KQV is ready."), ("2. NEXT", "The KQV moves on."))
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
    """{document and section number} held."""
    return sorted(f"{h['doc'].split('_')[1].split('.')[0]} {k.split(chr(39))[1][0]}" for (k, x), h in DB.holds(s).items() if t in (None, x))


def key(s, t, doc, sec):
    return next(AG.place_of(x) for x in s.results[t]["locations"] if x.startswith(doc) and f"'{sec}." in x)


# ---- (a) another meaning spelled out
s = session(); s.scan([SOW, ICD, QUI])
check("nothing is held before the term is on the list", not DB.holds(s))
s.add(["PDR"], PRE)
check("a document that spells out another meaning is held once, at its first place", held(s, "PDR") == ["ICD 1"], held(s, "PDR"))
k = key(s, "PDR", "Kestrel_ICD.docx", 1)
h = DB.held(s, k, "PDR") or {}
check("... and says why, with the other meaning", h.get("line") == f"Spelled out here as {PAY}" and h.get("other") == PAY, h)
check("the term itself stays on the list, never to decide", AG.state_of(s.results["PDR"]) == "list")
pgs = DB.adjust_pages(s, AG.pages(s.results))
check("the held place is to decide on its page and in the count; the others are settled",
      [(p["key"] == k, p["terms"]["PDR"]) for p in pgs if p["terms"].get("PDR") == "decide"] == [(True, "decide")]
      and next(p for p in pgs if p["key"] == k)["to_decide"] == sum(1 for x in next(p for p in pgs if p["key"] == k)["terms"].values() if x == "decide"))
back = DB.answer(s, k, "PDR", "same")
check("Same Meaning settles the whole document under the list's meaning", held(s, "PDR") == [] and s.effort.rows["PDR"]["Definition"] == PRE)
back()
check("Undo holds it again", held(s, "PDR") == ["ICD 1"])
back = DB.answer(s, k, "PDR", "both")
check("Keep Both adds the other meaning, as + Also does", s.effort.rows["PDR"]["Definition"] == f"{PRE}; {PAY}" and "ICD 1" not in held(s, "PDR"),
      (s.effort.rows["PDR"]["Definition"], held(s)))
check("... with both on the list, a document that spells out neither is held once", held(s, "PDR") == ["Memo 1"], held(s))
check("... and that document's meaning is the other one", DB.for_doc(s, "PDR", "Kestrel_ICD.docx") == f"{PAY}; {PRE}"
      and DB.for_doc(s, "PDR", "Kestrel_SOW.docx") == f"{PRE}; {PAY}", DB.for_doc(s, "PDR", "Kestrel_ICD.docx"))
back()
check("Undo takes the meaning off the list and holds the place again", s.effort.rows["PDR"]["Definition"] == PRE and held(s, "PDR") == ["ICD 1"],
      s.effort.rows["PDR"]["Definition"])
DB.answer(s, k, "PDR", "same"); s.save_now()
s.scan([SOW, ICD, QUI])
check("Scan again does not ask again", held(s, "PDR") == [])
s.flush(); s2 = session("Kestrel1"); s2.scan([ICD])
check("... nor after the effort is closed and opened", held(s2, "PDR") == [])
word("Kestrel_ICD.docx", ("1. BOX", "The PDR stores frames."), ("2. PARTS", "The Pressure Drop Ratio (PDR) is low."))
s2.scan([ICD])
check("a document that now spells out something else asks again", held(s2, "PDR") == ["ICD 1"] and "Pressure Drop Ratio" in
      list(DB.holds(s2).values())[0]["line"], DB.holds(s2))
word("Kestrel_ICD.docx", ("1. BOX", "The PDR stores frames."), ("2. PARTS", "The Payload Data Recorder (PDR) has two ports."),
     ("3. POWER", "The PDR draws little."))

# ---- loose match, both spelled out
s = session(); s.scan([SOW]); s.add(["PDR"], "preliminary-design reviews")
check("the same meaning in other capitals, hyphens or a plural is not another", held(s) == [], held(s))
s = session(); s.scan([MIX, SOW]); s.add(["PDR"], PRE)
check("a document that spells out both is held at each place that spells out the other one", held(s, "PDR") == ["Plan 2", "Plan 4"], held(s))
DB.answer(s, key(s, "PDR", "Kestrel_Plan.docx", 2), "PDR", "same")
check("... each answered by itself", held(s, "PDR") == ["Plan 4"], held(s))
DB.answer(s, key(s, "PDR", "Kestrel_Plan.docx", 4), "PDR", "both")
check("... until none is left; the list holds both", held(s, "PDR") == [] and PAY in s.effort.rows["PDR"]["Definition"])

# ---- (b) several known, none spelled out
s = session(); s.scan([QUI, SOW, ICD]); s.add(["KQV"], "Kestrel Quality Vault")
check("several known meanings and none spelled out: held once", held(s, "KQV") == ["Memo 1"], held(s))
k = key(s, "KQV", "Kestrel_Memo.docx", 1)
check("... and says why", DB.held(s, k, "KQV")["line"] == "Several meanings known, and this document does not say which", DB.held(s, k, "KQV"))
check("... one other is known, so it is filled in", DB.held(s, k, "KQV")["other"] == "Kestrel Quick Vehicle", DB.held(s, k, "KQV"))
DB.answer(s, k, "KQV", "both", "Kestrel Quick Vehicle")
check("Keep Both: the document is under the other meaning", held(s, "KQV") == [] and DB.for_doc(s, "KQV", "Kestrel_Memo.docx").startswith("Kestrel Quick Vehicle"))
s = session(); s.scan([QUI]); s.add(["KQV"], "Kestrel Quality Vault"); DB.added(s, ["KQV"], key(s, "KQV", "Kestrel_Memo.docx", 1))
check("added from a place in the document: that Add is the document's answer", held(s, "KQV") == [])
s = session(); s.scan([QUI]); s.add(["PDR"], PRE)
check("one meaning known, none spelled out: settled", held(s, "PDR") == [])
s = session(); s.scan([QUI, SOW, ICD]); s.add(["PDR"], f"{PRE}; {PAY}")
check("the list holds both: a document that spells out either is settled, one with neither is held once", held(s, "PDR") == ["Memo 1"], held(s))
s = session(); s.scan([ICD, QUI]); s.add(["KQV"], "")
check("added with no meaning yet: nothing to compare, nothing held", held(s) == [])

# ---- never held
s = session(); s.scan([ICD]); s.add(["PDR"], PRE)
s.exclude_instance("PDR", key(s, "PDR", "Kestrel_ICD.docx", 1))
check("a place left out as Not a term is never held (the next one is)", held(s) == ["ICD 2"], held(s))
s.set_status(["PDR"], "Not a term")
check("Not a term on the list: nothing held", held(s) == [])

# ---- terms already on a list when this arrives
s = session(); s.scan([ICD]); s.add(["PDR"], PRE); s.flush(); s.save_now()
st = W.read_json(os.path.join(s.ws.root, "settings.json"), {})
st.pop(DB.KEY, None); st.pop(DB.STARTED, None); W.write_json(os.path.join(s.ws.root, "settings.json"), st)
ses = s.ws.load_session()
for d in ses["results"].values():
    d.pop("spelled", None)                             # a session saved before 4.348.0
s.ws.save_session(ses)
name = os.path.basename(os.path.dirname(s.ws.root)) if os.path.basename(s.ws.root) == "ws" else ""
s = session(name)
check("a term on the list before this version is not reopened", s.results and held(s) == [], held(s))
s.scan([ICD, MIX])
check("... nor when its document is scanned again; a document scanned after is held", held(s) == ["Plan 2", "Plan 4"], held(s))
s.list_remove(["PDR"]); s.add(["PDR"], PRE)
check("taken off and added again: it is a new Add", held(s) == ["ICD 1", "Plan 2", "Plan 4"], held(s))

# ---- what is kept with a find
d = {"PDR": {}}
for i in range(3):
    TX.note(d, f"Kestrel_X.pdf (p.{i})", "The Payload Data Recorder (PDR) ships.")
check("every place a meaning is spelled out is kept, the suggestion once", len(d["PDR"]["spelled"]) == 3 and len(d["PDR"]["text_defs"]) == 1, d)

# ---- the finds and the answers go with their document
import acrcarry as AC, acrdocpart as P, draftrename as DR, draftvols as DVL, programdocs as PD
s = session(); s.scan([ICD, SOW, QUI]); s.add(["PDR"], PRE); s.add(["KQV"], "Kestrel Quality Vault")
DB.answer(s, key(s, "PDR", "Kestrel_ICD.docx", 1), "PDR", "same")
part = P.part(s, s.ws, ["Kestrel_ICD.docx"])
check("a document's part holds only its own spelled-out places", {x["where"].split(" (")[0] for x in part["results"]["PDR"]["spelled"]} == {"Kestrel_ICD.docx"},
      part["results"]["PDR"].get("spelled"))
P.take(s, s.ws, part)
s.ws.set(DB.KEY, {}); DB.drop_cache(s)
P.put(s, s.ws, part)
check("put back: its places, what it spells out and its answer are back", held(s) == ["Memo 1"] and
      any(x["definition"] == PAY for x in s.results["PDR"]["spelled"]), (held(s), s.results["PDR"].get("spelled")))
ours, theirs = {"PDR": {"locations": ["Kestrel_SOW.docx (p.1)"], "spelled": [{"definition": PRE, "where": "Kestrel_SOW.docx (p.1)"}]}}, \
    {"PDR": {"locations": ["Box.docx (p.2)"], "spelled": [{"definition": PAY, "where": "Box.docx (p.2)"}]},
     "KQV": {"locations": ["Box.docx (p.2)"], "spelled": [{"definition": "Kestrel Quick Vehicle", "where": "Box.docx (p.2)"}]}}
AC.lay_finds(ours, theirs, {"Box.docx": "Kestrel_Box.docx"})
check("a list moved into an effort: the places a meaning is spelled out are under the effort's file name",
      [x["where"] for x in ours["PDR"]["spelled"]] == ["Kestrel_SOW.docx (p.1)", "Kestrel_Box.docx (p.2)"]
      and ours["KQV"]["spelled"][0]["where"] == "Kestrel_Box.docx (p.2)", ours)
check("the answers go with it, and each program document keeps its own", DB.KEY in AC.SETTINGS and DB.KEY in P.SETTINGS
      and DB.KEY in PD.KEYS and DB.STARTED in PD.KEYS)
where = DVL.places(ICD, "Technical", ["PDR"])
check("a draft's places come with what they spell out", [x["definition"] for x in where.spelled["PDR"]] == [PAY]
      and where.spelled["PDR"][0]["where"] in where["PDR"], getattr(where, "spelled", None))
s = session()
DVL.send_unlisted(s, "Technical", {"findings": [{"term": "PDR", "kind": "unlisted"}], "unlisted_use": {"PDR": 3}}, path=ICD)
s.add(["PDR"], PRE)
hs = DB.holds(s)
check("a draft that spells out another meaning is held once", [h["doc"] for h in hs.values()] == ["From our drafts: Technical"], hs)
DR.rename(s.ws, s, "Technical", "Tech Volume")
hs = DB.holds(s)
check("... under its new name when it is renamed", [(h["doc"], h["why"]) for h in hs.values()] == [("From our drafts: Tech Volume", "spelled")], hs)
DB.answer(s, list(hs)[0][0], "PDR", "same"); DR.rename(s.ws, s, "Tech Volume", "Technical")
check("... and its answer goes with it", DB.holds(s) == {}, DB.holds(s))

# ---- another version of the same document
s = session(); s.scan([ICD]); s.add(["PDR"], PRE)
DB.answer(s, key(s, "PDR", "Kestrel_ICD.docx", 1), "PDR", "same")
V2 = word("Kestrel_ICD_revB.docx", ("1. NEW", "The PDR is lighter."), ("2. PARTS", "The Payload Data Recorder (PDR) has three ports."))
s.scan([V2]); s._held_family = {"Kestrel_ICD_revB.docx": ["Kestrel_ICD.docx"], "Kestrel_ICD.docx": ["Kestrel_ICD_revB.docx"]}
check("a new version that spells out the same is not asked about again", held(s) == [], held(s))
s._held_family = {}; s._held = {}
check("... another document that does is", held(s) == ["ICD_revB 1"] or len(DB.holds(s)) == 1, DB.holds(s))

# ---- the meaning a document uses: First use, the volumes' check, the exported lists
import acrfix as F
import acrtypelists as TL
import docx as _docx
import volcheck as V
from skqt.acrlayout import list_entries

s = session(); s.scan([SOW, ICD]); s.add(["PDR"], PRE)
DB.answer(s, key(s, "PDR", "Kestrel_ICD.docx", 1), "PDR", "both")
ent = list_entries(s)
check("the list's entries are as before for a document that uses the first meaning", dict(DB.entries_for(ent, SOW))["PDR"] == f"{PRE}; {PAY}", DB.entries_for(ent, SOW))
check("... and have a document's own meaning first where it uses the second", dict(DB.entries_for(ent, ICD))["PDR"] == f"{PAY}; {PRE}", DB.entries_for(ent, ICD))
check("... plain entries stay as they are", DB.entries_for([("PDR", PRE)], ICD) == [("PDR", PRE)])
f = [x for x in F.check(ICD, DB.entries_for(ent, ICD), None, {"PDR"})["findings"] if x["term"] == "PDR"]
check("First use in that document spells out its own meaning", f and all(F.meanings(x["definition"])[0] == PAY for x in f), f)
VOL = word("Kestrel_Volume.docx", ("1. BOX", "The PDR is mounted."))
s = session()
DVL.send_unlisted(s, "Technical", {"findings": [{"term": "PDR", "kind": "unlisted"}], "unlisted_use": {"PDR": 1}}, path=VOL)
s.add(["PDR"], f"{PRE}; {PAY}")
at = next((k for (k, t) in DB.holds(s) if "Technical" in k), None)
if at:
    DB.answer(s, at, "PDR", "same", PAY)
check("... a draft goes by its volume's name", dict(DB.entries_for(list_entries(s), VOL, "Technical"))["PDR"] == f"{PAY}; {PRE}", (at, DB.entries_for(list_entries(s), VOL, "Technical")))
s = session(); s.scan([SOW, ICD]); s.add(["PDR"], PRE)
DB.answer(s, key(s, "PDR", "Kestrel_ICD.docx", 1), "PDR", "both")
rows = dict(s.effort.rows)
rep = V.build(s.results, rows, ["Kestrel_SOW.docx", "Kestrel_ICD.docx"], vol_defs={"Kestrel_ICD.docx": {"PDR": [{"definition": PAY, "where": "x"}]}},
              file_of=A._file_of, vol_lists={"Kestrel_ICD.docx": {"entries": {"PDR": PAY}}}, meaning=lambda t, v: DB.meaning_of(s, t, v))
check("the volumes' check: a definition that is one of the two is no difference", not [x for x in rep["acronym_list"] if "differs" in x["state"]], rep["acronym_list"])
check("... and each volume's own list has the meaning it uses", [x["definition"] for x in rep["lists"]["Kestrel_ICD.docx"] if x["key"] == "PDR"] == [PAY]
      and [x["definition"] for x in rep["lists"]["Kestrel_SOW.docx"] if x["key"] == "PDR"] == [PRE], rep["lists"])
s.effort.rows["PDR"]["Found in"] = "Kestrel_SOW.docx; Kestrel_ICD.docx"
out = os.path.join(tmp, "lists"); os.makedirs(out)
TL.export(s, out, "both")
got = {n: [c.text for r in _docx.Document(os.path.join(out, n)).tables[0].rows for c in r.cells][3] for n in os.listdir(out) if n.endswith(".docx")
       and len(_docx.Document(os.path.join(out, n)).tables[0].rows) == 2}
check("the exported list for one volume has its own meaning", [v for n, v in got.items() if "ICD" in n] == [PAY] and [v for n, v in got.items() if "SOW" in n] == [PRE], got)
check("... the whole effort's list has both", any(PRE in v and PAY in v for v in got.values()), got)

# ------------------------------------------------------------------ a meaning whose first word begins like a small word in it
import custdefs as CD
for sf, text, want in (("OPM", "sent to the Office of Personnel Management", "Office of Personnel Management"), ("OMB", "The Office of Management and Budget", "Office of Management and Budget"),
                       ("OCIO", "the Office of the Chief Information Officer", "Office of the Chief Information Officer"), ("OSD", "The Office of the Secretary of Defense", "Office of the Secretary of Defense"),
                       ("OPM", "the office of personnel management", "office of personnel management"), ("DOD", "The Department of Defense", "Department of Defense"),
                       ("IAW", "work included in accordance with", "in accordance with"), ("FOUO", "Files marked For Official Use Only", "For Official Use Only"),
                       ("OOM", "a cost within an order of magnitude", "order of magnitude"), ("PDR", "Only one of the Preliminary Design Review", "Preliminary Design Review")):
    got = CD._best_long_form(sf, text.split())
    check(f"{sf} is read whole: {want}", got == want, got)
s = session()
OPM = word("Kestrel_Office.docx", ("1. NOTE", "The Office of Personnel Management (OPM) replies."), ("2. NEXT", "The OPM files it."))
OP2 = word("Kestrel_Second.docx", ("1. NOTE", "The Office of Personnel Management (OPM) agrees."),)
s.scan([OPM, OP2]); s.add(["OPM"], "Office of Personnel Management")
check("... so a document that spells it out is not held", held(s, "OPM") == [] and s.results["OPM"]["effort"] == "In the list", DB.holds(s))

print(f"TEST held places {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1) if hasattr(hangguard, "end") else sys.exit(0 if all(checks) else 1)
