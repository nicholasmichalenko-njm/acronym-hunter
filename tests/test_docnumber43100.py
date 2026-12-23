"""4.310.0 (fault D38): a document's name keeps its solicitation number whole. NOIA-26-R-0042 (fictional) showed as
"NOIA-26- 2": the R and the first digits read as a revision mark. Real revision marks still come off."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import docversions as DV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


for given, want in (("NOIA-26-R-0042.pdf", "NOIA-26-R-0042"), ("NOIA_26_R_0042.pdf", "NOIA 26 R 0042"),
                    ("KST26R0042 SOW.docx", "KST26R0042 SOW"), ("NOIA-26-R-042 Section L.pdf", "NOIA-26-R-042 Section L"),
                    ("NOIA-26-R-0042_Amendment_0001.pdf", "NOIA-26-R-0042"),
                    ("NOIA-26-R-0042 SOW Rev B.docx", "NOIA-26-R-0042 SOW"), ("NOIA-26-R-0042 SOW r2.docx", "NOIA-26-R-0042 SOW"),
                    ("SOW_v2.docx", "SOW"), ("SOW-r3.docx", "SOW"), ("SOW r03.docx", "SOW"), ("Pricing 2026-01-15 v12.xlsx", "Pricing"),
                    ("Section L Mod 0003.pdf", "Section L"), ("Effort_RFP_CLM_Amd2 (1).docx", "Effort RFP CLM")):
    check(f"{given} shows as {want}", DV.display_name(given) == want, DV.display_name(given))
check("an amendment is still the same document as the one it amends",
      DV.stem("NOIA-26-R-0042_Amendment_0001.pdf") == DV.stem("NOIA-26-R-0042.pdf"))
check("two solicitations are not the same document", DV.stem("NOIA-26-R-0042.pdf") != DV.stem("NOIA-26-R-0051.pdf"))
check("with the effort's number set, it still comes off", DV.display_name("NOIA-26-R-0042 SOW.pdf", ("NOIA-26-R-0042",)) == "SOW")
n = sum(checks)
print("OK" if n == len(checks) else "FAILED", f"{n}/{len(checks)}", flush=True)
sys.exit(0 if n == len(checks) else 1)
