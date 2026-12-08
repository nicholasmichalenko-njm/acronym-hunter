"""WF1 (4.167.1; acronyms direction, Walk 1, item 12): a program document revved twice within one minute kept one
name for both revs, so the second rev's file was never copied and the library recorded it against the first rev's
file, with no message. docintake.free_name gives each differing file its own name. Without windows; fictional text."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import docintake as DI
import docversions as DV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


d = tempfile.mkdtemp()
dest = os.path.join(d, "Kestrel Fleet Manual.docx")
open(dest, "w").write("rev 0")
names = []
for k in (1, 2, 3):
    src = os.path.join(d, f"src{k}.txt"); open(src, "w").write(f"rev {k}")
    got = DI.free_name(dest, DV.sha256(src))
    if not os.path.exists(got):
        open(got, "w").write(f"rev {k}")
    names.append(got)
check("three revs in the same minute get three names", len(set(names)) == 3 and dest not in names, names)
check("... each holding its own rev", [open(n).read() for n in names] == ["rev 1", "rev 2", "rev 3"])
src = os.path.join(d, "again.txt"); open(src, "w").write("rev 2")
check("the same file again takes the name that already holds it", DI.free_name(dest, DV.sha256(src)) == names[1])
print(f"{sum(checks)}/{len(checks)} passed")
print(f"TEST DOCINTAKE SAMEMIN {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
