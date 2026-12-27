"""4.354.0 (RL-B): a returned copy is read, compared and kept as the next version, an update or a replacement. Fictional."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
import openpyxl
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
import redlinesbook as RB, redlinesheet as RS, redlineversions as RV, redlinework as RK, workspace as W
from _redlinekit import docx, p, r, ins, dele

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
ws = W.Workspace(os.path.join(d, "app data"), "Kestrel")
F = os.path.join(d, "Redlines"); os.makedirs(F)
T = ["3.1 Reports", "Deliver the report within five (5) calendar days of month end.", "Keep all source code in the Government repository.",
     "Provide two operators on site.", "Notify the Government within one hour of any anomaly."]
base = docx(os.path.join(F, "SOW - redline copy.docx"), p(T[0], style="Heading1") + "".join(p(t) for t in T[1:]))
KEEP = RK.Keeper(os.path.join(d, "Kestrel Effort Redlines.xlsx"), "Kestrel", ws, "Avery Cole")


def work(n=None):
    return RK.Work(KEEP, "SOW", base, F, source="SOW.docx", version=n or RV.current(KEEP, "SOW"))


def back(name, body, comments=""):
    return docx(os.path.join(d, name), p(T[0], style="Heading1") + body, comments)


at = lambda n, s: (n, T[n].index(s), T[n].index(s) + len(s))   # noqa: E731
K = work()
K.add("Replace", [at(1, "five (5) calendar")], new="ten (10) business")
K.add("Strike", [at(3, "on site")])
K.add("Insert", [(4, len(T[4]) - 1, len(T[4]) - 1)], new="in writing")
rows = KEEP.rows()
rid = next(x[RB.ID] for x in rows if x[RB.MARK] == "Replace")
KEEP.change([{RB.ID: rid, RB.STATE: RB.AGREED, RB.AGREED_BY: "R. Diaz", RB.REASON: "Month end closes late"}])
sid = next(x[RB.ID] for x in rows if x[RB.MARK] == "Insert")
KEEP.change([{RB.ID: sid, RB.STATE: RB.AGREED, RB.NOTE: "Ask the lead"}]); K.refresh()
check("a document's redlines are Version 1", [(v["n"], v["how"], v["replaced"]) for v in RV.versions(KEEP, "SOW")] == [(1, "first", False)], RV.versions(KEEP, "SOW"))

out = K.export("tracked")["path"]
same = RV.read_back(K, out)
check("our own tracked copy, back as it went, is the same as Version 1", same["same"] == 1 and not same["edits"] and not same["lost"], same)

ret = back("SOW back.docx",
           p("Deliver the report within ", dele("five (5) calendar"), ins(r("ten (10) business")), " days of month end.")          # as it was
           + p("Keep all source code in the ", dele("Government", "B. Lin"), ins(r("escrow"), "B. Lin"), " repository.")            # new
           + p(T[3])                                                                                                               # ours taken off
           + p("Notify the Government within one hour of any anomaly", ins(r(" in writing and by phone")), "."))                   # changed
b = RV.read_back(K, ret)
check("it is not the same as any version kept", b["same"] is None and len(b["marks"]) == 3, b)
c = RV.compare(K.marks, b["marks"], K.order)
check("New, Changed, No longer there, Unchanged", sorted((x["what"], (x["b"] or x["a"])["kind"]) for x in c) ==
      [("Changed", "Insert"), ("New", "Replace"), ("No longer there", "Strike"), ("Unchanged", "Replace")], [(x["what"], (x["b"] or x["a"])["kind"]) for x in c])
check("nothing is kept until the question is answered", len(RV.versions(KEEP, "SOW")) == 1 and len(KEEP.rows()) == 3)
n = RV.take(K, ret, b, "update")
K2 = work()
check("an update is the next version, and the current one", n == 2 == K2.version and len(K2.marks) == 3, (n, K2.version))
v = RV.versions(KEEP, "SOW")
check("each version is there, with how it came, who brought it and a file", [(x["n"], x["how"], x["of"], x["replaced"]) for x in v] == [(1, "first", 0, False), (2, "update", 1, False)]
      and v[1]["by"] == "Avery Cole" and all(os.path.isfile(os.path.join(F, x["file"])) for x in v), v)
check("Version 1 opens as it was", [m["kind"] for m in work(1).marks] == ["Replace", "Strike", "Insert"])
got = {x[RB.MARK]: x for x in KEEP.rows() if x[RB.VERSION] == 2 and x[RB.OURS] != "escrow"}
check("an unchanged redline keeps its state and what was typed beside it", (got["Replace"][RB.STATE], got["Replace"][RB.AGREED_BY], got["Replace"][RB.REASON]) ==
      (RB.AGREED, "R. Diaz", "Month end closes late"), got["Replace"])
check("a changed one goes back to Answered and says why", got["Insert"][RB.STATE] == RB.ANSWERED and got["Insert"][RB.AGREED_BY] == "" and "Ask the lead" in got["Insert"][RB.NOTE]
      and "Changed in Version 2" in got["Insert"][RB.NOTE] and "in writing" in got["Insert"][RB.NOTE], got["Insert"])
check("the reviewer's name stays on theirs", next(m["author"] for m in K2.marks if m["new"] == "escrow") == "B. Lin")
check("the exports are of the current version, on the customer's own words", K2.after(2) == "Keep all source code in the escrow repository." and K2.text(2) == T[2])
K2.export("plain")
check("... and it is known to be up to date", RK.sent(KEEP)("SOW")["stale"] is False and RK.sent(KEEP)("SOW")["rows"] == 3, RK.sent(KEEP)("SOW"))

third = back("SOW third.docx", p("Deliver this report within five (5) calendar days of month end.") + p(T[2]) + p("Provide two operators ", dele("on site", "B. Lin"), ".") + p(T[4]))
b3 = RV.read_back(K2, third)
check("an edit made with Track Changes off is listed, never taken as the customer's words", [(e["was"], e["now"]) for e in b3["edits"]] ==
      [(T[1], "Deliver this report within five (5) calendar days of month end.")], b3["edits"])
n = RV.take(K2, third, b3, "replacement", of=2)
v = RV.versions(KEEP, "SOW")
check("a replacement takes the place of a version, which is kept, listed as replaced", n == 3 and [(x["n"], x["how"], x["of"], x["replaced"]) for x in v] ==
      [(1, "first", 0, False), (2, "update", 1, True), (3, "replacement", 2, False)], v)
check("... and still opens", len(work(2).marks) == 3 and work().version == 3)
check("... its rows are marked Replaced in the workbook", {str(x[RB.REPLACED]).upper() for x in KEEP.rows() if x[RB.VERSION] == 2} == {"TRUE"})
check("any two versions can be compared", {x["what"] for x in RV.compare(work(1).marks, work(3).marks, K.order)} == {"Unchanged", "No longer there"} or
      sorted(x["what"] for x in RV.compare(work(1).marks, work(3).marks, K.order)) == ["Changed", "No longer there", "No longer there"], RV.compare(work(1).marks, work(3).marks, K.order))
check("what it says of each", [RV.said(x) for x in v] == ["Version 1", "Version 2, Update to Version 1", "Version 3, Replaces Version 2"], [RV.said(x) for x in v])
check("a copy brought in again is said to be the version it is, a replaced one too", RV.read_back(work(), ret)["same"] == 2)

for name, body, why in (("Clean.docx", "".join(p(t) for t in T[1:]), "no tracked changes or comments"),
                        ("Other.docx", p("An unrelated memo.") + p("It has ", ins(r("other")), " words in it, and none of ours at all."), "does not look like")):
    try:
        RV.read_back(work(), back(name, body)); said = ""
    except ValueError as e:
        said = str(e)
    check(f"refused, in words: {why}", why in said, said)
try:
    RV.read_back(work(), K2.export("plain")["path"]); said = ""
except ValueError as e:
    said = str(e)
check("the copy to send has nothing to read back, and it says which to bring", "red text" in said and "tracked changes" in said, said)

# ---- a document whose first redlines come from Word
E0 = RK.Work(KEEP, "PWS", base, F, source="PWS.docx")
b = RV.read_back(E0, ret)
check("with no redline yet, the copy is Version 1 and nothing is asked", RV.take(E0, ret, b, "first") == 1 and len(RK.Work(KEEP, "PWS", base, F).marks) == 3
      and [(x["n"], x["how"]) for x in RV.versions(KEEP, "PWS")] == [(1, "first")], RV.versions(KEEP, "PWS"))

# ---- the workbook from another PC, with nothing remembered beside it
ws.set(RK.STATE, {})
check("the versions are known from the workbook alone", [(x["n"], x["replaced"]) for x in RV.versions(KEEP, "SOW")] == [(1, False), (2, True), (3, False)] and RV.current(KEEP, "SOW") == 3)

# ---- Excel
xl = os.path.join(d, "Prices.xlsx"); wb = openpyxl.Workbook(); s = wb.active; s.title = "Data"
s.append(["Item", "Due", "Hours"]); s.append(["Status report", "five (5) calendar days", 8]); s.append(["Source code", "At delivery", 12]); wb.save(xl)
X = RK.Work(KEEP, "Prices", xl, F, source="Prices.xlsx")
X.add("Replace", [(("Data", "B2"), 0, 17)], new="ten (10) business")
X.add("Replace", [(("Data", "C2"), 0, 1)], new="10")
X.add("Comment", [(("Data", "A3"), 0, 11)], note="Which code?")
o = X.export("plain")["path"]
b = RV.read_back(X, o)
check("our Excel copy, back as it went, is the same; a comment it can't hold is not counted", b["same"] == 1 and not b["edits"], b)
wb = openpyxl.load_workbook(o, rich_text=True); s = wb.active
red, cut = InlineFont(color="FFFF0000"), InlineFont(color="FFFF0000", strike=True)
s["B3"] = CellRichText("At ", TextBlock(cut, "delivery"), TextBlock(red, " final delivery")); s["A2"] = "Status reports"
o2 = os.path.join(d, "Prices back.xlsx"); wb.save(o2)
b = RV.read_back(X, o2)
c = RV.compare(X.marks, b["marks"], X.order)
check("a returned Excel copy is read from its red and struck words", sorted(x["what"] for x in c) == ["New", "Unchanged", "Unchanged", "Unchanged"], [(x["what"], x["b"] or x["a"]) for x in c])
check("... a cell typed over in black is listed", [(e["place"], e["was"], e["now"]) for e in b["edits"]] == [("Data, A2", "Status report", "Status reports")], b["edits"])
RV.take(X, o2, b, "update"); X2 = RK.Work(KEEP, "Prices", xl, F, source="Prices.xlsx", version=2)
check("... and is the next version, our comment with it", sorted(m["kind"] for m in X2.marks) == ["Comment", "Replace", "Replace", "Replace"] and X2.after(("Data", "B3")) == "At final delivery", X2.marks)

# ---- two of ours side by side read back as one
q = lambda k, s, e, new="": {"kind": k, "para": 0, "s": s, "e": e, "words": "x" * (e - s), "new": new, "note": ""}   # noqa: E731
check("a strike and an insert beside it are the replace Word makes of them", [x["what"] for x in RV.compare([q("Strike", 0, 3), q("Insert", 3, 3, "abc")], [q("Replace", 0, 3, "abc")])] == ["Unchanged"])

# ---- a reviewer changes our added words with Track Changes on (found in real Word, 2026-12-27)
N0 = docx(os.path.join(F, "nested - redline copy.docx"), "".join(p(x) for x in T))
NW = RK.Work(KEEP, "Nested", N0, F, source="Nested.docx")
NW.add("Replace", [(1, T[1].index("five"), T[1].index(" days"))], new="ten (10) business"); NW.add("Strike", [(2, T[2].index("all "), T[2].index("all ") + 4)])
nested = ins(r("ten (10)").replace("<w:t ", "<w:delText ").replace("</w:t>", "</w:delText>").join(('<w:del w:id="7" w:author="B. Lin" w:date="2026-12-09T09:00:00Z">', "</w:del>")))
first, last = T[1].split("five (5) calendar")
body = "".join(p(x) if n != 1 else p(first, dele("five (5) calendar"), nested, ins(r("twelve (12)"), "B. Lin"), ins(r(" business")), last) for n, x in enumerate(T))
body = body.replace(p(T[2]), p(T[2].split("all ")[0], dele("all "), T[2].split("all ")[1]))
b = RV.read_back(NW, docx(os.path.join(d, "nested back.docx"), body))
c = RV.compare(NW.marks, b["marks"], NW.order)
check("our words changed by a reviewer are one Changed redline, the rest the same", sorted(x["what"] for x in c) == ["Changed", "Unchanged"], [(x["what"], x["a"], x["b"]) for x in c])
RV.take(NW, os.path.join(d, "nested back.docx"), b, "update")
NW2 = RK.Work(KEEP, "Nested", N0, F, source="Nested.docx", version=2)
check("... and the new version reads as the reviewer left it", NW2.after(1) == T[1].replace("five (5) calendar", "twelve (12) business"), NW2.after(1))

# ---- the wrong file is told quickly
import random, time   # noqa: E402, E401
random.seed(4); W0 = ["".join(random.choice("abcdefghijklmnop") for _ in range(random.randint(2, 9))) for _ in range(900)]
long = lambda: [" ".join(random.choice(W0) for _ in range(30)) for _ in range(800)]   # noqa: E731
t0 = time.time(); pairs, edits = RV._lines(long()[:800], long()[:800]); took = time.time() - t0
check("800 paragraphs of another document are told apart in seconds", took < 12 and not pairs, (round(took, 1), len(pairs)))
pairs, edits = RV._lines(["Reports", "Send the plan by May 5."], ["Report", "Send the plan by May 6."])
check("... and a short line with a letter changed is still the same line", pairs == {0: 0, 1: 1}, pairs)

ok = all(checks)
print(f"REDLINEVERSIONS4354 {'OK' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
