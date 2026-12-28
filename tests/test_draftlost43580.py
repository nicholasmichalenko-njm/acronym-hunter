"""4.358.0 (ID-1): which edits a new draft lost, found by working out which earlier draft it was made from
(draftlost.py; W18 of the workflow study). Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import draftlost as DL
from incoming43580 import D1, draft, ref, swap

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
_n = [0]


def rd(lines):
    _n[0] += 1
    return DL.read(draft(os.path.join(tmp, f"d{_n[0]}.docx"), lines))


def lost(*drafts, open_=()):
    return DL.lost([rd(x) for x in drafts], open_)


def kinds(got):
    return [(e["kind"], e["state"]) for e in got["edits"]]


D2 = swap(D1, ("four satellites", "six satellites"), ("eight hours", "four hours"),
          ("Two operators staff", "Three operators staff"))
D3 = swap(D1, ("ninety days", "one hundred twenty days"))        # another person's file, made from Draft 1

g = lost(D1, D2, D3)
check("W18: the draft it was made from is Draft 1, not the one before", g["made_from"] == 0, g)
check("... the three edits of Draft 2 are lost", kinds(g) == [("changed", "lost")] * 3 and all(e["draft"] == 1 for e in g["edits"]), g["edits"])
e = g["edits"][0]
check("... each with its words before and after, and its section", "six satellites" in e["new"] and "four satellites" in e["old"]
      and e["section"] == "2 Technical Approach" and g["edits"][1]["section"] == "2.1 Operations", g["edits"][:2])
check("... Draft 3's own edit is not said", not any("days" in x["new"] for x in g["edits"]))

check("a clean next draft says nothing", lost(D1, D2, swap(D2, ("ninety days", "sixty days")))["edits"] == [])
check("one earlier draft: nothing is said", lost(D1, D3)["edits"] == [] and lost(D1)["edits"] == [])
check("the same file text again says nothing", lost(D1, D2, D2)["edits"] == [])

moved = [x for x in D2 if not x.startswith("Spare")] + ["Spare parts are kept on site for ninety days."]
check("a moved paragraph is not an edit", lost(D1, moved, D3)["edits"] == [] or all("Spare" not in x["new"] + x["old"] for x in lost(D1, moved, D3)["edits"]),
      lost(D1, moved, D3)["edits"])

both = swap(D1, ("four satellites", "eight satellites"), ("ninety days", "one hundred days"))
g = lost(D1, D2, both)
c = [x for x in g["edits"] if x["state"] == "both"]
check("a sentence both changed is said as both", len(c) == 1 and "six" in c[0]["new"] and "eight" in c[0]["now"], g["edits"])
check("... the others are lost", len(g["edits"]) == 3)

kept = swap(D1, ("four satellites at once", "six satellites at any one time"), ("ninety days", "one hundred days"))
g = lost(D1, D2, kept)
check("an edit already in the new draft, beside another change to its sentence, is not lost",
      not any("satellites" in x["new"] for x in g["edits"]) and len(g["edits"]) == 2, g["edits"])

shuffled = swap(D1, ("Spare parts are kept on site for ninety days.", "Tools are stored in the locked cabinet near the gate."),
                ("The plan is reviewed", "Spare parts are kept on site for ninety days. The plan is reviewed"))
g = lost(D1, shuffled, swap(D1, ("eight hours", "ten hours")))
check("a sentence moved while a new one took its place: only the new one is said", kinds(g) == [("added", "maybe")] and "Tools" in g["edits"][0]["new"], g["edits"])

add = swap(D1, ("The team keeps a log of every pass.", "The team keeps a log of every pass. The log is kept for two years."))
g = lost(D1, add, D3)
check("a sentence only added, then missing: maybe cut on purpose", kinds(g) == [("added", "maybe")], g["edits"])
g = lost(D1, swap(add, ("eight hours", "four hours")), D3)
check("... but lost with the rest when other edits were lost too", kinds(g) == [("added", "lost"), ("changed", "lost")], g["edits"])

cut = swap(D1, (" Each pass is planned a day ahead.", ""), ("eight hours", "four hours"))
g = lost(D1, cut, D3)
check("a sentence cut before and back again is lost", ("cut", "lost") in kinds(g) and "planned" in [x for x in g["edits"] if x["kind"] == "cut"][0]["old"], g["edits"])

tab = swap(D1, ("|Receiver|12", "|Receiver|24"))
g = lost(D1, tab, D3)
check("a number in a table cell is an edit", kinds(g) == [("changed", "lost")] and g["edits"][0]["new"] == "24" and g["edits"][0]["old"] == "12", g["edits"])

P = "<w:p>" + '<w:r><w:t xml:space="preserve">The layout is in Figure </w:t></w:r>%s<w:r><w:t xml:space="preserve"> and is kept current.</w:t></w:r></w:p>'
F1, F2 = D1 + [P % ref("2-1")], D1 + [P % ref("2-2")]
check("a renumbered cross-reference is not an edit", lost(F1, F2, swap(F1, ("ninety days", "ten days")))["edits"] == [])
quote = swap(D1, ("The antenna controller has a backup.", "The antenna controller has a \u201cwarm\u201d backup."))
quote2 = swap(D1, ("The antenna controller has a backup.", "The antenna controller has a \"warm\" backup."), ("ninety days", "ten days"))
check("curly and straight quotes are the same words", lost(D1, quote, quote2)["edits"] == [])

D4 = swap(D3, ("every quarter", "every month"))
g = lost(D1, D2, D3, D4)
check("edits lost before, and settled or never open, are not said again", g["made_from"] == 2 and g["edits"] == [], g)
g = lost(D1, D2, D3, D4, open_=(2,))
check("... still open: they are said for the next draft too", len(g["edits"]) == 3 and g["edits"][0]["draft"] == 1, g)
g = lost(D1, D2, D3, swap(D2, ("every quarter", "every month")))
check("made from Draft 2: Draft 3's edit is the lost one", g["made_from"] == 1 and [x["draft"] for x in g["edits"]] == [2] and "twenty" in g["edits"][0]["new"], g)
a, b = lost(D1, D2, D3)["edits"], lost(D1, D2, D3, D4, open_=(2,))["edits"]
check("an edit keeps its key from draft to draft", [x["key"] for x in a] == [x["key"] for x in b] and len({x["key"] for x in a}) == 3)

big = ["# 1 Volume"]
for i in range(700):
    if i % 20 == 0:
        big.append(f"## 1.{i // 20 + 1} Part {i // 20 + 1}")
    big.append(f"Requirement {i} is met by unit {i * 7 % 131} of the ground segment. It is checked in test {i * 3} by the crew. "
               f"The result for item {i} is filed with report {i * 11 % 977}.")
b2 = [x.replace("by the crew", "by the night crew") if i % 40 == 3 else x for i, x in enumerate(big)]
b3 = [x.replace("ground segment", "space segment") if i % 50 == 7 else x for i, x in enumerate(big)]
R = [rd(x) for x in (big, b2, b3)]
t = time.perf_counter()
g = DL.lost(R)
s = time.perf_counter() - t
check(f"2,100 sentences compared quickly ({s:.2f} s)", s < 4 and len(g["edits"]) == sum(i % 40 == 3 and "crew" in x for i, x in enumerate(big)), (s, len(g["edits"])))

# two drafts with much new text of their own: every new sentence is looked for among the other draft's new ones
import random
R = random.Random(7)
word = ["".join(R.choice("aeiostrnlmdpc") for _ in range(R.randint(3, 9))) for _ in range(2000)]
new = lambda n: [" ".join(R.choice(word) for _ in range(16)).capitalize() + "." for _ in range(n)]
first, one, two = new(100), new(250), new(250)
one[40] = "The night crew checks the antenna controller before each pass."
two[90] = "The night crew checks the antenna controller after each pass."
R = [rd(["# 1 Volume"] + x) for x in (first, first + one, first + two)]
t = time.perf_counter()
g = DL.lost(R)
s = time.perf_counter() - t
both = [(e["new"], e["now"]) for e in g["edits"] if e["state"] == DL.BOTH]
check(f"250 new sentences on each side compared quickly ({s:.2f} s)", s < 4 and len(g["edits"]) == 250 and both == [(one[40], two[90])], (s, len(g["edits"]), both))

print(f"DRAFT LOST {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
