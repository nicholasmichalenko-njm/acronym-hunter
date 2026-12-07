"""4.150.0 (FU0): first use is for acronyms only (his words, 2026-12-07 10:44 MT: "acronyms only. This does not apply to
abbreviations, symbols or units of measurement"). An abbreviation, unit or symbol in the effort's list is counted as used
and listed, never said as used before it is spelled out or spelled out again. Fictional Kestrel terms."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import docxw, acrfix as F

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
d = docxw.Doc()
d.heading("3.2 Link Budget", 1)
d.para("The MOC sends commands at 2 dBW, with approx. 3 dB of margin.")
d.para("The Mission Operations Center (MOC) keeps the decibel watts (dBW) log, approximately (approx.) daily.")
d.para("Each Mission Operations Center (MOC) shift reads decibel watts (dBW) again.")
draft = os.path.join(tmp, "Kestrel_VolIII_draft_v2.docx"); d.save(draft)
ent = [("MOC", "Mission Operations Center"), ("dBW", "decibel watts"), ("approx.", "approximately")]

r = F.check(draft, ent)
k_all = {(f["term"], f["kind"]) for f in r["findings"]}
check("with no types given (as before), every listed term is held to first use", ("dBW", "before") in k_all, k_all)

r = F.check(draft, ent, acronyms={"MOC"})
k = {(f["term"], f["kind"]) for f in r["findings"]}
check("the acronym is held to first use: used before it is spelled out, and spelled out again",
      ("MOC", "before") in k and ("MOC", "again") in k, k)
check("the unit and the abbreviation are never first-use findings",
      not any(t in ("dBW", "approx.") for t, kind in k if kind in ("before", "again")), k)
check("... and are not said as unlisted", ("dBW", "unlisted") not in k, k)
check("... but their uses are still counted", r["use"].get("dBW") == 3 and r["use"].get("MOC") == 3, r["use"])

# the effort's own terms: Type Acronym (or none yet) is held to first use; the other three are not
from skqt import acrlayout as L


class S:
    def __init__(self, results, rows):
        self.results = results
        self.effort = type("E", (), {"rows": rows})()


s = S({"MOC": {"effort": "In the list", "list_definition": "Mission Operations Center", "category": "Acronym"},
       "TLE": {"effort": "In the list", "list_definition": "Two-Line Element", "category": "Acronym (Candidate)"},
       "GSaaS": {"effort": "In the list", "list_definition": "Ground Station as a Service"},
       "dBW": {"effort": "In the list", "list_definition": "decibel watts", "category": "Unit"},
       "approx.": {"effort": "In the list", "list_definition": "approximately", "category": "Abbreviation (Candidate)"},
       "Ω": {"effort": "In the list", "list_definition": "ohm", "category": "Symbol"},
       "RF": {"effort": "In the list", "list_definition": "radio frequency"},
       "LEO": {"effort": "To decide", "category": "Acronym"}},
      {"RF": {"Type": "Abbreviation"}})
fu = L.first_use_terms(s)
check("held to first use: acronyms, candidates and terms with no type yet", {"MOC", "TLE", "GSaaS"} <= fu, fu)
check("not held: a unit, an abbreviation, a symbol, or a term the list row types as an abbreviation",
      not ({"dBW", "approx.", "Ω", "RF"} & fu), fu)
check("a term not in the list is not held either", "LEO" not in fu, fu)

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
