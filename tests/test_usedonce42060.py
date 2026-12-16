"""UO-A (open item 177; claude/stationkeeper-acronyms-direction.md, "Acronyms used only once: written out instead, and
off the list"). His words, 2026-12-16 10:46 MT: "For some acronyms only used once, we don't need to define like first
use. Instead it's just written out. I want to be able to identify which items are used only once and decide if it's
spelled out in that spot or not." His answer UO2 (10:51 MT): "Ask each place, no default".

An acronym is used once when it appears exactly once in the volume, counting every place (running text, tables, text
boxes and figures, headings, captions, headers and footers, the cover) but the table of contents and the volume's own
Acronyms table. Such a place gets one finding, Used once ("once"), never Used before it is spelled out beside it. Its two
answers: Write it out here (the place becomes the meaning alone) or Keep the acronym (a bare one gets "Meaning (TERM)").
Fictional content (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrfix, acrchecks
from docx import Document
from docx.oxml import parse_xml

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
LIST = [("KGS", "Kestrel Ground Station"), ("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle")]
ACR = {"KGS", "KPO", "QRV"}
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def draft(name, build):
    d = Document(); build(d)
    p = os.path.join(tmp, name); d.save(p)
    return p


def table(d, rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            t.cell(i, j).text = c
    return t


def text_box(d, words):
    """A paragraph holding a text box (w:txbxContent) with words, the way Word keeps a drawn box."""
    p = d.add_paragraph("See the box.")
    p._p.append(parse_xml(f'<w:r {W}><w:pict><v:shape xmlns:v="urn:schemas-microsoft-com:vml"><v:textbox>'
                          f'<w:txbxContent><w:p><w:r><w:t>{words}</w:t></w:r></w:p></w:txbxContent>'
                          f'</v:textbox></v:shape></w:pict></w:r>'))


def toc_line(d, words):
    p = d.add_paragraph(words)
    p._p.get_or_add_pPr().append(parse_xml(f'<w:pStyle {W} w:val="TOC1"/>'))


def of(rep, term):
    return [f for f in rep["findings"] if f["term"] == term]


def kinds(rep, term):
    return sorted(f["kind"] for f in of(rep, term))


# 1. a bare single use in the running text: Used once, not Used before it is spelled out
def bare(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs each plan. The Kestrel Ground Station (KGS) is staffed. The KGS links the sites.")
rep = acrfix.check(draft("bare.docx", bare), LIST, None, ACR)
f = of(rep, "KPO")
check("a bare single use is one finding, Used once", kinds(rep, "KPO") == ["once"], rep["findings"])
check("... marked bare, at its place", f and f[0].get("bare") is True and "signs each plan" in f[0]["where"], f)
check("... Write it out here: the acronym becomes the meaning", f and [(e["find"], e["replace"]) for e in f[0]["edits"]]
      == [("KPO", "Kestrel Program Office")], f and f[0]["edits"])
check("... Keep the acronym: the meaning goes in before it", f and [(e["find"], e["replace"]) for e in f[0].get("keep_edits") or []]
      == [("KPO", "Kestrel Program Office (KPO)")], f and f[0].get("keep_edits"))
check("a term used twice is not used once", kinds(rep, "KGS") == [], of(rep, "KGS"))

# 2. spelled out at its one use: Used once, not bare (as 4.155.0's never used again)
def spelled(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The Quick Response Vehicle (QRV) is on call.")
rep = acrfix.check(draft("spelled.docx", spelled), LIST, None, ACR)
f = of(rep, "QRV")
check("spelled out at its one use: Used once, not bare", kinds(rep, "QRV") == ["once"] and f[0].get("bare") is False, f)
check("... Write it out here takes off (QRV)", [(e["find"], e["replace"]) for e in f[0]["edits"]]
      == [("Quick Response Vehicle (QRV)", "Quick Response Vehicle")], f[0]["edits"])
check("... Keep the acronym changes nothing", not f[0].get("keep_edits"), f[0].get("keep_edits"))

# 3. a second use in a text box: not used once
def boxed(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs each plan.")
    text_box(d, "KPO review")
rep = acrfix.check(draft("boxed.docx", boxed), LIST, None, ACR)
check("used again in a text box: not used once (used before it is spelled out)", kinds(rep, "KPO") == ["before"], rep["findings"])

# 4. a second use in a header: not used once
def headed(d):
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs each plan.")
    d.sections[0].header.paragraphs[0].text = "KPO proposal"
rep = acrfix.check(draft("header.docx", headed), LIST, None, ACR)
check("used again in a header: not used once", kinds(rep, "KPO") == ["before"], rep["findings"])

# 5. a second use in a heading: not used once
def heading(d):
    d.add_heading("1 KPO Approach", 1)
    d.add_paragraph("The KPO signs each plan.")
rep = acrfix.check(draft("heading.docx", heading), LIST, None, ACR)
check("used again in a heading: not used once", kinds(rep, "KPO") == ["before"], rep["findings"])

# 6. the table of contents never counts
def toc(d):
    toc_line(d, "1 KPO Approach\t3")
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs each plan.")
rep = acrfix.check(draft("toc.docx", toc), LIST, None, ACR)
check("a line in the table of contents is not a use: used once", kinds(rep, "KPO") == ["once"], rep["findings"])

# 7. the volume's own Acronyms table never counts
def listed(d):
    table(d, [["Acronym", "Definition"], ["KPO", "Kestrel Program Office"]])
    d.add_heading("1 Approach", 1)
    d.add_paragraph("The KPO signs each plan.")
rep = acrfix.check(draft("list.docx", listed), LIST, None, ACR)
check("the volume's Acronyms table is not a use: used once", kinds(rep, "KPO") == ["once"], rep["findings"])

# 8. a single use in a table only is found too; Keep the acronym changes nothing there (a table is never a first use)
def in_table(d):
    d.add_heading("1 Approach", 1)
    table(d, [["Office", "Lead"], ["KPO", "One"]])
rep = acrfix.check(draft("table.docx", in_table), LIST, None, ACR)
f = of(rep, "KPO")
check("a single use in a table: Used once", kinds(rep, "KPO") == ["once"], rep["findings"])
check("... Keep the acronym adds nothing in a table", f and not f[0].get("keep_edits"), f and f[0].get("keep_edits"))

# 9. the figures: a used-once term used again in a picture is not used once; one used only once in a picture is
rep = acrfix.check(draft("bare2.docx", bare), LIST, None, ACR)
rep["figures"] = {"use": {"KPO": 1, "QRV": 1}, "where": {"KPO": ["Figure 2-1"], "QRV": ["Figure 3-4"]}}
acrfix.settle_once(rep)
check("used again in a figure: Used before it is spelled out again", kinds(rep, "KPO") == ["before"], of(rep, "KPO"))
check("... with the fix that spells it out", [(e["find"], e["replace"]) for e in of(rep, "KPO")[0]["edits"]]
      == [("KPO", "Kestrel Program Office (KPO)")], of(rep, "KPO"))
q = of(rep, "QRV")
check("used once, only in a picture: Used once, named by its figure", kinds(rep, "QRV") == ["once"] and q[0].get("figure") == "Figure 3-4"
      and not q[0]["edits"], q)
check("the Changes snapshot still says a bare used-once term is not spelled out first",
      acrchecks.snapshot(acrfix.check(draft("bare3.docx", bare), LIST, None, ACR))["terms"]["KPO"]["spelled_first"] is False)


# 10. the copy: Write it out here and Keep the acronym as tracked changes
def doc_xml(p):
    with zipfile.ZipFile(p) as z:
        return z.read("word/document.xml").decode("utf-8")


src = draft("bare4.docx", bare)
rep = acrfix.check(src, LIST, None, ACR)
f = of(rep, "KPO")[0]
out = acrfix.fix(src, os.path.join(tmp, "out1.docx"), [f])
x = doc_xml(out)
check("Write it out here: KPO deleted and the meaning inserted, tracked", ">KPO</w:delText>" in x
      and ">Kestrel Program Office</w:t>" in x and "<w:ins " in x, x[-1500:])
out = acrfix.fix(src, os.path.join(tmp, "out2.docx"), [dict(f, keep=True)])
x = doc_xml(out)
check("Keep the acronym: the meaning inserted before it, nothing deleted", "Kestrel Program Office (" in x
      and "<w:delText>KPO" not in x, x[-1500:])

print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
