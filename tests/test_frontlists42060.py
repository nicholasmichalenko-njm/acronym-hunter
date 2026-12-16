"""4.206.0 (FL-A, open item 174; his answer CF2 of 2026-12-16 09:30 MT, "Skip list tables by their heading"): in our
drafts a table whose top row names Acronym, Abbreviation, Unit, Symbol or Measurement gives no finds, wherever it sits.
Every such table is read as the volume's own list (Show: Differs), and its meanings are still offered as suggestions.
A table of other words still gives finds; the customer's documents keep reading their lists. Fictional Kestrel terms."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import listtables as LT

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---------------------------------------------------------------- which top row names a list
H = LT.is_head
check("Acronym | Definition", H(["Acronym", "Definition"]))
check("a numbered first column: No. | Acronym | Meaning", H(["No.", "Acronym", "Meaning"]))
check("Acronyms and Abbreviations across the row", H(["Acronyms and Abbreviations"]))
check("Abbreviation | Meaning", H(["Abbreviation", "Meaning"]))
check("Unit | Meaning", H(["Unit", "Meaning"]))
check("Units of Measure | Meaning", H(["Units of Measure", "Meaning"]))
check("Symbol | Description", H(["Symbol", "Description"]))
check("List of Symbols", H(["List of Symbols"]))
check("Measurements | Meaning", H(["Measurements", "Meaning"]))
check("Units & Symbols", H(["Units & Symbols", "Meaning"]))
check("a price table's Unit Price is not a list", not H(["Item", "Unit Price", "Quantity"]))
check("Business Unit is not a list", not H(["Business Unit", "Lead"]))
check("Terms | Definition is not a list (counted by the top row's words only)", not H(["Terms", "Definition"]))
check("Requirement | Response is not a list", not H(["Requirement", "Response"]))
check("an empty top row is not a list", not H([]) and not H(["", ""]))
check("Item | Unit | Qty is not a list", not H(["Item", "Unit", "Qty", "Unit Price"]))
check("Parameter | Measurement | Threshold is not a list", not H(["Parameter", "Measurement", "Threshold"]))
check("CLIN | Units is not a list", not H(["CLIN", "Units"]))
check("Unit | Commander is not a list", not H(["Unit", "Commander"]))
check("No. | Symbol | Description is a list", H(["No.", "Symbol", "Description"]))
check("the term column after a number column", LT.term_column(["No.", "Acronym", "Meaning"]) == 1
      and LT.term_column(["Acronym", "Definition"]) == 0)
check("a passage label from a list table", LT.is_label("Vol.docx (section 'Front', list table, para 3-9)")
      and LT.is_label("Vol.docx (list table, para 3-9)") and not LT.is_label("Vol.docx (table, para 3-9)"))

# ---------------------------------------------------------------- a draft with lists at the front
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _p(*runs, style=None):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{ppr}{''.join(runs)}</w:p>"


def _r(t):
    return f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r>'


def _tr(*cells):
    return "<w:tr>" + "".join(f"<w:tc>{_p(_r(c))}</w:tc>" for c in cells) + "</w:tr>"


def _tbl(*rows):
    return "<w:tbl>" + "".join(_tr(*r) for r in rows) + "</w:tbl>"


def _docx(path, body):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {W}><w:body>{body}</w:body></w:document>')


import app_gui as A
d = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(d, "config"); os.makedirs(A.CONFIG_DIR)
A.DB_FILE = os.path.join(d, "acronym_database.csv")

front = (_p(_r("Acronyms and Abbreviations"), style="Heading1")
         + _tbl(("Acronym", "Definition"), ("KTRS", "Kestrel Tracking Relay Station"), ("QZVF", "Quartz Verification Facility"),
                ("SOW", "Statement of Work"))
         + _p(_r("Units of Measure"), style="Heading1")
         + _tbl(("Unit", "Meaning"), ("kHz", "kilohertz"), ("XRBU", "Xeric Radiance Base Unit"))
         + _p(_r("Interfaces"), style="Heading1")
         + _tbl(("Item", "Unit Price", "Quantity"), ("PLVX relay", "100", "2"))
         + _p(_r("1. Technical Approach"), style="Heading1")
         + _p(_r("The Kestrel Tracking Relay Station (KTRS) meets the SOW. The KTRS crew logs the MNWQ data.")))
draft = os.path.join(d, "Vol 1 Technical.docx")
_docx(draft, front)
cust = os.path.join(d, "Kestrel RFP.docx")
_docx(cust, front)

chunks, _sk, err = A.scan_file(draft, lambda m: None, 1, 1)
labels = [c[0] for c in chunks]
check("the scan reads without an error", err is None, err)
check("the two list tables are their own passages, marked as list tables",
      sum(1 for l in labels if LT.is_label(l)) == 2, labels)
check("the price table is read as a table, not a list", any(", table, " in l and "list table" not in l for l in labels), labels)
check("a list table's passage is a table to first use (loc_kind)", all(A.loc_kind(l) == "table" for l in labels if LT.is_label(l)))

ours = {os.path.normcase(os.path.abspath(draft))}
got = A.analyze_batch([draft], lambda m: None, ours=ours)
check("our draft: a term only in the Acronyms table at the front is not found", "QZVF" not in got, sorted(got))
check("our draft: a term only in the Units table is not found", "XRBU" not in got, sorted(got))
check("our draft: a table of other words still gives finds", "PLVX" in got, sorted(got))
check("our draft: the text after the lists is read as before", "MNWQ" in got and "KTRS" in got, sorted(got))
k = got.get("KTRS") or {}
check("our draft: the list's term is counted only where the text uses it",
      not any(LT.is_label(l) for l in k.get("locations") or ()), k.get("locations"))
sw = (got.get("SOW") or {}).get("text_defs") or []
check("our draft: the list's meaning is still offered as a suggestion", any("Statement of Work" in str(x) for x in sw), sw)

got_c = A.analyze_batch([cust], lambda m: None)
check("a customer's document keeps reading its lists", "QZVF" in got_c and "XRBU" in got_c, sorted(got_c))
got_n = A.analyze_batch([draft], lambda m: None)
check("with no effort to say it is ours, a file is read as before", "QZVF" in got_n, sorted(got_n))

# ---------------------------------------------------------------- the volume's own list: every list table
import acrfix as F
rep = F.check(draft, [("KTRS", "Kestrel Tracking Relay Station"), ("SOW", "Statement of Work"), ("kHz", "kilohertz")])
rows = dict(rep["table"]["rows"])
check("every list table is read as the volume's own list", {"KTRS", "QZVF", "SOW", "kHz", "XRBU"} <= set(rows), rows)
check("the price table is not part of the volume's list", "PLVX relay" not in rows, rows)
unl = {f["term"] for f in rep["findings"] if f["kind"] == "unlisted"}
check("the draft check says no unlisted term from the Units table", "XRBU" not in unl and "QZVF" not in unl, unl)
check("the draft check still says an unlisted term in the text", "MNWQ" in unl, unl)
check("a unit in the Units table is not said as missing from the table", "kHz" not in rep["table"]["used_not_listed"], rep["table"])

import acrdrafts
_paras, tab = acrdrafts._read(draft)
check("the drafts' table check reads the Units table too", "XRBU" in tab and "KTRS" in tab, tab)
check("the drafts' text leaves the list tables out", not any("QZVF" in t for _n, t in _paras), _paras)

num = os.path.join(d, "Vol 3 Numbered.docx")
_docx(num, _tbl(("No.", "Acronym", "Meaning"), ("1", "KTRS", "Kestrel Tracking Relay Station"))
      + _tbl(("Layout", "x"), ("in", "x")).replace("<w:tc><w:p><w:r><w:t xml:space=\"preserve\">in</w:t></w:r></w:p></w:tc>",
             "<w:tc>" + _tbl(("Abbreviation", "Meaning"), ("PDRX", "Preliminary Design Review X")) + "<w:p/></w:tc>")
      + _p(_r("The KTRS and the PDRX meet.")))
rep = F.check(num, [("KTRS", "Kestrel Tracking Relay Station")])
rows = dict(rep["table"]["rows"])
check("a numbered list table gives its terms, not its numbers", rows.get("KTRS") == "Kestrel Tracking Relay Station"
      and "1" not in rows, rows)
check("a list table inside a layout table is still the volume's list", "PDRX" in rows, rows)
_paras, tab = acrdrafts._read(num)
check("the drafts' table check reads a numbered list's terms", tab.get("KTRS") == "Kestrel Tracking Relay Station", tab)
got = A.analyze_batch([num], lambda m: None, ours={os.path.normcase(os.path.abspath(num))})
sw = (got.get("KTRS") or {}).get("text_defs") or []
check("a numbered list's meaning is offered as a suggestion", any("Kestrel Tracking" in str(x) for x in sw), sw)

# ---------------------------------------------------------------- which files are ours in an effort
import types
vols = os.path.join(d, "Kestrel", "Volumes"); os.makedirs(vols)
inv = os.path.join(vols, "Vol 2 Management.docx"); _docx(inv, front)
import effortfolders as EF
_orig = EF.folder
EF.folder = lambda epath, kind, make=True: vols if kind == "volumes" else _orig(epath, kind, make)
s = types.SimpleNamespace(effort=types.SimpleNamespace(name="Kestrel"), efforts={"Kestrel": {"path": os.path.join(d, "Kestrel")}},
                          ws=None, volumes=lambda: [{"files": ["Not read here.docx", "Vol 1 Technical.docx"]}],
                          path_for=lambda f: None if f.startswith("Not") else os.path.join(d, f))
mine = LT.ours(s, [draft, inv, cust])
EF.folder = _orig
check("one of the effort's volumes is ours", os.path.normcase(os.path.abspath(draft)) in mine, mine)
check("a file in the effort's Volumes folder is ours", os.path.normcase(os.path.abspath(inv)) in mine, mine)
check("a customer's document is not ours", os.path.normcase(os.path.abspath(cust)) not in mine, mine)
check("with no effort open nothing is ours", LT.ours(types.SimpleNamespace(effort=None), [draft]) == set())

print(f"{sum(checks)}/{len(checks)} passed")
if not all(checks):
    sys.exit(1)
