"""2.56.1 a header or footer that repeats on every page is one line of the review, not text missing from it: the text
check does not add it again, and copies added by 2.55.0 and 2.56.0 are taken out once."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
import app_gui as A, compliance as C, textcheck as T, setupdoc as SD

PDF = os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", "Section_L_print.pdf")     # a header on each of its 3 pages
items = C.extract([("Section_L_print.pdf", A.rfp_chunks(PDF))])
heads = [it for it in items if "FA8811-26-R-0099" in it["text"]]
assert len(heads) == 1, "the reader keeps the repeated header once"
r = T.check(PDF, items)
assert not [l for l in r["lines"] if l[2] == "missing" and "FA8811" in l[1]], [l for l in r["lines"] if l[2] == "missing"]
print("repeats ok")
