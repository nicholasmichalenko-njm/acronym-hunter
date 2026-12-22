"""4.298.0 (BD-A, open item 235): a Copy Review answer is known by its words, not its place: a paragraph added above, or a
new draft, keeps it; the same words in several places are told apart by the paragraph above; when that is not certain the
finding comes back To decide. Fictional content."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import app_gui as A  # noqa: F401
import techanswers as TA
import techedit as T

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def review(*texts):
    paras = [{"i": i, "text": t, "style": "", "heading": False, "table": False, "outline": None, "list": False}
             for i, t in enumerate(texts)]
    found = T.review((paras, {"tracked": 0, "comments": 0, "hidden": 0}), "full", {}, {})
    return TA.place(found, paras)


def find(found, rule, n=0):
    return [f for f in found if f["rule"] == rule][n]


def answer(f, st="Skipped"):
    return TA.answer(f, st)


ONE = "The the team staffs the site."
a = review("Kestrel flies.", ONE)
ans = [answer(find(a, "doubled"))]
b = review("A new opening line.", "Kestrel flies.", ONE)
check("a paragraph added above keeps the answer", TA.match(ans, b).get(find(b, "doubled")["key"], {}).get("st") == "Skipped")
c = review("Kestrel flies.", "The the team staffs the site at night.")
check("a reworded sentence comes back", not TA.match(ans, c))
d = review(ONE, "Kestrel flies.", ONE)
got = TA.match(ans, d)
check("the same words twice now: only the one under the same paragraph keeps it", list(got) == [find(d, "doubled", 1)["key"]], got)

t = review("Mass", "TBD", "Power", "TBD", "Length", "TBD")
ans = [answer(find(t, "placeholders", 1))]                 # the one under Power
u = review("Mass", "TBD", "Power", "TBD", "Length", "TBD")
check("one of three: only that one", list(TA.match(ans, u)) == [find(u, "placeholders", 1)["key"]])
u = review("Power", "TBD", "Length", "TBD")
check("... still that one when the first is gone", list(TA.match(ans, u)) == [find(u, "placeholders", 0)["key"]])
u = review("Mass", "TBD", "Length", "TBD")
check("... and none when it is gone: the others are never hidden", not TA.match(ans, u))
u = review("Mass", "TBD")
check("... nor when a single other one is left", not TA.match(ans, u))

ans = [answer(find(review("Mass", "TBD"), "placeholders"))]
check("a few words alone (a table cell) need the paragraph above, even once", not TA.match(ans, review("Power", "TBD"))
      and TA.match(ans, review("Kestrel flies.", "Mass", "TBD")))

two = "Dana wrote the web site and Lee read the website; the website holds."
v = review(two, "Our web site is new. Our web site is old.")
check("two finds in one paragraph are told apart", len({(f["sig"], f["near"], f["n"]) for f in v if f["rule"] == "variants"})
      == sum(1 for f in v if f["rule"] == "variants"))

la = [answer(find(a, "doubled"), "Skipped"), answer(find(a, "doubled"), "Accepted")]
check("the later answer wins", TA.match(la, a)[find(a, "doubled")["key"]]["st"] == "Accepted")


def left(n):
    paras = [{"i": 0, "text": "Kestrel flies.", "style": "", "heading": False, "table": False, "outline": None, "list": False}]
    return TA.place(T.review((paras, {"tracked": 0, "comments": n, "hidden": 0}), "full", {}, {}), paras)


ans = [answer(find(left(3), "file_left"))]
check("comments left in the file: the same count stays skipped, another count comes back",
      TA.match(ans, left(3)) and not TA.match(ans, left(5)))

fig = {"key": "fig_spelling|Figure 1|Telemtry", "rule": "fig_spelling", "hit": "Telemtry", "sentence": "Telemtry in", "para": 4,
       "start": 0, "end": 0, "section": "Figure 1", "why": "", "data": b"picture one"}
ans = [answer(TA.place([dict(fig)], [])[0])]
moved = TA.place([dict(fig, key="fig_spelling|Figure 2|Telemtry", section="Figure 2", para=9)], [])
other = TA.place([dict(fig, data=b"picture two")], [])
check("a figure's word is known by its picture, not its number", TA.match(ans, moved) and not TA.match(ans, other))

print(f"TECH ANSWERS {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
