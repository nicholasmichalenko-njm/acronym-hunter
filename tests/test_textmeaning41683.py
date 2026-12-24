"""4.168.3 (TX1; Nicholas 2026-12-09 12:01 MT: "Is there a way to suggest a definition based on context of the
document. For example, I am defining a lot of acronyms that are defined in the document somewhere, oftentimes near the
acronym itself."). A meaning the text itself spells out, "Kestrel Ground Station (KGS)" or "KGS (Kestrel Ground
Station)", is kept with the find as it is read and shown as a suggestion with its place. The stated order stands (the
effort's list, the customer's list, the customer's documents, the Acronym Database): a database meaning the text spells
out goes first among the database's, in the database's own wording; one only the text has follows it, ahead of the
rest of the database. Fill takes the text's one meaning when nothing else disagrees. Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrtextdef as TX
import acrsuggest as AS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


P2 = "Kestrel_Program_Manual.pdf (p.2)"
SEC = "Kestrel_Technical_Volume.docx (section '1. SCOPE OF WORK', para 2-9)"
f = {"KGS": {}, "KDR": {}, "KOC": {}, "KTV": {}}
TX.note(f, P2, "The Kestrel Ground Station (KGS) talks to the KOC. A KDR (Kestrel Data Relay) carries it. The Kestrel "
               "Quality Zone (KQZ) is not a find.")
check("words before the term in brackets are its meaning, with the place", f["KGS"].get("text_defs")
      == [{"definition": "Kestrel Ground Station", "where": P2}], f["KGS"])
check("the term then its meaning in brackets, too", f["KDR"].get("text_defs") == [{"definition": "Kestrel Data Relay", "where": P2}], f["KDR"])
check("a term only used, never spelled out, has none", "text_defs" not in f["KOC"], f["KOC"])
check("a term the reader did not find is not added", "KQZ" not in f, sorted(f))
TX.note(f, SEC, "The kestrel ground station (KGS) is here again. So is the Kestrel Ground Segment (KGS).")
check("the same meaning again is one line (capitals aside), the first place kept; another meaning is a second line",
      f["KGS"]["text_defs"] == [{"definition": "Kestrel Ground Station", "where": P2}, {"definition": "Kestrel Ground Segment", "where": SEC}],
      f["KGS"])
for i in range(9):
    TX.note(f, P2, f"The Kestrel Test Vehicle{'s' * 0} number {i} is the Kestrel Type{i} Vehicle (KTV).")
check("at most five are kept for a term", len(f["KTV"].get("text_defs", [])) <= TX.MOST, f["KTV"])
check("the place in short words: a page", TX.place(P2) == "p. 2", TX.place(P2))
check("... a heading in a Word file", TX.place(SEC) == "under 1. SCOPE OF WORK", TX.place(SEC))
check("... a slide", TX.place("Kestrel_PDR_Briefing.pptx (Slide 4)") == "slide 4", TX.place("Kestrel_PDR_Briefing.pptx (Slide 4)"))
check("... anything else: the file", TX.place("Kestrel_Notes.txt") == "Kestrel_Notes.txt", TX.place("Kestrel_Notes.txt"))

# the order of the suggestions
d = {"text_defs": [{"definition": "kestrel ground station", "where": P2}], "in_db": True,
     "definitions": ["Kestrel Gate Switch", "Kestrel Ground Station"]}
xs = AS.suggestions(d)
check("a database meaning the text spells out is first of the database's, in the database's own wording",
      [x["definition"] for x in xs] == ["Kestrel Ground Station", "Kestrel Gate Switch"], xs)
check("... still from the Acronym Database (it can be corrected there), and it says the text has it, with the place",
      xs[0]["source"] == "This PC" and xs[0].get("text") == P2 and xs[0]["why"] == "In the Acronym Database, and from the text, p. 2", xs[0])
check("... the other is as before", xs[1]["why"] == "In the Acronym Database" and not xs[1].get("text"), xs[1])
d = {"text_defs": [{"definition": "Kestrel Ground Segment", "where": SEC}], "in_db": True, "definitions": ["Kestrel Gate Switch"]}
xs = AS.suggestions(d)
check("a meaning only the text has comes before the database's, as From the text with its place",
      [(x["definition"], x["source"], x["why"]) for x in xs] == [("Kestrel Ground Segment", "Text", "From the text, under 1. SCOPE OF WORK"),
                                                                 ("Kestrel Gate Switch", "This PC", "In the Acronym Database")], xs)
d = {"text_defs": [{"definition": "Kestrel Ground Segment", "where": SEC}], "client_definitions": ["Kestrel Ground Station"],
     "custdef_all": [{"definition": "Kestrel Ground Segment", "where": SEC}], "list_definition": "Kestrel Gateway Site"}
xs = AS.suggestions(d)
check("the stated order stands: the effort's list, the customer's list, the customer's documents",
      [x["source"] for x in xs] == ["List", "Customer's list", "Customer"], xs)
check("... and the customer's own spelling out is not said twice", len(xs) == 3)
check("Text has its place in the stated order", AS.ORDER == ("List", "Program", "Customer's list", "Customer", "Text", "This PC"), AS.ORDER)
import acrmeanings as MN
check("where a suggestion comes from, in plain words", MN.words("Text") == "the text", MN.words("Text"))

# Fill the ones with one meaning
import acrdefine as DF


class S:
    def __init__(self, d):
        self.results = {"KGS": d}


one = lambda d: DF.one(S(d), "KGS")
check("Fill: the text's one meaning, nothing else known, is taken", one({"text_defs": [{"definition": "Kestrel Ground Station", "where": P2}]})
      == "Kestrel Ground Station")
check("Fill: two database meanings, the text spells out one: that one",
      one({"text_defs": [{"definition": "kestrel ground station", "where": P2}], "in_db": True,
           "definitions": ["Kestrel Gate Switch", "Kestrel Ground Station"]}) == "Kestrel Ground Station")
check("Fill: the text says one thing and the database another: a choice, not filled",
      one({"text_defs": [{"definition": "Kestrel Ground Segment", "where": SEC}], "in_db": True, "definitions": ["Kestrel Gate Switch"]}) == "")
check("Fill: the text spells it out two ways: not filled",
      one({"text_defs": [{"definition": "Kestrel Ground Segment", "where": SEC}, {"definition": "Kestrel Ground Station", "where": P2}]}) == "")
check("Fill: the customer's list still wins over the text",
      one({"text_defs": [{"definition": "Kestrel Ground Segment", "where": SEC}], "client_definitions": ["Kestrel Ground Station"]})
      == "Kestrel Ground Station")
DF.TEXT_FILLS = False
check("Fill can be told to leave the text's meanings as suggestions only",
      one({"text_defs": [{"definition": "Kestrel Ground Station", "where": P2}]}) == ""
      and one({"text_defs": [{"definition": "kestrel ground station", "where": P2}], "in_db": True,
               "definitions": ["Kestrel Gate Switch", "Kestrel Ground Station"]}) == "")
DF.TEXT_FILLS = True

# the reader keeps it as it reads
import app_gui as A
os.makedirs(A.DATA_DIR, exist_ok=True)
chunks, _skipped, _err = A.scan_file(os.path.join(os.path.dirname(HERE), "test_samples", "Kestrel_Program_Manual.pdf"), lambda *a, **k: None, 1, 1)
res = {}
A.match_chunks(res, chunks, A.build_matcher())
srd = (res or {}).get("SRD") or {}
check("a real read keeps the meaning the page spells out (SRD, p. 3 of the Kestrel manual)",
      srd.get("text_defs") == [{"definition": "System Requirements Document", "where": "Kestrel_Program_Manual.pdf (p.3)"}], srd.get("text_defs"))
n = sum(checks)
print(f"TEXTMEANING 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
