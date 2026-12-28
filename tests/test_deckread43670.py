"""4.367.0 (LD-2, open item 300): Copy Review's reading of a deck, without Qt: every word by slide, shape and paragraph, what
is left out, the findings with their place, and what goes to PowerPoint. Fictional (Kestrel)."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import deckfix, figspell as FSP, techanswers as TA, techdeck as TK, techsheet as TS, techword as TW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


path = os.path.join(tmp, "Kestrel", "Kestrel Review.pptx"); at = deckfix.make(path)
size = os.path.getmtime(path), os.path.getsize(path)
deck = TK.read(path); ps = deck["paras"]


def para(text):
    return next((p for p in ps if p["text"] == text), {})


check("a deck is known by its name", TK.is_deck("a.PPTX") and TK.is_deck("a.pptm") and not TK.is_deck("a.docx") and not TK.is_deck(None))
check("five slides, by number, id, title and hidden", [(s["n"], s["title"], s["hidden"]) for s in deck["slides"]] ==
      [(1, "Kestrel ground segment overview", False), (2, "Site Status", True), (3, "Launch Readiness", False), (4, "Growth by Site", False), (5, "", False)], deck["slides"])
p = para("Site survey")
check("a bulleted line: its slide, shape and place in the shape", (p["slide"], p["slide_id"], p["shape"], p["at"], p["in"], p["list"]) == (1, *at["list"], 1, "text", True), p)
p = para("Kestrel ground segment overview")
check("a slide title is a heading of the first level, and no list item", p["heading"] and p["style"] == "Heading 1" and not p["list"] and p["shape"] == at["title"][1])
p = para("The bus  is ready")
check("a table cell: its row and column from 1", (p["shape"], p["row"], p["col"], p["at"], p["in"], p["table"], p["hidden"]) == (at["table"][1], 2, 2, 0, "table", True, True), p)
p = para("We utilize 5kg masses")
check("a shape in a group: its own id; a blank line above it counts", (p["shape"], p["at"], p["list"]) == (at["group"][1], 1, False), p)
check("a line break in a title is kept as one mark", para("Launch\vReadiness").get("heading"))
p = para("Say the the line twice")
check("speaker notes", (p["in"], p["slide"]) == ("notes", 3) and p["shape"] > 0, p)
check("a chart's words", (para("North  site")["in"], para("North  site")["shape"]) == ("chart", at["chart"][1]) and len([p for p in ps if p["text"] == "Passes"]) == 1)
check("slide numbers and dates are the template's", not [p for p in ps if "#" in p["text"]])
check("the pictures, one of a kind", [(f["slide"], f["shape"]) for f in deck["pictures"]] == [(4, at["picture"][1])], [(f["slide"], f["shape"]) for f in deck["pictures"]])
check("each place has a number of its own, in order", [p["i"] for p in ps] == sorted({p["i"] for p in ps}) and deck["pictures"][0]["i"] not in {p["i"] for p in ps})

refs = {"banned": [{"Phrase": "utilize", "Level": "Banned", "Use instead": "use"}]}
sheet = TS.for_review(A.CONFIG_DIR, None, deck=True)
found = TK.review(deck, "full", sheet, refs)
by = {}
for f in found:
    by.setdefault(f["rule"], []).append(f)
check("the writing rules read slides", {"doubled", "unit_space", "banned", "wordy", "customer_terms", "passive", "spaces", "heading_case"} <= set(by), sorted(by))
check("what starts off for slides is not read", not {"numbers_small", "long_sentence", "captions", "list_lead", "keep_together", "file_left"} & set(by), sorted(by))
check("a finding knows its slide and shape", [(f["slide"], f["shape"], f["at"], f["in"]) for f in by["doubled"]] ==
      [(1, at["list"][1], 0, "text"), (3, para("Say the the line twice")["shape"], 0, "notes")], by["doubled"])
check("... and says so in the list", [f["section"] for f in by["doubled"]] == ["Slide 1: Kestrel ground segment overview", "Slide 3, notes"], [f["section"] for f in by["doubled"]])
check("... a hidden slide is marked", by["banned"][0]["section"] == "Slide 2 (hidden): Site Status" and by["banned"][0]["hidden"], by["banned"][0]["section"])
check("... a slide with no title has its number", by["passive"][0]["section"] == "Slide 5")
check("a title follows the case for Heading 1", by["heading_case"][0]["fix"] == "Kestrel Ground Segment Overview" and len(by["heading_case"]) == 1, [f["fix"] for f in by["heading_case"]])
check("two lists side by side are two lists", not [f for f in by.get("list_parallel", []) if f["slide"] == 3 and f["hit"] in ("Report", "Review")], by.get("list_parallel"))
check("... an end mark that departs is found in its own list", [(f["slide"], f["hit"]) for f in by["list_punct"] if f["slide"] == 3] == [(3, "bus.")], by.get("list_punct"))
check("no line break mark reaches the person", not [f for f in found if "\v" in f["sentence"] + f["hit"] + f["section"]])
check("the deck is only read", (os.path.getmtime(path), os.path.getsize(path)) == size)
check("only the kinds asked for", {f["rule"] for f in TK.review(deck, "last", sheet, refs)} <= {"banned", "doubled"})

TA.place(found, ps); again = TK.review(TK.read(path), "full", sheet, refs); TA.place(again, ps)
check("the same words are known on the next deck", [f["sig"] for f in found] == [f["sig"] for f in again])

figs = [dict(f, how="picture", text="Telemtry", para=f["i"]) for f in deck["pictures"]]
fig = TK.picture_findings(FSP.check(figs, (), 0.8, fixes={}), deck)
check("a word in a picture names its slide and shape", [(f["rule"], f["slide"], f["shape"], f["in"], f["section"]) for f in fig] ==
      [("fig_spelling", 4, at["picture"][1], "picture", "Slides 4 and 5: Growth by Site")] if fig else False, fig)
check("a picture on many slides names the first ones and how many more", TK.on_slides([2, 3, 9, 10, 11]) == "Slides 2, 3, 9 and 2 more" and
      TK.on_slides([2, 3, 9]) == "Slides 2, 3 and 9" and TK.on_slides([7]) == "Slide 7")
rd = object.__new__(TK._Reader); rd.seen = {"p": {"slides": [4], "hidden": True}}; rd.names = {"p"}; rd.slide = {"n": 6, "id": 9, "hidden": False}
rd.picture(__import__("xml.etree.ElementTree", fromlist=["x"]).fromstring(
    '<p:pic xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><a:blip r:embed="r1"/></p:pic>'), {"r1": ("image", "p", False)})
check("a picture on a hidden slide and one that shows is not hidden", rd.seen["p"] == {"slides": [4, 6], "hidden": False}, rd.seen)
one = dict(deck["pictures"][0], slides=[4, 6], hidden=True)
check("... and is not called hidden when a slide that shows has it", "hidden" not in TK.section({"slides": [{"n": 4, "title": "", "hidden": True}, {"n": 6, "title": "", "hidden": False}]}, one))

folder = os.path.join(tmp, "Kestrel", "Stationkeeper Data"); name = os.path.basename(path)
place = {"doc": "d1", "draft": "v1", "label": "Draft 1"}
every = found + fig
TW.write_open(folder, path, place, "full", every, {by["passive"][0]["key"]: "Accepted", by["wordy"][0]["key"]: "Skipped"}, reviewed=True)
got = json.load(open(os.path.join(folder, TW.OPEN), encoding="utf-8")); rows = got["drafts"][name]["open"]
check("the open file keeps its format", got["format"] == 1)
check("what no macro fixes goes to PowerPoint, with its place", {"slide": 1, "slide_id": at["list"][0], "shape": at["list"][1], "in": "text", "para": 2}.items() <=
      next(r for r in rows if r["rule"] == "customer_terms").items(), rows)
check("... not what the window fixes, but the same in a chart is by hand", not [r for r in rows if r["rule"] == "doubled"]
      and [(r["in"], r["slide"]) for r in rows if r["rule"] == "spaces"] == [("chart", 4)], rows)
check("... an accepted one stays, since nothing has written it; a skipped one goes", {"passive"} <= {r["rule"] for r in rows} and "wordy" not in {r["rule"] for r in rows})
pic = next(r for r in rows if r["rule"] == "fig_spelling")
check("... a picture's word is named, not looked for", pic["hit"] == "" == pic["sentence"] and pic["shape"] == at["picture"][1])
check("... hidden only where it is", [r.get("hidden") for r in rows if r["slide"] == 1] == [None] * len([r for r in rows if r["slide"] == 1]))

json.dump({"format": 1, "drafts": {name: {"draft": "v1", "at": "2027-01-02T10:00:00", "by": "Avery Finch", "app": "PowerPoint", "kinds": [
    {"rule": "quotes", "found": 3, "fixed": 2, "left": 1, "hand": False}, {"rule": "deck:fonts", "found": 9, "fixed": 9, "left": 0, "hand": False}]}}},
    open(os.path.join(folder, TW.WORD), "w", encoding="utf-8"))
f = TW.facts(folder, "techedit", path, place)
check("PowerPoint's report is said as PowerPoint's; its format kinds are passed over",
      f.get("word_says") == "In PowerPoint, Jan 2, by Avery Finch: 2 fixed, 1 left." and list(f["word"]) == ["numbers"]
      and f["word"]["numbers"] == "Done in PowerPoint, Jan 2, by Avery Finch: 2 fixed, 1 left. Copy Review checks it on the next draft.", f)

bad = os.path.join(tmp, "bad.pptx")
with zipfile.ZipFile(bad, "w") as z:
    z.writestr("word/document.xml", "<a/>")
try:
    TK.read(bad); check("a file that is no deck is refused", False)
except Exception:  # noqa: BLE001
    check("a file that is no deck is refused", True)

print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
