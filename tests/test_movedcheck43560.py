"""4.356.0 (open item D49): the check of the watched folders runs beside the add. A file the app moved to its own folder
while the check ran was called missing until the next check, 3 minutes later. What a check calls missing is looked at once
more against the documents as they are now."""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import docversions as DV, watch as WA

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


tmp = tempfile.mkdtemp()
data = os.path.join(tmp, "data"); docs = os.path.join(data, "documents"); os.makedirs(docs)
a, b = os.path.join(tmp, "Our Documents"), os.path.join(tmp, "01_Proposal"); os.makedirs(a); os.makedirs(b)
S = [{"x": "The Offeror shall.", "l": "1", "s": "", "t": ""}]
lib = DV.Library(docs).load()
ids = []
for n in ("one.txt", "two.txt", "three.txt"):
    p = os.path.join(a, n); open(p, "w").write(n)
    d, v = lib.add(p, S, doc_name=n, dtype="Draft"); ids.append(d["id"])
lib.save()
old = DV.Library(docs).load()
found = {"new": [], "changed": [], "auto": [], "moved": [],
         "missing": [(old.doc(i), old.doc(i)["versions"][-1], os.path.join(a, n)) for i, n in zip(ids, ("one.txt", "two.txt", "three.txt"))]}
shutil.move(os.path.join(a, "one.txt"), os.path.join(b, "one.txt"))              # the app moved it, and wrote where
now = DV.Library(docs).load(); v = now.doc(ids[0])["versions"][-1]
for k in ("path", "source"):
    if v.get(k):
        v[k] = os.path.join(b, "one.txt")
now.save(); now = DV.Library(docs).load()
check("the document is at its new place", os.path.isfile(now.path_of(now.doc(ids[0])["versions"][-1]) or ""), v)
os.remove(os.path.join(a, "two.txt"))                                             # really gone
got = WA.still_missing(found, now)
check("a file the app moved is not missing; one really gone is; one that is there is not",
      [d["id"] for d, _v, _p in got["missing"]] == [ids[1]], [d["name"] for d, _v, _p in got["missing"]])
now.doc(ids[1])["withdrawn"] = True
check("a document marked withdrawn since is not asked about", not WA.still_missing(got, now)["missing"])
check("no result stays no result", WA.still_missing(None, now) is None)
src = open(os.path.join(os.path.dirname(WA.__file__), "skqt", "mainwin.py"), encoding="utf-8").read()
check("the window looks once more before it says so", "still_missing(" in src)
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
