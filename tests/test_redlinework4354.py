"""4.354.0 (RL-A): the redlines of one document as they are made: add, edit, take off, undo, saved in the workbook each
time, found again after the copy is made again, exported and known to be out of date."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
import openpyxl
import redlinesbook as RB
import redlinework as RK
import workspace as W
from _redlinekit import docx, p, r, ins, dele

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
ws = W.Workspace(os.path.join(d, "app data"), "Kestrel")
F = os.path.join(d, "Redlines"); os.makedirs(F)
BODY = [p("3.1 Reports", style="Heading1"), p("Deliver the report within five (5) calendar days of month end."), p("Keep all source code in the Government repository."),
        p("Before ", '<w:r><w:drawing/></w:r>', " after")]
base = docx(os.path.join(F, "SOW - redline copy - 2026-12-27.docx"), "".join(BODY))
KEEP = RK.Keeper(os.path.join(d, "Kestrel Effort Redlines.xlsx"), "Kestrel", ws, "Avery Cole")


def work(b=base, name="SOW"):
    return RK.Work(KEEP, name, b, F, source="SOW.pdf")


K = work()
T = [b["text"] for b in K.doc.blocks]
at = lambda n, s: (n, T[n].index(s), T[n].index(s) + len(s))   # noqa: E731
m, = K.add("Replace", [at(1, "five (5) calendar ")], new="ten (10) business")
check("a selection's edge spaces are left out of it", m["words"] == "five (5) calendar" and K.after(1) == "Deliver the report within ten (10) business days of month end.", K.after(1))
s, = K.add("Strike", [at(2, "all")])
check("a struck word takes one space with it", s["words"] == "all " and K.after(2) == "Keep source code in the Government repository.", s)
i, = K.add("Insert", [(2, T[2].index(" the Gov"), T[2].index(" the Gov"))], new="escrow and")
check("added words get the space they need", K.after(2) == "Keep source code in escrow and the Government repository.", K.after(2))
c, = K.add("Comment", [at(2, "Government repository")], note="Which one?")
rows = RB.read(KEEP.path)
check("each is a row at once", [(x["Mark"], x["Document"], x["Version"], x["Place"], x["Came from"], x["State"], x["Made by"]) for x in rows] ==
      [("Replace", "SOW", 1, "3.1 Reports", "Marked on the page", "Answered", "Avery Cole"), ("Strike",) + ("SOW", 1, "3.1 Reports", "Marked on the page", "Answered", "Avery Cole"),
       ("Insert",) + ("SOW", 1, "3.1 Reports", "Marked on the page", "Answered", "Avery Cole"), ("Comment",) + ("SOW", 1, "3.1 Reports", "Marked on the page", "Needs an Answer", "Avery Cole")], rows)
check("a comment's words go in What was asked", (rows[3]["What was asked"], rows[3]["Our words"], rows[3]["Customer's words"]) == ("Which one?", "", "Government repository"), rows[3])
for spans, kind, why in (([at(1, "calendar days")], "Strike", "already"), ([(3, 5, 9)], "Strike", "picture"), ([(1, 3, 3)], "Strike", "")):
    try:
        got = K.add(kind, spans); said = "" if not got else "made"
    except ValueError as e:
        said = str(e)
    check(f"refused, in words ({why or 'nothing selected'})", why in said and said != "made", said)
check("a picture takes a comment", K.add("Comment", [(3, 7, 8)], note="Show the site")[0]["words"] == "\ufffc" and RB.read(KEEP.path)[-1]["Customer's words"] == "(a picture)")
check("in page order whatever order they were made in", [x["kind"] for x in K.marks] == ["Replace", "Strike", "Insert", "Comment", "Comment"], K.marks)

g = K.add("Strike", [(1, T[1].index("month"), len(T[1])), (2, 0, 4)])
check("a selection over two paragraphs is one in each", len(g) == 2 and g[0]["group"] == g[1]["group"] != "", g)
K.remove(g[1]["id"])
check("and they come off together", len(K.marks) == 5 and len(RB.read(KEEP.path)) == 5)
K.undo()
check("Undo brings both back", len(K.marks) == 7 and len(RB.read(KEEP.path)) == 7, len(K.marks))
K.undo()
check("Undo again takes off what was added", len(K.marks) == 5)
K.edit(m["id"], "twelve (12) business")
check("an edit is saved", K.after(1).startswith("Deliver the report within twelve") and RB.read(KEEP.path)[0]["Our words"] == "twelve (12) business")
K.undo()
check("and undone", "ten (10)" in K.after(1))
check("the page opened again has the same redlines", [(x["kind"], x["para"], x["s"], x["e"], x["words"], x["new"], x["note"]) for x in work().marks] ==
      [(x["kind"], x["para"], x["s"], x["e"], x["words"], x["new"], x["note"]) for x in K.marks])

# edited in Excel meanwhile
wb = openpyxl.load_workbook(KEEP.path); wsx = wb["Redlines"]; wsx["I2"] = "ninety (90)"; wsx["K2"] = "Rowan Hale"; wb.save(KEEP.path)
check("a change typed in Excel shows on the page", K.refresh() and "ninety (90)" in K.after(1), K.after(1))
K.edit(m["id"], "ten (10) business")
check("and who answers is kept", RB.read(KEEP.path)[0]["Who answers"] == "Rowan Hale")

# exports
check("nothing exported yet", K.stale() is None)
res = K.export("plain")
check("the copy to send, dated, in the effort's Redlines folder", os.path.dirname(res["path"]) == F and res["path"].endswith(f"SOW - redlined - {RB.now()[:10]}.docx") and
      not res["differences"] and (res["made"], res["left_out"]) == (3, 2), res)
check("up to date after it", K.stale() is False)
res2 = K.export("plain")
check("the next one is a file of its own", res2["path"] != res["path"] and os.path.isfile(res["path"]))
K.add("Strike", [at(1, "of month end")])
check("a redline made since is known", K.stale() is True and work().stale() is True)
t = K.export("tracked")
check("the tracked copy carries the comments", (t["made"], t["comments"]) == (4, 2) and K.stale() is True, t)
rw = K.exceptions()
check("the exceptions table, from the redlines", [(x["Kind"], x["Original text"], x["Our text"]) for x in rw][:2] == [("Replaced", "five (5) calendar", "ten (10) business"), ("Deleted", " of month end", "")]
      and rw[0]["Number"] == "3.1" and rw[-1]["Comment"] == "Show the site", rw)

# the copy made again: places move
base2 = docx(os.path.join(F, "SOW - redline copy - 2026-12-27 (2).docx"), p("A new first line.") + "".join(BODY[:1] + BODY[2:]))
K2 = work(base2)
check("after the copy is made again, a redline follows its words", [(x["kind"], x["para"]) for x in K2.marks] == [("Strike", 2), ("Insert", 2), ("Comment", 2), ("Comment", 3)], K2.marks)
check("one whose words are gone is listed, not guessed", [x["Customer's words"] for x in K2.unplaced] == ["five (5) calendar", " of month end"], K2.unplaced)
res = K2.export("plain")
check("and the export says so", len(res["not_placed"]) == 2, res)

# redlines the file came with
back = docx(os.path.join(F, "back.docx"), p("Deliver in ", dele("five"), ins(r("ten"), n=3), " days."))
B = work(back, "Q and A")
check("redlines found in the file are rows of their own", [(x["Came from"], x["Made by"], x["Our words"]) for x in RB.read(KEEP.path) if x["Document"] == "Q and A"] ==
      [("Found in Word", "Avery Cole", "ten")], RB.read(KEEP.path)[-1])
B.remove(B.marks[0]["id"])
check("one taken off does not come back", work(back, "Q and A").marks == [])

# the workbook open in Excel
real = W.replace_retry


def held(src, dst, *a, **k):
    if dst.endswith(".xlsx"):
        raise PermissionError(13, "in use", dst)
    return real(src, dst, *a, **k)


W.replace_retry = held
n = len(RB.read(KEEP.path))
x, = B.add("Strike", [(0, 0, 7)])
check("open in Excel: the redline is made and waits", KEEP.waiting == 1 and len(B.marks) == 1 and len(RB.read(KEEP.path)) == n, KEEP.waiting)
KEEP2 = RK.Keeper(KEEP.path, "Kestrel", ws, "Avery Cole")
check("it is still there after the app closes", len(RK.Work(KEEP2, "Q and A", back, F, source="q.docx").marks) == 1 and KEEP2.waiting == 1)
W.replace_retry = real
check("and is saved when the workbook is free", KEEP2.flush() and KEEP2.waiting == 0 and len(RB.read(KEEP.path)) == n + 1)

# Excel
wb = openpyxl.Workbook(); s1 = wb.active; s1.title = "Items"
for v in (["Item", "Days"], ["Status report", 30], ["Late - fee", "=B2*2"]):
    s1.append(v)
xl = os.path.join(d, "list.xlsx"); wb.save(xl)
X = RK.Work(KEEP2, "Item list", xl, F, source="list.xlsx")
X.add("Replace", [(("Items", "B2"), 0, 1)], new="45")
X.add("Strike", [(("Items", "A3"), 5, 10)])
check("a number is marked whole", [(x["cell"], x["words"]) for x in X.marks] == [("B2", "30"), ("A3", " - fee")] or [(x["cell"], x["words"]) for x in X.marks] == [("B2", "30"), ("A3", "- fee")], X.marks)
check("its place is the sheet and the cell", [x["Place"] for x in RB.read(KEEP.path) if x["Document"] == "Item list"] == ["Items, B2", "Items, A3"])
try:
    X.add("Insert", [(("Items", "B2"), 0, 0)], new="x"); said = ""
except ValueError as e:
    said = str(e)
check("a number takes no Insert, and says what it takes", "Replace" in said, said)
res = X.export("plain")
check("exported to Excel, with the formulas it upsets", res["path"].endswith(".xlsx") and [e["cell"] for e in res["errors"]] == ["B3"] and not res["differences"], res)
check("opened again, the same", [(x["cell"], x["words"], x["new"]) for x in RK.Work(KEEP2, "Item list", xl, F, source="list.xlsx").marks] == [(x["cell"], x["words"], x["new"]) for x in X.marks])

# ---- a workbook that cannot be read or is not ours: the redline waits, and is not lost
bad = os.path.join(d, "Bad Effort Redlines.xlsx")
with open(bad, "wb") as f:
    f.write(b"not a workbook")
ws3 = W.Workspace(os.path.join(d, "app data 3"), "Bad"); KEEP3 = RK.Keeper(bad, "Bad", ws3, "Avery Cole")
B3 = RK.Work(KEEP3, "SOW", docx(os.path.join(F, "third.docx"), "".join(BODY)), F, source="SOW.pdf")
try:
    B3.add("Strike", [at(2, "all")]); said = None
except OSError as e:
    said = str(e)
check("a damaged workbook is said as one that cannot be written", said and "could not be read" in said, said)
check("... the redline is on the page and waits", len(B3.marks) == 1 and RK.Keeper(bad, "Bad", ws3, "Avery Cole").waiting == 1, KEEP3.waiting)
os.remove(bad)
check("... and is saved once it can be", KEEP3.flush() and len(RB.read(bad)) == 1)

ok = all(checks)
print(f"REDLINEWORK4354 {'OK' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
