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
check("... a fixed rule set aside is off, saying Customer; this effort's value is there", rows["serial_comma"]["on"] == "No"
      and rows["serial_comma"]["source"] == "Customer" and rows["percent"]["value"] == "percent" and r["settings"]["PercentStyle"] == "percent")
check("... the settings say which set: this effort", r["settings"]["RulesFrom"] == "This effort")
schema = json.load(open(ED.schema_path(), encoding="utf-8"))
errs = MS.errors(dict(r, manifest_revision=1), schema)   # publish sets the revision
check("... rules.json still follows its schema", not errs, errs[:3])

RS.sync_effort(ws, [{"kind": "Format", "subject": "Font in tables and figures", "value": "9 point", "doc": "Kestrel RFP"}], True)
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

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
