"""Page numbers read as Word shows them (4.349.0, XP-1 of open item 272): I-4 with headings numbered I, II, III; a section
number that is there twice; a page number built by hand in the footer. Made-up drafts."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SK_SANDBOX_TEMP", "temp_pagenum")
import copy, shutil
from docx import Document
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from prodengine.engine import safewrite
from prodengine.engine.ordered import check_order
from prodengine.engine.ops import word_ops as WO
from prodengine.engine.pkg import Package
from prodengine.pe import pagenum as PN, rules as R, sections as S
import pageplan as PP
import templatesample as TSM
import structparts as SP

ok = []
def check(name, cond, detail=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail != "" and not cond else ""))

SEC = {"fmt": "decimal", "restart": "each", "start_at": 1, "chapter_level": 1, "separator": "hyphen"}
APP = dict(SEC, chapter_level=7)

def std_with(look=None, **body):
    std = R.resolve(R.COMPANY)
    std["heading_numbering"] = {"on": bool(look), "levels": [
        {"style": s, "fmt": look if (look and s == "Heading 1") else f, "text": t, "number_at": 0, "text_at": .5, "restart": r}
        for s, f, t, _a, _b, r in WO.HEADING_LEVELS]}
    std["pagination"] = copy.deepcopy(std["pagination"])
    next(p for p in std["pagination"]["parts"] if p["key"] == "body")["numbers"].update(body)
    return std

# ------------------------------------------------------------------ reading a number
check("4-39", PN.read(SEC, 39, 4) == "4-39")
check("I-4 when Heading 1 is numbered I, II, III", PN.read(SEC, 4, 1, {1: ("upperRoman", 1)}) == "I-4", PN.read(SEC, 4, 1, {1: ("upperRoman", 1)}))
check("A-1 for an appendix", PN.read(APP, 1, 1) == "A-1")
check("the mark between", PN.read(dict(SEC, separator="emDash"), 2, 3) == "3\u20142")
check("no numbers, no text", PN.read(None, 1) == "" and PN.read({}, 1) == "")
check("letters past Z are AA, BB as Word writes them", PN.text(27, "upperLetter") == "AA" and PN.text(28, "lowerLetter") == "bb")
check("roman in both cases", PN.text(14, "lowerRoman") == "xiv" and PN.text(39, "upperRoman") == "XXXIX")
h = PN.heads(std_with("upperRoman"))
check("the standard's heading numbers", h[1] == ("upperRoman", 1) and h[7][0] == "upperLetter", h)
check("heading numbering off: 1, 2, 3 and A, B, C", PN.heads(std_with())[1][0] == "decimal")

# every place that writes a sample says the same
check("the structure's pages: I-4", PP.number(SEC, 4, 1, h) == "I-4" and PP.number(SEC, 4, 1) == "1-4")
check("the template sample: I-1", TSM.page_number(SEC, h) == "I-1" and TSM.page_number(SEC) == "1-1")
check("the structure's words: I-1, I-2 by section", SP.numbers_text(SEC, "body", h).startswith("I-1, I-2"), SP.numbers_text(SEC, "body", h))

# ------------------------------------------------------------------ made-up drafts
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
three = draft(("Management", "Heading 1", ["Page ", PAGE], RIGHT),
              ("Staffing", "Heading 1", [("STYLEREF 1 \\s", "2"), "-", PAGE], {"start": "1"}),
              ("Cost Notes", "Heading 1", [("STYLEREF 1 \\s", "3"), "-", PAGE], RIGHT),
              ("Schedule", "Heading 1", ["4-", PAGE], {"start": "1"}))
std = std_with()
sm = S.map_sections(Package(three), std)
got = [(s.should, s.reads) for s in sm.sections[1:]]
check("what each should read and reads", got == [("1-1", "1-1"), ("2-1", "2-1"), ("3-1", "3-3-1"), ("4-1", "4-1")], got)
fs = [f for f in S.audit(sm, std) if f.rule in ("P1", "P2", "P6", "P14", "P15")]
for f in fs:
    print("  ", f.rule, f.what, "->", f.fix)
check("built by hand and there twice are named, each once", [f.rule for f in fs] == ["P15", "P14", "P15"], [f.rule for f in fs])
check("built by hand says why it matters", "table of contents" in fs[0].what and "Should read 2-1. Reads 2-1." in fs[0].what, fs[0].what)
check("there twice says so", "Should read 3-1. Reads 3-3-1." in fs[1].what and "twice" in fs[1].what, fs[1].what)

roman = draft(("Management", "Heading 1", [PAGE], RIGHT), ("Technical", "Heading 1", [PAGE], RIGHT), look="upperRoman")
sm = S.map_sections(Package(roman), std_with("upperRoman"))
check("I-1 and II-1 read from the draft's own headings", [(s.should, s.reads) for s in sm.sections[1:]] == [("I-1", "I-1"), ("II-1", "II-1")],
      [(s.should, s.reads) for s in sm.sections[1:]])
check("and nothing is said about them", not [f for f in S.audit(sm, std_with("upperRoman")) if f.rule in ("P1", "P2", "P6", "P14", "P15")])
sm = S.map_sections(Package(three), std_with("upperRoman"))
check("headings numbered another way: should read I-1, reads 1-1", (sm.sections[1].should, sm.sections[1].reads) == ("I-1", "1-1"))
f = [x for x in S.audit(sm, std_with("upperRoman")) if x.rule == "P16"]
check("and the headings are named as the cause", f and "headings" in f[0].what and f[0].fix == "op_heading_numbering", [x.what for x in f])

# a heading's words beside the number are not a section number
title = draft(("Management", "Heading 1", [("STYLEREF \"Heading 1\"", "Management"), " \u2013 ", PAGE], RIGHT))
check("the section's title beside the number is left alone", not [x for x in S.audit(S.map_sections(Package(title), std), std) if x.rule in ("P14", "P15")])

# ------------------------------------------------------------------ the fix
fixed = three.replace(".docx", " fixed.docx"); shutil.copyfile(three, fixed)
r = safewrite.apply(fixed, S.op_page_by_hand, allowed=S.BY_HAND_ALLOWED, op_args={"std": std})
pk = Package(fixed); sm = S.map_sections(pk, std)
check("the fix passes the guard", r.changed and check_order(pk.tree(pk.main)) == [])
check("every section reads as it should", all(s.should == s.reads for s in sm.sections[1:]), [(s.should, s.reads) for s in sm.sections])
check("from the section's own setting, so the contents show it", all(s.numbers.get("chapStyle") == "1" for s in sm.sections[1:]))
check("words in the footer stay", sm.sections[1].footers["default"].text.startswith("Page "), sm.sections[1].footers["default"].text)
check("nothing left to say", not [f for f in S.audit(sm, std) if f.rule in ("P1", "P2", "P6", "P14", "P15")])
check("a second run changes nothing", not safewrite.apply(fixed, S.op_page_by_hand, allowed=S.BY_HAND_ALLOWED, op_args={"std": std}).changed)

print(f"TEST PAGE NUMBERS {'PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
sys.exit(0 if all(ok) else 1)
