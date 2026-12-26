"""Buttons that hand their own False to a method with an optional first argument.

    python tools/pressure/slotcheck.py

Qt's clicked says False with every press. Connected bare to `def export(self, path=None)`, path becomes False and the
fallback for None never runs: Matrix > Export to Excel... stopped this way in 4.353.0. This reads the pages and lists every
such pair; a person decides which matter (a method that only asks `if x:` is safe). Development only."""
import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAKERS = ("button", "primary", "tool", "link_button", "secondary")       # helpers that connect clicked themselves


def pairs(folder):
    files = sorted(f for f in os.listdir(folder) if f.endswith(".py"))
    trees = {}
    for f in files:
        with open(os.path.join(folder, f), encoding="utf-8") as fh:
            trees[f] = ast.parse(fh.read())
    takes = {}
    for f, tree in trees.items():
        for c in ast.walk(tree):
            for m in c.body if isinstance(c, ast.ClassDef) else ():
                if isinstance(m, ast.FunctionDef):
                    names = [a.arg for a in m.args.args][1:]
                    if names and len(m.args.defaults) >= len(names):
                        takes[f, m.name] = names[0]
    for f, tree in trees.items():
        for c in ast.walk(tree):
            if not isinstance(c, ast.Call):
                continue
            fn = c.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            wired = name == "connect" and isinstance(fn.value, ast.Attribute) and fn.value.attr in ("clicked", "triggered")
            if not wired and name not in MAKERS:
                continue
            for x in c.args + [k.value for k in c.keywords]:
                if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id == "self" and (f, x.attr) in takes:
                    yield f, c.lineno, x.attr, takes[f, x.attr]


def main():
    got = list(pairs(os.path.join(ROOT, "skqt")))
    for f, line, method, arg in got:
        print("skqt/%s:%d  %s(%s) is handed False" % (f, line, method, arg))
    print("%d to look at" % len(got))
    return 0


if __name__ == "__main__":
    sys.exit(main())
