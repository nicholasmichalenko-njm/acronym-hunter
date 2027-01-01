"""XR4 (4.254.0): cross-references compared with the earlier version of the same draft. Fictional Kestrel Draft 2 and
Draft 3 (tests/xreffix.py): New since Draft 2, Still there, Fixed since Draft 2 (fixed or taken out) and OK, matched by
sentence and target, never by place; skipped stays skipped; accepted but still a problem is said; the earlier version is
found on Documents."""
import datetime, json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SK_SANDBOX_TEMP", "temp_xrefchg")
import xrefchanges as C
import xrefreview as X
from tests import xreffix as F

ok = []
def check(name, cond, detail=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))

def state(f):
    return next(s for s, v in X.STATES.items() if v[0] == f["rule"])

d = tempfile.mkdtemp(prefix="xrefchg_")
p2, p3 = os.path.join(d, "Kestrel Volume II draft 2.docx"), os.path.join(d, "Kestrel Volume II draft 3.docx")
F.make(p2, earlier=True); F.make(p3)
old, cur = X.findings(p2), X.findings(p3)
cmp = C.compare(cur, old)
g = cmp["groups"]
for k in C.ORDER:
    got = [(state(f), f["hit"]) + ((cmp["how"][f["key"]],) if k == C.FIXED else ()) for f in g[k]]
    check(f"group {k}: {len(F.GROUPS[k])}", got == F.GROUPS[k], got)
check("every reference of this draft is in one group", sorted(cmp["of"][f["key"]] for f in cur if f["key"] in cmp["of"])
      and all(f["key"] in cmp["of"] for f in cur))
check("the summary says the counts", C.summary(cmp, "Draft 2") == "3 new, 4 still there, 2 fixed since Draft 2", C.summary(cmp, "Draft 2"))
check("headings name the earlier draft", C.heading(C.NEW, "Draft 2") == "New since Draft 2" and C.heading(C.FIXED, "Draft 2") == "Fixed since Draft 2")

# matched by sentence and target, not by place: Draft 2's Table 2-9 sits in another paragraph number
o = next(f for f in old if f["hit"] == "Table 2-9"); n = next(f for f in cur if f["hit"] == "Table 2-9")
moved = [dict(f, para=f["para"] + 5, key=f["key"] + "|moved") for f in cur]
cm = C.compare(moved, old)
check("a reference is matched though its place moved", [len(cm["groups"][k]) for k in C.ORDER] == [3, 4, 2, 2]
      and cm["of"][n["key"] + "|moved"] == C.STILL)
# a reworded sentence counts as new
cur2 = [dict(f, sentence=f["sentence"].replace("for the staffing", "for the crew plan")) if f["hit"] == "Table 2-9" else f for f in cur]
c2 = C.compare(cur2, old)
check("a reworded sentence counts as new", c2["of"][n["key"]] == C.NEW and any(f["hit"] == "Table 2-9" for f in c2["groups"][C.FIXED]))
# skipped on Draft 2 stays skipped; accepted on Draft 2 and still a problem is said
sk = next(f for f in old if f["hit"] == "Section 2.1"); ac = next(f for f in old if f["hit"] == "Figure 2-4")
c3 = C.compare(cur, old, skips={sk["key"]}, accepted={ac["key"]})
n_sk = next(f for f in cur if f["hit"] == "Section 2.1"); n_ac = next(f for f in cur if f["hit"] == "Figure 2-4")
check("skipped on the earlier draft stays skipped", c3["skipped"] == {n_sk["key"]}, c3["skipped"])
check("accepted on the earlier draft and still a problem is marked", c3["accepted_before"] == {n_ac["key"]}, c3["accepted_before"])
# the fix file's accepted keys
fx = os.path.join(d, "Stationkeeper Data")
X.write_fixes(fx, p2, p2.replace(".docx", " - edited.docx"), [ac])
check("accepted keys come from the earlier draft's entry in the fix file", C.accepted_keys(fx, p2) == {ac["key"]}
      and C.accepted_keys(fx, p3) == set() and C.accepted_keys(os.path.join(d, "none"), p2) == set())
# no earlier draft: nothing to compare
check("no earlier findings: every problem is new", not C.compare(cur, [])["groups"][C.STILL]
      and len(C.compare(cur, [])["groups"][C.NEW]) == 7)

# the earlier version on Documents
import docversions as DVS, workspace as W
class WS:
    def __init__(self, root): self.root = root
    def p(self, *a): return os.path.join(self.root, *a)
ws = WS(os.path.join(d, "Kestrel" + W.DATA_SUFFIX)); os.makedirs(ws.p("documents"))
lib = DVS.Library(ws.p("documents")).load()
dd, _v = lib.add(p2, [{"text": "a"}], doc_name="Technical Volume", category="ours", draft=True, when=f"{datetime.date.today().year}-12-18T09:00")
lib.add(p3, [{"text": "b"}], doc_id=dd["id"], draft=True)
e = C.earlier(ws, p3)
check("the earlier version is the one before on Documents", e is not None and DVS.same_path(e["path"], p2)
      and e["label"] == "Draft 1" and e["doc"] == "Technical Volume" and e["filed"] == "Dec 18", e)
check("the first version has no earlier one", C.earlier(ws, p2) is None)
check("a file not on Documents has none", C.earlier(ws, os.path.join(d, "other.docx")) is None and C.earlier(None, p3) is None)

print(f"XREF CHANGES {'PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
sys.exit(0 if all(ok) else 1)
