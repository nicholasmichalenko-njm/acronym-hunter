"""4.370.0 (item 302, MO-2): the new version of a matrix: a copy of their workbook, every row as it was, with the missing
requirements put in where they belong and marked New. What Excel keeps beside the cells (formulas, filters, merged
cells, colors by rule, drop-down lists, notes, names, a table) moves with the rows."""
import datetime, hashlib, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table
import matrixover as MO
import outsidematrix as OM
import overnew as ON
import over_fixture as V
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
A = ["The Contractor shall design all structures for 50 years.", "The Contractor shall install three cranes.", "The Contractor shall treat stormwater runoff.",
     "The Contractor shall maintain a safety plan.", "The Contractor shall deliver operation manuals.", "The Contractor shall provide a warranty of two years."]
PS = MO.passages(V.items([(V.W, f"3.{n}", t) for n, t in enumerate(A, 1)]))


class Ans:
    def __init__(self, add): self.a = {MO.key(A[k]) for k in add}
    def get(self, p, r): return ""
    def about(self, p): return False
    def adds(self, p): return MO.key(p) in self.a


def book(path, notes=True, table=False, kept=(0, 2, 4)):
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Their Matrix"
    ws.append(["Fictional matrix"])
    ws.append(["No.", "Source", "Para", "Requirement", "Owner", "Status"] + (["Comments"] if notes else []) + ["Pages"])
    for n, k in enumerate(kept):
        ws.append([n + 1, "SOW", f"3.{k + 1}", A[k], "Rita Okafor", "Open"] + (["Look again"] if notes else []) + [n + 2])
    last = ws.max_row
    P = openpyxl.utils.get_column_letter(8 if notes else 7)
    for r in range(3, last + 1):
        ws.cell(r, 4).font = Font(name="Georgia", size=11, bold=(r == 3)); ws.cell(r, 4).fill = PatternFill("solid", fgColor="FFEEDD")
    ws.column_dimensions["D"].width = 61
    ws.cell(last + 2, 1, "Total"); ws[f"{P}{last + 2}"] = f"=SUM({P}3:{P}{last})"; ws[f"{P}{last + 3}"] = f'=COUNTIF($F$3:$F${last},"Open")+{P}4'
    ws.merge_cells(f"A{last + 5}:C{last + 6}"); ws[f"A{last + 5}"] = "Signed"
    ws["E4"].comment = Comment("Ask Rita", "Dana")
    ws["D5"].hyperlink = "https://example.com/"
    ws.freeze_panes = "A3"
    ws.conditional_formatting.add(f"F3:F{last}", CellIsRule(operator="equal", formula=['"Open"'], fill=PatternFill("solid", bgColor="FFCCCC")))
    dv = DataValidation(type="list", formula1='"Open,Done"'); dv.add(f"F3:F{last}"); ws.add_data_validation(dv)
    if table:
        ws.add_table(Table(displayName="Reqs", ref=f"A2:{P}{last}"))
    else:
        ws.auto_filter.ref = f"A2:{P}{last}"
    o = wb.create_sheet("Summary"); o["A1"] = f"='Their Matrix'!{P}5*2"; o["A2"] = "=A1"
    wb.defined_names["Scope"] = DefinedName("Scope", attr_text=f"'Their Matrix'!$D$3:$D${last}")
    wb.save(path); wb.close()
    return path


def made(src, add, out="new.xlsx"):
    bk = OM.read(src); sh = bk["sheets"][bk["best"]]; roles = OM.roles_for(sh)
    o = MO.Over(PS, OM.rows(sh, roles)[0], Ans(add))
    p = os.path.join(tmp, out)
    n = ON.write(o, bk, sh, roles, p)
    return o, p, n


# ---- the order
src = book(os.path.join(tmp, "their.xlsx"))
sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
o, p, n = made(src, (1, 3, 5))
order = ON.order(o)
check("each new row goes where it belongs in the solicitation's order", [("+" if k == "new" else "") + x["text"][15:30] for k, x in order] ==
      [("+" if k % 2 else "") + A[k][15:30] for k in range(6)], order)
ws = openpyxl.load_workbook(p)["Their Matrix"]
check("the file reads the same way", [ws.cell(r, 4).value for r in range(3, 9)] == A, [ws.cell(r, 4).value for r in range(3, 10)])
check("three rows were added", n == 3)
check("the original is untouched", hashlib.sha256(open(src, "rb").read()).hexdigest() == sha)

# ---- what a new row holds
check("a new row has its words, its reference and New; the rest is blank", [ws.cell(4, c).value for c in range(1, 9)] == [None, None, "3.2", A[1], None, None, "New", None],
      [ws.cell(4, c).value for c in range(1, 9)])
check("... and looks like the row above it", ws["D4"].font.name == "Georgia" and ws["D4"].fill.fgColor.rgb == "00FFEEDD" and ws.column_dimensions["D"].width == 61)
check("their rows are as they were", [ws.cell(5, c).value for c in range(1, 9)] == [2, "SOW", "3.3", A[2], "Rita Okafor", "Open", "Look again", 3])

# ---- what moves with the rows
check("a total still adds every row", ws["H10"].value == "=SUM(H3:H8)", ws["H10"].value)
check("... a rule on one cell still points at it", ws["H11"].value == '=COUNTIF($F$3:$F$8,"Open")+H5', ws["H11"].value)
wb2 = openpyxl.load_workbook(p)
check("another sheet's formula follows", wb2["Summary"]["A1"].value == "='Their Matrix'!H7*2" and wb2["Summary"]["A2"].value == "=A1", wb2["Summary"]["A1"].value)
check("the filter takes the new last row in", ws.auto_filter.ref == "A2:H8", ws.auto_filter.ref)
check("merged cells moved", [str(m) for m in ws.merged_cells.ranges] == ["A13:C14"] and ws["A13"].value == "Signed", ws.merged_cells.ranges)
check("a note stays on its cell", ws["E5"].comment is not None and ws["E5"].comment.text.endswith("Ask Rita") and ws["E4"].comment is None)
check("a link stays on its cell", ws["D7"].hyperlink is not None and ws["D5"].hyperlink is None)
check("a color rule and a drop-down list cover the new rows", [str(c.sqref) for c in ws.conditional_formatting] == ["F3:F8"] and
      [str(d.sqref) for d in ws.data_validations.dataValidation] == ["F3:F8"], [str(c.sqref) for c in ws.conditional_formatting])
check("a named range follows", wb2.defined_names["Scope"].attr_text == "'Their Matrix'!$D$3:$D$8", wb2.defined_names["Scope"].attr_text)
check("the headings stay in view", ws.freeze_panes == "A3")
z = zipfile.ZipFile(p)
check("the file is whole", z.testzip() is None and "xl/calcChain.xml" not in z.namelist())
vml = [z.read(x).decode() for x in z.namelist() if x.endswith(".vml")]
check("the note's box is on its row too", vml and "Row>4</" in vml[0], vml[0][-400:] if vml else z.namelist())

# ---- no notes column: one is added at the end
s2 = book(os.path.join(tmp, "nonotes.xlsx"), notes=False)
_o, p, _n = made(s2, (3,), "b.xlsx")
ws = openpyxl.load_workbook(p)["Their Matrix"]
check("with no notes column, New goes in a column at the end", ws["H2"].value == "New Version" and ws["H5"].value == "New" and ws["H4"].value is None,
      [[c.value for c in r] for r in ws.iter_rows(min_row=2, max_row=6)])
check("... its heading looks like theirs", ws["H2"].font.b == ws["G2"].font.b)

# ---- a table, and a row that spans rows
s3 = book(os.path.join(tmp, "table.xlsx"), table=True)
_o, p, _n = made(s3, (5,), "c.xlsx")
ws = openpyxl.load_workbook(p)["Their Matrix"]
check("a table takes the new last row in", ws.tables["Reqs"].ref == "A2:H6" and ws["D6"].value == A[5], (ws.tables["Reqs"].ref, ws["D6"].value))
wb = openpyxl.load_workbook(src); w1 = wb.active; w1.merge_cells("B3:B4"); w1.merge_cells("C4:C5"); wb.save(os.path.join(tmp, "merged.xlsx"))
_o, p, _n = made(os.path.join(tmp, "merged.xlsx"), (1, 3), "d.xlsx")
ws = openpyxl.load_workbook(p)["Their Matrix"]
check("inside cells merged down a new row joins them, unless they would cover its reference", sorted(str(m) for m in ws.merged_cells.ranges) == ["A12:C13", "B3:B5", "C5:C6"]
      and [ws[f"D{r}"].value for r in range(3, 8)] == [A[0], A[1], A[2], A[4], A[3]] and ws["C7"].value == "3.4", ([str(m) for m in ws.merged_cells.ranges], ws["D4"].value))

_o, p, _n = made(book(os.path.join(tmp, "first.xlsx"), kept=(1, 2)), (0,), "g.xlsx")
ws = openpyxl.load_workbook(p)["Their Matrix"]
check("before the first row: it looks like a row, not like the headings", ws["D3"].value == A[0] and ws["D3"].font.name == "Georgia", (ws["D3"].value, ws["D3"].font.name))

wb = openpyxl.load_workbook(src); w1 = wb.active; w1.insert_rows(3); w1["A3"] = "Section 3"; wb.save(os.path.join(tmp, "band.xlsx"))
bk = OM.read(os.path.join(tmp, "band.xlsx")); sh = bk["sheets"][0]
check("a line that names a section stays above the first row", ON.first(sh, OM.roles_for(sh)) == 3, sh["head_row"])

# ---- a summary table made from the matrix, and letters a file cannot hold
import xlsxrows as XR
s6 = os.path.join(tmp, "pivot.xlsx")
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(s6, "w") as zo:
    for x in zi.namelist():
        zo.writestr(x, zi.read(x))
    zo.writestr("xl/pivotCache/pivotCacheDefinition1.xml", f'<pivotCacheDefinition xmlns="{XR.NS}"><cacheSource type="worksheet"><worksheetSource ref="A2:H5" sheet="Their Matrix"/></cacheSource></pivotCacheDefinition>')
XR.insert(s6, os.path.join(tmp, "h.xlsx"), "Their Matrix", [(5, {3: "A\x0bB"})])
check("the summary takes the new row in", b'ref="A2:H6"' in zipfile.ZipFile(os.path.join(tmp, "h.xlsx")).read("xl/pivotCache/pivotCacheDefinition1.xml"))
check("a letter a file cannot hold is left out", openpyxl.load_workbook(os.path.join(tmp, "h.xlsx"))["Their Matrix"]["D6"].value == "AB")

# ---- shared formulas (what Excel writes when one is filled down)
wb = openpyxl.load_workbook(src); w1 = wb.active; w1["I3"] = "=H3*2"; w1["I4"] = "=H4*2"; w1["I5"] = "=H5*2"; q = os.path.join(tmp, "shared0.xlsx"); wb.save(q)
s4 = os.path.join(tmp, "shared.xlsx")
with zipfile.ZipFile(q) as zi, zipfile.ZipFile(s4, "w") as zo:
    for x in zi.namelist():
        b = zi.read(x)
        if x == "xl/worksheets/sheet1.xml":
            b = b.replace(b"<f>H3*2</f>", b'<f t="shared" ref="I3:I5" si="0">H3*2</f>').replace(b"<f>H4*2</f>", b'<f t="shared" si="0"/>').replace(b"<f>H5*2</f>", b'<f t="shared" si="0"/>')
        zo.writestr(x, b)
_o, p, _n = made(s4, (1,), "e.xlsx")
ws = openpyxl.load_workbook(p)["Their Matrix"]
check("formulas filled down each follow their own row", [ws[f"I{r}"].value for r in (3, 4, 5, 6)] == ["=H3*2", None, "=H5*2", "=H6*2"], [ws[f"I{r}"].value for r in (3, 4, 5, 6)])

# ---- rows in another order, rows that match nothing, nothing placed
s5 = book(os.path.join(tmp, "back.xlsx"), kept=(4, 0, 2))
o, p, _n = made(s5, (1, 5), "f.xlsx")
check("a matrix in its own order: after the row that comes before it in the solicitation", [x["text"] for _k, x in ON.order(o)] == [A[4], A[5], A[0], A[1], A[2]], [x["text"] for _k, x in ON.order(o)])
o = MO.Over(PS, [{"n": 5, "text": "Nothing like it at all here"}, {"n": 6, "text": A[2]}], Ans((0, 3)))
check("before the first of theirs, and past a row that matches nothing", [x["text"][:20] for _k, x in ON.order(o)] == ["Nothing like it at a", A[0][:20], A[2][:20], A[3][:20]], ON.order(o))
check("an answer of yes takes it out again", [k for k, _x in ON.order(MO.Over(PS[:1], [{"n": 2, "text": A[0]}], Ans((0,))))] == ["row"])

# ---- this effort's own matrix
import outside_fixture as F
M = F.matrix(os.path.join(tmp, "m")); keep = [it for it in M.items if it["text"] != F.VEH]
for it in keep:
    it["decision"] = "Keep"
import overrows as OR
sol = OR.solicitation(None, M)
class All(Ans):
    def __init__(self): self.a = {MO.key(F.VEH)}
o = MO.Over(sol.passages, OR.own(M), All())
p = os.path.join(tmp, "own.xlsx")
n = ON.write_own(o, M, p, "Kestrel")
bk = OM.read(p); rs = OM.rows(bk["sheets"][bk["best"]], OM.roles_for(bk["sheets"][bk["best"]]))[0]
at = [r["text"] for r in rs]
check("ours: the export, with the piece that is not kept in its place", n == 1 and F.VEH in at and at.index(F.VEH) == at.index(F.L51) + 1 and
      next(r for r in rs if r["text"] == F.VEH)["notes"] == "New", at)

# ---- Excel opens a file only when its rows, and the cells in a row, are stored in order; other readers don't mind
import re, xlsxrows
from openpyxl.utils import column_index_from_string as col_no
def stored(path):
    """Sheets whose rows or cells are stored out of order."""
    bad = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if re.fullmatch(r"xl/worksheets/[^/]+\.xml", name):
                x = z.read(name).decode("utf-8")
                rows = [int(v) for v in re.findall(r'<row\b[^>]*?\sr="(\d+)"', x)]
                cells = [[(int(n), col_no(c)) for c, n in re.findall(r'<c\b[^>]*?\sr="([A-Z]+)(\d+)"', r)] for r in re.findall(r"<row\b.*?(?:</row>|/>)", x, re.S)]
                if rows != sorted(set(rows)) or any(c != sorted(set(c)) for c in cells):
                    bad.append((name, rows))
    return bad
many = os.path.join(tmp, "many.xlsx"); wb = openpyxl.Workbook()
for i in range(10):
    wb.active.append([f"r{i + 1}", "b"])
wb.active.title = "S"; wb.save(many)
out = os.path.join(tmp, "many2.xlsx")
xlsxrows.insert(many, out, "S", [(2, {0: "x"}), (5, {0: "y"}), (5, {3: "z", 0: "z"}), (8, {0: "w"})], [], 1)
check("rows added in several places are stored in order", not stored(out), stored(out))
wrong = {n: stored(os.path.join(tmp, n)) for n in sorted(os.listdir(tmp)) if n.endswith(".xlsx") and zipfile.is_zipfile(os.path.join(tmp, n))}
check("... and so is every file made above", len(wrong) > 6 and not any(wrong.values()), {k: v for k, v in wrong.items() if v})

print(f"OVER NEW {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
