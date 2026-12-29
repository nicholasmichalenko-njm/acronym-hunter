"""4.370.0 (item 302, MO-3): a matrix kept in a Word table, read as one kept in Excel is, and its new version as a copy
of the Word file with the new rows in the table. Fictional content."""
import hashlib, os, re, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor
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
H = ["No.", "Para", "Requirement", "Source", "Owner", "Comments"]


class Ans:
    def __init__(self, add): self.a = {MO.key(A[k]) for k in add}
    def get(self, p, r): return ""
    def about(self, p): return False
    def adds(self, p): return MO.key(p) in self.a


def table(d, rows, heads=H):
    t = d.add_table(rows=0, cols=len(rows[0])); t.style = "Table Grid"
    for r in ([heads] if heads else []) + rows:
        for c, x in zip(t.add_row().cells, r):
            c.text = x
    return t


def row(k, *more): return [str(k + 1), f"3.{k + 1}", A[k], "SOW", "Rita Okafor", "Look again"][:len(H)] + list(more)


def save(d, name):
    p = os.path.join(tmp, name); d.save(p); return p


def cells(p, k=0): return [[c.text for c in r.cells] for r in docx.Document(p).tables[k].rows]


def read(p):
    b = OM.read(p); s = b["sheets"][b["best"]]; return b, s, OM.roles_for(s)


def made(p, add, name):
    b, s, roles = read(p)
    o = MO.Over(PS, OM.rows(s, roles)[0], Ans(add)); out = os.path.join(tmp, name)
    return ON.write(o, b, s, roles, out), out


# ---- read
d = docx.Document(); d.add_paragraph("Fictional matrix")
table(d, [["Name", "Call"], ["Dana", "Mon"]], None)
d.add_paragraph("The matrix")
t = table(d, [row(0), row(2), row(4)])
r0 = t.rows[1].cells[2].paragraphs[0].runs[0]; r0.font.name = "Georgia"; r0.font.color.rgb = RGBColor(0x22, 0x44, 0x66)
p1 = save(d, "one.docx"); sha = hashlib.sha256(open(p1, "rb").read()).hexdigest()
b, s, roles = read(p1)
check("the table that reads like a matrix is found", len(b["sheets"]) == 1 and s["head_row"] == 1 and list(s["heads"].values()) == H, (len(b["sheets"]), s))
check("its columns are read as an Excel one's are", [roles[c] for c in s["heads"]] == ["", "ref", "requirement", "source", "owner", "notes"], roles)
rs = OM.rows(s, roles)[0]
check("its rows", [(r["n"], r["ref"], r["text"], r["owner"]) for r in rs] == [(2, "3.1", A[0], "Rita Okafor"), (3, "3.3", A[2], "Rita Okafor"), (4, "3.5", A[4], "Rita Okafor")], rs)

# ---- a table for each section, one that runs on with no headings, cells merged down, changes tracked
d = docx.Document()
d.add_heading("Section 3", 1); table(d, [row(0), row(1)])
d.add_heading("Section 4", 1); table(d, [row(2)])
d.add_paragraph(""); t = table(d, [row(3), row(4)], None)
t.cell(0, 3).merge(t.cell(1, 3)); t.cell(0, 3).text = "SOW"
gone = OxmlElement("w:del"); run = t.cell(1, 2).paragraphs[0]._p.find(qn("w:r")); x = OxmlElement("w:r"); y = OxmlElement("w:delText"); y.text = "Old words "; x.append(y); gone.append(x); run.addprevious(gone)
p2 = save(d, "many.docx")
b, s, roles = read(p2)
rs = OM.rows(s, roles)[0]
check("tables with the same headings, and one that runs on, are one matrix", len(b["sheets"]) == 1 and [r["text"] for r in rs] == A[:5], [r["text"] for r in rs])
check("a cell merged down its rows is read on each", [r["source"] for r in rs] == ["SOW"] * 5, [r["source"] for r in rs])

# ---- the new version
n, q = made(p1, (1, 5), "one2.docx")
got = cells(q, 1)
check("the new rows are in the table where they belong", n == 2 and [r[2] for r in got[1:]] == [A[0], A[1], A[2], A[4], A[5]], got)
check("a new row has its words, its reference and New; the rest blank", got[2] == ["", "3.2", A[1], "", "", "New"], got[2])
f = docx.Document(q).tables[1].rows[2].cells[2].paragraphs[0].runs[0].font
check("... and looks like the row above it", f.name == "Georgia" and str(f.color.rgb) == "224466", (f.name, f.color.rgb))
check("... each cell as the one above it", docx.Document(q).tables[1].rows[2].cells[1].paragraphs[0].runs[0].font.color.rgb is None)
check("their rows and their other table are as they were", got[1] == row(0) and got[3] == row(2) and cells(q, 0) == cells(p1, 0))
check("the original is untouched", hashlib.sha256(open(p1, "rb").read()).hexdigest() == sha)
z1, z2 = zipfile.ZipFile(p1), zipfile.ZipFile(q)
check("nothing but the text of the document changed", z1.namelist() == z2.namelist() and all(z1.read(x) == z2.read(x) for x in z1.namelist() if x != "word/document.xml"))
ids = re.findall(r'paraId="(\w+)"', z2.read("word/document.xml").decode())
check("no paragraph's id is there twice", len(ids) == len(set(ids)))
n, q = made(p2, (5,), "many2.docx")
check("added after the last row of the table it belongs in", [r[2] for r in cells(q, 2)] == [A[3], docx.Document(p2).tables[2].cell(1, 2).text, A[5]], cells(q, 2))

# ---- inside cells merged down; before the first; no notes column
d = docx.Document(); t = table(d, [row(1), row(3)]); t.cell(1, 3).merge(t.cell(2, 3)); t.cell(1, 3).text = "SOW"
n, q = made(save(d, "merged.docx"), (0, 2), "merged2.docx")
got = cells(q)
check("put inside cells merged down, the merge takes the row in", [r[2] for r in got[1:]] == [A[0], A[1], A[2], A[3]] and [r[3] for r in got[1:]] == ["", "SOW", "SOW", "SOW"], got)
hd = docx.Document(q).tables[0].rows[1]._tr.find(qn("w:trPr"))
check("the first row is not made a heading", hd is None or hd.find(qn("w:tblHeader")) is None)
d = docx.Document(); t = table(d, [["Section 3"] + [""] * 5, row(2)]); t.cell(1, 0).merge(t.cell(1, 5))
n, q = made(save(d, "band.docx"), (0,), "band2.docx")
got = cells(q)
check("a line that names a section, across the table, stays above the first row", got[1][0].strip() == "Section 3" and [r[2] for r in got[2:]] == [A[0], A[2]] and got[2][5] == "New", got)
d = docx.Document(); H5 = H[:5]; table(d, [row(0)[:5], row(2)[:5]], H5)
n, q = made(save(d, "none.docx"), (1,), "none2.docx")
got = cells(q)
check("with no notes column, New goes in a column at the end", got[0] == H5 + ["New Version"] and got[2][5] == "New" and got[1][5] == "", got)
w = [sum(int(c._tc.tcPr.find(qn("w:tcW")).get(qn("w:w"))) for c in docx.Document(x).tables[0].rows[0].cells) for x in (os.path.join(tmp, "none.docx"), q)]
check("... and the table is no wider than it was", w[1] <= w[0] + 6, w)

# ---- not a matrix, not a Word file
for name, make in (("prose.docx", lambda p: save(docx.Document(), "prose.docx")), ("bad.docx", lambda p: open(p, "w").write("no"))):
    p = os.path.join(tmp, name); make(p)
    try:
        OM.read(p); said = ""
    except ValueError as e:
        said = str(e)
    check(f"{name}: said plainly", said.startswith(name) and "Traceback" not in said and "zip" not in said.casefold(), said)
check("a Word file is no export of ours", OM.exported_from(p1) == "")

print(f"OUTSIDE WORD {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
