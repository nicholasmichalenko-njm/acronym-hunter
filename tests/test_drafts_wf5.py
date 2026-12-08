"""WF5 and WF3 (4.167.2, claude/stationkeeper-acronyms-direction.md, Walk 1): Our drafts on Acronyms. An ordinary word in
capitals (a heading's DESIGN, KEY, OF) is not sent back as a term to decide; a term a volume's draft no longer uses leaves
To decide for that volume; a term not in the list is still counted in the draft, so once it is added Found in reads the
draft. Without windows; fictional terms and a fictional draft."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
from types import SimpleNamespace
import app_gui as A
tmp = tempfile.mkdtemp()
A.DATA_DIR = tmp
import draftvols as DV, acrfix, acrfound, docxw

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


words = ["DESIGN", "KEY", "OF", "SCOPE", "THERMAL", "WORK"]
check("ordinary words in capitals are words, not terms", all(DV.plain_word(w) for w in words), [w for w in words if not DV.plain_word(w)])
check("... a real term is not", not any(DV.plain_word(t) for t in ("ZQX", "KPO", "WVR", "DFARS", "CDRL", "Design")))

saved = []
s = SimpleNamespace(results={"ZQX": {"from_drafts": ["Volume I", "Volume II"]}, "WVR": {"from_drafts": ["Volume I"]},
                             "KPO": {"from_drafts": ["Volume I"], "effort": "In the list"}},
                    manual_items={"WVR": {"from_drafts": ["Volume I"], "from_figures": {"Volume I": "In Figure 2"}}},
                    save=lambda: saved.append(1))
rep = {"findings": [{"term": "ZQX", "kind": "unlisted", "where": ""}, {"term": "DESIGN", "kind": "unlisted", "where": ""}]}
check("a heading word is not added to decide", DV.send_unlisted(s, "Volume I", rep) == 0 and "DESIGN" not in s.results, list(s.results))
check("a term this draft still uses stays", s.results["ZQX"]["from_drafts"] == ["Volume I", "Volume II"])
check("a term this draft no longer uses leaves To decide for it", "WVR" not in DV.pending(s)
      and s.manual_items["WVR"]["from_drafts"] == [] and s.manual_items["WVR"]["from_figures"] == {}, (DV.pending(s), s.manual_items))
check("... a decided term is left as it is", s.results["KPO"]["from_drafts"] == ["Volume I"])
check("the count is what is listed", DV.pending(s) == {"ZQX": ["Volume I", "Volume II"]}, DV.pending(s))

d = docxw.Doc(); d.heading("Volume I", 1)
d.rich([("The ZQX bench runs nightly. The ZQX log is kept.", None)])
p = os.path.join(tmp, "Tech.docx"); d.save(p)
got = acrfix.check(p, [("KPO", "Kestrel Program Office")])
check("a term not in the list is counted in the draft", got["unlisted_use"].get("ZQX") == 2, got.get("unlisted_use"))
store = {}
ws = SimpleNamespace(get=lambda k, dflt=None: store.get(k, dflt), set=lambda k, v: store.__setitem__(k, v))
acrfound.record(ws, "Volume I", dict(got, figures={"use": {}, "where": {}, "unlisted": [{"term": "QRT", "where": "In Figure 3"}]}))
check("... so once added, Found in reads the draft", store[acrfound.TEXT_KEY].get("ZQX") == {"Volume I": 2}
      and store[acrfound.FIG_KEY].get("QRT") == {"Volume I": ["Figure 3"]}, store)
import acrchecks as AK
h = [{"at": "2026-12-01T09:00:00"}, {"at": "2026-12-03T09:00:00"}, {"at": "2026-12-05T09:00:00"}, {"at": "2026-12-07T09:00:00"}]
check("WF3: compared with the draft before by default", AK.base_of(h) is h[2] and AK.base_of(h, AK.BEFORE) is h[2])
check("... or the first draft", AK.base_of(h, AK.FIRST) is h[0])
check("... or any kept check, by its time", AK.base_of(h, "2026-12-03T09:00:00") is h[1] and AK.base_of(h, "2026-12-04T00:00:00") is h[1])
check("... a volume first checked after it: its first check", AK.base_of(h, "2026-11-01T00:00:00") is h[0])
check("... a volume checked once: nothing to compare", AK.base_of(h[:1], AK.FIRST) is None)
print(f"{sum(checks)}/{len(checks)} passed")
print(f"TEST DRAFTS WF5 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
