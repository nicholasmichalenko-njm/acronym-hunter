"""4.187.12 no key letters on buttons. His words, 2026-12-15 00:55Z: "I notice that none of the keyboard commands that are
in the titles for the commands or for the buttons appear to work. Remove the key commands from that and probably elsewhere
in the app right now. I don't need those in the titles of the buttons or anything."
So no text in the program ends in two spaces and a key ("Add to effort list  Enter", "Keep part  K", "Fit width  Ctrl+0"),
and none is made that way from parts (f"{name}  {key}"). Menu entries that name a key in brackets ("Symbols...
(Ctrl+Shift+Space)") are gone too. Hover text that says how to use the mouse (Ctrl+click) stays."""
import ast, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repofiles

SKIP_DIRS = {"tests", "tools", "prototypes", "training_kit_src", "training_kit_doctr_src", "venv", "build", "dist", ".git",
             "_local_sandbox", "test_samples", "__pycache__", "vendor", "logs", "internal_builds", "kit_build", "training_kit"}
KEY = r"(Enter|Esc|Del|Space|Tab|F\d{1,2}|[A-Z0-9]|(Ctrl|Shift|Alt)\+\S+)"
ENDS = re.compile(r"(\S|^)  " + KEY + r"$")             # "Keep part  K", or "  Enter" added to a name
BRACKET = re.compile(r"\.\.\. \((Ctrl|Shift|Alt)\+[^)]*\)$")   # "Symbols... (Ctrl+Shift+Space)"

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def bad_in(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            if ENDS.search(n.value) or BRACKET.search(n.value):
                out.append((n.lineno, n.value[-40:]))
        elif isinstance(n, ast.JoinedStr) and len(n.values) >= 2:
            last, before = n.values[-1], n.values[-2]
            if (isinstance(last, ast.FormattedValue) and isinstance(before, ast.Constant) and isinstance(before.value, str)
                    and before.value.endswith("  ") and re.search(r"\[.key.\]|keyseq|get\('key'|^key_?$|^k$|^w\[2\]$", ast.unparse(last.value))):
                out.append((n.lineno, "f-string ending '  {key}'"))
    return out


bad, n_files = [], 0
for rel, p in repofiles.py_files(ROOT, SKIP_DIRS):
    n_files += 1
    for line, text in bad_in(ast.parse(open(p, encoding="utf-8").read(), rel)):
        bad.append(f"{rel}:{line} {text!r}")
check(f"the program's own code was read ({n_files} files)", n_files > 150, n_files)
check("no button or menu text ends in a key (his words, 2026-12-15)", not bad, f"{len(bad)}: " + "; ".join(bad[:12]))
check("the check finds one when there is one", bad_in(ast.parse('x = "Keep part  K"; y = f"{a}  {k}"; z = "Fit  Ctrl+0"')) != []
      and len(bad_in(ast.parse('x = "Keep part  K"; y = f"{a}  {k}"; z = "Fit  Ctrl+0"'))) == 3
      and not bad_in(ast.parse('x = "Keep part"; y = "Ctrl+click adds one"; z = f"{a} of {b}"')))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
