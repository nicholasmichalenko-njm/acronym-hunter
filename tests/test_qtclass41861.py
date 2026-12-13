"""4.186.1: no Qt class is made inside a function in the program. Such a class (from QThread, QObject, a widget...) is
a new Qt class each time the function runs, freed later by Python's collector on whatever thread runs it. The page copy
job of skqt/findtext.py was made this way, and its lambdas drew the preview on the job's own thread. Looked at for the
Acronym Finder test crashes (open items D31); it is not their cause. Static check over every program file git keeps,
tests excepted; then the copy job is one class and its callbacks are slots of an object on the window's thread."""
import ast, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


def qt_names(tree):
    """The names a file imports from PySide6 (the Qt classes a class could derive from)."""
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("PySide6"):
            out |= {a.asname or a.name for a in n.names}
    return out


def nested_qt_classes(path):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    qt = qt_names(tree)
    bad = []

    def walk(node, in_func):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, ast.ClassDef) and in_func:
                bases = [ast.unparse(b) for b in ch.bases]
                if any(b.split(".")[0] in qt or b.startswith(("Q", "PySide6")) or "QtCore" in b or "QtWidgets" in b
                       for b in bases):
                    bad.append(f"{os.path.relpath(path, ROOT)}:{ch.lineno} class {ch.name}({', '.join(bases)})")
            walk(ch, in_func or isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)))
    walk(tree, False)
    return bad


files = subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True).stdout.split()
files = [f for f in files if not f.startswith(("tests/", "tests\\"))]
check("the program's files are found", len(files) > 300, len(files))
bad = [b for f in files for b in nested_qt_classes(os.path.join(ROOT, f))]
check("no Qt class is made inside a function", not bad, "\n".join(bad))
src = "from PySide6.QtCore import QThread\n\ndef f():\n    class Job(QThread):\n        pass\n    return Job()\n"
tree = ast.parse(src)
seen = []


def walk(node, in_func):
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, ast.ClassDef) and in_func:
            seen.append(ch.name)
        walk(ch, in_func or isinstance(ch, ast.FunctionDef))


walk(tree, False)
check("... (a made-up example is caught)", seen == ["Job"] and "QThread" in qt_names(tree), seen)

from PySide6.QtCore import QObject, QThread                       # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget               # noqa: E402
import time                                                        # noqa: E402
import threading                                                   # noqa: E402
app = QApplication.instance() or QApplication([])
from skqt import findtext as FT                                    # noqa: E402
import office_pdf as OP, wordpages as WPG                          # noqa: E402
check("the page copy job is one class, made once", isinstance(FT._CopyJob, type) and issubclass(FT._CopyJob, QThread))
MAIN = threading.get_ident()
drawn = []
FT._again = lambda fv: drawn.append(threading.get_ident())
OP.available = lambda *a, **k: True
WPG.make_copies = lambda paths, folder, *a, **k: time.sleep(0.1)
WPG.page_label = lambda *a, **k: WPG.NOT_YET


class FV(QWidget):
    term, find_k = "KZQ", 0

    def __init__(self):
        super().__init__()
        from PySide6.QtWidgets import QLabel
        self.where = QLabel("Place 1 of 1")

    def copies(self):
        return HERE


fv = FV()
kinds = set()
for i in range(3):
    FT.page_line(fv, os.path.join(HERE, f"kestrel_{i}.docx"), f"kestrel_{i}.docx (para 1)")
    kinds |= {type(t) for t in FT._ALIVE}
check("three copies asked: three jobs of the one class", kinds == {FT._CopyJob} and len(FT._ALIVE) == 3, (kinds, len(FT._ALIVE)))
t0 = time.time()
while (FT._ALIVE or len(drawn) < 3) and time.time() - t0 < 10:
    app.processEvents(); time.sleep(0.02)
check("each finished job redraws the preview once", len(drawn) == 3, drawn)
check("... on the window's thread, not the job's", drawn and all(t == MAIN for t in drawn), drawn)
check("finished jobs are let go", not FT._ALIVE, FT._ALIVE)
ok = all(checks)
print(f"TEST QT CLASS 41861 {'PASS' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
