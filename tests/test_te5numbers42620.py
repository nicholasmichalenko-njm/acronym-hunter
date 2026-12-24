"""4.262.0 (TE5 of claude/stationkeeper-technical-editing-direction.md, "Later groups"): every writing rule from Chicago
says so on Rules with its paragraph, one we chose reads "Ours" (his words of 2026-12-20 14:55 and 16:25 MT, no label that says it departs),
a choice rule may allow more than one form and a draft that mixes them is flagged (his card G6-2, "Both allowed, one
per draft"); Copy Review's numbers and dashes checks, G4 and G6 (his card G6-1, "Closed em dash (Chicago)").
Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import ruleset as RS, techedit as T, techlater as TL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def para(i, text, heading=False, table=False, style=""):
    return {"i": i, "text": text, "style": style, "heading": heading, "table": table, "outline": 0 if heading else None, "list": False}


def run(texts, values=None, off=()):
    ps = [para(i, t) for i, t in enumerate(texts)]
    return T.review((ps, {"tracked": 0, "comments": 0, "hidden": 0}), "full",
                    {"terms": {}, "off": list(off), "skips": [], "words": [], "values": values or {}}, {})


def of(found, rid):
    return [(f["hit"], f["fix"], f["level"]) for f in found if f["rule"] == rid]


cfg = A.CONFIG_DIR
# ---- Rules: labels and allowed forms
rs = {r["id"]: r for r in RS.writing(cfg)}
check("every new rule is on Rules with its Chicago paragraph", all(rs[k]["chicago"] == v for k, v in
      (("num_start", "9.5"), ("num_category", "9.7"), ("range_from", "9.62"), ("dash_break", "6.91"), ("colon_cap", "6.67"),
       ("eg_comma", "6.51"), ("quote_punct", "6.9"), ("us_form", "10.33"), ("range_dash", "6.83"))),
      {k: rs.get(k, {}).get("chicago") for k in ("num_start", "us_form")})
check("a rule from Chicago shows Chicago and its paragraph as its source", rs["serial_comma"]["shown"] == "Chicago 6.19"
      and rs["us_form"]["shown"] == "Chicago 10.33" and rs["dash_break"]["shown"] == "Chicago 6.91", rs["serial_comma"]["shown"])
check("Section L.4 capitalized is our choice, so it reads Ours", rs["numbered_parts"]["shown"] == RS.OURS)
check("a look rule of ours reads Ours too", all(x["shown"] == RS.OURS for x in RS.look(cfg) if x["source"] == "Global Standards"))
check("no label says a rule departs from Chicago", not any("changed from" in str(x.get("shown", "")).lower() for x in rs.values()))
check("a rule that is ours alone reads Ours", rs["doubled"]["shown"] == RS.OURS, rs["doubled"]["shown"])
check("US and U.S. may both be allowed, typed in any order", RS.readable("us_form", "u.s.; US") == "US; U.S."
      and RS.readable("us_form", "U.S.") == "U.S." and RS.readable("us_form", "USA") is None)
RS.set_value(cfg, "us_form", "US; U.S.")
r = RS.get(cfg, "us_form")
check("... then it reads Ours, and says one way through the draft", r["shown"] == RS.OURS
      and r["value"] == "US; U.S." and "one way through the draft" in r["text"], (r["shown"], r["text"]))
row = next(x for x in RS.sheet_rows(cfg) if x["ID"] == "us_form")
check("... the Rules tab the macros read says the same", row["Source"] == RS.OURS and row["Value"] == "US; U.S.", row)
RS.set_value(cfg, "us_form", "US")
check("% and percent may both be allowed too", RS.readable("percent", "percent; %") == "%; percent")

# ---- numbers (G4)
f = run(["12 sensors cover the site. In 2027 the team grows. 2026 was quiet.",
         "The team placed eight to 12 sensors. Five engineers and three analysts joined.",
         "Coverage runs from 10-20 km and between 5-8 hours.",
         "See pages 3-5, the 2027-2029 plan, 10-20 kg loads, FAR 52.212-4, MIL-STD-810, call 555-1234 and the 4-6 split."])
check("a numeral starting a sentence is a Check; a year may start one", of(f, "num_start") == [("12", of(f, "num_start")[0][1], "Check")]
      if of(f, "num_start") else False, of(f, "num_start"))
check("one kind in a sentence: eight becomes 8 beside 12; no numerals 10 or more, words stay", of(f, "num_category") == [("eight", "8", "Check")],
      of(f, "num_category"))
check("... and one to nine are not asked to be spelled out in that sentence", not [x for x in of(f, "numbers_small") if x[0] == "12"])
check("from and between take words, not a dash", [x[1] for x in of(f, "range_from")] == ["10 to 20", "5 and 8"], of(f, "range_from"))
rd = {x[0]: x for x in of(f, "range_dash")}
check("an en dash in every number range: pages, years and units are Fixes", rd.get("3-5", (0, 0, ""))[2] == "Fix"
      and rd.get("2027-2029", (0, 0, ""))[1] == "2027\u20132029" and rd.get("10-20", (0, 0, ""))[2] == "Fix", rd)
check("... a range that may be a code is a Check", rd.get("4-6", (0, 0, ""))[2] == "Check", rd)
check("... an identifier or a phone number is never changed", not ({"52.212-4", "212-4", "810", "555-1234"} & set(rd)), rd)

# ---- dashes and punctuation (G6)
f = run(["The bus -- not the car -- left. The van - a loaner - came. The cab \u2013 late \u2013 waited. The rig\u2014new\u2014ran.",
         "One rule holds: the team owns every report it signs. Two notes: rain, wind.",
         "Pick a sensor, e.g. the Kestrel one, i.e., the small one. He said \u201cready\u201d. She said \u201cgo\u201d, then left.",
         "US forces met U.S. teams. The U.S. Army helped. Kestrel works in the U.S."])
# 4.342.0: a table's or a figure's own number is not a range (Table 2-1 never became Table 2\u20131 at one press)
LABELS = ("Table 2-1. Kestrel staffing", "See Table 2-1 for it.", "See Fig. 2-1.", "Exhibit 3-2 shows it.", "Section 3-5 says so.", "See Appendix 2-1.",
          "Attachment 1-2 holds it.", "See Figures 2-1 and 2-2.", "See Tables 2-1, 2-2, and 2-4.", "See Tables 2-1 to 2-6.",
          "See Tables 2-1 through 2-6.", "See Tables 2\u20131 and 2-2.", "See Table 2-1 to Table 2-6.")
for x in LABELS:
    got = of(run([x]), "range_dash")
    check(f"a label's number is no range: {ascii(x)}", got == [], got)
for x, want in (("Table 2-1 and 3-5 days of work.", ["3-5"]), ("See Table 2-1, 2027-2029 plan.", ["2027-2029"]), ("See Table 2-1 on pages 10-12.", ["10-12"]),
                ("Steps 3-5 and chapters 2-4.", ["3-5", "2-4"]), ("Table 2-1 lists 4-6 crews.", ["4-6"])):
    got = of(run([x]), "range_dash")
    check(f"... and a range beside it still is: {x}", [g[0] for g in got] == want, got)
check("closed em dash (his card G6-1): double hyphens, spaced hyphens and spaced en dashes are fixed; a closed em dash is left",
      len(of(f, "dash_break")) == 6 and all(x[1] == "\u2014" for x in of(f, "dash_break")), of(f, "dash_break"))
check("a full sentence after a colon takes a capital; a list of words does not", [x[:2] for x in of(f, "colon_cap")] == [("the", "The")],
      of(f, "colon_cap"))
check("e.g. takes a comma; i.e., with one is left", [x[:2] for x in of(f, "eg_comma")] == [("e.g.", "e.g.,")], of(f, "eg_comma"))
check("a period or comma outside the closing quote moves inside", [x[1] for x in of(f, "quote_punct")] == [".\u201d", ",\u201d"],
      of(f, "quote_punct"))
fq = run(['The dish is 12". Set it to "high", then "low".'])
check("... a straight quote after a numeral is an inch mark and is left; after a word it moves", [x[0] for x in of(fq, "quote_punct")] == ['",', '".'],
      of(fq, "quote_punct"))
check("US (Chicago 10.33): every U.S. is fixed to US, keeping a sentence's own period", [x[1] for x in of(f, "us_form")] == ["US", "US", "US."],
      of(f, "us_form"))
f2 = run(["US forces met U.S. teams. The U.S. Army helped."], values={"us_form": "US; U.S."})
check("both allowed, one per draft: the form used less is flagged", [x[0] for x in of(f2, "us_form")] == ["US"], of(f2, "us_form"))
f3 = run(["The U.S. Army helped. The U.S. Navy too."], values={"us_form": "US; U.S."})
check("... a draft that keeps to one allowed form is not flagged", of(f3, "us_form") == [])
f4 = run(["The bus -- not the car\u2014left."], values={"dash_break": "Spaced en dash"})
check("a spaced en dash on Rules: the em dash and the double hyphen become spaced en dashes",
      [x[1] for x in of(f4, "dash_break")] == [" \u2013 ", " \u2013 "], of(f4, "dash_break"))
f5 = run(["We met 15% of goals and 20 percent of tasks."], values={"percent": "%; percent"})
check("% and percent both allowed: only the mix is flagged, the way used less", [x[0] for x in of(f5, "percent")] in (["20 percent"], ["15%"]),
      of(f5, "percent"))
check("the new checks filter by kind in Copy Review", {"Numbers", "Punctuation"} <= set(T.GROUPS)
      and T.RULE["dash_break"]["group"] == "Punctuation" and T.RULE["num_start"]["group"] == "Numbers")
f6 = run(["The bus -- not the car -- left."], off=["dash_break"])
check("a rule turned off is not checked", of(f6, "dash_break") == [])

print(f"TE5 42620 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
