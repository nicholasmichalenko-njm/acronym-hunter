"""4.268.0 (RF1 of claude/stationkeeper-rules-direction.md, open item 213, his card of 2026-12-20 16:35 MT "Yes, macros flag
on every run"): what a rule belongs to (Chicago or Ours only, read from the standard), what it affects, and the rules set
for an effort (a value, a switch, a customer exception), in the effort's workbook and in the data the macros read.
Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortformat as EFM, ruleset as RS, standardsbook as SB, teamlib as TL, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


cfg = A.CONFIG_DIR
rs = RS.rules(cfg)
OK_FROM = ("Chicago ", "Plain Language", "STE ", "NIST ", "GPO ", "Shipley")    # 4.271.0: each rule names its guide
check("From is a guide (Chicago N.NN, Plain Language, STE, NIST, GPO, Shipley) or Ours, on both tabs",
      all(r["shown"] == RS.OURS or r["shown"].startswith(OK_FROM) for r in rs),
      sorted({r["shown"] for r in rs if not (r["shown"] == RS.OURS or r["shown"].startswith(OK_FROM))}))
check("... a Chicago rule says Chicago with its paragraph; our own and every look rule say Ours",
      RS.get(cfg, "serial_comma")["shown"] == "Chicago 6.19" and RS.get(cfg, "doubled")["shown"] == RS.OURS
      and all(r["shown"] == RS.OURS for r in rs if r["tab"] == RS.LOOK))
check("... nothing says a rule departs from Chicago", not any("changed" in r["shown"].lower() for r in rs))
check("every rule affects something, named from the five", all(r["affects"] and set(r["affects"]) <= set(RS.AFFECTS) for r in rs),
      [r["id"] for r in rs if not r["affects"]])
check("... Copy Review and the Word macros for a dash rule", RS.get(cfg, "dash_break")["affects"] == [RS.COPY_REVIEW, RS.WORD_MACROS])
check("... styles and template for a formatting value", RS.TEMPLATE in RS.get(cfg, "L-body_size")["affects"])
check("... a checklist rule for people, an app-checked one for Submission Check",
      any(RS.PEOPLE in r["affects"] for r in rs) and RS.SUBMISSION in RS.get(cfg, "R3")["affects"])
check("no effort: nothing set", RS.set_for_effort(cfg, None) == [] and not any(r["set"] for r in rs))

D = os.path.join(tmp, "Kestrel"); os.makedirs(D)
LIST = os.path.join(D, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
check("an effort that follows the standards sets none", RS.set_for_effort(cfg, ws) == [])
RS.set_value(cfg, "dash_break", "Spaced en dash", ws)
r = RS.get(cfg, "dash_break", ws)
check("a value changed for the effort: set, still Chicago 6.91, the standard named", r["set"] and r["shown"] == "Chicago 6.91"
      and RS.standard_text(r) == "Closed em dash" and RS.effort_text(r) == "Spaced en dash", r)
RS.set_on(cfg, "passive", False, ws)
RS.set_exception(ws, "serial_comma", "RFP L.3")
EFM.set_value(cfg, ws, "body_size", 12 if RS.get(cfg, "L-body_size")["value"] != 12 else 11)
got = {r["id"] for r in RS.set_for_effort(cfg, ws)}
check("a switch, a customer exception and a look value count too", got == {"dash_break", "passive", "serial_comma", "L-body_size"}, got)
check("... the exception in words", RS.effort_text(RS.get(cfg, "serial_comma", ws)).startswith("Set aside as the customer asks (RFP L.3)")
      and RS.standard_text(RS.get(cfg, "serial_comma", ws)) == "Followed")
mac = {m["id"]: m for m in RS.for_macros(cfg, ws)}
check("the macros' copy names each set rule with its standard and the effort's value",
      mac["dash_break"]["set for effort"] == RS.YES and mac["dash_break"]["standard"] == "Closed em dash"
      and mac["dash_break"]["effort value"] == "Spaced en dash" and mac["us_form"]["set for effort"] == "")
TL._effort_write(ws, os.path.join(tmp, "eff.xlsx"), cfg)
eb = SB.read(os.path.join(tmp, "eff.xlsx"))
erows = {x["ID"]: x for x in eb["sheets"].get("Rules") or []}
check("the effort's workbook says Set for effort beside the source", RS.SET_FOR_EFFORT in eb["headers"]["Rules"]
      and erows["dash_break"][RS.SET_FOR_EFFORT] == RS.YES and not erows["us_form"].get(RS.SET_FOR_EFFORT)
      and erows["dash_break"]["Source"] == "Chicago 6.91")
changed, _p, _o = TL._apply_effort(ws, eb, cfg)
check("... read back unchanged: the set rules stand", {r["id"] for r in RS.set_for_effort(cfg, ws)} == got and not [c for c in changed if c[0] == "Rules"],
      changed)
RS.set_value(cfg, "dash_break", None, ws); RS.set_on(cfg, "passive", True, ws); RS.set_exception(ws, "serial_comma", "")
EFM.set_value(cfg, ws, "body_size", None)
check("every value back to the standard: none set (the filter goes)", RS.set_for_effort(cfg, ws) == [], RS.set_for_effort(cfg, ws))
check("a value typed the same as the standard is no change", RS.set_value(cfg, "dash_break", "Closed em dash", ws) and RS.set_for_effort(cfg, ws) == [])

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
