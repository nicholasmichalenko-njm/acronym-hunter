"""RF-4 (4.347.0, open item 270; claude/stationkeeper-cross-references-direction.md, "References that hold, ranges, and fields
by what they do", point 7): fields by what they do. One list in plain words; each shows a sample, asks only what it needs and
writes its own code; one made in the app is a Quick Part and a recipe on the open effort's lists; Word gets the same list with
the effort's Quick Parts. A request that needs a place in the open document is Word's alone. Fictional (Kestrel)."""
import json, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import docx
import effortset as ES, fieldneeds as FN, fieldrecipes as FR, partdata as PDT, prodquickparts as QP, prodrules as PRL, templatelib as TL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
root = os.path.join(tmp, "Kestrel", "work"); os.makedirs(root)
ws = W.Workspace(os.path.join(tmp, "Kestrel", "ws"), "Kestrel")

# ------------------------------------------------------------ the list
rows = {r["id"]: r for r in FN.NEEDS}
check("the four he was shown are on it", {"Page 3 of 12 for this volume", "The heading this page is in", "First and last term on this page", "Table number by chapter"}
      <= {r["name"] for r in FN.NEEDS}, [r["name"] for r in FN.NEEDS])
check("no name or question holds a field code", not any(re.search(r"\\|STYLEREF|SEQ|PAGE\b|TOC|DOCPROPERTY", r["name"] + " ".join(a["words"] for a in r["asks"])) for r in FN.NEEDS))
check("each one's sample is worked out, with the answers it starts with", all(FN.sample(FN.text(r["id"])) and "Error" not in FN.sample(FN.text(r["id"]))
      for r in FN.NEEDS), [(r["id"], FN.sample(FN.text(r["id"]))) for r in FN.NEEDS])
check("no page number by chapter: a table of contents takes the number from the section's own setting, so it would show 39 for 4-39",
      not [r["id"] for r in FN.NEEDS if "STYLEREF" in r["text"] and "{ PAGE }" in r["text"]])
check("each asks at most two things", all(len(r["asks"]) <= 2 for r in FN.NEEDS))
check("no cross-reference is on the list: it is another tool", not [r for r in FN.NEEDS if r["where"] == "Cross-reference" or not r["text"]] and all(r["text"] and r["sample"] for r in FN.for_word({})))

# ------------------------------------------------------------ the codes and samples
def made(nid, **a):
    t = FN.text(nid, a); return t, FN.sample(t)
check("Page 3 of 12", made("page_of_volume") == ("Page { PAGE } of { NUMPAGES }", "Page 3 of 12"), made("page_of_volume"))
check("the heading this page is in, by level", made("heading") == ("{ STYLEREF 1 }", "Technical Approach"), made("heading"))
check("... or by a style of ours", made("heading", style="AA Volume Title")[0] == '{ STYLEREF "AA Volume Title" }' and "Error" not in made("heading", style="AA Volume Title")[1])
t, s = made("first_last", style="AA Glossary Term")
check("first and last term", t == '{ STYLEREF "AA Glossary Term" } \u2013 { STYLEREF "AA Glossary Term" \\l }' and len(set(s.split(" \u2013 "))) == 2, (t, s))
check("Table number by chapter", made("caption_chapter") == ("Table { STYLEREF 1 \\s }-{ SEQ Table \\* ARABIC \\s 1 }", "Table 2-2"), made("caption_chapter"))
check("... for figures in an appendix", made("caption_chapter", label="Figure", level="Heading 7")[0] == "Figure { STYLEREF 7 \\s }-{ SEQ Figure \\* ARABIC \\s 7 }")
check("a count that starts at 1", made("count", word="Requirement") == ("Requirement { SEQ Requirement \\* ARABIC }", "Requirement 1"), made("count", word="Requirement"))
check("... or at another number", made("count", word="Action Item", start="101") == ("Action Item { = 100 + { SEQ Action_Item } }", "Action Item 101"), made("count", word="Action Item", start="101"))
check("a list of tables", made("list_of")[0] == '{ TOC \\h \\z \\c "Table" }' and "table" in made("list_of")[1].lower(), made("list_of"))
for nid, a, why in (("heading", {"style": ""}, "style"), ("count", {"start": "x"}, "number"), ("count", {"word": '"} { DATE'}, "letters"), ("heading", {"style": 'A" } { DATE } {"'}, "quotation")):
    check(f"an answer that cannot work is said, in words: {a}", why in FN.problem(nid, a), FN.problem(nid, a))
check("... and answers that can say nothing", not any(FN.problem(r["id"]) for r in FN.NEEDS))
check("no made field changes by itself or names a file", not any(re.search(r"\{ (DATE|TIME|FILENAME)\b", FN.text(r["id"])) for r in FN.NEEDS))

# ------------------------------------------------------------ made in the app
ES.enter(cfg, root)
got = FN.make(cfg, ws, "count", {"word": "Action Item", "start": "101"})
lib = TL.Library(cfg)
it = next((i for i in lib.shelf("quickpart") if lib.base_of(i) == got["name"]), None)
check("it is on the effort's Quick Parts, by its sample", got["name"] == "Action Item 101" and it is not None and lib.menu_of(it) == ("Field Codes", "docParts"), got)
check("... and in the effort's template", [x["name"] for x in (PRL.load(cfg)["company"].get("quick_parts") or {}).get("entries") or []] == ["Action Item 101"])
check("... and on Field Recipes, so the checks know it", any(r["name"] == "Action Item 101" and r["codes"] == ["= 100 + { SEQ Action_Item }"] for r in FR.load(cfg)), FR.load(cfg)[-1])
xml = __import__("zipfile").ZipFile(lib.source_path(lib.values(it)["source"])).read("word/glossary/document.xml").decode()
kinds = re.findall(r'fldCharType="(\w+)"|<w:instrText[^>]*>([^<]*)<|<w:t[^>]*>([^<]*)<', xml)
check("the field is a real one, one inside the other, with its sample shown", [a or b.strip() or c.strip() for a, b, c in kinds if a or b.strip() or c.strip()] ==
      ["Action Item", "begin", "= 100 +", "begin", "SEQ Action_Item", "separate", "1", "end", "separate", "101", "end"], kinds)
again = FN.make(cfg, ws, "count", {"word": "Action Item", "start": "101"})
check("made twice, there is one", again["had"] and len(TL.Library(cfg).shelf("quickpart")) == 1 and sum(r["name"] == "Action Item 101" for r in FR.load(cfg)) == 1, again)
got = FN.make(cfg, ws, "heading", {"style": "Heading 1"}, name="Header: section title")
check("a name of his own is kept", got["name"] == "Header: section title")
with ES.as_global():
    check("an effort's own are never on the Global lists", not TL.Library(cfg).shelf("quickpart") and not any(r["name"] == "Action Item 101" for r in FR.load(cfg)))
with ES.as_global():
    FN.make(cfg, None, "page_of_volume", {}); check("with no effort it is on the Global ones", [TL.Library(cfg).base_of(i) for i in TL.Library(cfg).shelf("quickpart")] == ["Page 3 of 12 for this volume"], [TL.Library(cfg).base_of(i) for i in TL.Library(cfg).shelf("quickpart")])

# ------------------------------------------------------------ for Word
std = PRL.for_effort(cfg, ws)
data = PDT.build("", std, ws)["fields"]
check("Word gets the same list, in the same order", [r["id"] for r in data] == [r["id"] for r in FN.NEEDS] and [r["name"] for r in data] == [r["name"] for r in FN.NEEDS])
row = next(r for r in data if r["id"] == "caption_chapter")
check("... each with what to write, its sample and what it asks", row["text"] == "<label> { STYLEREF <level> \\s }-{ SEQ <label:id> \\* ARABIC \\s <level> }" and row["sample"] == "Table 2-2"
      and [a["key"] for a in row["asks"]] == ["label", "level"] and row["asks"][0]["options"][:2] == ["Table", "Figure"], row)
styles = next(r for r in data if r["id"] == "heading")["asks"][0]["options"]
check("... with the effort's own styles to pick from", styles[0] == "Heading 1" and len(styles) == len(set(styles)), styles)
import partcapture as PC
_real, PC.add_new = PC.add_new, lambda *a, **k: ""
try:
    FN.make(tempfile.mkdtemp(), None, "page"); said = ""
except ValueError as e:
    said = str(e)
PC.add_new = _real
check("nothing kept is said, not called added", "nothing was kept" in said, said)
check("it is plain data", json.loads(json.dumps(data)) == data)
n = sum(checks)
print(f"FIELD NEEDS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
