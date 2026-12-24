"""4.348.0 (HP-B, open item 271): a term on the list that was read from a picture with low confidence is held at that
place, and answered there. The rules, no window. Fictional content (the Kestrel program); the reader's lines are given
here, so no reader is needed."""
import copy, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrdoubt as DB
import acrtextdef as TX
import picreadings as PR
import picsure as PS
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


LOW, HIGH = round(DB.READ_SURE - 0.15, 3), round(min(1.0, DB.READ_SURE + 0.05), 3)


def rd(*lines):
    return [((0, 20 * i, 90, 20 * i + 15), t, c, "read") for i, (t, c) in enumerate(lines)]


# ---- how sure the reader was of each term (picsure)
PR.use(os.path.join(tmp, "pics"))
PR.put("a", rd(("GNC to PDR", LOW), ("Star tracker", HIGH)))
PR.put("b", rd(("GNC to PDR", HIGH), ("Reaction wheel", HIGH)))
PR.put("c", rd(("KQV bus", LOW), ("KQV  power", HIGH)))
got = PS.of("GNC to PDR\nStar tracker", ["PDR", "GNC", "KQV"])
check("a term's confidence is its line's in the picture read there", got.get("PDR") == (LOW, "GNC to PDR") and "KQV" not in got, got)
check("the same line in another picture has its own", PS.of("GNC to PDR\nReaction wheel", ["PDR"])["PDR"][0] == HIGH, PS.of("GNC to PDR\nReaction wheel", ["PDR"]))
check("a term read twice in one picture is as sure as its best line", PS.of("KQV bus\nKQV power", ["KQV"])["KQV"][0] == HIGH)
check("a term typed on the page too is sure (no reading)", PS.of("The PDR is held first.\nGNC to PDR\nStar tracker", ["PDR"]) == {})
check("typed text has none", PS.of("The PDR is held first.", ["PDR"]) == {})
check("part of a longer word is not the term", "PD" not in PS.of("GNC to PDR\nStar tracker", ["PD"]))
PR.put("a", rd(("GNC to PDR", HIGH), ("Star tracker", HIGH)))
check("a picture read again has its new confidence", PS.of("GNC to PDR\nStar tracker", ["PDR"])["PDR"][0] == HIGH)
PR.use(os.path.join(tmp, "other"))
check("another effort's pictures are not used", PS.of("GNC to PDR\nStar tracker", ["PDR"]) == {})
PR.use(os.path.join(tmp, "pics")); PR.put("a", rd(("GNC to PDR", LOW), ("Star tracker", HIGH)))

# ---- kept with the find as it is scanned
f = {"PDR": {"locations": ["Deck.pptx (Slide 2, image 1)"]}, "KQV": {"locations": ["Deck.pptx (Slide 1)"]}}
TX.note(f, "Deck.pptx (Slide 2, image 1)", "GNC to PDR\nStar tracker")
check("the scan keeps it with the find's place", f["PDR"].get("read_conf") == {"Deck.pptx (Slide 2, image 1)": [LOW, "GNC to PDR"]}, f)
check("a term not at that place gets none", "read_conf" not in f["KQV"], f)

# ---- held at each place, answered at each place
from acrsession import AcronymSession
import effort as E, workspace as W
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
open(A.DB_FILE, "w", encoding="utf-8-sig").write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\n")
n = [0]


def session(name=None):
    if name is None:
        n[0] += 1; name = f"Kestrel{n[0]}"
    root = os.path.join(tmp, name); os.makedirs(root, exist_ok=True)
    lst = os.path.join(root, "List.xlsx")
    L = E.EffortList(lst, name); L.pending = True; L.save()
    s = AcronymSession(W.Workspace(os.path.join(root, "ws"), name), lst, {}, {})
    s.restore()
    return s


D1, D2, D3 = "Deck.pptx (Slide 1)", "Deck.pptx (Slide 2, image 1)", "Deck.pptx (Slide 3, image 1)"


def results(**conf):
    return {"PDR": {"category": "Acronym", "count": 3, "locations": [D1, D2, D3], "definitions": ["Preliminary Design Review"],
                    "in_db": True, "excluded": False, "status": "", "selected_definition": "Preliminary Design Review",
                    "read_conf": {k: list(v) for k, v in conf.items()}}}


def opened(res, name=None):
    s = session(name)
    s.results = res
    DB.start(s)
    if "PDR" not in s.effort.rows:
        s.effort.add_or_update("PDR", Definition="Preliminary Design Review", Status="In the list")
    s.apply_effort()
    DB.drop_cache(s)
    return s


two = {D2: (LOW, "GNC to PDR"), D3: (LOW, "PDR exit")}
s = opened(results(**two))
hs = DB.holds(s)
check("each place read with low confidence is held, the typed one is not", len(hs) == 2 and all(h["why"] == "read" for h in hs.values()), hs)
h = next(iter(hs.values()))
check("its line says why, with no percentage", h["line"] == "Read from a picture with low confidence" and "%" not in h["tip"], h)
check("nothing is filled in for Keep Both", h["other"] == "" and not h["listed"], h)
k2, k3 = sorted(k for k, _t in hs)
back = DB.answer(s, k2, "PDR", "same")
check("Same Meaning settles that place alone", {k for k, _ in DB.holds(s)} == {k3}, DB.holds(s))
back()
check("Undo holds it again", {k for k, _ in DB.holds(s)} == {k2, k3})
DB.answer(s, k2, "PDR", "same")
DB.drop_cache(s)
check("the answer is kept with the effort", {k for k, _ in DB.holds(s)} == {k3})
s.results = results(**{D2: (LOW, "GNC to PDR"), D3: (LOW, "PDR exit")})
s.results["PDR"]["locations"] = [D1, D2, D3]; s.apply_effort()
check("Scan again does not ask it again", {k for k, _ in DB.holds(s)} == {k3}, DB.holds(s))
s = opened(results(**{D2: (HIGH, "GNC to PDR")}))
check("a sure reading is not held", DB.holds(s) == {}, DB.holds(s))
s = opened(results(**two))
DB.added(s, ["PDR"], k2)
check("Add at a doubtful place answers for that place, the other stays held", {k for k, _ in DB.holds(s)} == {k3}, DB.holds(s))

# ---- with a meaning sign on the same page: one answer for the page, the meaning first
r = results(**two)
r["PDR"]["spelled"] = [{"definition": "Preliminary Design Review", "where": D1}, {"definition": "Payload Data Recorder", "where": D2}]
s = opened(r)
check("the meaning is asked first where both signs are", {k: h["why"] for (k, _), h in DB.holds(s).items()} == {k2: "spelled", k3: "read"}, DB.holds(s))
back = DB.answer(s, k2, "PDR", "same")
check("one answer settles a place with both signs", {k for k, _ in DB.holds(s)} == {k3}, DB.holds(s))
back()
check("and one Undo takes it back", {k for k, _ in DB.holds(s)} == {k2, k3}, DB.holds(s))

# ---- on the list before this arrived: not reopened
s = session()
s.results = results(**two)
s.effort.add_or_update("PDR", Definition="Preliminary Design Review", Status="In the list"); s.apply_effort()
s.ws.set(DB.STARTED, False); DB.drop_cache(s)              # the first time this version opens the effort
DB.start(s); DB.scanned(s)
check("a term on the list already is not reopened", DB.holds(s) == {}, DB.holds(s))
s.results["PDR"]["read_conf"]["Deck.pptx (Slide 3, image 1)"] = [LOW, "PDR entry"]
DB.drop_cache(s)
check("a doubtful reading new to that document is held", {k for k, _ in DB.holds(s)} == {k3}, DB.holds(s))

# ---- it goes with a document: renamed, in a draft's figure
import draftrename as DR, acrcarry as AC, draftvols as DV
V1 = "From our drafts: Volume 1"
d = {"PDR": {"locations": [V1], "from_drafts": ["Volume 1"], "read_conf": {V1: [LOW, "GNC to PDR"]}}}
DR.finds(d, {}, "Volume 1", "Technical")
check("a renamed volume keeps it", list(d["PDR"]["read_conf"]) == ["From our drafts: Technical"] == d["PDR"]["locations"], d)
o = {"PDR": {"locations": [D1], "count": 1}}
AC.lay_finds(o, {"PDR": {"locations": [D2], "read_conf": {D2: [LOW, "GNC to PDR"]}}}, {})
check("moved into an effort with its document", o["PDR"].get("read_conf") == {D2: [LOW, "GNC to PDR"]}, o)
import draftfigs as DF
PR.use(os.path.join(tmp, "pics"))
g = DF.terms([{"label": "Figure 1", "text": "GNC to PDR\nStar tracker", "how": "picture", "para": 0},
              {"label": "Figure 2", "text": "KQV power", "how": "exact", "para": 1}], [])
u = {x["term"]: x for x in g["unlisted"]}
check("a draft's figure keeps the reader's confidence", u["PDR"].get("read") == [LOW, "GNC to PDR"] and "read" not in u["KQV"], g["unlisted"])
s = session()
DV.send_unlisted(s, "Technical Volume", {"findings": [], "figures": g}, path="Draft.docx", where={})
check("and sends it to Decide with the term's place", s.results["PDR"].get("read_conf") == {"From our drafts: Technical Volume": [LOW, "GNC to PDR"]}
      and not s.results["KQV"].get("read_conf"), s.results.get("PDR"))
g2 = copy.deepcopy(g)
for x in g2["unlisted"]:
    x.pop("read", None)
DV.send_unlisted(s, "Technical Volume", {"findings": [], "figures": g2}, path="Draft.docx", where={})
check("the next draft's reading replaces it", not s.results["PDR"].get("read_conf"), s.results["PDR"])

print("ALL OK" if all(checks) else "FAILED", len(checks))
hangguard.end(0 if all(checks) else 1)
