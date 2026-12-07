"""4.141.1: the preview boxes a term only where it stands as a word (Nicholas 2026-12-07: "it finds and suggests ss
because it sees it in the word addressed"). The PDF search fell back to any letters in a row, so ss was boxed inside
addressed; now a find is kept only where the scan would count it (acrpages.spans). Fictional content (the Kestrel set)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui as A
from skqt import foundview as FV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


P = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Program_Manual.pdf")
check("a term inside a longer word is not boxed (OW inside SOW)", FV.pdf_hits(P, "x.pdf (p.3)", 1000, "OW") == [])
check("a term as its own word is (SOW twice on page 3)", len(FV.pdf_hits(P, "x.pdf (p.3)", 1000, "SOW")) == 2)
check("written in another case it is still found (eps for EPS)", len(FV.pdf_hits(P, "x.pdf (p.6)", 1000, "eps")) == 1)
k = sum(checks)
print(f"{k}/{len(checks)} passed")
sys.exit(0 if k == len(checks) else 1)
