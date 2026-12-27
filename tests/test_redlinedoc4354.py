"""4.354.0 (RL-A, open item 275): the Word file a redline is made on, read as its paragraphs, cells and pictures, and
its clean form: every tracked change in it undone and its comments taken off, those changes read as redlines first."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
import redlinedoc as RD
from _redlinekit import docx, p, r, ins, dele

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
box = ('<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><w:txbxContent>' + p("In a box") +
       '</w:txbxContent></w:drawing></mc:Choice><mc:Fallback><w:pict><w:txbxContent>' + p("In a box") +
       '</w:txbxContent></w:pict></mc:Fallback></mc:AlternateContent></w:r>')
tbl = ('<w:tbl><w:tr><w:tc>' + p("Item") + '</w:tc><w:tc>' + p("Days") + '</w:tc></w:tr><w:tr><w:tc>' + p("Report") +
       '</w:tc><w:tc>' + p("five (5)") + '</w:tc></w:tr></w:tbl>')
A = docx(os.path.join(d, "a.docx"), p("H.4 Deliverables", style="Heading1") + p("The Contractor ", "shall", " deliver.") +
         p(r("One"), "<w:r><w:tab/><w:t>two</w:t><w:br/><w:t>three</w:t></w:r>") + p("Before ", box, "after") + tbl)
D = RD.Doc(A)
b = D.blocks
check("paragraphs in order, the words of split runs joined", [x["text"] for x in b[:2]] == ["H.4 Deliverables", "The Contractor shall deliver."], [x["text"] for x in b])
check("a heading has its level", (b[0]["kind"], b[0]["level"]) == ("heading", 1), b[0])
check("a tab and a line break are one space each", b[2]["text"] == "One two three", b[2])
check("a text box is one object in its paragraph, and its words are a block of their own, once",
      b[3]["text"] == "Before " + RD.OBJ + "after" and [x["text"] for x in b].count("In a box") == 1, [x["text"] for x in b])
cells = [x for x in b if x["kind"] == "cell"]
check("table cells carry their table, row and column", [(x["row"], x["col"], x["text"]) for x in cells] ==
      [(0, 0, "Item"), (0, 1, "Days"), (1, 0, "Report"), (1, 1, "five (5)")], cells)
check("a place is the heading above, and the table's row and column", D.place(cells[3]["n"]) == "H.4 Deliverables, table 1, row 2, column 2", D.place(cells[3]["n"]))
check("nothing in it to begin with", D.found == [] and D.clean_changes == 0, D.found)

# taking hold of part of a run that also holds a tab
P = D.paras[b[2]["n"]]
runs = P.runs(4, 7)
check("a run with a tab in it is cut at the marked words only", "".join(t.text for x in runs for t in x.iter(RD.W + "t")) == "two"
      and not any(True for x in runs for _t in x.iter(RD.W + "tab", RD.W + "br")), [RD.etree.tostring(x) for x in runs])
check("cutting changes no words", P.text() == "One two three", P.text())

# a file that already has redlines
C = ('<w:comment w:id="7" w:author="Rowan Hale" w:date="2026-12-02T09:00:00Z"><w:p><w:r><w:t>Which site?</w:t></w:r></w:p></w:comment>')
B = docx(os.path.join(d, "b.docx"),
         p("Deliver in ", dele("five"), ins(r("ten"), n=3), " days.") +
         p("Report ", ins(r("monthly "), n=4), "status.") +
         p("Keep ", dele("all "), "records.") +
         p("At the ", '<w:commentRangeStart w:id="7"/>', "ground site", '<w:commentRangeEnd w:id="7"/><w:r><w:commentReference w:id="7"/></w:r>', ".") +
         '<w:p><w:pPr><w:rPr><w:ins w:id="8" w:author="Avery Cole" w:date="2026-12-01T09:00:00Z"/></w:rPr></w:pPr>' + ins(r("A whole new line."), n=9) + "</w:p>" +
         p(r("Bold", '<w:b/><w:rPrChange w:id="10" w:author="Avery Cole"><w:rPr><w:i/></w:rPr></w:rPrChange>')), comments=C)
E_ = RD.Doc(B)
check("the clean form reads as before any change", [x["text"] for x in E_.blocks] ==
      ["Deliver in five days.", "Report status.", "Keep all records.", "At the ground site.", "Bold"], [x["text"] for x in E_.blocks])
f = E_.found
check("each change in the file is a redline, in order", [(x["kind"], x["words"], x["new"], x["author"]) for x in f] ==
      [("Replace", "five", "ten", "Avery Cole"), ("Insert", "", "monthly ", "Avery Cole"), ("Strike", "all ", "", "Avery Cole"),
       ("Comment", "ground site", "", "Rowan Hale"), ("Insert", "", "A whole new line.", "Avery Cole")], f)
check("a comment keeps its words", f[3]["note"] == "Which site?", f[3])
ok = all(E_.paras[x["para"]].text()[x["s"]:x["e"]] == x["words"] for x in f)
check("each is where its words are in the clean form", ok, f)
xml = RD.etree.tostring(E_.root).decode()
check("no tracked change and no comment is left in the clean form", not any(t in xml for t in ("<w:ins ", "<w:del ", "delText", "comment", "rPrChange")), xml[:400])
check("a changed format goes back to what it was", "<w:i/>" in xml and "<w:b/>" not in xml)
check("the comments part goes too", not any("comments" in n for n in E_.names) and b"comments" not in E_.data["[Content_Types].xml"]
      and b"comments" not in E_.data["word/_rels/document.xml.rels"], E_.names)
check("the file itself is not changed", RD.Doc(B).found == f)

# moved words, and a paragraph whose end mark was put in
M = docx(os.path.join(d, "m.docx"),
         p('<w:moveFromRangeStart w:id="1" w:name="m1" w:author="Avery Cole"/><w:moveFrom w:id="2" w:author="Avery Cole">' + r("Moved words. ") + '</w:moveFrom><w:moveFromRangeEnd w:id="1"/>', "Stays.") +
         p("End. ", '<w:moveTo w:id="3" w:author="Avery Cole">' + r("Moved words.") + "</w:moveTo>") +
         '<w:p><w:pPr><w:rPr><w:ins w:id="8" w:author="Avery Cole"/></w:rPr></w:pPr>' + r("Split ") + "</w:p>" + p("here.", dele(" Now", n=5)))
G = RD.Doc(M)
check("moved words are back, and a line cut in two is one again", [x["text"] for x in G.blocks] == ["Moved words. Stays.", "End. ", "Split here. Now"], [x["text"] for x in G.blocks])
check("a move reads as a Strike and an Insert, and the places hold after two lines join", [(x["kind"], x["words"], x["new"]) for x in G.found] ==
      [("Strike", "Moved words. ", ""), ("Insert", "", "Moved words."), ("Strike", " Now", "")] and
      all(G.paras[x["para"]].text()[x["s"]:x["e"]] == x["words"] for x in G.found), G.found)

# the customer's own red and struck text
R = docx(os.path.join(d, "r.docx"), p("Plain ", r("warning", '<w:color w:val="FF0000"/>'), " and ", r("gone", "<w:strike/>"), " end", r("dark", '<w:color w:val="1F3864"/>')))
own = RD.Doc(R).own_red()
check("the customer's own red and struck words are found", [(x["how"], x["words"]) for x in own] == [("red", "warning"), ("struck", "gone")], own)

# the numbers Word shows
lv = lambda i, f, t, s=1, x="": f'<w:lvl w:ilvl="{i}"><w:start w:val="{s}"/><w:numFmt w:val="{f}"/>{x}<w:lvlText w:val="{t}"/></w:lvl>'   # noqa: E731
NUM = (f'<w:numbering xmlns:w="{RD.NS_W}"><w:abstractNum w:abstractNumId="0">' + lv(0, "decimal", "%1.", 3, '<w:pStyle w:val="Clause"/>') +
       lv(1, "decimal", "%1.%2") + lv(2, "lowerLetter", "(%3)") + '</w:abstractNum><w:abstractNum w:abstractNumId="1">' + lv(0, "bullet", "\uf0b7") +
       '</w:abstractNum><w:num w:numId="5"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="6"><w:abstractNumId w:val="1"/></w:num>'
       '<w:num w:numId="7"><w:abstractNumId w:val="0"/><w:lvlOverride w:ilvl="1"><w:startOverride w:val="1"/></w:lvlOverride></w:num></w:numbering>')
STY = (f'<w:styles xmlns:w="{RD.NS_W}"><w:style w:styleId="Clause"><w:name w:val="Clause Title"/><w:pPr><w:numPr><w:numId w:val="5"/></w:numPr>'
       '<w:outlineLvl w:val="0"/></w:pPr></w:style><w:style w:styleId="Ours"><w:basedOn w:val="Clause"/><w:rPr><w:color w:val="C00000"/></w:rPr></w:style></w:styles>')
num = lambda i, l: f'<w:numPr><w:ilvl w:val="{l}"/><w:numId w:val="{i}"/></w:numPr>'   # noqa: E731
N = RD.Doc(docx(os.path.join(d, "n.docx"), p("Data", style="Clause") + p("one", ppr=num(5, 1)) + p("two", ppr=num(5, 1)) + p("a", ppr=num(5, 2)) +
                p("dot", ppr=num(6, 0)) + p("Rights", style="Ours") + p("one", ppr=num(5, 1)) + p("again", ppr=num(7, 1)) + p("off", style="Clause", ppr=num(0, 0)),
                parts={"word/numbering.xml": NUM, "word/styles.xml": STY}))
check("each numbered paragraph has the number Word shows", [x["label"] for x in N.blocks] == ["3.", "3.1", "3.2", "(a)", "\u2022", "4.", "4.1", "4.1", ""],
      [x["label"] for x in N.blocks])
check("a clause title is a heading by its outline level, and a place carries both numbers", N.place(2) == "3. Data, 3.2", N.place(2))
check("red from a style counts as the customer's red", [x["words"] for x in N.own_red()] == ["Rights"], N.own_red())

check("a number typed as words is read as the paragraph's", [RD.typed(t) for t in ("H.4.1 The Contractor", "(a) Notify", "3.2.1. Reports", "L.5 Format", "2.5 kg", "Deliver 3.2 ", "30 days")][:4] == ["H.4.1", "(a)", "3.2.1", "L.5"]
      and RD.typed("Deliver 3.2 ") == RD.typed("30 days") == "", RD.typed("(a) Notify"))

locked = os.path.join(tempfile.mkdtemp(), "Locked.docx")
with open(locked, "wb") as f:
    f.write(b"\xd0\xcf\x11\xe0" + b"locked" * 90)
try:
    RD.Doc(locked); said = ""
except ValueError as e:
    said = str(e)
check("a file locked with a password says so", said.startswith("This file is locked with a password"), said)

# ---- a reviewer changes words we added (found in real Word, 2026-12-27): Word marks a deletion inside the insertion
def late(x, day):
    return x.replace("2026-12-01T", f"2026-12-{day:02d}T")


def nest(*inner):
    """Our insertion, with a reviewer's deletions in it."""
    return ins("".join(late(dele(x[1:], "B. Lin"), 9) if x.startswith("-") else r(x) for x in inner))


def got(*runs):
    D = RD.Doc(docx(os.path.join(tempfile.mkdtemp(), "x.docx"), p("Within ", *runs, " days.")))
    return D.blocks[0]["text"], [(m["kind"], m["words"], m["new"], m["author"]) for m in D.found]


five, twelve = dele("five (5) calendar"), late(ins(r("twelve (12)"), "B. Lin"), 9)
one = ("Within five (5) calendar days.", [("Replace", "five (5) calendar", "twelve (12) business", "B. Lin")])
check("words of ours a reviewer took out do not come back as added", got(five, nest("-ten (10)"), twelve, ins(r(" business"))) == one, got(five, nest("-ten (10)"), twelve, ins(r(" business"))))
check("... the same with the new words before the ones taken out", got(five, twelve, nest("-ten (10)", " business")) == one, got(five, twelve, nest("-ten (10)", " business")))
x = got(five, nest("-ten (10) business"), late(ins(r("twelve (12) business"), "B. Lin"), 9))
check("... and when all of ours was typed over", x == one, x)
x = got(five, nest("ten (10) ", "-working ", "business"))
check("... a word taken out of the middle", x[1] == [("Replace", "five (5) calendar", "ten (10) business", "B. Lin")], x)
x = got(five, ins(r("ten (10) ")), late(ins(r("full "), "B. Lin"), 9), ins(r("business")))
check("... a word added in the middle", x[1] == [("Replace", "five (5) calendar", "ten (10) full business", "B. Lin")], x)
x = got(five, nest("-ten (10) business"))
check("... all of ours taken out leaves the strike", x == ("Within five (5) calendar days.", [("Strike", "five (5) calendar", "", "Avery Cole")]), x)
check("... and an insert of ours taken out leaves nothing", got("30", nest("- working")) == ("Within 30 days.", []), got("30", nest("- working")))
x = got("30", ins(r(" working")), late(ins(r(" and paid"), "B. Lin"), 9))
check("two people's words side by side, neither changed, stay two redlines", x[1] == [("Insert", "", " working", "Avery Cole"), ("Insert", "", " and paid", "B. Lin")], x)
x = got(five, late(ins(r("ten"), "B. Lin"), 9))
check("one strikes and another adds beside it: two redlines", [m[0] for m in x[1]] == ["Strike", "Insert"], x)
x = got(five, ins(r("ten (10)")), late(ins(r(" business")), 2))
check("one person's words typed at two times are one redline", x[1] == [("Replace", "five (5) calendar", "ten (10) business", "Avery Cole")], x)

ok = all(checks)
print(f"REDLINEDOC4354 {'OK' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
