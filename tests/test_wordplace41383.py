"""4.138.3: every find a scan counts in a Word passage is highlighted in the preview (Nicholas 2026-12-07: "sometimes I
get acronym candidates but don't see its highlighted use in the preview"). The preview had its own rule: a term joined
by a hyphen (NASA in NASA-STD-8739.8), a plural (RFPs) or one with & (TT&C, marked after the text was escaped) was not
highlighted. Fictional content (the Kestrel set)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui as A
import wordplace as WP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


TOK = {"warn_soft": "#FCE7A1", "warn": "#B45309", "muted": "#6B7280"}
P = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")
paras = WP.paragraphs(P)
n_nasa = next(q["n"] for q in paras if "NASA-STD" in q["text"])
loc = f"Kestrel_Technical_Volume.docx (section 'x', para {n_nasa}-{n_nasa})"
for term in ("NASA", "MIL", "STD"):
    pl = WP.place(P, loc, term)
    h = WP.html_of(pl, term, TOK)
    check(f"{term}, joined by hyphens, is found and highlighted", pl and "NASA-STD" in pl["find"] and f"font-weight:700'>{term}</span>" in h, h[:200])
check("hits: a hyphen is a boundary, a longer word is not", WP.hits("the NASA-STD-8739.8 rule", "NASA") == [(4, 8)]
      and WP.hits("NASAL spray", "NASA") == [] and WP.hits("BigNASA", "NASA") == [])
check("hits: a plural holds the term (as the scan counts it)", WP.hits("Both RFPs say so", "RFP") == [(5, 8)])
check("hits: exact case first, any case with fold", WP.hits("the Sow and the SOW", "SOW") == [(16, 19)]
      and WP.hits("the Sow", "SOW", fold=True) == [(4, 7)])
pl = {"kind": "text", "find": "The TT&C link and the TT&C dish", "before": "", "after": "", "fold": False}
h = WP.html_of(pl, "TT&C", TOK)
check("a term with & is highlighted, escaped once", h.count("font-weight:700'>TT&amp;C</span>") == 2, h)
long = "word " * 500 + "the KGS term here " + "word " * 100
h = WP.html_of({"kind": "text", "find": long, "before": "", "after": "", "fold": False}, "KGS", TOK)
check("a find past the first 1,600 letters is still shown and highlighted", "font-weight:700'>KGS</span>" in h and h.count("word") < 400, len(h))
k = sum(checks)
print(f"{k}/{len(checks)} passed")
sys.exit(0 if k == len(checks) else 1)
