"""4.351.0: a page drawn for one term is kept for the next one, with the next one's own boxes. Fictional content."""
import os, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
from skqt import viewcache as VC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


class Pic:
    def height(self):
        return 100


cache, lock, asked, pic = {}, threading.Lock(), [], Pic()
at = {"KMB": [(1, 1, 2, 2)], "KGS": [(5, 5, 6, 6)]}


def hits(path, loc, h, term):
    asked.append((term, h)); return at.get(term, [])


def get(key, term):
    return VC.get(cache, key, "Kestrel.pdf (p.1)", term, lock, hits)


PDF, PNG = ("Kestrel.pdf", "page 1"), ("Kestrel.png", "Image")
check("nothing kept: it has to be drawn", get(PDF, "KMB") is None)
VC.keep(cache, PDF, (pic, [], at["KMB"], ""), "KMB")
check("the same term: as it was drawn, nothing looked up", get(PDF, "KMB") == (pic, [], at["KMB"], "") and not asked)
check("another term on the page: its own boxes, on the same picture", get(PDF, "KGS") == (pic, [], at["KGS"], "") and asked == [("KGS", 100)], asked)
check("a term with no typed place there: the picture is read", get(PDF, "KXQ") is None)
lines = [((0, 0, 9, 9), "KXQ", 0.9)]
VC.keep(cache, PDF, (pic, lines, [], ""), "KXQ")
check("... once: the readings serve the next such term", get(PDF, "KZZ") == (pic, lines, [], ""))
lock.acquire()
check("a page being read is not waited for", get(PDF, "KGS") is None); lock.release()
VC.keep(cache, PNG, (pic, lines, [], ""), "KXQ"); asked.clear()
check("a picture file: the readings serve every term", get(PNG, "KGS") == (pic, lines, [], "") and not asked)
for i in range(60):
    VC.keep(cache, ("x", i), (pic, [], [], ""), "")
check("the oldest go", len(cache) == VC.MOST and PDF not in cache)
print(f"VIEWCACHE 43510 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
