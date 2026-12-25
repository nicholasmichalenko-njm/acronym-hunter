"""RF-5 (4.346.0, open item 270; claude/stationkeeper-cross-references-direction.md, "References that hold, ranges, and fields
by what they do", point 8): the field check in Copy Review, kind Fields. It reports and never fixes: a field that names a
style the draft does not have, a missing bookmark or property, a link to an outside file, a date that changes each time the
file opens, a file name or path the customer would see, and a field that prints an error. The body, tables, text boxes,
headers, footers and notes are read; what Cross-references already lists is not listed twice. Made-up Kestrel drafts."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SK_SANDBOX_TEMP", "temp_fieldcheck")
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
import fieldcheck as F
import ruleset as RS
import techedit as T
import techeditdocx as TD
import worklines as WL
from tests.pefix.fixtures_doc import Builder

ok = []
def check(name, cond, detail=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))

d = tempfile.mkdtemp(prefix="fields_")
N = [0]
def draft(*fields, extra=None):
    """A draft with a heading, a first paragraph, then "Kestrel <field>." for each (code, shown)."""
    N[0] += 1
    b = Builder()
    b.p("Operations", "Heading 1"); b.p("The Kestrel team runs the station.")
    for code, shown in fields:
        p = b.p("Kestrel "); b.field(p, code, shown); p.add_run(".")
    if extra:
        extra(b)
    path = os.path.join(d, f"Kestrel_{N[0]}.docx"); b.doc.save(path)
    return path
def rules(*fields, extra=None, **k):
    return [f["rule"] for f in F.findings(draft(*fields, extra=extra), **k)]
def one(*fields, extra=None, **k):
    fs = F.findings(draft(*fields, extra=extra), **k)
    return fs[0] if len(fs) == 1 else {"rule": f"{len(fs)}: {[(f['rule'], f['why']) for f in fs]}", "hit": "", "why": "", "fix": "", "section": "", "para": -9, "start": 0, "sentence": ""}

# ------------------------------------------------------------ each kind, and its fine twin
f = one(('STYLEREF "AA Volume Title"', "Volume I"))
check("a style the draft does not have", f["rule"] == "field_style" and "AA Volume Title" in f["why"], f)
check("... where it is, and what it shows", f["para"] == 2 and f["start"] == 8 and f["hit"] == "Volume I" and f["section"] == "Operations"
      and f["sentence"] == "Kestrel Volume I.", f)
check("a style it has, by name in any case, by number, or with switches", rules(('STYLEREF "heading 1"', "Operations"), ("STYLEREF 1 \\s", "1"),
      ('STYLEREF "Heading 1" \\n', "1"), ("STYLEREF Caption", "x")) == [])
def alias(b):
    a = OxmlElement("w:aliases"); a.set(qn("w:val"), "H1,Section Head"); b.doc.styles["Heading 1"].element.insert(1, a)
check("... or by its other name", rules(('STYLEREF "Section Head"', "Operations"), extra=alias) == [])
f = one(('TOC \\h \\z \\t "Heading 1,1,AA Appendix,2"', "Operations"))
check("a table of contents that lists a style the draft does not have", f["rule"] == "field_style" and "AA Appendix" in f["why"] and "Heading 1" not in f["why"].split(" Its code")[0], f)
f = one(('TOC \\o "1-3" \\b Part_Two', "Operations"))
check("a table of contents over a bookmark that is gone", f["rule"] == "field_missing" and "Part_Two" in f["why"], f)
f = one(('DOCPROPERTY "Contract Number"', "KS-100"))
check("a document property the draft does not have", f["rule"] == "field_missing" and "Contract Number" in f["why"], f)
check("... one every Word file has is fine", rules(("DOCPROPERTY Title", "Kestrel"), ('DOCPROPERTY "Company" \\* MERGEFORMAT', "Kestrel")) == [])
def custom(b):
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    x = ('<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" xmlns:vt="http://schemas.openxmlformats.org/'
         'officeDocument/2006/docPropsVTypes"><property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Contract Number">'
         '<vt:lpwstr>KS-100</vt:lpwstr></property></Properties>').encode()
    pk = b.doc.part.package
    pk.relate_to(Part(PackURI("/docProps/custom.xml"), "application/vnd.openxmlformats-officedocument.custom-properties+xml", x, pk),
                 "http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties")
check("... nor one the draft has", rules(('DOCPROPERTY "contract number"', "KS-100"), extra=custom) == [])
for code in ('LINK Excel.Sheet.12 "C:\\\\Kestrel\\\\Costs.xlsx" "Sheet1!R1C1" \\a', 'INCLUDETEXT "Costs.docx"', 'INCLUDEPICTURE "S:\\\\Kestrel\\\\Antenna.png" \\d',
             'HYPERLINK "file:///S:/Kestrel/Costs.xlsx"', 'HYPERLINK "Costs.xlsx"'):
    f = one((code, "Costs"))
    check(f"an outside file: {code[:28]}", f["rule"] == "field_outside" and ("Costs" in f["why"] or "Antenna" in f["why"]) and "\\\\" not in f["why"].split(" Its code")[0], f)
check("a web or mail address is not an outside file", rules(('HYPERLINK "https://example.com/a"', "a"), ('HYPERLINK "mailto:a@example.com"', "a")) == [])
def links(b):
    rid = b.doc.part.relate_to("file:///S:/Kestrel/Costs.xlsx", RT.HYPERLINK, is_external=True)
    web = b.doc.part.relate_to("https://example.com", RT.HYPERLINK, is_external=True)
    for attr, v in ((qn("r:id"), rid), (qn("r:id"), web), (qn("w:anchor"), "No_Such_Place"), (qn("w:anchor"), "_top")):
        p = b.p("Open "); h = OxmlElement("w:hyperlink"); h.set(attr, v); h.append(parse_xml('<w:r xmlns:w="%s"><w:t>costs</w:t></w:r>' % qn("w:p")[1:].split("}")[0])); p._p.append(h)
check("a link Word keeps without a field: the file, and the place that is gone", rules(extra=links) == ["field_outside", "field_missing"], rules(extra=links))
f = one(('DATE \\@ "MMMM d, yyyy"', "March 3, 2027"))
check("a date that changes each time the file opens", f["rule"] == "field_date" and f["hit"] == "March 3, 2027", f)
check("... and a time", rules(("TIME", "9:00")) == ["field_date"])
check("a saved or created date does not", rules(("SAVEDATE", "x"), ("CREATEDATE", "x"), ("PRINTDATE", "x")) == [])
f = one(("FILENAME \\p", "C:\\Kestrel\\Vol1.docx"))
check("a file's path", f["rule"] == "field_name" and "path" in f["why"], f)
check("... and its name alone", one(("FILENAME", "Vol1.docx"))["rule"] == "field_name")
f = one(('STYLEREF "Heading 1"', "Error! No text of specified style in document."))
check("a field that prints an error", f["rule"] == "field_error" and "No text of specified style" in f["why"], f)
f = one(('STYLEREF "AA Volume Title"', "Error! No text of specified style in document."))
check("one finding for one field: the reason before the error it shows", f["rule"] == "field_style" and "Error!" in f["why"], f)
check("... and with that rule off, the error is still said", rules(('STYLEREF "AA Volume Title"', "Error! No text of specified style in document."),
      on=lambda r: r != "field_style") == ["field_error"])
check("fine fields give nothing", rules(("PAGE", "3"), ("NUMPAGES", "9"), ("SEQ Table \\* ARABIC", "1"), ("= 2 + 2", "4")) == [])
check("a word such as Error in the text is not a field's error", rules(extra=lambda b: b.p("Error! The operator sees this word.")) == [])

# ------------------------------------------------------------ not listed twice
check("what Cross-references lists in the body is left to it", rules(("REF _Ref1 \\h", "Error! Reference source not found."), ("PAGEREF _Ref1", "Error! Bookmark not defined."),
      ("HYPERLINK \\l _Ref1", "x")) == [])
def toc(b):
    p = b.p(); el = p._p
    def add(run):
        el.append(run)
    def fc(t):
        r = OxmlElement("w:r"); c = OxmlElement("w:fldChar"); c.set(qn("w:fldCharType"), t); r.append(c); return r
    def it(t):
        r = OxmlElement("w:r"); c = OxmlElement("w:instrText"); c.text = t; r.append(c); return r
    def tx(t):
        r = OxmlElement("w:r"); c = OxmlElement("w:t"); c.text = t; r.append(c); return r
    for r in (fc("begin"), it(' TOC \\o "1-3" '), fc("separate")):
        add(r)
    for k in range(3):
        for r in (tx("Operations "), fc("begin"), it(f" PAGEREF _Toc{k} "), fc("separate"), tx("Error! Bookmark not defined."), fc("end")):
            add(r)
        el = b.p()._p
    add(fc("end"))
check("a table of contents with errors on its lines is one finding", rules(extra=toc) == ["field_error"], rules(extra=toc))

# ------------------------------------------------------------ everywhere in the draft
def header(b):
    s = b.doc.sections[0]
    b.field(s.header.paragraphs[0], 'STYLEREF "AA Volume Title"', "Volume I")
    b.field(s.footer.paragraphs[0], "REF _Ref1 \\h", "Table 1")
    s2 = b.doc.add_section(); s2.header.is_linked_to_previous = False
    b.field(s2.header.paragraphs[0], 'STYLEREF "AA Volume Title"', "Volume I")
fs = F.findings(draft(extra=header))
check("a header and a footer are read; the same field in two headers is one finding", [(f["rule"], f["section"]) for f in fs] == [("field_style", "Header"), ("field_missing", "Footer")], fs)
check("... that says so, and is put on the first words of the draft", "2 headers" in fs[0]["why"] and fs[0]["para"] == 0 and fs[0]["start"] == fs[0]["end"] == 0, fs[0])
def footnotes(b):
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    one_ = '<w:footnote w:id="%d"><w:p><w:fldSimple w:instr=" STYLEREF &quot;AA Volume Title&quot; "><w:r><w:t>Volume I</w:t></w:r></w:fldSimple></w:p></w:footnote>'
    x = f'<w:footnotes xmlns:w="{w}">{one_ % 1}{one_ % 2}</w:footnotes>'.encode()
    b.doc.part.relate_to(Part(PackURI("/word/footnotes.xml"), "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml", x, b.doc.part.package),
                         "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes")
f = one(extra=footnotes)
check("the same field in two footnotes is one finding that says how many", f["why"].startswith("In the footnotes, 2 times. "), f)
def cell(b):
    t = b.doc.add_table(1, 1); b.field(t.rows[0].cells[0].paragraphs[0], "FILENAME", "Vol1.docx")
check("a table is read", rules(extra=cell) == ["field_name"])
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
def box(b):
    fld = '<w:txbxContent><w:p><w:fldSimple w:instr=" FILENAME "><w:r><w:t>Vol1.docx</w:t></w:r></w:fldSimple></w:p></w:txbxContent>'
    b.p("Kestrel ")._p.append(parse_xml(f'<w:r xmlns:w="{W}" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:AlternateContent>'
                                        f'<mc:Choice Requires="wps">{fld}</mc:Choice><mc:Fallback><w:pict>{fld}</w:pict></mc:Fallback></mc:AlternateContent></w:r>'))
check("a text box is read once, though Word stores it twice", rules(extra=box) == ["field_name"], rules(extra=box))
def gone(b):
    p = b.p("Kestrel "); b.field(p, "FILENAME", "Vol1.docx")
    dl = OxmlElement("w:del"); rs = [r for r in p._p.findall(qn("w:r"))][1:]
    p._p.append(dl)
    for r in rs:
        dl.append(r)
check("a field in a tracked deletion is left alone", rules(extra=gone) == [])
def nested(b):
    p = b.p("Kestrel ")
    p._p.append(parse_xml(f'<w:r xmlns:w="{W}"><w:fldChar w:fldCharType="begin"/></w:r>'))
    p._p.append(parse_xml(f'<w:r xmlns:w="{W}"><w:instrText> STYLEREF "</w:instrText></w:r>'))
    b.field(p, "DOCPROPERTY Title", "Heading 1")
    for x in ('<w:instrText>" </w:instrText>', '<w:fldChar w:fldCharType="separate"/>', "<w:t>Operations</w:t>", '<w:fldChar w:fldCharType="end"/>'):
        p._p.append(parse_xml(f'<w:r xmlns:w="{W}">{x}</w:r>'))
check("a style named by another field is not guessed at", rules(extra=nested) == [], rules(extra=nested))
def lock(b):
    p = b.p("Kestrel "); b.field(p, "DATE", "March 3, 2027"); next(p._p.iter(qn("w:fldChar"))).set(qn("w:fldLock"), "true")
check("a locked date does not change, so it is fine", rules(extra=lock) == [])

# ------------------------------------------------------------ Copy Review, Rules and the edited copy
IDS = ("field_style", "field_missing", "field_outside", "field_date", "field_name", "field_error")
p = draft(("FILENAME", "Vol1.docx"), ("DATE", "March 3, 2027"))
for lv in T.LEVELS:
    got = [f["rule"] for f in T.review(p, lv) if f["group"] == "Field codes"]
    check(f"Copy Review lists them at {lv}", got == ["field_name", "field_date"], got)
check("a rule turned off drops its findings", [f["rule"] for f in T.review(p, "full", {"off": ["field_date"]}) if f["group"] == "Field codes"] == ["field_name"])
got = [f for f in T.review(p) if f["group"] == "Field codes"]
out = os.path.join(d, "out.docx"); n = TD.write(p, got, out)
check("accepted, each is a comment in the copy and changes no words", n["comments"] == 2 and n["changes"] == 0 and n["skipped"] == 0, n)
hp = draft(extra=header); got = [f for f in T.review(hp) if f["group"] == "Field codes"]
n = TD.write(hp, got, os.path.join(d, "out2.docx"))
check("... a header's too, on the first words", n["comments"] == 2 and n["skipped"] == 0, n)
cfg = os.path.join(d, "cfg"); os.makedirs(cfg)
check("each has its row on Rules, in its own words", all(RS.get(cfg, i) and RS.get(cfg, i)["text"] != T.RULE[i]["finds"] for i in IDS), [RS.get(cfg, i) for i in IDS][:1])
on_line = {r: line for _j, line, _w, rs in WL.CHECKED for r in rs}
check("each counts on one line of Complete means", {i: on_line.get(i) for i in IDS} == {"field_style": "xrefs", "field_missing": "xrefs", "field_error": "xrefs",
      "field_outside": "behind", "field_date": "behind", "field_name": "behind"})
n = sum(ok)
print(f"FIELD CHECK {'PASS' if n == len(ok) else 'FAIL'} ({n}/{len(ok)})")
sys.exit(0 if n == len(ok) else 1)
