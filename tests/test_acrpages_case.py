"""SF1 (4.167.4; his sign-off, 2026-12-08 11:58 MT): "I clicked on a found SoH and the Candidate filled was SOH". Where
two terms differ only in case (SoH and SOH), each is marked only where it is written that way, so a click on SoH
selects SoH and adding SOH leaves SoH to decide. A term with no twin is still found whatever its case (picture
readings). Fictional terms only; standard library checks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import acrpages as AG

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


T = "The SOH packet carries the battery State of Health (SoH). The SoH drops slowly."
got = [(x["term"], x["line"]) for x in AG.all_spans(T, ["SOH", "SoH"])]
check("each twin only where written so", sorted(got) == [("SOH", "SOH"), ("SoH", "SoH"), ("SoH", "SoH")], got)
check("no twins: still found whatever its case", len(AG.all_spans(T, ["SOH"])) == 3)
fs = AG.text_finds(T, ["SoH", "SOH"])
check("text finds: each twin at its own place", [(T[a:b], t) for a, b, t in fs] == [("SOH", "SOH"), ("SoH", "SoH"), ("SoH", "SoH")], fs)
lf = AG.line_finds([((0, 0, 10, 10), "SoH and SOH", 0.9)], ["SOH", "SoH"])
check("picture readings: each twin at its own place", sorted((x["term"], x["line"][0:0]) for x in lf) == [("SOH", ""), ("SoH", "")]
      and len(lf) == 2, [(x["term"]) for x in lf])
n = sum(checks)
print(f"TEST ACRPAGES CASE {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
