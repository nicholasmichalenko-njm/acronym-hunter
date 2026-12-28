"""4.359.0 (RL-C, open item 275): a reviewer's words found in our draft by their own letters and the words beside them. A
comment made on an earlier draft is placed by its words; one whose words are gone is said to be gone. Fictional (Kestrel)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import reviewplace as PL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


T = ["1.2 Technical Approach", "Two operators cover each shift, and a flight director is on call at all times.",
     "Data is kept at all times in the ground segment.", "", "Our world-class engineers deliver on time. The report is one page.",
     "Monthly", "Quarterly"]
F = PL.Finder(T)


def quote(n, words, text=None):
    """A comment's words with what stands beside them, as reviewread gives them."""
    t = text or T
    full = "\n".join(t); at = sum(len(x) + 1 for x in t[:n]) + t[n].index(words)
    return {"words": words, "before": full[max(0, at - 90):at], "after": full[at + len(words):at + len(words) + 90], "rel": at / len(full)}


def words(spans):
    return [T[n][s:e] for n, s, e in spans or []]


one, two = F.place(quote(1, "at all times")), F.place(quote(2, "at all times"))
check("the same words twice are told apart by the words beside them", (one[0][0], two[0][0]) == (1, 2) and words(one) == ["at all times"], (one, two))
q = quote(1, "on call"); q["before"] = q["before"].replace("Two operators cover", "Three people cover")
check("... and still found when the words further off changed", words(F.place(q)) == ["on call"])
check("curly and straight quotes, case and line breaks do not matter", words(F.place({"words": "OUR world\u2011class\nengineers", "before": "", "after": "", "rel": 0}))
      == ["Our world-class engineers"])
check("words that are gone are not found", F.place({"words": "flight-proven bus", "before": "Our approach uses a ", "after": " and a team", "rel": 0}) is None)
check("a short word somewhere else is not taken for it", F.place({"words": "each", "before": "spare parts are held for ", "after": " of the launch sites", "rel": .9}) is None)
check("... nor is part of a longer word", F.place({"words": "all", "before": "\n", "after": "\n", "rel": .9}) is None)
full = "\n".join(T); i = full.index("on time. The"); j = full.index("Monthly") + 7
got = F.place({"words": full[i:j], "before": full[i - 40:i], "after": full[j:j + 40], "rel": .8})
check("words over two paragraphs are a place in each", words(got) == ["on time. The report is one page.", "Monthly"], got)
q = quote(1, ", and"); q["words"] = ","; q["after"] = " and" + q["after"]
check("a comma is found by the words beside it", F.place(q) == [(1, 30, 31)], F.place(q))


def gap(n, at, text=None):
    t = text or T
    full = "\n".join(t); x = sum(len(y) + 1 for y in t[:n]) + at
    return {"words": "", "before": full[max(0, x - 90):x], "after": full[x:x + 90], "rel": x / len(full)}


for n, at, name in ((1, 16, "in the middle"), (4, 0, "at a paragraph's start"), (4, len(T[4]), "at its end"), (1, 30, "before a comma"), (1, 31, "after a comma")):
    check(f"a place between words {name}", F.place(gap(n, at)) == [(n, at, at)], F.place(gap(n, at)))
check("a place whose words are gone is not found", F.place({"words": "", "before": "The bus is flight proven", "after": " and small", "rel": 0}) is None)
OLD = [T[0], "A new first paragraph that is only here.", *T[1:4], T[4].replace("deliver on time", "have delivered on time"), *T[5:]]
check("a copy of an earlier draft is placed by its words", words(F.place(quote(5, "world-class", OLD))) == ["world-class"])
check("a table's one-word cells too", words(F.place(quote(6, "Monthly", OLD))) == ["Monthly"])
pic = PL.Finder(["The bus \ufffc is shown here.", "Next"])
check("a picture is found by the words beside it", pic.place({"words": "\ufffc", "before": "The bus ", "after": " is shown here.\nNext", "rel": 0}) == [(0, 8, 9)])
check("an empty draft finds nothing", PL.Finder([]).place(quote(1, "on call")) is None)
check("how alike: a copy of the draft", PL.alike(T, OLD) > .5, PL.alike(T, OLD))
check("... another document", PL.alike(T, ["The contractor shall keep records of each delivery for six years.", "Invoices are due monthly."]) < .1)
print("TEST_REVIEWPLACE43590", "OK" if all(checks) else "FAILED", f"({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
