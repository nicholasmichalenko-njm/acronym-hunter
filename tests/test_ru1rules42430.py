"""4.243.0 (RU1 of claude/stationkeeper-rules-direction.md, his cards of 2026-12-18 20:30 to 20:32 MT): one rule list in
the record. Every rule, writing and look, in one shape (sentence, kind, value, source, Chicago paragraph, kept by, where
kept); a Rules tab in the Global Standards workbook and in the effort's workbook, read back (Value, On, Customer asks);
fixed rules have no switch and are set aside only as the customer asks; a look rule's value is read from where it is kept,
never held twice; Copy Review and the macros' data use the values and every rule not in force. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortdata as ED, effortformat as EFM, listsbook as LB, rulebook as RB, ruleset as RS
import standardsbook as SB, teamlib as TL, techedit as T, techsheet as TS, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
rs = RS.rules(cfg)
ids = [r["id"] for r in rs]
check("one list: every starter writing rule, Section L.4, R1 to R13 and every formatting value", all(r["id"] in ids for r in T.rules())
      and "numbered_parts" in ids and all("R" + str(n) in ids for n in range(1, 14)) and all("L-" + f[0] in ids for f in EFM.FIELDS))
check("... no id twice", len(ids) == len(set(ids)))
check("... every rule is one sentence ending in a period", all(r["text"].strip().endswith(".") for r in rs),
      [r["id"] for r in rs if not r["text"].strip().endswith(".")])
fixed = {r["id"]: r for r in rs if r["kind"] == RS.FIXED}
check("fixed rules: serial comma, en dash ranges, doubled words, with their Chicago paragraph", fixed.get("serial_comma", {}).get("chicago") == "6.19"
      and fixed.get("range_dash", {}).get("chicago") == "6.83" and "doubled" in fixed)
check("... 4.271.0: a fixed rule is on or off for every effort (his card 2026-12-20 22:37 MT), never for an effort",
      RS.set_on(cfg, "serial_comma", False) is False and not RS.get(cfg, "serial_comma")["on"]
      and RS.set_on(cfg, "serial_comma", True) is True and RS.get(cfg, "serial_comma")["on"])
ls = RS.get(cfg, "long_sentence")
check("a value: long sentences at 25 words (4.271.0: STE 6.3), from the choices", ls["value"] == 25 and 30 in ls["choices"] and "25 words" in ls["text"])
check("look values read from where they are kept (Settings), never a second copy",
      RS.get(cfg, "L-body_font")["where"] == "Settings: body_font" and RS.get(cfg, "L-body_font")["value"] == EFM.value(
          __import__("prodrules").load(cfg)["company"], "body_font"))

# the Global Standards workbook: a Rules tab, typed back
book = os.path.join(tmp, "Global Standards.xlsx")
SB.write(book, __import__("prodrules").load(cfg)["company"], [], {}, LB.load_all(cfg))
got = SB.read(book)
rows = got["sheets"].get("Rules") or []
check("the Global Standards workbook has a Rules tab, one row per rule", len(rows) == len(rs) and got["headers"]["Rules"][:5] ==
      ["ID", "Tab", "Group", "Rule", "Value"], (len(rows), got["headers"].get("Rules")))
for r in rows:
    if r["ID"] == "long_sentence":
        r["Value"] = 30
    if r["ID"] == "passive":
        r["On"] = "No"
    if r["ID"] == "serial_comma":
        r["On"] = "No"                                     # 4.271.0: a fixed rule typed off, off for every effort
    if r["ID"] == "L-body_font":
        r["Value"] = "Comic Sans MS"                       # a look value: changed on Settings, not here
got["sheets"]["Rules"] = rows
saved = LB.apply(cfg, got)
check("... typed Value and On are read back for every effort", "Rules" in saved and RS.get(cfg, "long_sentence")["value"] == 30
      and not RS.get(cfg, "passive")["on"], saved)
check("... a fixed rule typed off is off (4.271.0); a look value typed here is not taken", not RS.get(cfg, "serial_comma")["on"]
      and RS.get(cfg, "L-body_font")["value"] != "Comic Sans MS")
check("... kept in rules.json with the rules off", RB.load(cfg)["values"].get("long_sentence") == 30 and "passive" in RB.load(cfg)["off"])
RS.set_on(cfg, "serial_comma", True)                       # back on: the effort's exception below needs it in force

# an effort
D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
check("an effort inherits: 30 words from the Global Standards", RS.get(cfg, "long_sentence", ws)["value"] == 30
      and RS.get(cfg, "long_sentence", ws)["source"] == "Global Standards")
RS.set_value(cfg, "long_sentence", 35, ws)
RS.set_on(cfg, "passive", True, ws)
check("... this effort's own value and switch, with This effort as the source", RS.get(cfg, "long_sentence", ws)["value"] == 35
      and RS.get(cfg, "passive", ws)["on"] and RS.get(cfg, "passive", ws)["source"] == "This effort"
      and RS.get(cfg, "long_sentence")["value"] == 30)
check("... a fixed rule set aside only as the customer asks, saying where", RS.set_exception(ws, "serial_comma", "RFP Section L.2, p. 4")
      and not RS.get(cfg, "serial_comma", ws)["on"] and RS.get(cfg, "serial_comma", ws)["source"] == "Customer"
      and not RS.set_exception(ws, "passive", "anywhere"))
sh = TS.for_review(cfg, ws)
check("Copy Review reads every rule not in force and the values", "serial_comma" in sh["off"] and "passive" not in sh["off"]
      and sh["values"]["long_sentence"] == 35, (sh["off"], sh.get("values")))
r = ED.rules(cfg, ws, LIST)
check("the macros' data: rules on or off and the settings from Rules", not next(x for x in r["edit_rules"] if x["rule"] == "serial_comma")["on"]
      and r["settings"]["LongSentenceWords"] == 35 and r["settings"]["PercentStyle"] == "%" and r["settings"]["NumberedPartsCapitalized"])
para = [{"i": 0, "text": "We met it in Section L.4 with " + " ".join(["word"] * 30) + ".", "style": "", "heading": False, "table": False,
         "outline": None}]
f = T.review((para, {"tracked": 0, "comments": 0, "hidden": 0}), "full", {"values": {"long_sentence": 40, "numbered_parts": "Lower case"}}, {})
check("... a sentence of 37 words passes at 40; Section L.4 flagged when Rules says lower case",
      not [x for x in f if x["rule"] == "long_sentence"] and [x for x in f if x["rule"] == "capitals" and x["hit"] == "Section"])

# the effort's workbook
TL._effort_write(ws, os.path.join(tmp, "eff.xlsx"), cfg)
eb = SB.read(os.path.join(tmp, "eff.xlsx"))
erows = eb["sheets"].get("Rules") or []
check("the effort's workbook has a Rules tab with Customer asks (where)", erows and "Customer asks (where)" in eb["headers"]["Rules"]
      and next(x for x in erows if x["ID"] == "serial_comma")["Customer asks (where)"] == "RFP Section L.2, p. 4")
for x in erows:
    if x["ID"] == "serial_comma":
        x["Customer asks (where)"] = None
    if x["ID"] == "percent":
        x["Value"] = "percent"
eb["sheets"]["Rules"] = erows
changed, _p, _o = TL._apply_effort(ws, eb, cfg)
check("... read back: the exception taken off, percent chosen for this effort", RS.get(cfg, "serial_comma", ws)["on"]
      and RS.get(cfg, "percent", ws)["value"] == "percent" and ("Rules", "percent") in changed, changed)
check("an effort with no rule settings reads as the Global Standards", RS.effort(None) == {"values": {}, "on": [], "off": [], "except": {}})

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
