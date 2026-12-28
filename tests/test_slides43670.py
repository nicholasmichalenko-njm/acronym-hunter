"""4.367.0 (LD-2, open item 300; his card of 2026-12-28 08:23 MT, "Same rules, with a Slides switch"): each writing rule can
be off for slides alone, for every effort or for one, on Rules, in both workbooks and in what the macros read. Fictional
(Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, listsbook as LB, rulebook as RB, ruleset as RS, slideset as SL, standardsbook as SB, teamlib as TL
import techedit as T, techsheet as TS, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
START = {"numbers_small", "num_start", "long_sentence", "list_lead", "short_last", "blank_paras", "captions"}
rs = {r["id"]: r for r in RS.rules(cfg)}
check("seven rules start off for slides", {i for i, r in rs.items() if r["slides"] is False} == START, {i for i, r in rs.items() if r["slides"] is False})
none = {i for i, r in rs.items() if r["tab"] == RS.WRITING and r["slides"] is None}
check("no Slides for cross-references, field codes, Keep Together and what is left in the file",
      {"keep_together", "file_left", "xref_stale", "field_date"} <= none and not none & START and "serial_comma" not in none, none)
check("... every check Copy Review makes is on, off or without one by name", all(r["slides"] is not None or SL.no_meaning(r["id"]) for r in rs.values() if r["id"] in T.RULE))
check("... nor for a look rule", all(r["slides"] is None for r in rs.values() if r["tab"] == RS.LOOK))
check("serial commas and list end marks start on", rs["serial_comma"]["slides"] and rs["list_punct"]["slides"])

rows = {x["ID"]: x for x in RS.sheet_rows(cfg)}
check("Slides is beside On in both workbooks", all(c[c.index("On") + 1] == "Slides" for c in (list(RS.COLS), list(RS.EFFORT_COLS))))
check("... Yes, No or blank", (rows["serial_comma"]["Slides"], rows["captions"]["Slides"], rows["keep_together"]["Slides"], rows["L-body_size"]["Slides"]) == ("Yes", "No", "", ""))
check("... and typed there", "Slides" not in RS.READ_ONLY and "Slides" not in LB.READ_ONLY["Rules"])

before = open(RB._path(cfg), encoding="utf-8").read() if os.path.isfile(RB._path(cfg)) else ""
changed = RS.read_rows(cfg, [dict(rows["captions"], Slides="yes"), dict(rows["serial_comma"], Slides="No"), dict(rows["keep_together"], Slides="Yes")])
check("typed for every effort", sorted(changed) == ["captions", "serial_comma"], changed)
check("... kept", (RS.get(cfg, "captions")["slides"], RS.get(cfg, "serial_comma")["slides"], RS.get(cfg, "keep_together")["slides"]) == (True, False, None))
check("... On is untouched", RS.get(cfg, "serial_comma")["on"] and RS.get(cfg, "captions")["on"])
check("a workbook from before the column changes nothing", RS.read_rows(cfg, [{k: v for k, v in x.items() if k != "Slides"} for x in RS.sheet_rows(cfg)]) == [])
kept = json.load(open(RB._path(cfg), encoding="utf-8"))
check("only what departs from the start is kept, in the same format", kept["slides"] == {"captions": True, "serial_comma": False} and kept["format"] == RB.FORMAT, kept)
RB.set_on(cfg, "R1"[1:], False); RB.set_on(cfg, "R1"[1:], True)
check("another change on Rules keeps it", RS.get(cfg, "captions")["slides"] is True)
SL.set_slides(cfg, "captions", False); SL.set_slides(cfg, "serial_comma", True)
check("back to the start: nothing kept", not RB.load(cfg)["slides"])

D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
SL.set_slides(cfg, "numbers_small", True, ws)
r = RS.get(cfg, "numbers_small", ws)
check("an effort changes it for itself, a fixed rule too", r["slides"] is True and r["std_slides"] is False and r["set"] and r["on"] and RS.get(cfg, "numbers_small")["slides"] is False)
check("... it is no customer exception", r["source"] != "Customer" and RS.effort(ws)["except"] == {})
RS.set_value(cfg, "dash_break", "Spaced en dash", ws)
check("... another change on the effort keeps it", RS.get(cfg, "numbers_small", ws)["slides"] is True)
mac = {m["id"]: m for m in RS.for_macros(cfg, ws)}
check("the macros read it", (mac["numbers_small"]["slides"], mac["numbers_small"]["slides standard"], mac["captions"]["slides"], mac["captions"]["slides standard"], mac["keep_together"]["slides"])
      == ("Yes", "No", "No", "", ""), mac["numbers_small"])
check("... and a Word macro does not name a change about slides alone", mac["numbers_small"]["set for effort"] == "" and mac["dash_break"]["set for effort"] == "Yes")

p = os.path.join(tmp, "eff.xlsx"); TL._effort_write(ws, p, cfg)
erows = {x["ID"]: x for x in SB.read(p)["sheets"]["Rules"]}
check("the effort's workbook carries it", (erows["numbers_small"]["Slides"], erows["captions"]["Slides"], erows["numbers_small"]["Set for effort"]) == ("Yes", "No", "Yes"), erows["numbers_small"])
check("... read back untouched, nothing changes", RS.read_rows(cfg, list(erows.values()), ws) == [])
SL.set_slides(cfg, "captions", True)
check("... nor when the standard has moved since it was written", RS.read_rows(cfg, list(erows.values()), ws) == [] and RS.get(cfg, "captions", ws)["slides"] is True)
SL.set_slides(cfg, "colon_cap", False); RS.sheet_rows(cfg, ws); SL.set_slides(cfg, "colon_cap", True); SL.set_slides(cfg, "long_sentence", True)
check("... nor when only another cell of the row was typed", RS.read_rows(cfg, [dict(erows["long_sentence"], Value="30")], ws) == ["long_sentence"]
      and RS.get(cfg, "long_sentence", ws)["slides"] is True and not RS.get(cfg, "long_sentence", ws)["slides_set"])
SL.set_slides(cfg, "long_sentence", False); RS.set_value(cfg, "long_sentence", None, ws)
SL.set_slides(cfg, "captions", False); RS.sheet_rows(cfg, ws)
check("... typed there, it is the effort's", RS.read_rows(cfg, [dict(erows["quotes"], Slides="No")], ws) == ["quotes"]
      and RS.get(cfg, "quotes", ws)["slides"] is False and RS.get(cfg, "quotes")["slides"] is True)
old = dict(ws.get(RS.EFFORT_KEY)); old["written"] = {k: v[:3] for k, v in old["written"].items()}; ws.set(RS.EFFORT_KEY, old)
check("a workbook written by the version before reads as it did", RS.read_rows(cfg, [{k: v for k, v in erows["colon_cap"].items() if k != "Slides"}], ws) == [])

word, deck = TS.for_review(cfg, ws), TS.for_review(cfg, ws, deck=True)
check("a Word review is as before: Slides off is not off there", not {"captions", "quotes", "long_sentence"} & set(word["off"]))
check("a deck's review leaves out what is off for slides and what has no meaning there",
      {"captions", "quotes", "long_sentence", "keep_together", "xref_stale", "file_left"} <= set(deck["off"]) and "numbers_small" not in deck["off"], sorted(deck["off"]))
RS.set_on(cfg, "passive", False, ws)
check("Slides never turns on a rule that is off", RS.get(cfg, "passive", ws)["slides"] is True and "passive" in TS.for_review(cfg, ws, deck=True)["off"])
SL.set_slides(cfg, "numbers_small", False, ws)
check("back to the standard: nothing kept for the effort", "numbers_small" not in (ws.get(RS.EFFORT_KEY).get("slides") or {}) and not RS.get(cfg, "numbers_small", ws)["set"])

print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
