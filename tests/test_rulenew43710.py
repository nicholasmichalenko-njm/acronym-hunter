"""4.371.0 (D90): a rule changed on the Global Standards waits on an effort until someone takes it, one rule or all of them
(rulenew.py), and Formatting's list of differences can take one whose group the effort's file left out. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortdiff as ED, effortset as ES, rulebook as RB, ruleguard as RG, rulenew as RN, ruleset as RS, slideset as SL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR; os.makedirs(cfg, exist_ok=True)
ed = os.path.join(tmp, "Kestrel"); os.makedirs(ed)
path = os.path.join(ed, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
ES.enter(cfg, ws.root)
check("an effort just started has nothing to take", RN.changes(cfg, ws) == {})
RB.add(cfg, "Kestrel's own rule stays.")                     # the effort's own rule, on its own side
own = RB.load(cfg)["own"][0]["id"]
check("... nor does a rule of the effort's own make one", RN.changes(cfg, ws) == {}, RN.changes(cfg, ws))
std = {r["id"]: r for r in RS.rules(cfg)}
was = std["long_sentence"]["value"]
with ES.as_global():
    RS.set_value(cfg, "long_sentence", 30)
    SL.set_slides(cfg, "passive", False)
    RS.set_on(cfg, "doubled", False)
    RS.set_on(cfg, "short_last", True)
    RS.set_on(cfg, "R7", False)
    RG.set_strength(cfg, "passive", RG.MUST)
    RG.set_strength(cfg, "S-pages", RG.SHOULD)
    RS.set_preset(cfg, "table_size", "9")
    new = RB.add(cfg, "Every figure is called out first.", group="Writing")
check("the numbers of the two own rules clash", new == own, (new, own))
got = RN.changes(cfg, ws)
check("each changed rule waits, and nothing else", set(got) == {"long_sentence", "passive", "doubled", "short_last", "R7", "S-pages", "L-table_size", "new:R" + new}, sorted(got))
check("... it says what Global has now", got["long_sentence"]["said"] == "30" and got["passive"]["said"] == f"Slides No, {RG.MUST}" and got["doubled"]["said"] == "Off", {k: v["said"] for k, v in got.items()})
check("the effort still reads its own", RS.get(cfg, "long_sentence", ws)["value"] == was and RS.get(cfg, "doubled", ws)["on"])
rows = [r for r in ED.rows(cfg, ws.root) if "slides" in r["what"] or "values" in r["what"]]
check("Formatting can take a value whose group the effort's file left out", rows and all(r["can"] for r in rows), rows)
k = next(r["key"] for r in rows if "long sentence" in r["what"])
check("... it does, and gives it back", ED.use_global(cfg, ws.root, k) and RS.get(cfg, "long_sentence", None)["value"] == 30
      and ED.use_mine(cfg, ws.root, k) and RS.get(cfg, "long_sentence", None)["value"] == was)
RS.set_value(cfg, "long_sentence", 40, ws)                   # set for this effort only
check("one rule taken", RN.take(cfg, ws, ["passive"]) == 1 and "passive" not in RN.changes(cfg, ws) and len(RN.changes(cfg, ws)) == 7)
r = RG.by_id(RG.every(cfg, ws, []))
check("... with its Slides and Required, and no other rule", r["passive"]["slides"] is False and r["passive"]["strength"] == RG.MUST and r["doubled"]["on"], r["passive"])
check("a rule set for the effort keeps its value, on the new standard", RN.take(cfg, ws, ["long_sentence"]) == 1 and RS.get(cfg, "long_sentence", ws)["value"] == 40
      and RS.get(cfg, "long_sentence", ws)["std_value"] == 30)
check("the rest taken in one step", RN.take(cfg, ws) == 6 and RN.changes(cfg, ws) == {}, RN.changes(cfg, ws))
r = RG.by_id(RG.every(cfg, None, []))
check("... On, Off, Required and the page-limited value", not r["doubled"]["on"] and r["short_last"]["on"] and not r["R7"]["on"] and r["S-pages"]["strength"] == RG.SHOULD
      and str(r["L-table_size"]["pl_value"]) == "9", r["L-table_size"])
texts = {x["id"]: x["text"] for x in RB.load(cfg)["own"]}
check("both own rules are there, each with its own number", sorted(texts.values()) == ["Every figure is called out first.", "Kestrel's own rule stays."] and len(texts) == 2, texts)
with ES.as_global():
    check("the Global Standards were not touched", [x["text"] for x in RB.load(cfg)["own"]] == ["Every figure is called out first."] and RS.get(cfg, "long_sentence", None)["value"] == 30)
    RS.set_value(cfg, "long_sentence", None); SL.set_slides(cfg, "passive", True)
check("put back on Global: offered again, and taken", set(RN.changes(cfg, ws)) == {"long_sentence", "passive"} and RN.take(cfg, ws) == 2 and RN.changes(cfg, ws) == {}, RN.changes(cfg, ws))
check("the words after a change name the page that lists it", "Rules page" in RN.saved_words({"id": "passive"}) and "Formatting page" in RN.saved_words({"id": "L-body_size"}))
check("no effort, nothing", RN.changes(cfg, None) == {})
ES.leave()
print("TEST_OK" if all(checks) else "TEST_FAILED", f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
