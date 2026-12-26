"""The scripts in words: each scenario's steps, what must be true after each, and the answer key that scores it.

    python tools/pressure/describe.py            a JSON list, for the scenario workbook

Read from the scripts themselves, so the workbook never says something the script does not do."""
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def words(n):
    """The plain words of an expression; what is filled in as it runs shows as (...)."""
    if isinstance(n, ast.Constant):
        return str(n.value)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        return words(n.left) + words(n.right)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod):
        return words(n.left).replace("%d", "(...)").replace("%s", "(...)")
    return "(...)"


def _all(node, here, seen=None):
    """Everything in this step, with what the script file's own helpers check when the step calls them, each helper once."""
    seen = set() if seen is None else seen
    for x in ast.walk(node):
        yield x
        fn = here.get(getattr(x.func, "id", "")) if isinstance(x, ast.Call) else None
        if fn is not None and fn.name != "says" and fn.name not in seen:
            seen.add(fn.name)
            yield from _all(fn, here, seen)


def scenarios():
    out = {}
    for f in sorted(os.listdir(os.path.join(HERE, "scripts"))):
        if not f.endswith(".py") or f.startswith("_"):
            continue
        with open(os.path.join(HERE, "scripts", f), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for fn in tree.body:
            deco = next((d for d in getattr(fn, "decorator_list", []) if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "scenario"), None)
            if deco is None:
                continue
            here = {x.name: x for x in tree.body if isinstance(x, ast.FunctionDef) and not x.decorator_list}
            sid, title = words(deco.args[0]), words(deco.args[1])
            s = out.setdefault(sid, {"id": sid, "title": title, "script": "tools/pressure/scripts/" + f, "sessions": 0, "steps": []})
            s["sessions"] += 1
            if s["sessions"] > 1:
                s["steps"].append({"do": "Close the app and open it again", "must": [], "keys": []})
            for w in ast.walk(fn):
                if not isinstance(w, ast.With):
                    continue
                c = w.items[0].context_expr
                if not (isinstance(c, ast.Call) and getattr(c.func, "attr", "") == "step"):
                    continue
                must, keys = [], []
                for x in _all(w, here):
                    if isinstance(x, ast.Call) and getattr(x.func, "id", "") == "says" and len(x.args) > 1:
                        must.append(words(x.args[1]))            # research.py's own short form
                    if isinstance(x, ast.Call) and getattr(x.func, "attr", "") in ("check", "same", "shows", "note") \
                            and getattr(x.func.value, "id", "") == "r":
                        kind, a = x.func.attr, x.args
                        said = words(a[1]) if kind == "shows" and len(a) > 1 else words(a[0])
                        must.append(("Read by a person: " if kind == "note" else "") + said)
                        k = {"check": 4, "same": 3}.get(kind)
                        if k and len(a) > k:
                            keys.append(words(a[k]))
                s["steps"].append({"do": words(c.args[0]), "must": must, "keys": sorted(set(keys))})
    return list(out.values())


if __name__ == "__main__":
    json.dump(scenarios(), sys.stdout, indent=1, ensure_ascii=False)
