"""4.356.0 (D62 5): the outline an effort starts with leaves out the customer's headings that only say how to hand the
proposal in (General Instructions, Proposal Submission, Page Format). A heading with sections of ours under it stays."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compliance_read as CR  # noqa: E402

got = []


def check(what, ok, seen=""):
    got.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {seen!r}"))


def outline(*heads):
    m = CR.new_matrix("Kestrel_Compliance_Matrix.xlsx", [], [{"num": n, "title": t, "file": "L.docx"} for n, t in heads], [])
    return [o["title"] for o in m.outline]


a = outline(("L.1", "General Instructions"), ("L.2", "Proposal Submission"), ("L.4", "Page Format"), ("L.5", "Volume I: Technical"),
            ("L.5.1", "Technical Approach"), ("L.10", "Questions"))
check("Only what we write is a section", a == ["Volume I: Technical", "Technical Approach"], a)
b = outline(("L.3", "Proposal Submission"), ("L.3.1", "Technical Volume"), ("L.3.2", "Page Limits"))
check("A heading with one of our sections under it stays", b == ["Proposal Submission", "Technical Volume"], b)
c = outline(("L.1", "General Instructions"), ("L.2", "Page Format"))
check("With nothing else the headings are kept, so the outline is not empty", len(c) == 2, c)
d = outline(("L.6", "Submission of Cost Data"), ("L.7", "Format Conversion Approach"))
check("A title that only starts like one stays", len(d) == 2, d)

print("test_howsubmitheads43560:", "OK" if all(got) else "FAILED", f"({sum(got)}/{len(got)})")
sys.exit(0 if all(got) else 1)
