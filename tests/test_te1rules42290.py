"""4.229.0 (TE1 of claude/stationkeeper-technical-editing-direction.md): one rule list for the app and Word. The effort's
style sheet reaches rules.json in the effort's Stationkeeper Data (his card of 2026-12-18 19:10 MT, "App finds, Word fixes,
one list"): terms, words known, rules on or off, Keep together (with acronyms that hold a space or slash), proper nouns
(the editor's and the acronym meanings'), and the house settings (numbered parts capitalized, % with numerals). Words
known go into effort.dic too. A word added in Word comes onto the sheet once. % is fine; only a draft that mixes % and
percent is flagged (Q6). An older effort with no sheet publishes the same. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortdata as ED, techedit as T, techsheet as TS, workspace as W
import _minischema as MS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True
for t, m in (("KGS", "Kestrel Ground Station"), ("Eb/N0", "Energy per bit to noise density"), ("DO 178", "Software Considerations")):
    L.rows[t] = {"Term": t, "Definition": m, "Status": E.IN}; L.order.append(t)
L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")

# an older effort: no sheet
r0 = ED.rules(cfg, ws, LIST)
check("an effort with no style sheet: the lists are there and empty of the editor's own", r0["style_terms"] == [] and r0["known_words"] == []
      and r0["proper_nouns"] and all(p["source"] == "Acronym meaning" for p in r0["proper_nouns"]), r0.get("proper_nouns"))
check("... rules on or off: every starter rule, all on (4.270.0: but a page-limited-only one in an effort that is not; 4.271.0: and a rule no guide holds)",
      len(r0["edit_rules"]) == len(T.rules()) and all(x["on"] or x["rule"] in __import__("ruleguard").PL_ONLY
      or x["rule"] in __import__("ruleset").START_OFF for x in r0["edit_rules"]),
      [x["rule"] for x in r0["edit_rules"] if not x["on"]])

s = TS.sheet(ws)
s["terms"]["web site"] = "website"; s["words"] = ["Kestrelnet"]; s["off"] = ["passive"]
TS.add_keep(s, "Kestrel Operations Plan", "Document name"); TS.add_proper(s, ["Osprey"])
TS.save(ws, s)
r = ED.rules(cfg, ws, LIST)
check("terms: written and write", {"written": "web site", "write": "website"} in r["style_terms"], r["style_terms"])
check("words known", r["known_words"] == [{"word": "Kestrelnet"}], r["known_words"])
check("a rule off is off", next(x for x in r["edit_rules"] if x["rule"] == "passive")["on"] is False)
keep = {(k["text"], k["kind"]) for k in r["keep_together"]}
check("Keep together: the editor's, and acronyms with a space or slash", {("Kestrel Operations Plan", "Document name"),
      ("Eb/N0", "Acronym"), ("DO 178", "Acronym")} <= keep and not any(t == "KGS" for t, _k in keep), keep)
pn = {p["word"]: p["source"] for p in r["proper_nouns"]}
check("proper nouns: added, and from acronym meanings", pn.get("Osprey") == "Added" and pn.get("Kestrel") == "Acronym meaning"
      and pn.get("Station") == "Acronym meaning" and "per" not in pn, pn)
check("house settings: numbered parts capitalized, % with numerals", r["settings"]["NumberedPartsCapitalized"] is True
      and r["settings"]["PercentStyle"] == "%")
schema = json.load(open(os.path.join(os.path.dirname(HERE), "effortdata", ED.SCHEMA_FILE), encoding="utf-8"))
errs = MS.errors(dict(r, manifest_revision=1), schema)
check("rules.json follows the shipped schema", not errs, errs)
check("words known go into the effort's dictionary", "Kestrelnet" in ED.dictionary_words(cfg, LIST, ws))

res = ED.publish(cfg, ws, LIST, "Kestrel", "4.229.0")
got = json.load(open(os.path.join(ED.folder(LIST), "rules", "rules.json"), encoding="utf-8"))
check("published: the lists are in rules.json", any(k["text"] == "Kestrel Operations Plan" for k in got["keep_together"]) and res)

# a word added in Word
wf = os.path.join(ED.folder(LIST), TS.WORD_FILE)
json.dump({"format": 1, "added": [{"word": "Heron", "document": "Kestrel Vol I.docx", "at": "2026-12-19 08:00:00"}]}, open(wf, "w"))
check("a proper noun added in Word comes onto the sheet", TS.take_in_word(ws, ED.folder(LIST)) == ["Heron"] and "Heron" in TS.sheet(ws)["proper"])
s = TS.sheet(ws); s["proper"].remove("Heron"); TS.save(ws, s)
check("... once: removed here, it does not come back", TS.take_in_word(ws, ED.folder(LIST)) == [] and "Heron" not in TS.sheet(ws)["proper"])
open(wf, "w").write("{not json")
check("... a broken file is left alone", TS.take_in_word(ws, ED.folder(LIST)) == [])

# % (Q6)
def para(i, text):
    return {"i": i, "text": text, "style": "", "heading": False, "table": False, "outline": None}


same = ([para(0, "Margins hold at 15% and 20% across the bus.")], {"tracked": 0, "comments": 0, "hidden": 0})
mixed = ([para(0, "Margins hold at 15% across the bus."), para(1, "Power margin is 20 percent at end of life.")],
         {"tracked": 0, "comments": 0, "hidden": 0})
check("% throughout: nothing flagged", not [f for f in T.review(same) if f["rule"] == "percent"])
f = [f for f in T.review(mixed) if f["rule"] == "percent"]
check("% and percent mixed: the fewer way flagged, the other suggested", len(f) == 1 and f[0]["hit"] == "20 percent" and f[0]["fix"] == "20%", f)

print(f"TE1 RULES 42290 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
