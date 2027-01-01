"""4.382.0 (NC-1, open item 313; "People's names" on claude/stationkeeper-technical-editing-direction.md): the names check's rules.
His cards of 2027-01-01: "Names already in the effort", "Misspellings and uneven full names", "Both, like other edits".
Every person in these tests is made up."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import app_gui as A  # noqa: F401
import namecheck as N, techedit as T
from names_cases import CASES, PEOPLE, RES

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def paras(ts):
    return [t if isinstance(t, dict) else {"i": i, "text": t, "style": "", "heading": False, "table": False, "outline": None} for i, t in enumerate(ts)]


def run(ps, people=(), keep=()):
    return N.places(paras(ps), [{"name": n, "from": f} for n, f in people], keep)


def short(got):
    return [(x["para"], x["hit"], " / ".join(x["choices"]) if x["choices"] else x["fix"]) for x in got]


for what, people, keep, ps, want in CASES:
    got = run(ps, people, keep)
    check(what, short(got) == want, short(got))
    check("... each place holds its own words", all(ps[x["para"]][x["start"]:x["end"]] == x["hit"] for x in got))

# ------------------------------------------------------------------ why
g = run(["Bob Tanner leads."], PEOPLE)
check("says which list has it", g[0]["why"] == "Robert Tanner is on Resumes.", g[0]["why"])
g = run(["John Smith leads. John Smith signs.", "Jon Smith checks."])
check("says how often each is written", g[0]["why"] == "Written John Smith 2 times, Jon Smith once.", g[0]["why"])
g = run(["Robert Tanner leads. Bob Tanner signs."], [("Robert Tanner", RES), ("Bob Tanner", "the Response Team")])
check("says each form and where it is from", g[0]["why"] == "The effort's lists write this name more than one way: Robert Tanner (Resumes), Bob Tanner (the Response Team).", g[0]["why"])
g = run(["Bob Tanner leads."], [("Robert Tanner", RES), ("Robert Tanner", "the Author List")])
check("a name on two lists names both", g[0]["why"] == "Robert Tanner is on Resumes and the Author List.", g[0]["why"])

# ------------------------------------------------------------------ what is not read
check("hidden words are left alone", not run([{"i": 0, "text": "Robert Taner leads", "style": "", "hide": [(0, 12)]}], PEOPLE))
check("a table of contents is left alone", not run([{"i": 0, "text": "Robert Taner", "style": "TOC2"}], PEOPLE))
check("the customer's own words are left alone", not run([{"i": 0, "text": "Robert Taner", "style": "SKCustomerText"}], PEOPLE)
      and not run([{"i": 0, "text": "Robert Taner", "style": "Quote"}], PEOPLE))
check("a line break ends a name", not run([{"i": 0, "text": "Robert TanerPriya Raghunathan", "style": "", "gaps": [6, 12]}], [("Priya Raghunathan", RES)]))
check("a line on a list that is no name is never a right spelling", N.person("Resume_Tanner_v2.docx") is None and N.person("Chief Engineer, 12 years") is None
      and N.person("Tanner") is None)
check("... and its words still do no harm", not run(["Senior Enginer leads"], [("Senior Engineer", RES)]) )

# ------------------------------------------------------------------ how fast
long = paras([f"The Kestrel Ground Team at Site {i} keeps Night Watch Office records, and Robert Tanner signs them for Ms. Voss." for i in range(6000)])
t0 = time.time(); N.places(long, [{"name": n, "from": f} for n, f in PEOPLE]); dt = time.time() - t0
check("a volume of several hundred pages is read in a few seconds", dt < 8, dt); print(f"     6,000 paragraphs in {dt:.1f} s")
T.word_list()
print(f"{sum(checks)}/{len(checks)} checks passed"); sys.exit(0 if all(checks) else 1)
