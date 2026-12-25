"""4.353.1 (D53) No press hands its tick (False) to something that takes it for an answer. D.button sees to its own
(design._no_tick); this reads every place that ties a button's clicked or a menu entry's triggered by hand. Standard library
only."""
import ast, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWN = {("navrail.py", "w.go"), ("teampage.py", "self.host.rail_go"), ("stagesplan.py", "self.picked.emit")}  # frames whose own clicked hands nothing


def optional_first(args, bound):
    """The name of the first thing it takes when that is optional, else ""."""
    a = (args.posonlyargs + args.args)[1 if bound else 0:]
    if not a or len(args.defaults) < len(a) or a[0].arg.startswith("_"):
        return ""
    first = args.defaults[len(args.defaults) - len(a)]
    return "" if isinstance(first, ast.Constant) and first.value is False else a[0].arg     # c=False: the tick is what it wants


def bad(src, name):
    out = []

    def walk(node, cls):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "connect" and n.args \
                    and isinstance(n.func.value, ast.Attribute) and n.func.value.attr in ("clicked", "triggered"):
                fn, got = n.args[0], ""
                if isinstance(fn, ast.Lambda):
                    got = optional_first(fn.args, False)
                    if isinstance(fn.body, ast.Call) and (name, ast.unparse(fn.body.func)) in OWN:
                        got = ""
                elif isinstance(fn, ast.Attribute) and ast.unparse(fn.value) == "self" and fn.attr in cls:
                    got = optional_first(cls[fn.attr].args, True)
                elif isinstance(fn, ast.Name) and fn.id in funcs:
                    got = optional_first(funcs[fn.id].args, False)
                if got:
                    out.append(f"{name}:{n.lineno} hands the tick to {got}")
            walk(n, {d.name: d for d in n.body if isinstance(d, ast.FunctionDef)} if isinstance(n, ast.ClassDef) else cls)
    tree = ast.parse(src)
    methods = {id(d) for c in ast.walk(tree) if isinstance(c, ast.ClassDef) for d in c.body}
    funcs = {d.name: d for d in ast.walk(tree) if isinstance(d, ast.FunctionDef) and id(d) not in methods}
    walk(tree, {})
    return out


checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


old = "class A:\n def __init__(self):\n  self.b.clicked.connect(self.pick)\n def pick(self, run=True): pass\n"
check("the fault is seen when a method is tied by hand", len(bad(old, "x.py")) == 1)
check("... and in a loop's lambda", len(bad("b.clicked.connect(lambda k=k: go(k))", "x.py")) == 1)
check("... and what is right is left alone", not bad("b.clicked.connect(lambda _=False, k=k: go(k))\nb.clicked.connect(lambda c=False: on(c))\nb.clicked.connect(lambda: go())", "x.py"))
found = []
for base in (ROOT, os.path.join(ROOT, "skqt")):
    for f in sorted(os.listdir(base)):
        if f.endswith(".py"):
            with open(os.path.join(base, f), encoding="utf-8-sig") as h:
                found += bad(h.read(), f)
check("no button or menu entry in the app hands its tick to an optional answer", not found, found)
print(f"BUTTONTICK43531 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
