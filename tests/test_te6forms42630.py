"""4.263.0 (TE6 of claude/stationkeeper-technical-editing-direction.md, "Later groups"): Copy Review's prefixes and
compounds (G7, his card of 2026-12-20 14:58 MT "Closed (Chicago), with exceptions"), vertical lists (G8, his card 15:00
MT "Chicago: period only on sentences") and units (G9). Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import ruleset as RS, techedit as T, techforms as TF

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def para(i, text, heading=False, table=False, lst=False):
    return {"i": i, "text": text, "style": "ListParagraph" if lst else "", "heading": heading, "table": table,
            "outline": 0 if heading else None, "list": lst}


def run(ps, values=None, terms=None):
    if ps and isinstance(ps[0], str):
        ps = [para(i, t) for i, t in enumerate(ps)]
    return T.review((ps, {"tracked": 0, "comments": 0, "hidden": 0}), "full",
                    {"terms": terms or {}, "off": [], "skips": [], "words": [], "values": values or {}}, {})


def of(found, rid):
    return [(f["hit"], f["fix"], f["level"]) for f in found if f["rule"] == rid]


cfg = A.CONFIG_DIR
rs = {r["id"]: r for r in RS.writing(cfg)}
check("the new rules are on Rules with their Chicago paragraph and filter by kind", rs["prefix_closed"]["chicago"] == "7.96"
      and rs["list_punct"]["chicago"] == "6.142" and rs["unit_numeral"]["chicago"] == "9.13" and T.RULE["unit_mixed"]["group"] == "Units"
      and T.RULE["list_caps"]["group"] == "Lists" and T.RULE["ly_hyphen"]["group"] == "Hyphens")
check("closed prefixes and period only on sentences are Chicago's own; data rates are ours", rs["prefix_closed"]["shown"] == "Chicago 7.96"
      and rs["list_punct"]["shown"] == "Chicago 6.142" and rs["data_rate"]["shown"] == "Global Standards", (rs["data_rate"]["shown"],))

# ---- G7 prefixes and compounds
f = run(["The non-linear model is non-compliant with the re-use plan and multi-mission goals.",
         "Keep non-US parts, anti-inflammatory gel, pre-2026 stock, mid-year reviews and the re-cover task."])
pc = {x[0]: x for x in of(f, "prefix_closed")}
check("prefixes closed up (Chicago 7.96): non-linear, non-compliant, re-use, multi-mission",
      {"non-linear", "non-compliant", "re-use", "multi-mission"} <= set(pc) and pc["re-use"][1] == "reuse" and pc["non-linear"][2] == "Fix", pc)
check("... kept: before a capital or a numeral, two i's, mid", not ({"non-US", "anti-inflammatory", "pre-2026", "mid-year"} & set(pc)), pc)
check("... re-cover closed is another word: a Check", pc.get("re-cover", ("", "", ""))[2] == "Check", pc.get("re-cover"))
f2 = run(["The non-linear model."], terms={"nonlinear": "non-linear"})
check("... a hyphenated form on the Style Sheet is kept", of(f2, "prefix_closed") == [], of(f2, "prefix_closed"))
f3 = run(["The nonlinear model."], values={"prefix_closed": "Hyphenated"})
check("... Hyphenated on Rules: closed forms are asked to take the hyphen", [x[1] for x in of(f3, "prefix_closed")] == ["non-linear"],
      of(f3, "prefix_closed"))
f = run(["A highly-reliable link and a newly-built site, but an early-stage plan and a family-owned firm.",
         "We send real time data and long term plans. Data moves in real-time. It stays up-to-date, and in real time and in full."])
check("-ly adverbs are never hyphenated (7.93); early and family are not adverbs", [x[1] for x in of(f, "ly_hyphen")] ==
      ["highly reliable", "newly built"], of(f, "ly_hyphen"))
cm = [(x[0], x[1]) for x in of(f, "compound_mod")]
check("compounds: hyphenated before the noun, open after it (7.89)", ("real time", "real-time") in cm and ("long term", "long-term") in cm
      and ("real-time", "real time") in cm and ("up-to-date", "up to date") in cm, cm)
check("... in real time and is left alone", len(cm) == 4, cm)

# ---- G8 lists
lst = [para(0, "The team does three things."),
       para(1, "provide daily reports;", lst=True), para(2, "Track every sensor;", lst=True), para(3, "Train staff, and", lst=True),
       para(4, "After the list."),
       para(5, "Each site gets these:"),
       para(6, "Power", lst=True), para(7, "The team checks the antenna every week", lst=True), para(8, "Cooling.", lst=True),
       para(9, "Then text."),
       para(10, "Typed ones follow:"), para(11, "\u2022 Testing the link.", lst=False), para(12, "\u2022 Training staff.", lst=False),
       para(13, "\u2022 Reports.", lst=False)]
f = run(lst)
lp = {x[0]: x for x in of(f, "list_punct")}
check("fragments take no end mark: semicolons and a trailing 'and' are taken off", lp.get("reports;", ("", "", ""))[1] == "reports"
      and lp.get("sensor;", ("", "", ""))[1] == "sensor" and lp.get("staff, and", ("", "", ""))[1] == "staff", lp)
check("a list with one sentence item gives every item a period", lp.get("Power", ("", "", ""))[1] == "Power."
      and lp.get("week", ("", "", ""))[1] == "week." and "Cooling." not in lp, lp)
check("typed bullets count as a list too", lp.get("link.", ("", "", ""))[1] == "link" and lp.get("Reports.", ("", "", ""))[1] == "Reports", lp)
check("each item starts with a capital", [x[:2] for x in of(f, "list_caps")] == [("provide", "Provide")], of(f, "list_caps"))
check("a full-sentence lead-in ends with a colon", [(x[0], x[1]) for x in of(f, "list_lead")] == [(".", ":")], of(f, "list_lead"))
check("items start the same way: Reports beside Testing and Training is a Check", [x[0] for x in of(f, "list_parallel")] == ["Reports"],
      of(f, "list_parallel"))
f2 = run(lst[:4], values={"list_punct": "Period on every item"})
check("Rules can say a period on every item", sorted(x[1] for x in of(f2, "list_punct")) == ["reports.", "sensor.", "staff."], of(f2, "list_punct"))

# ---- G9 units
f = run(["The radio runs at 10 KHZ and 5 MHZ, weighs 5 kgs and 3 kg. with 20 Mbps links.",
         "Five kg of gear sat two km away, 12 km from the 40 kilometers road and 3 km past it."])
us = [(x[0], x[1]) for x in of(f, "unit_symbol")]
check("unit symbols: case, no plural, no period mid-sentence", us == [("KHZ", "kHz"), ("MHZ", "MHz"), ("kgs", "kg"), ("kg.", "kg")], us)
check("a spelled-out number before a symbol becomes a numeral (9.13)", [x[1] for x in of(f, "unit_numeral")] == ["5", "2"], of(f, "unit_numeral"))
check("one unit one way: km is used more, kilometers is a Check", [(x[0], x[1], x[2]) for x in of(f, "unit_mixed")] ==
      [("kilometers", "km", "Check")], of(f, "unit_mixed"))
f4 = run(["The Phase 2 CM plan cost $5 MM and holds 3 DB servers; the mast is 4 KM high."])
check("capitals read as acronyms are left: 2 CM (configuration management), 5 MM (millions), 3 DB, 4 KM",
      of(f4, "unit_symbol") == [], of(f4, "unit_symbol"))
f2 = run(["Links run at 20 Mb/s and 1 Gbps."])
check("data rates: Mbps on Rules turns Mb/s into Mbps", [(x[0], x[1]) for x in of(f2, "data_rate")] == [("Mb/s", "Mbps")], of(f2, "data_rate"))
f3 = run(["Links run at 20 Mb/s and 1 Gb/s and 3 Mbps."], values={"data_rate": "Mbps; Mb/s"})
check("... both allowed: the form used less is flagged", [x[0] for x in of(f3, "data_rate")] == ["Mbps"], of(f3, "data_rate"))
check("hyphen_forms gives way to the prefix finding on the same words",
      not [x for x in of(run(["We re-use code and reuse tests."]), "hyphen_forms")])

print(f"TE6 42630 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
