"""WF8 (4.167.3; acronym walk 2, item 5): with Compare with set to the first draft or a kept check, a Gone row names
that check, not "the last draft"; each kept check in Compare with has its number and its time to the second, so two
checks made in the same minute read differently. Fictional terms only; standard library checks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import acrchecks as AK

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def snap(at, *terms):
    return {"at": at, "file": "Kestrel Volume.docx", "terms": {t: {"text": True, "figures": []} for t in terms}}


H = [snap("2026-12-08T09:20:26", "QRV", "ZNT"), snap("2026-12-08T09:20:31", "ZNT"), snap("2026-12-08T09:20:37", "ZNT", "KLX"),
     snap("2026-12-08T09:20:42", "KLX")]
AK.history = lambda ws, v: H
AK.volumes = lambda ws: ["Kestrel Volume"]


def gone(base):
    return [r["said"] for r in AK.compare(object(), base=base) if r["kind"] == AK.GONE]


check("the draft before: the last draft", all(s.startswith("In the last draft,") for s in gone(AK.BEFORE)) and gone(AK.BEFORE),
      gone(AK.BEFORE))
check("the first draft: named so", gone(AK.FIRST) and all(s.startswith("In the first draft,") for s in gone(AK.FIRST)), gone(AK.FIRST))
k = gone("2026-12-08T09:20:31")
check("a kept reading tied to no draft: named by its time", k and all(s.startswith("In the reading of 2026-12-08 09:20:31,") for s in k), k)
labels = [say for _at, say in AK.kept(object())]
check("kept checks read differently within one minute", len(labels) == 3 and len(set(labels)) == 3, labels)
check("kept readings tied to no draft: an earlier reading, to the second (4.178.0)", labels and labels[0].startswith("An earlier reading, 2026-12-08 09:20:37"), labels)
check("which check a base is", AK.base_name(H, AK.FIRST) == "the first draft" and AK.base_name(H, AK.BEFORE) == "the draft before"
      and AK.base_name(H, "2026-12-08T09:20:31") == "the reading of 2026-12-08 09:20:31",
      (AK.base_name(H, AK.FIRST), AK.base_name(H, "2026-12-08T09:20:31")))
n = sum(checks)
print(f"TEST ACRCHECKS WF8 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
