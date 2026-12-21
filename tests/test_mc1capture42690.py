"""4.269.0 (MC1, open item 214; his words 2026-12-20 17:36-17:46 MT and card "On the effort at once", 18:10 MT): what the
Stationkeeper Macros capture goes onto the open effort's own set at once, marked Added from Macro with the document and
date, and never onto the Global Standards. Each capture is taken once. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import effortset as ES, macrocapture as MC, prodrules as PRL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "Stationkeeper Data", "config"); os.makedirs(cfg)
root = os.path.join(tmp, "Kestrel", "work"); os.makedirs(root)
data = os.path.join(tmp, "Kestrel", "Stationkeeper Data"); os.makedirs(data)
ws = W.Workspace(os.path.join(tmp, "Kestrel", "ws"), "Kestrel")


def put(kind, added):
    with open(os.path.join(data, MC.FILES[kind]), "w", encoding="utf-8") as f:
        json.dump({"format": 1, "added": added}, f)


GC = {"phrase": "game-changing", "level": "Avoid", "use_instead": "name the change", "why": "Vague",
      "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:00:00"}      # the macros only add to a file: this one stays as it is
put("phrases", [GC])
check("with no effort open nothing is taken", MC.take_in(cfg, data, ws) == [] and not ws.get(MC.TAKEN))

ES.enter(cfg, root)
got = MC.take_in(cfg, data, ws)
company = PRL.load(cfg)["company"]
b = next((x for x in company["terms"]["banned"] if x["find"] == "game-changing"), {})
check("a captured phrase goes on the effort's Words to avoid and fix", got == [("phrases", "game-changing")], got)
check("... with what to use instead, why, and Added from Macro with the document and date",
      b.get("suggest") == "name the change" and b.get("why") == "Avoid. Vague"
      and b.get("added") == "Added from Macro, Kestrel Draft 2.docx, 2026-12-21", b)
with ES.as_global():
    check("... and never on the Global Standards", not any(x.get("find") == "game-changing" for x in PRL.load(cfg)["company"]["terms"]["banned"]))
check("the note says how many were added from Macro", MC.says(got) == "1 added from Macro: game-changing.", MC.says(got))
check("taken once: the second look adds nothing", MC.take_in(cfg, data, ws) == [])
d = PRL.load(cfg); d["company"]["terms"]["banned"] = [x for x in d["company"]["terms"]["banned"] if x["find"] != "game-changing"]; PRL.save(cfg, d)
check("a phrase removed in the app is not brought back", MC.take_in(cfg, data, ws) == []
      and not any(x["find"] == "game-changing" for x in PRL.load(cfg)["company"]["terms"]["banned"]))

put("phrases", [GC,
                {"phrase": "World-Class", "level": "Banned", "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:05:00"}])
d = PRL.load(cfg); d["company"]["terms"]["banned"].append({"find": "world-class", "suggest": "", "why": "Unsupported claim"}); PRL.save(cfg, d)
check("a phrase the effort already has is not added twice", MC.take_in(cfg, data, ws) == [], PRL.load(cfg)["company"]["terms"]["banned"])

put("headings", [{"levels": [{"style": "Heading 1", "fmt": "1, 2, 3", "text": "Section %1", "number_at": 0, "text_at": 0.75},
                             {"style": "Heading 2", "fmt": "a, b, c", "text": "%1.%2", "number_at": "0", "text_at": "0.5"}],
                  "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:10:00"}])
put("styles", [{"name": "ZZ Body", "set": "", "row": {"Type": "Paragraph", "Font": "Arial", "Size (pt)": 10, "Bold": True,
                                                       "Space after (pt)": 6, "Alignment": "Centered", "Tab stops": "0.5; 3.25 Center"},
                "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:12:00"},
               {"name": "Normal", "row": {"Type": "Paragraph", "Font": "Times"}, "at": "2026-12-21 09:12:00"}])
d = PRL.load(cfg); d["company"].setdefault("style_defs", {})["Normal"] = {"type": "paragraph", "font": "Aptos"}; PRL.save(cfg, d)
got = MC.take_in(cfg, data, ws)
company = PRL.load(cfg)["company"]
hn = company["heading_numbering"]
h1 = next(x for x in hn["levels"] if x["style"] == "Heading 1")
h2 = next(x for x in hn["levels"] if x["style"] == "Heading 2")
check("captured heading numbering replaces the effort's levels of those styles", ("headings", "Heading 1") in got and h1["text"] == "Section %1"
      and h1["fmt"] == "decimal" and h1["text_at"] == 0.75 and h2["fmt"] == "lowerLetter" and h2["text_at"] == 0.5, (got, h1, h2))
check("... marked Added from Macro, and set when fixing (in use at once)", h1["added"].startswith("Added from Macro, Kestrel Draft 2.docx") and hn["on"] is True)
check("... the other levels stay", len(hn["levels"]) == 9 and "added" not in next(x for x in hn["levels"] if x["style"] == "Heading 3"))
sd = company["style_defs"]
check("a captured style goes on the effort's styles in the app's values", sd.get("ZZ Body", {}).get("font") == "Arial"
      and sd["ZZ Body"].get("size") == 10 and sd["ZZ Body"].get("type") == "paragraph" and sd["ZZ Body"].get("jc") == "center", sd.get("ZZ Body"))
check("... marked Added from Macro", sd["ZZ Body"].get("added") == "Added from Macro, Kestrel Draft 2.docx, 2026-12-21")
check("... a style the effort has already is left as it is", sd["Normal"].get("font") == "Aptos" and ("styles", "Normal") not in got)
with ES.as_global():
    g = PRL.load(cfg)["company"]
    check("nothing Global changed", "ZZ Body" not in (g.get("style_defs") or {}) and not g["heading_numbering"].get("on"))

# Code review: an effort folder can be shared, and another PC's clock may run behind. A capture made there after this
# PC's was taken still comes in, and each capture is still taken once.
put("phrases", [GC,
                {"phrase": "World-Class", "level": "Banned", "document": "Kestrel Draft 2.docx", "at": "2026-12-21 09:05:00"},
                {"phrase": "best-in-breed", "level": "Banned", "document": "Kestrel Draft 3.docx", "at": "2026-12-21 08:30:00"}])
got = MC.take_in(cfg, data, ws)
check("a capture stamped earlier by another PC's clock still comes in", got == [("phrases", "best-in-breed")], got)
check("... once", MC.take_in(cfg, data, ws) == [])

open(os.path.join(data, MC.FILES["styles"]), "w").write("{not json")
check("a broken file is left alone", MC.take_in(cfg, data, ws) == [])
ES.leave()

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
