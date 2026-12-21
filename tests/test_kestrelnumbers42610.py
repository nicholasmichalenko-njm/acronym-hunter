"""4.261.0 (MP4 of open item 209; Matrix walk 1, his card pick of 2026-12-20 15:00 MT): the Kestrel test files' Section L
documents never give one number to two different sections. On the walk the Section L of test_samples/rfp_walk and the
one of test_samples/rfp both had an L.4.1 (Integrated Master Schedule and Technical Approach), so the IMS piece landed
under "L.4.1 Technical Approach". A number may appear in two files only with the same title (L.1 General Instructions)."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import docx
import pypdfium2 as P

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


HEAD = re.compile(r"^(L\.\d+(?:\.\d+)*)\s+(.+)$")


def heads_of(lines):
    out = {}
    for t in lines:
        m = HEAD.match(" ".join(t.split()))
        if m and len(m.group(2).split()) <= 6 and not re.search(r"\b(shall|will|must|may)\b", m.group(2), re.I):
            out[m.group(1)] = m.group(2).replace("-", " ").casefold().split()
    return out


def docx_lines(p):
    return [x.text for x in docx.Document(p).paragraphs]


def pdf_lines(p):
    d = P.PdfDocument(p)
    out = []
    for i in range(len(d)):
        out += d[i].get_textpage().get_text_range().splitlines()
    d.close()
    return out


S = os.path.join(ROOT, "test_samples")
FILES = {"rfp/Kestrel_RFP_Sections_C_L_M.docx": docx_lines, "rfp/Kestrel_RFP_Section_L_Part2.pdf": pdf_lines,
         "rfp_walk/Section_L.docx": docx_lines, "rfp_walk/Section_L_print.pdf": pdf_lines}
seen = {}
for rel, fn in FILES.items():
    hs = heads_of(fn(os.path.join(S, rel)))
    check(f"{rel}: its Section L headings are read", len(hs) >= 2, hs)
    for num, words in hs.items():
        seen.setdefault(num, []).append((rel, " ".join(words)))
clash = {n: v for n, v in seen.items() if len({t for _f, t in v}) > 1}
check("no Section L number names two different sections across the Kestrel files", not clash, clash)
check("the walk's own Section L keeps its numbers (L.4.1 Integrated Master Schedule)",
      ("rfp_walk/Section_L.docx", "integrated master schedule") in seen.get("L.4.1", []), seen.get("L.4.1"))

n = sum(checks)
print(f"KESTREL NUMBERS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
