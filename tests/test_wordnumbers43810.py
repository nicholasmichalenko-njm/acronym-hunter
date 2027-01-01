"""4.381.0 (D102): the numbers Word makes for headings and paragraphs are the section numbers of what a Word file says.
The pieces and their words are the same as before; only their section, its title and the list of headings are new."""
import os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app_gui as A
import compliance as C
import docversions as DV
import setupdoc as SD
import wordnumber_fixture as F
from wordnumber_fixture import p

fails = []


def check(what, ok, got=""):
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f"  {got!r}"))
    if not ok:
        fails.append(what)


tmp = tempfile.mkdtemp()
NAME = "Attachment J-1.docx"


def path(name):
    os.makedirs(os.path.join(tmp, name), exist_ok=True)
    return os.path.join(tmp, name, NAME)


def read(f):
    heads = []
    return C.extract([(NAME, A.rfp_chunks(f))], heads), heads


def sec(items, words):
    return next(((it["section"], it["section_title"]) for it in items if words in it["text"]), None)


new = F.docx(path("new"), F.ATTACHMENT)
old = F.docx(path("old"), F.ATTACHMENT, numbering=False)            # the same words with no numbers: how the app read it before
items, heads = read(new)
was, _h = read(old)

check("a requirement under 4.3.1 says 4.3.1 and the heading's words", sec(items, "deliver the flight software") == ("4.3.1", "Flight Software"), sec(items, "deliver the flight software"))
check("the first section is 1", sec(items, "operate the relay") == ("1", "Scope"), sec(items, "operate the relay"))
check("what stands before the first number has none", sec(items, "read this attachment") == ("", ""), sec(items, "read this attachment"))
check("a numbered paragraph has its own number (a numbered cell before it counts, as in Word)", sec(items, "build log") == ("4.3.1.2", "Flight Software"), sec(items, "build log"))
check("a heading in capitals is numbered too", sec(items, "the ground software") == ("4.3.2", "GROUND SOFTWARE"), sec(items, "the ground software"))
check("a list's (a) and a plain 1. are not section numbers", sec(items, "a test report")[0] == "4.3.1" and sec(items, "label each disc")[0] == "4.3.1.3", (sec(items, "a test report"), sec(items, "label each disc")))
check("a number in a table cell names no section", sec(items, "fill in this cell")[0] == "4.3.1", sec(items, "fill in this cell"))
check("the headings are listed by number", [(h["num"], h["title"]) for h in heads][:4] == [("4.1", "Sites"), ("4.2", "Links"), ("4.3", "Software"), ("4.3.1", "Flight Software")], heads)

same = lambda got: [(it["text"], it["lead"], it["key"], it["loc"], it["type"], it.get("lead_in")) for it in got]   # noqa: E731
check("the pieces, their words and their places are the same as before", same(items) == same(was), [x for x in zip(same(items), same(was)) if x[0] != x[1]][:2])
check("before, no piece had a section", not any(it["section"] for it in was), [it["section"] for it in was])
check("other tools read the same text", [(a, str(b)) for a, b in A.typed_chunks(new)] == [(a, str(b)) for a, b in A.typed_chunks(old)])

M = C.Matrix(os.path.join(tmp, "m.xlsx"), "Kestrel"); M.items = items; M.headings = heads
it = next(x for x in items if "deliver the flight software" in x["text"])
check("the setup prints the number, not REFERENCE MISSING", SD.block_text(M, it).startswith("4.3.1: The contractor"), SD.block_text(M, it))

# a number typed in the heading's own words wins
t, _h = read(F.docx(path("typed"), p("C.5.2 Training", "Heading1") + p("The contractor shall train the crew.")))
check("a number typed by hand is the one used", sec(t, "train the crew") == ("C.5.2", "Training"), sec(t, "train the crew"))

# Section L by Word's own letters
L = F.lvl(0, "SECTION %1", "upperLetter", "Heading1", 12) + F.lvl(1, "%1.%2", style="Heading2")
t, h = read(F.docx(path("letters"), p("Instructions to Offerors", "Heading1") + p("Technical Volume", "Heading2") + p("The Offeror shall describe its approach."), heads=L))
check("Section L numbered by Word reads as Section L", sec(t, "its approach") == ("L.1", "Technical Volume") and C.outline_from_headings(h, "L")[0]["num"] == "L.1", (sec(t, "its approach"), h))

# a heading with no number closes the numbered one at its level or under it
off = '<w:numPr><w:numId w:val="0"/></w:numPr>'
t, _h = read(F.docx(path("closed"), p("Scope", "Heading1") + p("Sites", "Heading2") + p("The contractor shall visit each site.") + p("Notes", "Heading3", more=off) +
                    p("The contractor shall keep notes.") + p("References", "Heading1", more=off) + p("The contractor shall use the latest issue.")))
check("an unnumbered heading below stays in its section, one at the top does not", (sec(t, "keep notes")[0], sec(t, "latest issue")[0]) == ("1.1", ""), (sec(t, "keep notes"), sec(t, "latest issue")))

# a heading taken out with Track Changes is not counted
gone = ('<w:p><w:pPr><w:pStyle w:val="Heading1"/><w:rPr><w:del w:id="1" w:author="A"/></w:rPr></w:pPr><w:del w:id="2" w:author="A"><w:r><w:delText>Old</w:delText></w:r></w:del></w:p>')
t, _h = read(F.docx(path("tracked"), p("Scope", "Heading1") + gone + p("Sites", "Heading1") + p("The contractor shall visit each site.")))
check("a heading taken out with Track Changes is not counted", sec(t, "visit each site") == ("2", "Sites"), sec(t, "visit each site"))

# a level that never starts over
K = F.lvl(0, "%1", style="Heading1") + F.lvl(1, "%1.%2", style="Heading2", more='<w:lvlRestart w:val="0"/>')
t, _h = read(F.docx(path("running"), p("A", "Heading1") + p("One", "Heading2") + p("B", "Heading1") + p("Two", "Heading2") + p("The contractor shall visit each site."), heads=K))
check("a level Word never starts over goes on counting", sec(t, "visit each site")[0] == "2.2", sec(t, "visit each site"))

# numbering that cannot be read
t, _h = read(F.docx(path("broken"), F.ATTACHMENT, numbering="<not xml"))
check("a file whose numbering cannot be read is read as before", same(t) == same(was) and not any(x["section"] for x in t))

# an amendment: the version added before this release has no numbers, the new one has
import impact as IM
a, b = DV.snapshot(NAME, A.rfp_chunks(old)), DV.snapshot(NAME, A.rfp_chunks(new))
check("nothing is changed between the two reads of the same words", DV.summary(DV.compare(a, b))["same"] == len(a) == len(b), DV.summary(DV.compare(a, b)))
check("headings that only got their number are not new headings", IM.structure(a, b) == [], IM.structure(a, b))
more = F.docx(path("more"), F.ATTACHMENT + p("Cyber Security", "Heading3") + p("The contractor shall patch each host."))
check("a heading that is new is", [(x["num"], x["now"]) for x in IM.structure(a, DV.snapshot(NAME, A.rfp_chunks(more)))] == [("4.3.3", "Cyber Security")])
word = lambda *more: [{"s": "", "t": "", "x": x, "l": ""} for x in ("Scope", "Security", *more)]   # noqa: E731
got = IM.structure(word(), [{"s": "1.1", "t": "Scope", "x": "Scope", "l": ""}, {"s": "1.1", "t": "Scope", "x": "Security", "l": ""},
                            {"s": "1.2", "t": "Security", "x": "Security", "l": ""}])
check("a new heading whose words a line of the old version already had is new", [x["num"] for x in got] == ["1.2"], got)

# a typed heading below Word's numbered ones: the next heading with no number ends the typed one's section
t, _h = read(F.docx(path("mixed"), p("A", "Heading1") + p("B", "Heading2") + p("1.1.7 Typed", "Heading3", num=(0, 0)) + p("The contractor shall test.") +
                    p("Plain", "Heading2", num=(0, 0)) + p("The contractor shall report.")))
check("the typed number is used, and ends at the next heading of its level or above", (sec(t, "shall test")[0], sec(t, "shall report")[0]) == ("1.1.7", "1"), (sec(t, "shall test"), sec(t, "shall report")))
check("a passage with an empty line keeps its numbers on their lines", __import__("wordnumbers").carry(["", "x"], [None, "1.2"]).numbers == {1: "1.2"})

print("FAILED" if fails else "ALL PASS", len(fails))
sys.exit(1 if fails else 0)
