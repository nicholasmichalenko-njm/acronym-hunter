"""4.264.0 (TE7 of claude/stationkeeper-technical-editing-direction.md, "Later groups"): heading case per level. His card
of 2026-12-20 15:02 MT, "Title case 1-3, sentence below": each level is a value on Rules; Copy Review flags a heading off
its level's case; title case by Chicago 18th (8.159 to 8.162). Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import ruleset as RS, techedit as T, techheads as TH

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def head(i, text, lv):
    return {"i": i, "text": text, "style": f"Heading{lv}", "heading": True, "table": False, "outline": None, "list": False}


def body(i, text):
    return {"i": i, "text": text, "style": "", "heading": False, "table": False, "outline": None, "list": False}


cfg = A.CONFIG_DIR
rs = {r["id"]: r for r in RS.writing(cfg)}
check("one value per level on Rules: title case 1 to 3, sentence case 4 and lower", [rs[f"heading_case_{n}"]["value"] for n in (1, 2, 3, 4)]
      == ["Title case", "Title case", "Title case", "Sentence case"] and rs["heading_case_1"]["chicago"] == "2.65")
ids = [r["id"] for r in RS.writing(cfg)]
check("... the level values sit beside the headings check on Rules", ids.index("heading_case_1") == ids.index("heading_case") + 1, ids[-8:])
check("title case, Chicago 18th: small words lower, prepositions of five letters or more capitalized, first and last capitalized",
      TH.cased("plan for the ground segment through launch and what it runs on", "Title case")
      == "Plan for the Ground Segment Through Launch and What It Runs On")
check("... a word after a colon, the parts of a compound, acronyms and numerals kept",
      TH.cased("risk: a pre-award look at the KSAT 2B link", "Title case") == "Risk: A Pre-Award Look at the KSAT 2B Link")
check("sentence case keeps acronyms, proper nouns and Section L.4", TH.cased("Kestrel Ground Segment Plan For Section L.4 And The NASA Link",
      "Sentence case", frozenset({"kestrel"})) == "Kestrel ground segment plan for Section L.4 and the NASA link")
check("a heading's level from its style or outline", TH.level_of(head(0, "x", 3)) == 3
      and TH.level_of({"style": "", "outline": 1}) == 2 and TH.level_of({"style": "Title", "outline": 0}) == 0)

paras = [head(0, "1.0 System overview", 1), body(1, "The Kestrel team flies the Osprey bus. We plan."),
         head(2, "2.1 Plan For The Ground Segment", 2), head(3, "2.1.1.1 Risk Register And Kestrel Notes", 4),
         head(4, "SCHEDULE", 1), head(5, "2.2 Power and Thermal Control", 2), head(6, "2.2.1.1 Power budget for Osprey", 4)]
f = T.review((paras, {"tracked": 0, "comments": 0, "hidden": 0}), "full",
             {"terms": {}, "off": [], "skips": [], "words": [], "values": {}}, {})
hc = [(x["hit"], x["fix"], x["level"]) for x in f if x["rule"] == "heading_case"]
check("Copy Review flags headings off their level's case, with the numbering left alone",
      hc == [("System overview", "System Overview", "Fix"), ("Plan For The Ground Segment", "Plan for the Ground Segment", "Fix"),
             ("Risk Register And Kestrel Notes", "Risk register and Kestrel notes", "Fix")], hc)
check("... a heading in capitals and one already right are left", not [x for x in hc if x[0] in ("SCHEDULE", "Power and Thermal Control",
      "Power budget for Osprey")])
f2 = T.review((paras, {"tracked": 0, "comments": 0, "hidden": 0}), "full",
              {"terms": {}, "off": [], "skips": [], "words": [], "values": {"heading_case_1": "Sentence case"}}, {})
check("a level set to sentence case on Rules is held to it", [(x["hit"], x["fix"]) for x in f2 if x["rule"] == "heading_case" and x["para"] == 0] == [])
check("headings filter as their own kind", T.RULE["heading_case"]["group"] == "Headings" and "Headings" in T.GROUPS)

print(f"TE7 42640 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
