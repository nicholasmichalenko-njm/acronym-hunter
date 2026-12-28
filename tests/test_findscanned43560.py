"""4.356.0 (E24): Documents > Find finds the words of a scanned document. Its kept text is one line of the page at a time,
so a phrase that runs over a line's end was missed, and a poor reading hid words Shred shows. Fictional (Kestrel)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import docversions as DV  # noqa: E402

got = []


def check(what, ok, seen=""):
    got.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f": {seen!r}"))


def lib_of(*lines):
    lib = DV.Library(tempfile.mkdtemp())
    p = os.path.join(tempfile.mkdtemp(), "J-8.pdf"); open(p, "w").write("x")
    d, _v = lib.add(p, [{"x": t} for t in lines], doc_name="Security (scanned)")
    return lib, d


lib, d = lib_of("4. The Contractor shall report any incident to the Contracting", "Officer within 24 hours.", "5. All personnel train.")
r = lib.search("Contracting Officer")
check("A phrase over a line's end is found", len(r) == 1 and "Contracting Officer within" in r[0][1][0][1], r)
check("Words two sentences apart are not", lib.search("personnel hours") == [], lib.search("personnel hours"))
lib, d = lib_of("4. Tne Contrctor sna11 rep0rt", "0ffrcer w1thin")
check("A poor reading alone finds nothing", lib.search("Contracting Officer") == [])
r = lib.search("Contracting Officer", more={"J-8.pdf": ["The Contractor shall report any incident to the Contracting Officer within 24 hours."]})
check("... the words Shred shows are found", len(r) == 1 and "Contracting Officer" in r[0][1][0][1], r)
p2 = os.path.join(tempfile.mkdtemp(), "J-8.PDF"); open(p2, "w").write("y")
d2, _v = lib.add(p2, [{"x": "0ther sc4n"}], doc_name="Another volume's J-8")
shown = {"J-8.pdf": ["The Contracting Officer decides."], "J-9.pdf": ["The Contracting Officer decides."]}
r = lib.search("Contracting Officer", more=shown)
check("Two documents with one file name: neither is given words that may be the other's", r == [], r)
check("... also when only one of them is listed", lib.search("Contracting Officer", docs=[d], more=shown) == [])
print("test_findscanned43560:", "OK" if all(got) else "FAILED", f"({sum(got)}/{len(got)})")
sys.exit(0 if all(got) else 1)
