"""4.271.0 (open item 216; his words of 2026-12-20 22:34 MT and cards 22:37 MT "Name the guide, every rule On/Off" and
22:53 MT "Yes, they stay On as Ours"): each writing rule names the guide behind it; every writing rule is on or off for
every effort and (but a fixed one) for one effort; a rule no guide holds starts Off; sentences at most 25 words (STE).
Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortdata as ED, ruleguard as RG, rulefacets as F, ruleset as RS, techedit as T, techsheet as TS
import workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
by = RG.by_id(RG.every(cfg))
want = {"long_sentence": "STE 6.3", "passive": "Plain Language", "nominal": "Plain Language", "wordy": "Plain Language",
        "shall": "Plain Language", "variants": "Plain Language", "acr_twice": "Plain Language", "unit_space": "NIST 7.2",
        "government": "GPO 3.21", "hyphen_forms": "Chicago 7.89", "customer_terms": "Shipley", "claims": "Shipley",
        "captions": "Shipley", "spaces": "Chicago 6.11"}
check("From names the guide behind each rule", all(by[k]["shown"] == v for k, v in want.items()),
      {k: by[k]["shown"] for k in want if by[k]["shown"] != want[k]})
check("mistake checks say Ours and are On", all(by[k]["shown"] == RS.OURS and by[k]["on"] for k in
      ("doubled", "space_punct", "unmatched", "spelling", "placeholders", "file_left", "stale", "acr_case", "banned")))
check("rules no guide holds start Off (short last line, Mbps, numbered parts)",
      all(by[k]["shown"] == RS.OURS and not by[k]["on"] for k in RS.START_OFF), {k: by[k]["on"] for k in RS.START_OFF})
check("Formatting, Graphics and Submission stay Ours and On",
      all(r["shown"] == RS.OURS and r["on"] for r in by.values() if r["section"] in ("Formatting", "Graphics", "Submission")
          and r["id"] not in ("C-cui_banner", "G-ocr_text")))   # both were Off before 4.271.0, as shipped
check("sentences: 25 words (STE 6.3)", by["long_sentence"]["value"] == 25 and T.SENTENCE_MAX == 25)
check("the Filter's From lists each guide", [x for k, _n, vals in F.FACETS if k == "from" for x in vals] ==
      ["Chicago", "Plain Language", "STE", "NIST", "GPO", "Shipley", "Ours"])
check("a rule falls under its guide in the Filter", F.values(by["unit_space"], "from") == ["NIST"]
      and F.values(by["doubled"], "from") == ["Ours"] and F.values(by["spaces"], "from") == ["Chicago"])

# every effort: on and off, for each kind
RS.set_on(cfg, "data_rate", True)
RS.set_on(cfg, "spaces", False)
RS.set_on(cfg, "long_sentence", False)
by = RG.by_id(RG.every(cfg))
check("a rule that starts Off turns on for every effort", by["data_rate"]["on"])
check("a fixed Chicago rule turns off for every effort", not by["spaces"]["on"])
check("a rule with a value turns off for every effort", not by["long_sentence"]["on"])
off = RS.writing_off(cfg)
check("Copy Review leaves out the rules turned off", {"spaces", "long_sentence"} <= set(off) and "data_rate" not in off, off)
RS.set_on(cfg, "data_rate", False); RS.set_on(cfg, "spaces", True); RS.set_on(cfg, "long_sentence", True)
import rulebook as RB
d = RB.load(cfg)
check("turned back, nothing is kept beyond the standard", "data_rate" not in d["on"] and not {"spaces", "long_sentence"} & set(d["off"]), d)
RS.set_value(cfg, "long_sentence", 30)
check("another sentence length than STE's says Ours", RS.get(cfg, "long_sentence", None)["shown"] == RS.OURS)
RS.set_value(cfg, "long_sentence", 20)
check("... and a tighter one still says STE 6.3", RS.get(cfg, "long_sentence", None)["shown"] == "STE 6.3")
RS.set_value(cfg, "long_sentence", None)

# one effort
LIST = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"); os.makedirs(os.path.dirname(LIST))
EL = E.EffortList(LIST, "Kestrel"); EL.pending = True; EL.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
RS.set_on(cfg, "long_sentence", False, ws)
RS.set_on(cfg, "data_rate", True, ws)
r1, r2 = RS.get(cfg, "long_sentence", ws), RS.get(cfg, "data_rate", ws)
check("an effort turns a rule with a value off, marked Set for effort", not r1["on"] and r1["set"] and r1["source"] == "This effort")
check("an effort turns on a rule that starts Off, marked Set for effort", r2["on"] and r2["set"])
check("... other efforts keep the standard", RS.get(cfg, "long_sentence", None)["on"] and not RS.get(cfg, "data_rate", None)["on"])
check("an effort cannot switch a fixed rule (only the customer exception)", RS.set_on(cfg, "spaces", False, ws) is None
      and RS.get(cfg, "spaces", ws)["on"])
s = TS.for_review(cfg, ws)
check("the effort's Copy Review and macros leave out long sentences and check Mbps",
      "long_sentence" in s["off"] and "data_rate" not in s["off"], s["off"])
rows = {x["rule"]: x["on"] for x in ED.technical_edit(ws, {}, cfg)["edit_rules"]}
check("the Word macros read the same On/Off", rows.get("long_sentence") is False and rows.get("data_rate") is True, rows)
RS.set_on(cfg, "long_sentence", True, ws); RS.set_on(cfg, "data_rate", False, ws)
check("put back, the effort follows the standard again", not RS.get(cfg, "long_sentence", ws)["set"] and not RS.get(cfg, "data_rate", ws)["set"])

print(f"RULE GUIDES {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
