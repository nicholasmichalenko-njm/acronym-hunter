"""4.210.0: No-Op (his 2026-12-16 "Didn't catch No-Op") and a term written in short capitalised pieces, like ConMon (Continuous Monitoring), DevSecOps or NetOps, is found
(Nicholas 2026-12-16: "the acronym scan missed (ConMon) each time I ran a draft"). The mixed-case shape took only DoD,
PoP, PhD, DoDAF: one small letter at most between capitals, ending in a capital. Ordinary joined words and names stay
out: PowerPoint, SharePoint, JavaScript, McDonald, MacBook, DeVos. What the scan found before stays found. Fictional."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
from docx import Document
import app_gui as A

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


LINES = ["Continuous Monitoring (ConMon) covers the Kestrel site. ConMon reports go out weekly.",
         "The DevSecOps pipeline and the NetOps desk share one OpsCon board; the CubeSat team joins; FedRAMP applies.",
         "Slides are in PowerPoint on SharePoint; the viewer is written in JavaScript.",
         "Ms. McDonald, Mr. DeVos and Dr. LaRue bring a MacBook to the review.",
         "The DoD and the MoU apply; a PhD leads; the DoDAF views are done; an iPhone is used.",
         "The No-Op case is logged. We will Re-Do it; Co-Op staff and the Pre-Bid call help.",
         "The PoP is set in the SoW; the DoE and the DoN review it. ThE draft AnD the plan were typed fast."]
tmp = tempfile.mkdtemp()
p = os.path.join(tmp, "Kestrel_camel.docx")
d = Document()
for ln in LINES:
    d.add_paragraph(ln)
d.save(p)
r = A.analyze_batch([p], lambda *a, **k: None)
got = set(r)
check("ConMon is found, in brackets and on its own", "ConMon" in got and r["ConMon"]["count"] == 2,
      (sorted(got), r.get("ConMon", {}).get("count")))
check("... as an acronym to decide", "ConMon" in got and r["ConMon"]["category"].startswith("Acronym"), r.get("ConMon"))
check("short capitalised pieces are found: DevSecOps, NetOps, OpsCon, CubeSat, FedRAMP",
      {"DevSecOps", "NetOps", "OpsCon", "CubeSat", "FedRAMP"} <= got, sorted(got))
check("ordinary joined words are not: PowerPoint, SharePoint, JavaScript",
      not ({"PowerPoint", "SharePoint", "JavaScript"} & got), sorted(got))
check("names are not: McDonald, DeVos, LaRue, MacBook", not ({"McDonald", "DeVos", "LaRue", "MacBook"} & got), sorted(got))
before = {"DoD", "MoU", "PhD", "DoDAF", "iPhone"}
check("what the scan found before is still found", before <= got, sorted(before - got))
check("a hyphenated term after a prefix is found when it is not a word: No-Op", "No-Op" in got, sorted(got))
check("... an ordinary word with a prefix is not: Re-Do, Co-Op, Pre-Bid", not ({"Re-Do", "Co-Op", "Pre-Bid"} & got), sorted(got))
check("a term both shapes take is counted once a use: DoDAF", r["DoDAF"]["count"] == 1, r["DoDAF"]["count"])
check("a mixed-case term that spells a word is found: PoP, SoW, DoE, DoN", {"PoP", "SoW", "DoE", "DoN"} <= got, sorted(got))
check("... a slip of the keys is not: ThE, AnD", not ({"ThE", "AnD"} & got), sorted(got))
check("no piece of a joined term is found on its own (Con, Mon, Ops)", not ({"Con", "Mon", "Ops", "Sec"} & got), sorted(got))
n = sum(checks)
print(f"TEST CAMELTERMS 42100 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
