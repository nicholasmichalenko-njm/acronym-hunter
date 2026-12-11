"""4.176.0: the build PC runs Python 3.11, which cannot reuse the outer quote inside an f-string (f'{d['k']}') and
cannot hold a backslash or a comment inside its braces; Python 3.12 and later can, so a cloud run passed code the PC
could not even import (373 tests failed there on one line of skqt/design.py). Every program file is checked here with
the tokenizer, on a Python new enough to tell (3.12 or later; on 3.11 itself the file would not import at all)."""
import io, os, sys, tokenize
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def faults(src):
    """[(line, why)] for what Python 3.11 cannot read inside an f-string."""
    out, stack = [], []                                   # stack: the quote of each f-string we are inside
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        name = tokenize.tok_name[tok.type]
        if name == "FSTRING_START":
            q = tok.string.lstrip("rRfFbBuU")
            if stack and q[0] == stack[-1][0]:
                out.append((tok.start[0], "an f-string inside an f-string with the same quote"))
            stack.append(q)
        elif name == "FSTRING_END":
            stack and stack.pop()
        elif stack and name == "STRING":
            q = tok.string.lstrip("rRbBuU")
            if q[0] == stack[-1][0] and len(stack[-1]) == 1:
                out.append((tok.start[0], "the outer quote used again inside the braces"))
            if "\\" in tok.string:
                out.append((tok.start[0], "a backslash inside the braces"))
        elif stack and name == "COMMENT":
            out.append((tok.start[0], "a comment inside the braces"))
    return out


if sys.version_info < (3, 12):
    print("SKIP: this Python reads f-strings the old way, so every file that imports is already fine")
else:
    check("the check sees a reused quote", faults("x = f'{d['k']}'\n") and not faults("x = f'{d[\"k\"]}'\n"))
    check("... and a nested f-string with the same quote", bool(faults('x = f"{f"{a}"}"\n')) and not faults("x = f\"{f'{a}'}\"\n"))
    bad, n = {}, 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "venv", "build", "dist", "__pycache__", "_local_sandbox", "node_modules")]
        for f in files:
            if f.endswith(".py"):
                p = os.path.join(base, f); n += 1
                try:
                    got = faults(open(p, encoding="utf-8").read())
                except (tokenize.TokenError, SyntaxError, UnicodeDecodeError) as e:
                    got = [(0, type(e).__name__)]
                if got:
                    bad[os.path.relpath(p, ROOT)] = got[:3]
    check(f"every Python file reads on the build PC's Python 3.11 ({n} files)", n > 300 and not bad, bad)
print(f"PY311 FSTRINGS {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
