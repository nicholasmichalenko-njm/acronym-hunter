"""4.251.0 (AM6, open items 184 and 206; his C39 of 2026-12-16 23:17 MT: "I love the idea of making use of the c ustomer
docs, extracting and seeing if and how they use or define the same acronym as found in our drafts to make sure we are
aligning with the custmer docs."). acrcustuse says, for one term, how the customer's documents use and spell it out and
whether our meaning matches (the loose match of first use, FT1), and which list terms differ. Our drafts' places never
count as the customer's. Fictional (Kestrel)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import acrcustuse as CU

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


RFP = "Kestrel RFP.pdf (p.3)"
SOW = "Kestrel SOW.docx (para 12)"
OURS = "From our drafts: Technical Volume | para 4"
d = {"locations": [RFP, SOW, "Kestrel RFP.pdf (p.9)", OURS],
     "text_defs": [{"definition": "Kestrel Mission Operations Center", "where": RFP},
                   {"definition": "Kestrel Mission Ops Cell", "where": OURS}]}
got = CU.of(d, "Kestrel mission-operations Centers")
check("the customer's places only: 3 uses in 2 documents", got["uses"] == 3 and got["docs"] == ["Kestrel RFP.pdf", "Kestrel SOW.docx"], got)
check("the customer's spelled-out meaning, with its place; our draft's is not theirs",
      got["spelled"] == [("Kestrel Mission Operations Center", "Kestrel RFP.pdf, p. 3")], got["spelled"])
check("capitals, a hyphen and a plural: ours matches", got["match"] is True and "matches" in got["line"], got)
got = CU.of(d, "Kestrel Mission Ops Cell")
check("another meaning: they differ, both said", got["match"] is False and "differ" in got["line"]
      and "Kestrel Mission Operations Center" in got["line"] and "Kestrel Mission Ops Cell" in got["line"], got["line"])
got = CU.of(d, "Kestrel Mission Ops Cell; Kestrel Mission Operations Center")
check("two meanings kept: one of them matching is a match", got["match"] is True, got)
got = CU.of({"locations": [RFP, SOW], "text_defs": []}, "Kestrel Mission Operations Center")
check("used but never spelled out by the customer: said, no match either way", got["match"] is None
      and got["line"] == "The customer's documents use it 2 times (Kestrel RFP.pdf, Kestrel SOW.docx) and never spell it out.", got["line"])
got = CU.of({"locations": [OURS]}, "Kestrel Mission Operations Center")
check("only in our drafts: not in the customer's documents", got["uses"] == 0 and got["match"] is None
      and got["line"] == "Not in the customer's documents.", got["line"])
results = {"KMOC": d, "KQV": {"locations": [RFP], "text_defs": [{"definition": "Kestrel Quick Vehicle", "where": RFP}]},
           "KLP": {"locations": [OURS]}}
rows = {"KMOC": {"Definition": "Kestrel Mission Ops Cell"}, "KQV": {"Definition": "Kestrel Quick Vehicles"},
        "KLP": {"Definition": "Kestrel Launch Plan"}, "KZZ": {"Definition": "Zenith"}}
check("differs: only the terms the customer spells out another way", CU.differs(results, rows) == ["KMOC"], CU.differs(results, rows))
n = sum(checks)
print(f"AM6 CUSTOMER USE 42510 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
