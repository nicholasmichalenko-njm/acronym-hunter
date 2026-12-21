"""4.245.0 (RU3 of claude/stationkeeper-rules-direction.md, his cards RQ3 and RQ4 of 2026-12-18 20:31 and 20:32 MT):
the customer's limits from Shred's submission requirements on look rules (a value that breaks one is red, with Fit to
the nearest value that meets it; nothing changes until clicked, and only this effort's value), the page-limited preset
(single spacing, 6 pt after body text, tables at the customer's smallest size; editable for every effort; the effort's
own values win), and the effort type's values tagged as such. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortformat as EFM, listsbook as LB, prodrules as PRL, ruleset as RS, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
rows = [{"kind": "Format", "subject": "Font", "value": "12 point or larger", "doc": "Kestrel RFP", "loc": "section 'L.3', p. 4"},
        {"kind": "Format", "subject": "Font in tables and figures", "value": "8 point", "doc": "Kestrel RFP", "loc": "p. 5"},
        {"kind": "Page limit", "subject": "Volume I", "value": "40 pages", "doc": "Kestrel RFP", "loc": "p. 6"}]
EFM.set_value(cfg, ws, "body_size", 11)
check("not synced yet: no limit, nothing red", not RS.get(cfg, "L-body_size", ws).get("breaks"))
check("sync: the customer's limits and page-limited kept on the effort", RS.sync_effort(ws, rows, True)
      and RS.limit_of(ws, "body_size")[0] == 12 and not RS.sync_effort(ws, rows, True))
r = RS.get(cfg, "L-body_size", ws)
check("11 pt body text breaks the customer's 12: red, Fit to 12, with where it was found", r["breaks"] and r["fit"] == 12
      and "L.3" in r["limit_where"] and "12 point" in r["limit_said"], r)
check("... nothing changed until clicked", EFM.get(cfg, ws, "body_size")["shown"] == 11)
RS.fit(cfg, "L-body_size", ws)
check("Fit to: this effort's value only", EFM.get(cfg, ws, "body_size")["effort"] == 12 and not RS.get(cfg, "L-body_size", ws)["breaks"]
      and EFM.value(PRL.load(cfg)["company"], "body_size") != 12)
ls = RS.get(cfg, "L-line_spacing", ws)
check("page-limited: single spacing, tagged Page-limited", ls["value"] == "single" and ls["source"] == "Page-limited", ls)
sa = RS.get(cfg, "L-space_after_body", ws)
check("... 6 pt after body text", sa["value"] == 6 and sa["source"] == "Page-limited", sa)
ts = RS.get(cfg, "L-table_size", ws)
check("... tables at the customer's smallest allowed size (8)", ts["value"] == 8 and ts["source"] == "Page-limited", ts)
std = PRL.for_effort(cfg, ws)
check("the standard in force (templates, styles, macros) carries the preset", (std.get("variables") or {}).get("line_spacing") == "single"
      and (std.get("variables") or {}).get("table_size") == 8)
EFM.set_value(cfg, ws, "line_spacing", "1.15")
check("the effort's own value wins over the preset", RS.get(cfg, "L-line_spacing", ws)["value"] == "1.15"
      and RS.get(cfg, "L-line_spacing", ws)["source"] == "This effort")
pre = [r for r in RS.rules(cfg) if r.get("preset")]
check("the preset is on Rules for every effort, editable", {"P-line_spacing", "P-space_after_body", "P-table_size"} <= {r["id"] for r in pre}   # 4.270.0: plus four
      and RS.set_preset(cfg, "space_after_body", 3) == 3 and RS.get(cfg, "L-space_after_body", ws)["value"] == 3)
book = {"sheets": {"Rules": [dict(r, Value="0" if r["ID"] == "P-space_after_body" else r["Value"]) for r in RS.sheet_rows(cfg)]}}
LB.apply(cfg, book)
check("... and typed on the Global Standards workbook's Rules tab", RS.preset(cfg)["space_after_body"] == 0)
RS.sync_effort(ws, rows, False)
check("not page-limited: no preset", RS.get(cfg, "L-space_after_body", ws)["source"] != "Page-limited"
      and (PRL.for_effort(cfg, ws).get("variables") or {}).get("table_size") != 8)
other = W.Workspace(W.data_dir_for(os.path.join(tmp, "Osprey", "x.xlsx")), "Osprey")
check("an effort never synced reads as before", RS.preset_layer(cfg, other) == {} and not RS.get(cfg, "L-body_size", other).get("breaks"))

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
