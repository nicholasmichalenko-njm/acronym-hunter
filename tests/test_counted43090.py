"""4.309.0 (FA-1, the page audit's fix 11): a count says "1 effort" and "4 open tasks", never "effort(s)": counted.s gives
the ending, and no words the app shows or writes hold "(s)" after a word, but for the names saved workbooks already
carry (a column's name is a format: it changes only with a new number in formats.py)."""
import ast, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


import counted as C
check("one takes no ending; none, many and a number typed as text take their own", [C.s(n) for n in (1, 0, 2, "1", "3", 1.0)] == ["", "s", "s", "", "s", ""])
check("another ending can be asked for", (C.s(1, "es"), C.s(2, "es"), C.s(1, "ies", "y"), C.s(2, "ies", "y")) == ("", "es", "y", "ies"))

# the names of columns in workbooks already saved, and words about one or several people
KEPT = {"Author(s)", "author(s)", "Field code(s)"}
found = []
files = subprocess.check_output(["git", "ls-files", "*.py"], cwd=ROOT, text=True).split()
for f in files:
    if f.startswith(("tests/", "tools/", "prototypes/", "docs/")):
        continue
    tree = ast.parse(open(os.path.join(ROOT, f), encoding="utf-8").read())
    said = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in said:
            got = [m for m in re.findall(r"(?:[A-Za-z][\w ]*?)?[A-Za-z]\((?:s|es|ies)\)", n.value) if not any(m.endswith(k) for k in KEPT)]
            if got:
                found.append(f"{f}:{n.lineno} {got}")
check("no words the app shows say (s)", not found, "\n" + "\n".join(found) + f"\n{len(found)}")
print(f"TEST COUNTED 4.309.0 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
