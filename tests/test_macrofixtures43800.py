"""4.380.0 (open item B29): the macros and the app refuse the same cells, with the same words. The macros' SKW_Allowed is the twin
of bookguard.py, and the macros' tests in Word read two texts the app's code wrote (tools/macro_fixtures.py). This one fails
when the app's answer changes, so the macros are never left behind. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
os.environ["AH_TEST"] = "1"
import macro_fixtures as MF

checks = []
SAY = "change SKW_Allowed.bas in the macros too, then run tools/macro_fixtures.py"


def check(name, ok, info=""):
    checks.append(bool(ok)); print("ok  " if ok else "FAIL", name, "" if ok else info)


def kept(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read().splitlines()


def differ(a, b):
    return f"{SAY}: {sorted(set(a) ^ set(b))[:4]}"


now, was = MF.allowed().splitlines(), kept("macro_allowed_values.txt")
check("what each column accepts is what the macros were given", now == was and len(now) > 100, differ(now, was))
now, was = MF.wrong_cells(os.path.join(tempfile.mkdtemp(), "w.xlsx")), kept("macro_wrong_cells.txt")
check("the cells that cannot be used, in the same words", now == was and len(now) > 30, differ(now, was))
SAY = "change SKW_TeNames.bas in the macros too, then run tools/macro_fixtures.py"
now, was = MF.names_lists().splitlines(), kept("macro_names_lists.txt")                                       # 4.382.0 (NC-1, NC-2)
check("the names check's word lists are the macros' too", now == was and len(now) > 5, differ(now, was))
now, was = MF.names_cases().splitlines(), kept("macro_names_cases.txt")
check("the same made-up paragraphs, places and reasons for both", now == was and sum(x.startswith("PLACE") for x in now) > 30, differ(now, was))
check("a tab of one's own, a column of one's own and a row with no name are never in it",
      not any(w in x for x in now for w in ("Kestrel notes", "My own column", "row 5")))
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
