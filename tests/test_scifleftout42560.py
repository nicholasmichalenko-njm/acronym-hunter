"""4.256.0 (SR3 of claude/stationkeeper-scif-ready-direction.md, open item 118; open item 206, the small batch): the SCIF
build leaves out the code that only logs, keeps training data or makes notes about the app (scifbuild.LEFT_OUT), and the
app runs without it. Checked here without a build: every name on the list is a module of the source; no module that
stays imports one of them when it is loaded (only inside a function, behind scifbuild.has); the spec leaves them out of
a SCIF build only; the build's SCIF check fails when the built program can still find one; the self test reports it."""
import ast, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import scifbuild as SB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def path_of(mod):
    return os.path.join(ROOT, *mod.split(".")) + ".py"


check("the list names the logging, notes and training modules", set(SB.LEFT_OUT) >= {"issuelog", "walknotes", "skqt.notethis",
      "diagwatch", "trainpack", "trainerlink", "skqt.trainingwin"}, SB.LEFT_OUT)
check("every name on the list is a module of the source", all(os.path.isfile(path_of(m)) for m in SB.LEFT_OUT),
      [m for m in SB.LEFT_OUT if not os.path.isfile(path_of(m))])
check("the safe start and the core stay (supportfile, diag, secure are not left out)",
      not {"supportfile", "diag", "secure", "skqt.pointat", "corrections", "efftrain"} & set(SB.LEFT_OUT))


def names(node, mod):
    """The modules an import statement in module mod reaches."""
    pkg = mod.rsplit(".", 1)[0] if "." in mod else ""
    if isinstance(node, ast.Import):
        return [a.name for a in node.names]
    base = node.module or ""
    if node.level:
        base = ".".join(x for x in (pkg, base) if x)
    return [base] + [f"{base}.{a.name}" for a in node.names]


def top_imports(tree):
    """Import statements run when the module loads (not inside a function or class body's methods)."""
    out = []
    stack = list(tree.body)
    while stack:
        n = stack.pop()
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            out.append(n)
        elif isinstance(n, (ast.If, ast.Try, ast.With, ast.ClassDef)):
            for f in ("body", "orelse", "finalbody", "handlers"):
                for x in getattr(n, f, []) or []:
                    stack.extend(x.body if isinstance(x, ast.ExceptHandler) else [x])
    return out


bad = []
for d in (ROOT, os.path.join(ROOT, "skqt")):
    for f in os.listdir(d):
        if not f.endswith(".py"):
            continue
        mod = ("skqt." if d.endswith("skqt") else "") + f[:-3]
        if mod in SB.LEFT_OUT or mod in ("skqt_training",):
            continue
        tree = ast.parse(open(os.path.join(d, f), encoding="utf-8").read())
        for n in top_imports(tree):
            hit = [x for x in names(n, mod) if x in SB.LEFT_OUT]
            if hit:
                bad.append((mod, hit))
check("no module that stays imports a left-out one when it loads", not bad, bad)

spec = open(os.path.join(ROOT, "Stationkeeper.spec"), encoding="utf-8").read()
check("the spec reads the list and leaves it out of the SCIF build only", "scifbuild" in spec and "_scif_out" in spec
      and re.search(r"if\s+_SCIF", spec), "")
ps = open(os.path.join(ROOT, "build.ps1"), encoding="utf-8").read()
check("the build's SCIF check fails when the built program still finds one", "left out: all" in ps and "SCIF CHECK FAILED" in ps)
main = open(os.path.join(ROOT, "skqt_main.py"), encoding="utf-8").read()
check("the self test reports what the SCIF build left out", "SB.report()" in main or "scifbuild" in main)

r = SB.report()
check("in the source every module is still there, so the report names them all as found",
      r.startswith("left out: FAILED, still found: ") and all(m in r for m in SB.LEFT_OUT), r)
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
