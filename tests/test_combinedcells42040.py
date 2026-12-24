"""4.204.0 (CF-A, open item 174; his answer CF1 of 2026-12-16 09:27 MT, "Any separator, same letters"): a term cell
typed with several versions of one acronym, DEV/Dev, DEV, Dev, DEV; Dev, DEV or Dev or a line break inside the cell,
is read as one term with its other forms, when every piece has the same letters once case, periods, hyphens,
ampersands and spaces are set aside. A/C keeps being one term. The same reading in every place a term cell is read:
the effort list in Excel, the effort workbook, customer lists and the Acronym Database, and a volume's own list table in Word.
Fictional Kestrel terms."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import alt_forms as AF

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---------------------------------------------------------------- the one reading of a term cell
S = AF.split_term
check("a slash with no spaces", S("DEV/Dev") == ("DEV", ["Dev"]), S("DEV/Dev"))
check("a slash with spaces", S("PoP / POP") == ("PoP", ["POP"]), S("PoP / POP"))
check("a comma", S("DEV, Dev") == ("DEV", ["Dev"]), S("DEV, Dev"))
check("a semicolon", S("DEV; Dev") == ("DEV", ["Dev"]), S("DEV; Dev"))
check("the word or", S("DEV or Dev") == ("DEV", ["Dev"]), S("DEV or Dev"))
check("a line break", S("DEV\nDev") == ("DEV", ["Dev"]), S("DEV\nDev"))
check("a line break with a carriage return", S("DEV\r\nDev") == ("DEV", ["Dev"]), S("DEV\r\nDev"))
check("three forms", S("TT&C / TTC / TT-C") == ("TT&C", ["TTC", "TT-C"]), S("TT&C / TTC / TT-C"))
check("a period is set aside", S("Inc/Inc.") == ("Inc", ["Inc."]), S("Inc/Inc."))
check("an ampersand is set aside", S("TT&C/TTC") == ("TT&C", ["TTC"]), S("TT&C/TTC"))
check("the same form twice stays as typed (S/S is a term)", S("DEV/DEV") == ("DEV/DEV", []) and S("S/S") == ("S/S", []), S("S/S"))
check("A/C stays one term", S("A/C") == ("A/C", []), S("A/C"))
check("C2/C4 stays one term", S("C2/C4") == ("C2/C4", []), S("C2/C4"))
check("I/O stays one term", S("I/O") == ("I/O", []), S("I/O"))
check("different letters with a comma stay as typed", S("DEV, OPS") == ("DEV, OPS", []), S("DEV, OPS"))
check("a long form with commas is not split", S("Telemetry, Tracking, and Command") == ("Telemetry, Tracking, and Command", []))
check("a plural is not a form (Plural of... ties them)", S("CDRL/CDRLs") == ("CDRL/CDRLs", []), S("CDRL/CDRLs"))
check("DEV (Dev) reads as before", S("DEV (Dev)") == ("DEV", ["Dev"]) and S("TT&C (TTC)") == ("TT&C", ["TTC"]))
check("a long form in parentheses reads as before", S("Statement of Work (SOW)") == ("Statement of Work (SOW)", []))
check("a plain term reads as before", S("SOW") == ("SOW", []) and S("C(3)") == ("C(3)", []))
check("the pieces are trimmed", S("  DEV  /  Dev  ") == ("DEV", ["Dev"]), S("  DEV  /  Dev  "))
check("a blank piece is dropped", S("DEV/ /Dev") == ("DEV", ["Dev"]), S("DEV/ /Dev"))

import app_gui as A
import effort as E
from openpyxl import load_workbook
d = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(d, "config"); os.makedirs(A.CONFIG_DIR)
A.DB_FILE = os.path.join(d, "acronym_database.csv")

# ---------------------------------------------------------------- the effort list typed in Excel
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel")
L.add_or_update("SOW", Type="Acronym", Definition="Statement of Work")
L.add_or_update("Dev", Type="Acronym", Definition="Development", **{"Used in volumes": "Vol II"})
L.save()
wb = load_workbook(L.path); ws = wb[E.SHEET]
head = [c.value for c in ws[1]]
for term, dfn in (("DEV/Dev", "Development"), ("PoP\nPOP", "Period of Performance"), ("A/C", "Aircraft"),
                  ("OPS or Ops", "Operations")):
    row = [None] * len(head); row[head.index("Term")], row[head.index("Definition")] = term, dfn
    ws.append(row)
wb.save(L.path)
L2 = E.EffortList(L.path); L2.load()
check("DEV/Dev typed in Excel is DEV with the form Dev", "DEV" in L2.rows and L2.alts("DEV") == ["Dev"]
      and "DEV/Dev" not in L2.rows, sorted(L2.rows))
check("a row the form had of its own joins the main term's row", "Dev" not in L2.rows
      and "Vol II" in L2.rows["DEV"]["Used in volumes"], (sorted(L2.rows), L2.rows.get("DEV")))
check("a line break in the cell", L2.alts("PoP") == ["POP"] and "PoP\nPOP" not in L2.rows, sorted(L2.rows))
check("the word or in the cell", L2.alts("OPS") == ["Ops"], sorted(L2.rows))
check("A/C stays one term in the list", "A/C" in L2.rows and L2.alts("A/C") == [])
check("a later draft reads Dev as decided", L2.alt_map().get("Dev") == "DEV" and L2.alt_map().get("POP") == "PoP",
      L2.alt_map())
L2.save()
wb = load_workbook(L2.path); ws = wb[E.SHEET]
cells = [r[0] for r in ws.iter_rows(min_row=2, values_only=True)]
check("nothing he typed is rewritten until the list is saved by the app, which writes the main term",
      "DEV" in cells and "DEV/Dev" not in cells, cells)

# a row of the main term already there and a typed cell naming it: one row, the forms joined
L3 = E.EffortList(os.path.join(d, "Osprey.xlsx"), "Osprey")
L3.add_or_update("DEV", Type="Acronym", Definition="Development", Notes="keep me")
L3.save()
wb = load_workbook(L3.path); ws = wb[E.SHEET]
head = [c.value for c in ws[1]]
row = [None] * len(head); row[head.index("Term")] = "DEV, Dev"; ws.append(row); wb.save(L3.path)
L4 = E.EffortList(L3.path); L4.load()
check("the main term's own row keeps its meaning and gains the form", L4.alts("DEV") == ["Dev"]
      and L4.rows["DEV"]["Definition"] == "Development" and L4.order.count("DEV") == 1, L4.rows.get("DEV"))

# the typed cell first, the term's own row after it: still one row with the form
L5 = E.EffortList(os.path.join(d, "Heron.xlsx"), "Heron")
L5.add_or_update("SOW", Type="Acronym", Definition="Statement of Work")
L5.save()
wb = load_workbook(L5.path); ws = wb[E.SHEET]
head = [c.value for c in ws[1]]
for term, dfn in (("DEV/Dev", ""), ("DEV", "Development")):
    row = [None] * len(head); row[head.index("Term")], row[head.index("Definition")] = term, dfn; ws.append(row)
wb.save(L5.path)
L6 = E.EffortList(L5.path); L6.load()
check("the term's own row after the typed cell keeps the form", L6.alts("DEV") == ["Dev"]
      and L6.rows["DEV"]["Definition"] == "Development" and L6.order.count("DEV") == 1, L6.rows.get("DEV"))

# ---------------------------------------------------------------- The Acronym Database
with open(A.DB_FILE, "w", encoding="utf-8") as f:
    f.write('Term,Definition,Category,Action\n"TT&C/TTC","Telemetry, Tracking, and Command",Acronym,Include\n'
            '"A/C",Aircraft,Acronym,Include\n')
inc = A.load_database()[0]
check("The Acronym Database: TT&C/TTC is TT&C with the form TTC", "TT&C" in inc and (inc.get("TTC") or {}).get("alt_of") == "TT&C"
      and "TT&C/TTC" not in inc, sorted(inc)[:10])
check("The Acronym Database: A/C stays one term", "A/C" in inc)

# ---------------------------------------------------------------- a Word table: line breaks and paragraphs in a cell
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _p(*runs):
    return "<w:p>" + "".join(runs) + "</w:p>"


def _r(t):
    return f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r>'


BR = "<w:r><w:br/></w:r>"


def _docx(path, body):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {W}><w:body>{body}</w:body></w:document>')


def _tr(*cells):
    return "<w:tr>" + "".join(f"<w:tc>{c}</w:tc>" for c in cells) + "</w:tr>"


table = ("<w:tbl>" + _tr(_p(_r("Acronym")), _p(_r("Definition")))
         + _tr(_p(_r("DEV"), BR, _r("Dev")), _p(_r("Development")))                 # a line break inside the paragraph
         + _tr(_p(_r("PoP")) + _p(_r("POP")), _p(_r("Period of Performance")))      # two paragraphs in the cell
         + _tr(_p(_r("SOW")), _p(_r("Statement of Work")))
         + "</w:tbl>")
v1 = os.path.join(d, "Vol 1 Technical.docx")
_docx(v1, _p(_r("Overview")) + table
      + _p(_r("The Statement of Work (SOW) sets the Development (DEV) plan. Dev work follows the SOW."))
      + _p(_r("The Period of Performance (PoP) is five years.")))
import acrfix as F
rep = F.check(v1, [("DEV", "Development"), ("PoP", "Period of Performance"), ("SOW", "Statement of Work")])
rows = dict(rep["table"]["rows"])
check("the volume's Acronyms table: a line break inside the cell gives one term", "DEV" in rows and "DEVDev" not in rows
      and "DEV Dev" not in rows, rows)
check("the volume's Acronyms table: two paragraphs in the cell give one term", "PoP" in rows and "PoP POP" not in rows, rows)
check("the table's forms are listed, not said as missing from it", "Dev" not in rep["table"]["used_not_listed"]
      and "DEV" not in rep["table"]["used_not_listed"] and "PoP" not in rep["table"]["used_not_listed"], rep["table"])

import custdefs
al = custdefs.acronym_list(v1)
check("the volume list (QA/QC): DEV with the form Dev", "DEV" in al["entries"] and al["alts"].get("DEV") == ["Dev"], al)
check("the volume list (QA/QC): PoP with the form POP", al["alts"].get("PoP") == ["POP"], al)

import acrdrafts
_paras, tab = acrdrafts._read(v1)
check("the drafts' table check reads DEV and PoP as the table's terms", "DEV" in tab and "PoP" in tab
      and not any(" " in t or "\n" in t for t in tab), tab)

# ---------------------------------------------------------------- the effort workbook's Acronyms tab
import effortbookacr as EB
x, errs = EB._Acronyms().parse({"Term": "DEV or Dev", "Definition": "Development"}, {})
check("the effort workbook: DEV or Dev is DEV with the form Dev", x and x["term"] == "DEV" and AF.parse_alts(x["alts"]) == ["Dev"], (x, errs))

# ---------------------------------------------------------------- customer lists (Excel, Word) and their lookup
from openpyxl import Workbook
cx = os.path.join(d, "Customer list.xlsx")
wb = Workbook(); ws = wb.active
for r in (("Acronym", "Definition"), ("DEV\nDev", "Development"), ("TT&C/TTC", "Telemetry, Tracking, and Command"),
          ("A/C", "Aircraft"), ("SOW", "Statement of Work")):
    ws.append(r)
wb.save(cx)
pairs = dict(A.parse_client_list(cx))
check("a customer list in Excel: a line break in the cell is read as forms", pairs.get("DEV (Dev)") == "Development"
      and pairs.get("TT&C (TTC)") and pairs.get("A/C") == "Aircraft", pairs)
cw = os.path.join(d, "Customer list.docx")
_docx(cw, "<w:tbl>" + _tr(_p(_r("Acronym")), _p(_r("Definition")))
      + _tr(_p(_r("PoP"), BR, _r("POP")), _p(_r("Period of Performance")))
      + _tr(_p(_r("SOW")), _p(_r("Statement of Work"))) + "</w:tbl>")
pairs = dict(A.parse_client_list(cw))
check("a customer list in Word: a line break in the cell is read as forms", pairs.get("PoP (POP)") == "Period of Performance", pairs)
A.set_client_lists([{"name": "Customer list.xlsx", "rows": [["DEV/Dev", "Development"], ["A/C", "Aircraft"]]}])
check("the customer's meaning reaches every form", A.CLIENT_DB.get("DEV", {}).get("definitions") == ["Development"]
      and A.CLIENT_DB.get("Dev", {}).get("definitions") == ["Development"] and "DEV/Dev" not in A.CLIENT_DB
      and "A/C" in A.CLIENT_DB, sorted(A.CLIENT_DB))
A.set_client_lists([])

print(f"{sum(checks)}/{len(checks)} passed")
if not all(checks):
    sys.exit(1)
