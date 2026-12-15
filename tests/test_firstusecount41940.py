"""4.194.0 (FU2; claude/stationkeeper-acronyms-direction.md, "First use: front matter, headings, an export, and one set
of answers", design 1 and 2, his answers FUD2 and FUD3 of 2026-12-14). First use is judged only in the body paragraphs
of the running text, counted from the first Heading 1 (shown, and movable per volume by its words). Never the first
use: the front matter (cover, title pages), the table of contents (wherever it sits), headers and footers, headings
(any Heading style, Title, Subtitle), captions (the Caption style or Word's caption numbering), tables and text boxes.
A term in any of those is still a use. His words (20:54 MT): "And first uses are never in headers or footers."
Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrfix as F
import firstusestart as FS
import workspace as W
from docx import Document
from docx.oxml import parse_xml

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
WNS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
LIST = [("KGS", "Kestrel Ground Station"), ("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"),
        ("TLM", "Telemetry Link Monitor")]
ACR = {t for t, _d in LIST}


def raw(d, xml):
    body = d.element.body
    sect = body.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")
    (sect.addprevious if sect is not None else body.append)(parse_xml(xml))


def page_break(d):
    raw(d, f'<w:p {WNS}><w:r><w:lastRenderedPageBreak/><w:t>.</w:t></w:r></w:p>')


def toc(d, lines):
    """Word's table of contents: a TOC field over TOC 1 paragraphs."""
    for i, ln in enumerate(lines):
        begin = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h '
                 '</w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>') if i == 0 else ""
        end = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if i == len(lines) - 1 else ""
        raw(d, f'<w:p {WNS}><w:pPr><w:pStyle w:val="TOC1"/></w:pPr>{begin}<w:r><w:t>{ln}</w:t></w:r>{end}</w:p>')


def caption(d, words, styled=True):
    st = '<w:pPr><w:pStyle w:val="Caption"/></w:pPr>' if styled else ""
    raw(d, f'<w:p {WNS}>{st}<w:r><w:t xml:space="preserve">Figure </w:t></w:r><w:fldSimple w:instr=" SEQ Figure \\* ARABIC ">'
           f'<w:r><w:t>1</w:t></w:r></w:fldSimple><w:r><w:t xml:space="preserve"> {words}</w:t></w:r></w:p>')


def box(d, words):
    raw(d, f'<w:p {WNS}><w:r><w:pict><w:txbxContent><w:p><w:r><w:t>{words}</w:t></w:r></w:p></w:txbxContent></w:pict></w:r></w:p>')


def kinds(rep, term):
    return sorted(f["kind"] for f in rep["findings"] if f["term"] == term)


def save(d, name):
    p = os.path.join(tmp, name); d.save(p)
    return p


# ---------------------------------------------------------------- the whole proposal
d = Document()
d.sections[0].header.paragraphs[0].text = "Kestrel Ground Station (KGS) proposal, KPO use only"
d.sections[0].footer.paragraphs[0].text = "QRV and TLM data, Kestrel Program Office (KPO)"
d.add_paragraph("Kestrel Ground Station (KGS) Proposal", style="Title")
d.add_paragraph("A KPO and QRV response", style="Subtitle")
d.add_paragraph("Prepared for the Kestrel Program Office (KPO) by the TLM team.")          # the cover's own text
page_break(d)
d.add_paragraph("Contents", style="TOC Heading")
toc(d, ["1.0 Introduction to the KGS\t3", "1.1 The QRV\t4"])
page_break(d)
d.add_heading("1.0 Introduction", 1)                                                       # page 3: counting starts here
d.add_heading("1.1 The KGS and the QRV", 2)
d.add_paragraph("The Kestrel Ground Station (KGS) is staffed all week. The KGS links each site.")
caption(d, "KPO review layout")
d.add_paragraph("The Kestrel Program Office (KPO) leads each review. The KPO meets weekly.")
caption(d, "Quick Response Vehicle (QRV) spares")
t = d.add_table(rows=2, cols=1); t.cell(0, 0).text = "Item"; t.cell(1, 0).text = "Quick Response Vehicle (QRV)"
box(d, "Quick Response Vehicle (QRV) parked")
d.add_paragraph("The QRV carries spares to each site.")
d.add_paragraph("Each Telemetry Link Monitor (TLM) report is read daily. The TLM flags a fault.")
whole = save(d, "Kestrel_VolI_draft_v1.docx")
rep = F.check(whole, LIST, None, ACR)

check("spelled out at its first body use after a title, subtitle, cover, TOC and heading used it first: no finding",
      kinds(rep, "KGS") == [], rep["findings"])
check("... and a cover that spells out KPO does not count as spelling it out, nor a caption using it first",
      kinds(rep, "KPO") == [], rep["findings"])
qrv = [f for f in rep["findings"] if f["term"] == "QRV"]
check("spelled out only in a caption, a table and a text box: its first body use is used before it is spelled out",
      [f["kind"] for f in qrv] == ["before"] and "carries spares" in qrv[0]["where"] and not qrv[0]["spelled"], qrv)
check("the cover's spelled-out TLM is not a first spelling: the body's spelling is not 'spelled out again'",
      kinds(rep, "TLM") == [], rep["findings"])
check("every one of them is still a use: title, subtitle, cover, TOC, headings, captions, table and body",
      rep["use"].get("KGS", 0) >= 5 and rep["use"].get("QRV", 0) >= 6, rep["use"])
check("a use in a header or a footer is still a use (counted), never a first use",
      rep["use"].get("TLM", 0) >= 4 and rep["use"].get("KPO", 0) >= 7, rep["use"])
st = rep.get("start") or {}
check("Counted from: the first Heading 1, with its page", st.get("how") == "heading1" and st.get("words") == "1.0 Introduction"
      and st.get("page") == 3, st)
check("... its first use is the body paragraph, not the title", "Kestrel Ground Station (KGS) is staffed" in
      F.draft_text(whole).split("\n")[rep["first_at"]["KGS"]["para"] - 1], rep["first_at"])

# ---------------------------------------------------------------- the start moved (per volume, by its words)
moved = F.check(whole, LIST, None, ACR, start="The Kestrel Program Office (KPO) leads each review. The KPO meets weekly.")
st = moved["start"]
check("a start moved by hand is kept by its words and said so", st.get("how") == "chosen" and "leads each review" in st["words"], st)
check("... a term spelled out before the start is no longer judged there (the KGS paragraph is front matter now)",
      kinds(moved, "KGS") == [] and moved["use"].get("KGS") == rep["use"].get("KGS"), moved["findings"])
check("... the start's own paragraph counts", kinds(moved, "KPO") == [], moved["findings"])
gone = F.check(whole, LIST, None, ACR, start="Words this draft no longer holds")
check("a start whose words are gone goes back to the first Heading 1 and says so",
      gone["start"].get("how") == "gone" and gone["start"].get("words") == "1.0 Introduction", gone["start"])

# ---------------------------------------------------------------- no Heading 1: from the start
d = Document()
d.add_paragraph("The Kestrel Ground Station (KGS) is staffed all week.")
d.add_paragraph("The KGS links each site.")
none = F.check(save(d, "none.docx"), LIST, None, ACR)
check("no Heading 1: counted from the start, and said so", none["start"].get("how") == "none" and none["start"].get("para") == 1,
      none["start"])
check("... and first use works as before", kinds(none, "KGS") == [], none["findings"])

# ---------------------------------------------------------------- a Heading 1 over the table of contents is not the start
d = Document()
d.add_paragraph("Kestrel Ground Station (KGS) cover")
d.add_heading("Table of Contents", 1)
toc(d, ["1.0 Scope of the KGS\t2"])
d.add_heading("1.0 Scope", 1)
d.add_paragraph("The KGS links each site.")
tocd = F.check(save(d, "toc_h1.docx"), LIST, None, ACR)
check("a Heading 1 that heads the table of contents is passed over", tocd["start"].get("words") == "1.0 Scope", tocd["start"])
check("... so the cover's spelling does not count and the body's KGS is used before it is spelled out",
      kinds(tocd, "KGS") == ["before"], tocd["findings"])

# ---------------------------------------------------------------- Word's outline level 1 is a Heading 1 too
d = Document()
d.add_paragraph("Kestrel Ground Station (KGS) cover")
raw(d, f'<w:p {WNS}><w:pPr><w:outlineLvl w:val="0"/></w:pPr><w:r><w:t>Section A Overview</w:t></w:r></w:p>')
d.add_paragraph("The KGS links each site.")
ol = F.check(save(d, "outline.docx"), LIST, None, ACR)
check("a paragraph at outline level 1 starts the count", ol["start"].get("words") == "Section A Overview"
      and kinds(ol, "KGS") == ["before"], (ol["start"], ol["findings"]))

# ---------------------------------------------------------------- a caption by its numbering alone
d = Document()
d.add_heading("1.0 Scope", 1)
caption(d, "Kestrel Ground Station (KGS) layout", styled=False)
d.add_paragraph("The KGS links each site.")
cap = F.check(save(d, "cap.docx"), LIST, None, ACR)
check("a paragraph holding Word's caption numbering (SEQ) is a caption, even unstyled", kinds(cap, "KGS") == ["before"], cap["findings"])

# ---------------------------------------------------------------- the start, kept per volume
ws = W.Workspace(os.path.join(tmp, "ws"), "Kestrel")
check("no start kept: None", FS.get(ws, "Volume I") is None)
FS.put(ws, "Volume I", "  The Kestrel Program   Office (KPO) leads each review. ")
check("a start is kept per volume by its words", FS.get(ws, "Volume I") == "The Kestrel Program Office (KPO) leads each review."
      and FS.get(ws, "Volume II") is None)
FS.put(ws, "Volume I", None)
check("... and taken back to the first Heading 1", FS.get(ws, "Volume I") is None)
check("the line above the findings", FS.line({"how": "heading1", "words": "1.0 Introduction", "page": 5})
      == 'Counted from: "1.0 Introduction" (page 5)', FS.line({"how": "heading1", "words": "1.0 Introduction", "page": 5}))
check("... with no page known, no page", FS.line({"how": "heading1", "words": "1.0 Introduction"}) == 'Counted from: "1.0 Introduction"')
check("... with no Heading 1", FS.line({"how": "none", "para": 1}) == "No Heading 1 found: counted from the start")
check("... gone", FS.line({"how": "gone", "words": "1.0 Introduction"}).startswith("The paragraph you counted from is gone"))
check("the paragraphs offered as a start skip the TOC, tables, text boxes and empty lines",
      [c[1] for c in FS.choices(whole)][:2] == ["Kestrel Ground Station (KGS) Proposal", "A KPO and QRV response"]
      and not any("Introduction to the KGS" in c[1] for c in FS.choices(whole)), FS.choices(whole)[:6])

print(f"\n{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
