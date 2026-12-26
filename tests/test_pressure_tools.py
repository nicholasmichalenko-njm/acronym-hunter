"""The pressure test's own tools load, and refuse the folders they must never touch (tools/pressure)."""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "pressure"))
import describe
import drive
import monkey
import papers_made
import hands
import run
import slotcheck

fails = 0


def ok(name, cond):
    global fails
    fails += not cond
    print(("PASS " if cond else "FAIL ") + name)


S = run.load()
ok("every scenario script loads", len(S) >= 69)
ok("the workbook's words have every script and a step that must hold", len(describe.scenarios()) == len(S)
   and all(any(st["must"] for st in s["steps"]) for s in describe.scenarios()))
tree = describe.ast.parse("def a(r):\n    b(r)\ndef b(r):\n    r.check('x', 1)\ndef s(r):\n    a(r)\n    a(r)\n")
fns = {f.name: f for f in tree.body}
ok("a check inside a helper's helper is in the workbook, once", sum(isinstance(x, describe.ast.Call) and getattr(x.func, "attr", "") == "check"
                                                                   for x in describe._all(fns["s"], fns)) == 1)
ok("every scenario has a title and a session", all(s["title"] and s["sessions"] for s in S.values()))

one = {"crash": False, "late": False, "errors": [], "freezes": [], "killed": False}
ok("a session that wrote no end is not a pass", run.verdict({"checks": [], "sessions": [dict(one, end={})]}) == "stopped")
ok("a session ended on purpose is a pass", run.verdict({"checks": [], "sessions": [dict(one, end={}, killed=True)]}) == "pass")
ok("an app that closed by itself is not a pass", run.verdict({"checks": [], "sessions": [dict(one, end={"stopped": "closed by itself"})]}) == "stopped")


class Chooser:
    """A screen with one chooser on it."""
    def ask(self, fn):
        return None if fn == self._file_window else ["First", "Second"]

    def _file_window(self):
        return None

    def screen(self):
        return [("chooser", "Every type", True)]


picks = [monkey.choose(Chooser(), monkey.random.Random(n)) for n in range(60)]
ok("a random walk writes down the item it picks, for the replay", any(p[0] == "choose" and p[2] in ("First", "Second") for p in picks)
   and not any(p[:2] == ["click", "chooser"] for p in picks))

with tempfile.TemporaryDirectory() as d:
    w = papers_made.docx.Document()
    w.add_heading("One", 1)
    w.add_table(1, 1).cell(0, 0).text = "goes"
    w.add_heading("Two", 1)
    w.add_table(1, 1).cell(0, 0).text = "stays"
    w.save(os.path.join(d, "w.docx"))
    papers_made.without(os.path.join(d, "w.docx"), os.path.join(d, "x.docx"), "One")
    w = papers_made.docx.Document(os.path.join(d, "x.docx"))
    ok("a section taken out takes its tables too", [t.cell(0, 0).text for t in w.tables] == ["stays"] and [p.text for p in w.paragraphs] == ["Two"])
    os.remove(os.path.join(d, "w.docx"))
    os.remove(os.path.join(d, "x.docx"))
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
