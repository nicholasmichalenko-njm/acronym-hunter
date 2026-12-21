"""4.249.0 (M-TF of claude/stationkeeper-acronyms-direction.md, "Correcting a term's letters..."; his card 4 of
2026-12-17, "Yes, a comment on each"): the effort's Wall of Truth right forms reach the Word macros. rules.json in the
effort's Stationkeeper Data carries right_forms: each Term or Name truth with Never write forms, as Write it as, the
Never write forms (comma-separated) and the kind. A Number or Fact truth, or a truth with no wrong forms, is left out.
A change to the wall republishes rules.json. Fictional (Kestrel)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortdata as ED, effortrec as R, walloftruth as WT, workspace as W
import _minischema as MS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True
L.rows["KGS"] = {"Term": "KGS", "Definition": "Kestrel Ground Station", "Status": E.IN}; L.order.append("KGS")
L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")

r0 = ED.rules(cfg, ws, LIST)
check("an effort with no right forms: right_forms is there and empty", r0.get("right_forms") == [], r0.get("right_forms"))

rec = R.Record(ws.root)
WT.add(rec, "Period of performance", "PoP", kind="Term", wrong=["POP", "Pop"])
WT.add(rec, "Ground station", "Kestrel Ground Station", kind="Name", wrong=["Kestrel ground station"])
WT.add(rec, "Contract value", "$4.2M", kind="Number", wrong=["$4.3M"])
WT.add(rec, "Program office", "KPO", kind="Term")
r = ED.rules(cfg, ws, LIST)
rf = {x["write"]: x for x in r["right_forms"]}
check("a Term with wrong forms: Write it as, Never write (comma-separated), kind",
      rf.get("PoP") == {"write": "PoP", "never": "POP, Pop", "kind": "Term"}, r["right_forms"])
check("a Name with wrong forms is there too", rf.get("Kestrel Ground Station", {}).get("never") == "Kestrel ground station", rf)
check("a Number, and a Term with no wrong forms, are left out", "$4.2M" not in rf and "KPO" not in rf, rf)
schema = json.load(open(os.path.join(os.path.dirname(HERE), "effortdata", ED.SCHEMA_FILE), encoding="utf-8"))
errs = MS.errors(dict(r, manifest_revision=1), schema)
check("rules.json follows the shipped schema", not errs, errs)


class Win:
    pass


w = Win(); w.ws = ws; w.effort_path = LIST; w.config_dir = cfg
s1 = ED._inputs_stamp(w)
WT.add(rec, "Statement of work", "SoW", kind="Term", wrong=["SOW"])
check("a change to the wall changes what the publisher watches", ED._inputs_stamp(w) != s1)

res = ED.publish(cfg, ws, LIST, "Kestrel", "4.249.0")
got = json.load(open(os.path.join(ED.folder(LIST), "rules", "rules.json"), encoding="utf-8"))
check("published: the right forms are in rules.json", any(x["write"] == "SoW" and x["never"] == "SOW" for x in got["right_forms"]) and res)

n = sum(checks)
print(f"\n{n}/{len(checks)} passed")
sys.exit(0 if n == len(checks) else 1)
