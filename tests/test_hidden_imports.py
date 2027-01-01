"""4.1.0: every module the code reaches only through __import__("...") is in Stationkeeper.spec's hidden imports, so the
built program has it (4.1.0's first PC build stopped at the self test: skqt.qadrawer was left out of the bundle)."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


STD = {"os", "re", "io", "sys", "json", "time", "datetime", "app_gui"}
files = [os.path.join(ROOT, f) for f in os.listdir(ROOT) if f.endswith(".py")]
files += [os.path.join(ROOT, "skqt", f) for f in os.listdir(os.path.join(ROOT, "skqt")) if f.endswith(".py")]
text = {f: open(f, encoding="utf-8").read() for f in files}
dyn = set()
for t in text.values():
    dyn |= set(re.findall(r'__import__\("([A-Za-z_][\w.]*)"', t))
spec = open(os.path.join(ROOT, "Stationkeeper.spec"), encoding="utf-8").read()


def static(m):
    last = m.rsplit(".", 1)[-1]
    pat = re.compile(rf"(from \. import [\w, ]*\b{last}\b|from \.{last} import|import {re.escape(m)}\b|from {re.escape(m)} import|"
                     rf"^\s*import [\w, ]*\b{last}\b|^\s*from {last} import)", re.M)
    return any(pat.search(t) for t in text.values())


missing = sorted(m for m in dyn - STD if f"'{m}'" not in spec and not static(m))
check("every module reached only through __import__ is a hidden import of the build", not missing, missing)
# 4.382.0 (D120): two modules that were gone long ago were still named, so each build printed an error for them
named = set(re.findall(r"'((?:skqt|prodengine)(?:\.\w+)+)'", spec))
gone = sorted(m for m in named if not any(os.path.exists(os.path.join(ROOT, *m.split(".")) + x) for x in (".py", os.sep + "__init__.py")))
check("the build names no module of ours that is gone", len(named) > 100 and not gone, gone)
# 4.331.0: a notebook.py of ours was left out of the build, which leaves out Jupyter's package of that name, and PyInstaller
# runs its own step for any module so named: such a module needs another name
m = re.search(r"^    excludes=(.*?)^    noarchive=", spec, re.S | re.M)
left_out = set(re.findall(r"'([\w.]+)'", re.sub(r"#.*", "", m[1]))) if m else set()
ours = {os.path.relpath(f, ROOT)[:-3].replace(os.sep, ".") for f in files}
clash = sorted(left_out & ours - {"tess_train", "trainerkit"})          # left out on purpose: only the training build has them
check("nothing the build leaves out has the name of one of our own modules", len(left_out) > 20 and not clash, clash or sorted(left_out))
try:
    import _pyinstaller_hooks_contrib as HK                             # on the build PC
    hooks = {h[5:-3] for h in os.listdir(os.path.join(os.path.dirname(HK.__file__), "stdhooks")) if h.startswith("hook-")}
except ImportError:
    hooks = {"notebook"}
clash = sorted(hooks & ours)
check("none of our modules has a name PyInstaller has a step of its own for", not clash, clash)
# 4.347.0: fieldneeds wrote its Word file with python-docx, which the build leaves out: every test passed from source, and Add to
# Quick Parts stopped in the built program
tops = {m for m in left_out if "." not in m} - ours - {"PySide6", "shiboken6"}      # Qt: left out of the editions with no window of ours
used = sorted({f"{os.path.relpath(f, ROOT)}: {m}" for f, t in text.items()
               for m in re.findall(r"^[ \t]*(?:import|from)[ \t]+(\w+)", t, re.M) if m in tops})
check("no program file imports a package the build leaves out", not used, used)
print(f"HIDDEN IMPORTS {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
