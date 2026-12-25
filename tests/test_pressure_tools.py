"""The pressure test's own tools load, and refuse the folders they must never touch (tools/pressure)."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "pressure"))
import drive
import hands
import run
import slotcheck

fails = 0


def ok(name, cond):
    global fails
    fails += not cond
    print(("PASS " if cond else "FAIL ") + name)


S = run.load()
ok("every scenario script loads", len(S) >= 45)
ok("every scenario has a title and a session", all(s["title"] and s["sessions"] for s in S.values()))

with tempfile.TemporaryDirectory() as d:
    def refused(fn):
        try:
            fn()
        except SystemExit:
            return True
        except Exception as e:                   # another refusal the tools make in words
            return "REFUSED" in str(e)
        return False
    ok("the real data folder is refused as results", refused(lambda: run.own_folder(os.path.join(d, "Stationkeeper Real Data"), d)))
    ok("the real data folder is refused as test files", refused(lambda: run.own_folder(os.path.join(d, "out"), os.path.join(d, "Stationkeeper Real Data"))))
    other = os.path.join(d, "someone")
    os.makedirs(other)
    open(os.path.join(other, "a.docx"), "w").close()
    ok("a folder with other files in it is refused", refused(lambda: run.own_folder(other, d)))
    ok("a folder with other files is refused as the app's data", refused(lambda: drive.make_data(other)))
    ok("and stays unmarked", os.listdir(other) == ["a.docx"])
    mine = run.own_folder(os.path.join(d, "mine"), d)
    ok("its own folder is taken again", run.own_folder(mine, d) == mine)
    ok("test files inside the results folder are refused", refused(lambda: run.own_folder(mine, os.path.join(mine, "S01", "files"))))
    pages = os.path.join(d, "pages")
    os.makedirs(pages)
    with open(os.path.join(pages, "a.py"), "w") as f:
        f.write("class A:\n    def go(self):\n        b.clicked.connect(self.out)\n        b.clicked.connect(self.safe)\n"
                "    def out(self, path=None):\n        pass\n    def safe(self):\n        pass\n")
    ok("a button wired to an optional argument is found", [x[2] for x in slotcheck.pairs(pages)] == ["out"])



def bad(line):
    try:
        hands.parse(line)
    except (ValueError, SyntaxError):
        return True
    return False


ok("a step by hand is read as a name and plain values", hands.parse("click('Documents', part=True)") == ("click", ["Documents"], {"part": True}))
ok("anything but a step is refused", all(bad(x) for x in ("ui.save()", "click.__self__", "__import__('os')", "click(open('x'))", "print(1)")))

print("test_pressure_tools: %s" % ("FAILED" if fails else "OK"))
sys.exit(1 if fails else 0)
