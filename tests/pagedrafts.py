"""Made-up drafts with page numbers set each way a person sets them (4.349.0): for test_pagenum43490, test_pagecheck43490
and qt_pagenums43490. Not a test itself."""
import os, tempfile
from docx import Document
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from prodengine.engine.ops import word_ops as WO
from prodengine.engine.pkg import Package


def field(p, instr, shown):
    for kind in ("begin", "instr", "separate", "text", "end"):
        r = p.add_run()
        if kind == "instr":
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; r._r.append(it)
        elif kind == "text":
            r.text = shown
        else:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); r._r.append(fc)

def footer(sec, *bits):
    f = sec.footer; f.is_linked_to_previous = False
    p = f.paragraphs[0]
    for b in bits:
        field(p, *b) if isinstance(b, tuple) else p.add_run(b)

def numbered(sec, **kw):
    sp = sec._sectPr
    for x in sp.findall(qn("w:pgNumType")):
        sp.remove(x)
    if kw:
        el = OxmlElement("w:pgNumType")
        for k, v in kw.items():
            el.set(qn("w:" + k), v)
        sp.find(qn("w:cols")).addprevious(el)

def draft(*sections, look="decimal"):
    """sections: (heading, style, footer bits, pgNumType)."""
    path = os.path.join(tempfile.mkdtemp(prefix="pn_"), "Kestrel Volume II draft.docx")
    d = Document(); d.add_paragraph("Kestrel Ground Segment", "Title")
    for head, style, bits, nums in sections:
        s = d.add_section(WD_SECTION.NEW_PAGE)
        d.add_paragraph(head, style); d.add_paragraph("The work is planned, staffed and controlled. " * 3)
        footer(s, *bits); numbered(s, **nums)
    d.save(path)
    pk = Package(path)
    WO.op_heading_numbering(pk, [((st, look if st == "Heading 1" else f, *rest)) for st, f, *rest in WO.HEADING_LEVELS])
    with open(path, "wb") as f:
        f.write(pk.to_bytes())
    return path

PAGE = ("PAGE", "1")
RIGHT = {"start": "1", "chapStyle": "1"}
