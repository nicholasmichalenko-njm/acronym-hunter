"""4.381.0 (D102): a Word file shredded before the app read Word's own heading numbers keeps its rows as they are; the
numbers are offered for it, and only what the app's own reader wrote is changed when the offer is taken. Fictional."""
import copy, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app_gui as A
import assign_ops as AO
import compliance as C
import compliance_read as CR
import numberoffer as NO
import setupdoc as SD
import wordnumber_fixture as F
import wordnumbers as WN
from wordnumber_fixture import p

fails = []


def check(what, ok, got=""):
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f"  {got!r}"))
    if not ok:
        fails.append(what)


tmp = tempfile.mkdtemp()
NAME = "Attachment J-1.docx"


def matrix(name, body=F.ATTACHMENT, before=True, **kw):
    """A matrix of one Word file, read as 4.380.0 read it (before) or as now."""
    os.makedirs(os.path.join(tmp, name), exist_ok=True)
    f = F.docx(os.path.join(tmp, name, NAME), body, **kw)
    now = WN.of
    if before:
        WN.of = lambda *a: {}
    try:
        items, heads, src, _e = CR.read_files([f], A.rfp_chunks)
    finally:
        WN.of = now
    return CR.new_matrix(os.path.join(tmp, name, "m.xlsx"), items, heads, src)


def row(M, words):
    return next(it for it in M.items if words in it["text"])


M = matrix("a")
r = row(M, "deliver the flight software"); r["decision"] = "Keep"; r["notes"] = "mine"
was = copy.deepcopy(M.items)
got = NO.find(M, NAME)
check("the offer finds the pieces with no section", got and len(got["rows"]) > 5 and M.items == was, got)
check("it says how many and gives the first", str(len(got["rows"])) in NO.words(got) and " 1 " in NO.words(got) + " ", NO.words(got))
n = NO.take(M, NAME, got)
check("taken, 4.3.1 is the section", (r["section"], r["section_title"]) == ("4.3.1", "Flight Software"), r)
check("decisions, notes, IDs and words stay", [{k: v for k, v in it.items() if k not in ("section", "section_title", "links")} for it in M.items]
      == [{k: v for k, v in it.items() if k not in ("section", "section_title", "links")} for it in was])
check("the headings are listed", any(h["num"] == "4.3.1" for h in M.headings), M.headings)
check("the count returned is the rows changed", n == len(got["rows"]), n)
check("once taken there is nothing to offer", NO.find(M, NAME) is None and not NO.words(None))

M = matrix("b")
row(M, "operate the relay")["section"] = "X.9"                       # a section someone typed
got = NO.find(M, NAME); NO.take(M, NAME, got)
check("a section the app did not write is never replaced", row(M, "operate the relay")["section"] == "X.9")

M = matrix("c", before=False)
check("a file read with its numbers has no offer", NO.find(M, NAME) is None)
M = matrix("d", p("C.5.2 Training") + p("The contractor shall train the crew."), numbering=False)
check("a file with no numbering has no offer", NO.find(M, NAME) is None)
M = matrix("e"); SD.setup_of(M)["superseded"] = [NAME]
check("an older version has no offer", NO.find(M, NAME) is None)
M = matrix("f"); os.remove(M.path_of(NAME))
check("a file no longer on this PC has no offer", NO.find(M, NAME) is None)
M = matrix("g"); F.docx(M.path_of(NAME), F.ATTACHMENT + p("One more line."))
check("a file that changed since it was read has no offer", NO.find(M, NAME) is None)
M = matrix("h"); NO.no(M, NAME)
check("turned down, it is not offered again", NO.find(M, NAME) is None and M.pending)

# the same words under two headings: each row takes its own place's number
M = matrix("i", p("One", "Heading1") + p("A", "Heading2") + p("The contractor shall report.") + p("B", "Heading2") + p("The contractor shall report."))
NO.take(M, NAME, NO.find(M, NAME))
check("the same words twice: each has its own section", [it["section"] for it in M.items if "shall report" in it["text"]] == ["1.1", "1.2"], [it["section"] for it in M.items])
M = matrix("j", p("One", "Heading1") + p("A", "Heading2") + p("The contractor shall report.") + p("B", "Heading2") + p("The contractor shall report."))
M.items.remove([it for it in M.items if "shall report" in it["text"]][0])
got = NO.find(M, NAME)
check("... and one of them gone, the other is left alone: which one it was is not known", not got or not any("shall report" in it["text"] for it in M.items if it["id"] in {r[0] for r in got["rows"]}), got)

# a section the reader got wrong, because one heading's number was typed and the next ones were Word's
M = matrix("k", p("C.1 General", "Heading1") + p("The contractor shall begin.") + p("Ground", "Heading1") + p("Sites", "Heading2") + p("The contractor shall visit."))
check("before: the typed number ran on", row(M, "shall visit")["section"] == "C.1", row(M, "shall visit"))
NO.take(M, NAME, NO.find(M, NAME))
check("a section the reader wrote is put right", row(M, "shall visit")["section"].endswith(".1") and row(M, "shall visit")["section"] != "C.1", row(M, "shall visit")["section"])
check("... and the typed one stays", row(M, "shall begin")["section"] == "C.1")

# an effort under way is opened from its workbook
M = matrix("n"); M.save(); M2 = C.Matrix(M.path); M2.load()
got = NO.find(M2, NAME)
check("opened again from its workbook, it is offered the same", got and got["rows"] == NO.find(M, NAME)["rows"], (got, NO.find(M, NAME)))
NO.take(M2, NAME, got); M2.save(); M3 = C.Matrix(M.path); M3.load()
check("... and what was added is saved", row(M3, "deliver the flight software")["section"] == "4.3.1" and NO.find(M3, NAME) is None
      and any(h["num"] == "4.3.1" for h in M3.headings), M3.headings)

# Undo puts the headings back too
M = matrix("l"); R = AO.Review(M)
heads, before = copy.deepcopy(M.headings), copy.deepcopy(M.items)
R.snap("the numbers"); NO.take(M, NAME, NO.find(M, NAME)); R.undo_last()
check("Undo puts the rows and the headings back", M.items == before and M.headings == heads, M.headings)
check("... and the offer is there again", bool(NO.find(M, NAME)))

print("ALL PASS" if not fails else "FAILED", len(fails))
sys.exit(1 if fails else 0)
