"""4.354.0 (RL-A): an Excel file redlined by changing only the marked cells. The old number struck beside the new one,
words in a cell marked as on a page, the formulas that then show an error listed, and everything else as it was."""
import os, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import openpyxl
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Font
from openpyxl.worksheet.table import Table
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.workbook.defined_name import DefinedName
import redlinesheet as RS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
wb = openpyxl.Workbook()
w = wb.active; w.title = "Deliverables List"
for r in (["No.", "Deliverable", "Due", "Quantity", "Rate", "Total"],
          ["A001", "Monthly status report, five (5) calendar days after month end", "Monthly", 12, 1250.5, "=D2*E2"],
          ["A002", "Source code with unlimited rights", "At delivery", 1, 0.075, "=D3*E3"],
          ["A003", "=SUM(D2:D3)", None, "=D2", "=ROUND(D2,0)", "=SUM(F2:F3)"]):
    w.append(r)
w["E2"].number_format, w["E3"].number_format = "$#,##0.00", "0.0%"
w["B2"].font = Font(name="Arial", size=9, bold=True)
w["B3"] = CellRichText("Source ", TextBlock(InlineFont(b=True, rFont="Arial", sz=9), "code"), " with unlimited rights")
s = wb.create_sheet("Roll Up")
s["A1"] = "='Deliverables List'!F4*2"; s["A2"] = "=IFERROR('Deliverables List'!F2,0)"; s["A3"] = "=Qty+1"; s["A4"] = "=COUNTA(B1:B2)"; s["A5"] = "steady"
s["C1"], s["D1"] = "Name", "Days"; s["C2"], s["D2"] = "Report", 30; s["C3"], s["D3"] = "Code", 5
s.add_table(Table(displayName="Times", ref="C1:D3")); s["A6"] = "=Times[Days]*2"; s["A7"] = "=SUM(Times[Days])"
s["F1"] = ArrayFormula("F1:F2", "=D2:D3*2")
wb.defined_names["Qty"] = DefinedName("Qty", attr_text="'Deliverables List'!$D$2")
wb.properties.creator = "Morgan Reyes"
SRC = os.path.join(d, "list.xlsx"); wb.save(SRC)
# shared formulas and a calculation chain, as Excel writes them (openpyxl writes neither)
with zipfile.ZipFile(SRC) as z:
    data = {n: z.read(n) for n in z.namelist()}
x = data["xl/worksheets/sheet1.xml"].decode()
x = x.replace("<f>D2*E2</f>", '<f t="shared" ref="F2:F3" si="0">D2*E2</f>').replace("<f>D3*E3</f>", '<f t="shared" si="0"/>')
assert 'si="0"/>' in x
data["xl/worksheets/sheet1.xml"] = x.encode()
data["xl/calcChain.xml"] = b'<calcChain xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><c r="F2" i="1"/></calcChain>'
data["[Content_Types].xml"] = data["[Content_Types].xml"].replace(b"</Types>", b'<Override PartName="/xl/calcChain.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.calcChain+xml"/></Types>')
data["xl/_rels/workbook.xml.rels"] = data["xl/_rels/workbook.xml.rels"].replace(b"</Relationships>", b'<Relationship Id="rIdCC" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/calcChain" Target="calcChain.xml"/></Relationships>')
data["xl/drawings/custom.bin"] = b"a part nobody reads"
with zipfile.ZipFile(SRC, "w", zipfile.ZIP_DEFLATED) as z:
    for n, b in data.items():
        z.writestr(n, b)

B = RS.Book(SRC)
L = "Deliverables List"
c = B.cell(L, "B2")
check("a text cell has its words", (c["kind"], c["text"]) == ("text", "Monthly status report, five (5) calendar days after month end"), c)
check("numbers show as the sheet shows them", [B.cell(L, a)["text"] for a in ("D2", "E2", "E3")] == ["12", "$1,250.50", "7.5%"], [B.cell(L, a)["text"] for a in ("D2", "E2", "E3")])
check("a formula is a formula, a blank a blank", (B.cell(L, "F2")["kind"], B.cell(L, "C4")["kind"], B.cell(L, "D2")["kind"]) == ("formula", "blank", "number"))
g = B.grid(0)
check("the sheet as rows of cells", (len(g["rows"]), len(g["rows"][0]), g["rows"][1][3]["text"], g["name"]) == (4, 6, "12", L), g["rows"][1])
check("what each cell takes", B.takes(L, "B2") == ("Strike", "Replace", "Insert", "Comment") and B.takes(L, "D2") == ("Strike", "Replace", "Comment") and
      B.takes(L, "C4") == ("Insert", "Comment"), (B.takes(L, "B2"), B.takes(L, "D2"), B.takes(L, "C4")))
check("a cell in a list formula, or a table's heading, takes a comment only", B.takes("Roll Up", "F2") == B.takes("Roll Up", "F1") == B.takes("Roll Up", "D1") == ("Comment",),
      (B.takes("Roll Up", "F2"), B.takes("Roll Up", "D1")))


def mark(kind, sheet, cell, words, new="", at=None, note=""):
    t = B.cell(sheet, cell)["text"]
    a = t.index(words) if at is None else at
    return {"id": kind + cell, "kind": kind, "sheet": sheet, "cell": cell, "s": a, "e": a + len(words), "words": words, "new": new, "note": note, "author": "Avery Cole"}


M = [mark("Replace", L, "B2", "five (5) calendar", "ten (10) business"), mark("Replace", L, "D2", "12", "10"), mark("Strike", L, "B3", " with unlimited rights"),
     mark("Replace", L, "F2", B.cell(L, "F2")["text"], "to be agreed"), mark("Insert", L, "C4", "", "On request"), mark("Comment", L, "C2", "Monthly", note="By which day?")]
out = os.path.join(d, "out.xlsx")
res = RS.plain(SRC, M, out)
check("every redline made, the comment left out and counted, no difference", (res["made"], res["left_out"], res["not_placed"], res["differences"], res["left"]) == (5, 1, [], [], []), res)
o = openpyxl.load_workbook(out, rich_text=True); q = o[L]
look = lambda c: [(str(t), bool(getattr(t, "font", None) and t.font.strike), (t.font.color.rgb if getattr(t, "font", None) is not None and t.font.color else None)) for t in c.value]   # noqa: E731
check("words in a cell: struck and red, then red", look(q["B2"]) == [("Monthly status report, ", False, None), ("five (5) calendar", True, "FFFF0000"),
      (" ten (10) business", False, "FFFF0000"), (" days after month end", False, None)], look(q["B2"]))
check("the cell's own font goes with them", all(t.font.rFont == "Arial" and t.font.sz == 9 and t.font.b for t in q["B2"].value), [t.font for t in q["B2"].value])
check("the old number struck beside the new one", look(q["D2"]) == [("12", True, "FFFF0000"), (" 10", False, "FFFF0000")], look(q["D2"]))
check("a word already bold stays bold", [t.font.b for t in q["B3"].value if str(t) == "code"] == [True], look(q["B3"]))
check("an empty cell takes new words", look(q["C4"]) == [("On request", False, "FFFF0000")], q["C4"].value)
check("the formula after a shared one keeps its formula", q["F3"].value == "=D3*E3", q["F3"].value)
e = {(x["sheet"], x["cell"]) for x in res["errors"]}
check("every formula that now shows an error is listed, also through another", e == {(L, "E4"), ("Roll Up", "A3"), (L, "F2")} - {(L, "F2")}, res["errors"])
lo = {(x["sheet"], x["cell"]) for x in res["leaves_out"]}
check("totals that quietly leave the number out are listed too", (L, "B4") in lo and (L, "F4") in lo and ("Roll Up", "A1") in lo, res["leaves_out"])
a, b = zipfile.ZipFile(SRC), zipfile.ZipFile(out)
same = [n for n in a.namelist() if n in b.namelist() and a.read(n) == b.read(n)]
check("every other part is the same, letter for letter", {"xl/worksheets/sheet2.xml", "xl/styles.xml", "xl/drawings/custom.bin", "xl/tables/table1.xml"} <= set(same), same)
check("the calculation chain goes, and Excel is told to calculate again", "xl/calcChain.xml" not in b.namelist() and b"calcChain" not in b.read("xl/_rels/workbook.xml.rels") + b.read("[Content_Types].xml")
      and b'fullCalcOnLoad="1"' in b.read("xl/workbook.xml"))
check("no name in its properties", b"Morgan" not in b.read("docProps/core.xml"))

res = RS.plain(SRC, [mark("Replace", "Roll Up", "D2", "30", "45")], os.path.join(d, "t.xlsx"))
check("a table's column read by name is followed", {x["cell"] for x in res["errors"]} == {"A6", "F1"} and {x["cell"] for x in res["leaves_out"]} == {"A7"}, res)
res = RS.plain(SRC, [mark("Strike", L, "B2", "five"), dict(mark("Strike", L, "B3", "code"), words="gone")], os.path.join(d, "n.xlsx"))
check("one whose words are not there is not made, and is listed", res["made"] == 1 and [m["cell"] for m in res["not_placed"]] == ["B3"], res)

# a difference is found
with zipfile.ZipFile(out) as z:
    data = {n: z.read(n) for n in z.namelist()}
data["xl/worksheets/sheet1.xml"] = data["xl/worksheets/sheet1.xml"].replace(b"<v>0.075</v>", b"<v>0.08</v>")
with zipfile.ZipFile(out, "w") as z:
    for n, x in data.items():
        z.writestr(n, x)
diff = RS.check(SRC, M, out)
check("a cell changed by anything else is listed", [(x["place"], x["was"], x["now"]) for x in diff] == [(f"{L}, E3", "7.5%", "8.0%")], diff)

# the customer's own red, and a macro workbook
wb = openpyxl.load_workbook(SRC); wb[L]["C2"].font = Font(color="FFFF0000"); own = os.path.join(d, "own.xlsm"); wb.save(own)
with zipfile.ZipFile(own, "a") as z:
    z.writestr("xl/vbaProject.bin", b"macros")
B = RS.Book(own)
check("the customer's own red cells are found", [(x["sheet"], x["cell"], x["words"], x["how"]) for x in B.own_red()] == [(L, "C2", "Monthly", "red")], B.own_red())
res = RS.plain(own, [mark("Replace", L, "C2", "Monthly", "Weekly")], os.path.join(d, "own2.xlsm"))
check("they are not taken for ours, and macros stay", res["differences"] == [] and zipfile.ZipFile(res["path"]).read("xl/vbaProject.bin") == b"macros", res)
back = RS.found(res["path"])
check("a returned copy reads back as redlines", [(m["kind"], m["cell"], m["words"], m["new"]) for m in back] == [("Replace", "C2", "Monthly", "Weekly")], back)
for name, blob in (("old.xls", b"\xd0\xcf\x11\xe0junk"), ("bad.xlsx", b"nothing")):
    f = os.path.join(d, name); open(f, "wb").write(blob)
    try:
        RS.Book(f); said = ""
    except ValueError as ex:
        said = str(ex)
    check(f"a file that is not one it can read says so ({name})", said.startswith("This"), said)

# comments that were in the customer's file stay in the copy, so the copy must say it holds them
from openpyxl.comments import Comment
wb = openpyxl.Workbook(); w = wb.active; w.title = "Items"; w["A1"] = "Monthly"; w["B1"] = "steady"
w["B1"].comment = Comment("Check this one", "Morgan Reyes")
f = os.path.join(d, "noted.xlsx"); wb.save(f)
mk = {"kind": "Replace", "sheet": "Items", "cell": "A1", "s": 0, "e": 7, "words": "Monthly", "new": "Weekly", "note": "", "author": "", "date": ""}
res = RS.plain(f, [mk], os.path.join(d, "noted out.xlsx"))
check("a copy that holds the file's own comments says so, and the name on them", (res["made"], res["left"]) == (1, ["comments", "a person's name"]), res)
PEOPLE = '<personList xmlns="http://schemas.microsoft.com/office/spreadsheetml/2018/threadedcomments">%s</personList>'
for who, want in (("", []), ('<person displayName="Morgan Reyes" id="{1}"/>', ["a person's name"])):
    f = os.path.join(d, "people.xlsx")
    with zipfile.ZipFile(os.path.join(d, "noted out.xlsx")) as a, zipfile.ZipFile(f, "w") as b:
        for n in a.namelist():
            if "comment" not in n.lower():
                b.writestr(n, a.read(n))
        b.writestr("xl/persons/person.xml", PEOPLE % who)
    check("Excel's list of people counts only when it names one", RS.left(f) == want, (who, RS.left(f)))

ok = all(checks)
print(f"REDLINESHEET4354 {'OK' if ok else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if ok else 1)
