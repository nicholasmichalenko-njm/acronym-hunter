"""4.337.0 (step AD-1 of claude/stationkeeper-documents-hub-direction.md; Nicholas's cards of 2026-12-23: "Six types plus
your own labels", "Short list plus your own labels"; calls e to h). The document types without a window: an effort's six and
a program's own list, the person's own labels (one list for efforts, one for programs), and what documents made before
read as. Fictional (Heron, Osprey)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
import docversions as DV
import owntypes as OT
import typemarks as T

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
OT.apply(cfg)
EFF = DV.Library(os.path.join(tmp, "Heron_Effort_List - app data", "documents")).load()
PRG = DV.Library(os.path.join(tmp, "Osprey_Program_List - app data", "documents")).load()


def add(lib, name, **k):
    d, _v = lib.add(os.path.join(tmp, name), [{"x": name}], sha=name, doc_name=name, **k)
    return d


def offered(lib):
    return [n for _k, n in T.offered(lib)]


SIX = ["Customer Doc", "Deliverable Draft", "Redline", "Form to Fill In", "File to Submit", "Reference"]
PROGRAM = ["ECN Report", "Engineering Report", "Test Document", "Specification", "Briefing", "Reference"]
check("an effort offers the six types", offered(EFF) == SIX, offered(EFF))
check("a program offers its own short list, and none of an effort's", offered(PRG) == PROGRAM, offered(PRG))

# own labels
k = T.key_for(EFF, "  Teaming   Agreement ")
check("a name that is not on the list is an own label, tidied", k == "own:Teaming Agreement" and T.name(k) == "Teaming Agreement", k)
check("typing a type's name in any case is that type", T.key_for(EFF, "customer doc") == "customer" and T.key_for(EFF, "") == "")
check("an own label is kept once, on the effort's list", OT.add("effort", "Teaming Agreement") and not OT.add("effort", "teaming agreement")
      and offered(EFF) == SIX + ["Teaming Agreement"], offered(EFF))
check("... and not on the programs' list", offered(PRG) == PROGRAM)
check("a type the app has is never added as an own label", not OT.add("effort", "Redline") and not OT.add("effort", "  "))
OT.apply(cfg)
check("the lists are kept on this PC, with a format number", offered(EFF) == SIX + ["Teaming Agreement"]
      and json.load(open(os.path.join(cfg, OT.FILE), encoding="utf-8"))["format"] == 1)

d = add(EFF, "Heron teaming.pdf", category="ours", role="not_needed")
check("a document with no type has none", T.of(EFF, d) == [])
T.set_own(EFF, d["id"], "Teaming Agreement")
check("a document carries its own label", T.names(EFF, d) == ["Teaming Agreement"] and T.matches(EFF, d, "own:Teaming Agreement"))
EFF.set_returns(d["id"], ["redline"])
check("... beside a type of the app's, in an effort", T.names(EFF, d) == ["Redline", "Teaming Agreement"], T.names(EFF, d))
T.set_own(EFF, d["id"], "")
check("... and it comes off alone", T.names(EFF, d) == ["Redline"])

# renamed and removed
T.set_own(EFF, d["id"], "Teaming Agreement")
check("an own label is renamed for every document that has it", OT.rename("effort", "Teaming Agreement", "Partner Agreement")
      and T.names(EFF, d) == ["Redline", "Partner Agreement"] and T.key_for(EFF, "Teaming Agreement") == "own:Partner Agreement", T.names(EFF, d))
check("a name already used is refused", not OT.rename("effort", "Partner Agreement", "Reference"))
check("removed: no longer offered; a document that has it keeps it", OT.remove("effort", "Partner Agreement") and offered(EFF) == SIX
      and T.names(EFF, d) == ["Redline", "Partner Agreement"], (offered(EFF), T.names(EFF, d)))
check("a program's types can be renamed and removed, Reference too", OT.rename("program", "Test Document", "Test Plan")
      and OT.remove("program", "Reference") and offered(PRG) == ["ECN Report", "Engineering Report", "Test Plan", "Specification", "Briefing"], offered(PRG))
OT.add("program", "Reference")

# a program's document has one type
p = add(PRG, "Osprey ECN 12.docx", category="ours", role="reference")
check("a program's document kept as Reference before reads Reference", T.names(PRG, p) == ["Reference"])
p["draft"] = True; p["returns"] = ["fill"]
check("one that carries an effort's types keeps their words until it is changed (call g)", T.names(PRG, p) == ["Deliverable Draft", "Form to Fill In"])
T.set_own(PRG, p["id"], "ECN Report")
check("a type picked in a program takes the place of what it had", T.names(PRG, p) == ["ECN Report"] and not p.get("draft") and not p.get("returns"), p)

# before 4.337.0
o = add(EFF, "Heron outline.docx", category="ours", role="reference"); o["outline"] = True
t = add(EFF, "Heron look.docx", category="ours", role="reference"); t["template"] = True
check("Effort Outline and Effort Template are own labels of the same name (call f)", T.names(EFF, o) == ["Effort Outline"]
      and T.names(EFF, t) == ["Effort Template"])
T.set_own(EFF, o["id"], "")
check("... that come off like any other", T.names(EFF, o) == ["Reference"] and "outline" not in o, o)
EFF.extra["folder_types"] = {"Plans": "outline", "Bad": "nonsense"}
check("a folder that gave Effort outline gives the label; a word nobody knows gives none", T.gives(EFF, "Plans") == "own:Effort Outline"
      and T.gives(EFF, "Bad") == "")
check("a folder can give an own label", T.set_folder_type(EFF, "Partners", "own:Partner Agreement") and T.gives(EFF, "Partners/2026") == "own:Partner Agreement")
check("no type says which tool reads it", not hasattr(T, "USED_BY") and not hasattr(T, "used_by"))
sys.exit(0 if all(checks) else 1)
