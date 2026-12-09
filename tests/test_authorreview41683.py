"""4.168.3 (AR1; Nicholas 2026-12-09 11:19 MT: "I also need to be able to set a definition for an item and tag it as
author review"; card T22). The mark is on the term, kept with the effort among the flags (acronym_flags.json, kind
Author review, no place). It is listed with the flags (the Flagged filter, Flags (Excel)), rides once, with the term's definition, in the next
packet of each writer whose section uses the term, and is cleared by hand. Fictional (Kestrel) content."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrflags as FL
import acrreview as AR
import authorpacket as AP
import effortrec as RR
import kickoff as KO
import formats as F

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


folder = os.path.join(tmp, "Kestrel - app data"); os.makedirs(folder)
rec = RR.Record(folder)
ws = type("WS", (), {"root": folder})()
check("nothing is marked at first", AR.marked(ws) == {} and not AR.is_marked(ws, "KGS"))
P1, P2 = "Kestrel_VolI.docx (para 4, section '1.2 Ground Segment')", "Kestrel_VolI.docx (para 2, section '1.1 Technical Approach')"
f = AR.mark(ws, "KGS", "Kestrel Ground Station", places=[P1, "Kestrel_SOW.pdf (p.3)"])
check("a term is marked for Author review, with its definition", f and f["kind"] == AR.KIND == "Author review" and f["term"] == "KGS"
      and f["note"] == "Kestrel Ground Station" and f["place"] == "", f)
check("... once: marking again keeps one mark and the newer definition", AR.mark(ws, "KGS", "Kestrel Ground Site", places=[P1])["id"] == f["id"]
      and len(FL.flags(ws)) == 1 and AR.marked(ws)["KGS"]["note"] == "Kestrel Ground Site", FL.flags(ws))
AR.mark(ws, "KTV", "", places=[P1, P2, P1])
check("the mark keeps the sections of our drafts the term is used in", AR.marked(ws)["KGS"]["sections"] == ["1.2 Ground Segment"]
      and AR.marked(ws)["KTV"]["sections"] == ["1.2 Ground Segment", "1.1 Technical Approach"], AR.marked(ws))
check("a term can be marked with no definition yet", AR.is_marked(ws, "KTV") and AR.marked(ws)["KTV"]["note"] == "")
place = FL.add(ws, "KGS", "Kestrel_VolI.docx (para 4)", "Spelled out wrong", "a place flag", volume="Volume I", section="1.2 Ground Segment")
check("a flag on a place is not the term's mark", set(AR.marked(ws)) == {"KGS", "KTV"} and len(FL.of_term(ws, "KGS")) == 2)
check("it is among the flags: the Flagged filter and Flags (Excel) list it", {"KGS", "KTV"} <= FL.terms(ws)
      and ["KTV", "Author review", ""] in [r[:3] for r in FL.rows(ws)], FL.rows(ws))
saved = json.load(open(os.path.join(folder, FL.FILE), encoding="utf-8"))
check("the file keeps its format (a flag of a new kind; nothing renamed)", saved["format"] == F.number("acronym flags") == 1)

KO.authors = lambda M: {"Dana Ruiz": {"lead": ["1.2 Ground Segment"], "with": []}, "Lee Park": {"lead": ["1.1 Technical Approach"], "with": []}}
M = type("M", (), {"outline": []})()
check("a term's mark is not a place flag for a section's writer", [x["id"] for x in FL.for_author(rec, M, "Dana Ruiz")] == [place["id"]])
defs = {"KGS": "Kestrel Ground Station", "KTV": ""}
rows = AR.for_author(rec, M, "Dana Ruiz", defs)
check("the terms for an author's packet, with the list's definition as it is now", [(r["term"], r["definition"]) for r in rows]
      == [("KGS", "Kestrel Ground Station"), ("KTV", "")], rows)
AP.signature = lambda rec, M, name, roles, packs=None: {"due": "", "sections": {}, "calls": []}
KO.section_pack = lambda rec, M, lab: {"reqs": [], "pages": 0}
KO._section = lambda d, pk, role: None
AP.storyboard_task = lambda d, rec, M, lab, pk: None
L = type("L", (), {"rows": {"KGS": {"Definition": "Kestrel Ground Station"}, "KTV": {"Definition": ""}}})()
out = os.path.join(tmp, "packets")
got = AP.send_all(out, rec, M, effort="Kestrel", names=["Dana Ruiz"], effort_list=L)
xml = zipfile.ZipFile(got[0][1]).read("word/document.xml").decode("utf-8") if got else ""
check("the packet lists the terms to confirm with their definitions, at the top", "Terms to confirm" in xml and "Kestrel Ground Station" in xml
      and "KTV" in xml and "No definition yet" in xml and xml.index("Terms to confirm") < xml.index("Your assignment"), xml[:300])
check("... once for that author; the writer of another section the term is in still gets it, and only that term",
      not AR.for_author(rec, M, "Dana Ruiz", defs) and [r["term"] for r in AR.for_author(rec, M, "Lee Park", defs)] == ["KTV"])
check("a term to confirm is a reason to send its section's writer a packet", AP.wanted(rec, M, "Lee Park", {"lead": [], "with": []}))
got2 = AP.send_all(out, rec, M, effort="Kestrel", names=["Dana Ruiz"], effort_list=L)
xml2 = zipfile.ZipFile(got2[0][1]).read("word/document.xml").decode("utf-8") if got2 else ""
check("... their next packet does not list them again", "Terms to confirm" not in xml2)
check("Clear takes the term's mark off and leaves the place flag", AR.clear(ws, "KGS") == 1 and not AR.is_marked(ws, "KGS")
      and [x["id"] for x in FL.of_term(ws, "KGS")] == [place["id"]])
check("... clearing a term that is not marked does nothing", AR.clear(ws, "KGS") == 0)
check("with no effort open nothing is marked", AR.mark(None, "KGS", "x") is None and AR.marked(None) == {})
n = sum(checks)
print(f"TEST AUTHORREVIEW 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
