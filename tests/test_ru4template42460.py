"""4.246.0 (RU4 of claude/stationkeeper-rules-direction.md, calls c and e): the macros read the rules in use (rules.json's
"rules", the Rules tab's rows; the settings say they came from the effort), and Make template builds a .dotx from the
rules in use: the page-limited preset and the effort's own values reach the template's styles. Fictional (Kestrel)."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortdata as ED, effortformat as EFM, ruleset as RS, templatereg as TR, workspace as W
import _minischema as MS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
RS.set_exception(ws, "serial_comma", "RFP Section L.2")
RS.set_value(cfg, "percent", "percent", ws)
r = ED.rules(cfg, ws, LIST)
rows = {x["id"]: x for x in r.get("rules") or []}
check("rules.json carries every rule in use, keyed as the macros read a sheet", len(rows) == len(RS.rules(cfg, ws))
      and set(rows["percent"]) >= {"id", "tab", "group", "rule", "value", "kind", "on", "source", "chicago", "kept by"})
check("... a fixed rule set aside is off and set for effort (4.268.0, RF1: From stays Chicago); this effort's value is there",
      rows["serial_comma"]["on"] == "No" and rows["serial_comma"]["source"] == "Chicago 6.19" and rows["serial_comma"]["set for effort"] == "Yes" and rows["percent"]["value"] == "percent" and r["settings"]["PercentStyle"] == "percent")
check("... the settings say which set: this effort", r["settings"]["RulesFrom"] == "This effort")
schema = json.load(open(ED.schema_path(), encoding="utf-8"))
errs = MS.errors(dict(r, manifest_revision=1), schema)   # publish sets the revision
check("... rules.json still follows its schema", not errs, errs[:3])

import effortrec as R
rec = R.Record(ws.root); rec.data["page_limited"] = "yes"; rec.save()     # marked page-limited on Effort Home
EFM.set_value(cfg, ws, "body_size", 12)
out = os.path.join(tmp, "templates"); os.makedirs(out)
job = RS.make_template(cfg, ws, out, "Kestrel")
check("Make template: a .dotx from the rules in use, named and versioned", os.path.isfile(job.copy) and job.copy.endswith(".dotx")
      and job.template_name == "Kestrel" and job.template_version == 1 and TR.latest(cfg, "Kestrel") is not None, job.copy)
styles = zipfile.ZipFile(job.copy).read("word/styles.xml").decode("utf-8")
check("... the effort's 12 pt body text reaches the styles (24 half-points)", 'w:val="24"' in styles)
check("... the page-limited preset's single spacing reaches them (line 240, auto)", 'w:line="240"' in styles)
job2 = RS.make_template(cfg, None, out, "Global Standards")
check("Make template for the Global Standards too", os.path.isfile(job2.copy) and job2.template_name == "Global Standards")

check("... Make template reads the page-limited mark itself (no visit to Rules needed)", (ws.get(RS.EFFORT_KEY) or {}).get("page_limited") is True)

# The code review's findings (4.246.0)
import bookmerge as BM, techedit as T, techsheet as TS
s = TS.sheet(ws); s["off"] = ["range_dash", "long_sentence", "capitals"]; TS.save(ws, s)
off = TS.for_review(cfg, ws)["off"]
check("Copy Review: an old style-sheet switch cannot keep a fixed or value rule off; a switch rule stays off",
      "range_dash" not in off and "long_sentence" not in off and "capitals" in off, off)
s["off"] = []; TS.save(ws, s)
before = RS.get(cfg, "long_sentence", ws)["value"]
check("A value that cannot be read is refused, nothing changes", RS.set_value(cfg, "long_sentence", "forty", ws) is None
      and RS.set_value(cfg, "long_sentence", "40 words", None) is None and RS.get(cfg, "long_sentence", ws)["value"] == before)
check("... a choice is read whatever its capitals", RS.readable("numbered_parts", "lower case") == "Lower case")
written = RS.sheet_rows(cfg, ws)                          # the effort's workbook written: long sentences 30, inherited
RS.set_global_value(cfg, "long_sentence", 35)             # then the Global Standards change
changed = RS.read_rows(cfg, written, ws)
check("The effort's workbook read back untouched keeps the Global change (an inherited value is not taken as the effort's)",
      "long_sentence" not in changed and RS.get(cfg, "long_sentence", ws)["value"] == 35, changed)
for x in written:
    if x["ID"] == "long_sentence":
        x["Value"] = 28
changed = RS.read_rows(cfg, written, ws)
check("... a value typed there is the effort's own", "long_sentence" in changed and RS.get(cfg, "long_sentence", ws)["value"] == 28, changed)
RS.set_value(cfg, "long_sentence", "", ws); RS.set_global_value(cfg, "long_sentence", "")


def para(i, text):
    return {"i": i, "text": text, "style": "", "heading": False, "table": False, "outline": None}


only_word = ([para(0, "Power margin is 20 percent at end of life.")], {"tracked": 0, "comments": 0, "hidden": 0})
f = [x for x in T.review(only_word, sheet={"values": {"percent": "%"}}) if x["rule"] == "percent"]
check("Rules says %: a draft that writes only percent is flagged", len(f) == 1 and f[0]["fix"] == "20%", f)
check("... with no Rules value, one way kept throughout is fine", not [x for x in T.review(only_word) if x["rule"] == "percent"])
check("Typed edits on the Rules tab are matched row by row in the workbook (by ID)", BM.KEYS.get("Rules") == "ID")

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
