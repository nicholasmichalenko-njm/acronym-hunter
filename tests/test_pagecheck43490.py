"""Check a Draft on Page Numbers (4.349.0, XP-4 of open item 272): each section's page number, and a copy put right.
Made-up drafts (Kestrel)."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SK_SANDBOX_TEMP", "temp_pagecheck")
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import hashlib
import pagecheck as PC, pagenums as PG, prodrules as PRL
from pagedrafts import PAGE, RIGHT, draft
from docx import Document

ok = []
def check(name, cond, detail=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail != "" and not cond else ""))

cfg = tempfile.mkdtemp(); std = PRL.load(cfg)["company"]
one = draft(("Management", "Heading 1", [PAGE], RIGHT),
            ("Technical", "Heading 1", [PAGE], {"chapStyle": "1"}),
            ("Staffing", "Heading 1", [("STYLEREF 1 \\s", "3"), "-", PAGE], {"start": "1"}),
            ("Cost Notes", "Heading 1", [("STYLEREF 1 \\s", "4"), "-", PAGE], RIGHT),
            ("Resumes", "Heading 7", [PAGE], {"start": "1", "chapStyle": "7"}))
sha = hashlib.sha256(open(one, "rb").read()).hexdigest()
R = PC.rows(one, std); by = {r["name"]: r for r in R}
for r in R:
    print("  ", r["name"], "|", r["says"], "|", r["why"])
check("each section by its number and heading", [r["name"] for r in R][-5:] == ["1 Management", "2 Technical", "3 Staffing", "4 Cost Notes", "A Resumes"], [r["name"] for r in R])
check("right", by["1 Management"]["ok"] and by["1 Management"]["says"] == "Should read 1-1. Reads 1-1." and by["1 Management"]["why"] == "Right." and by["A Resumes"]["says"] == "Should read A-1. Reads A-1.")
check("does not start again", not by["2 Technical"]["ok"] and by["2 Technical"]["why"] == "It does not start again at 1 here.", by["2 Technical"]["why"])
check("built by hand", "table of contents shows 1 instead of 3-1" in by["3 Staffing"]["why"], by["3 Staffing"]["why"])
check("there twice", by["4 Cost Notes"]["says"] == "Should read 4-1. Reads 4-4-1." and "twice" in by["4 Cost Notes"]["why"])

out = tempfile.mkdtemp()
job, now = PC.put_right(one, out, std, open_list=[])
for r in now:
    print("  ", r["name"], "|", r["says"], "|", r["why"])
check("the draft is not changed", hashlib.sha256(open(one, "rb").read()).hexdigest() == sha and job.copy != one and os.path.dirname(job.copy) == out)
check("every section reads right in the copy", all(r["ok"] for r in now) and len(now) == len(R), now)
check("what was wrong says Put right", {r["name"]: r["why"] for r in now}["4 Cost Notes"] == "Put right." and {r["name"]: r["why"] for r in now}["1 Management"] == "Right.")
check("no step was refused", not [s for s in job.steps if s.get("refused")], [s for s in job.steps if s.get("refused")])
check("the words of the draft are all there", [p.text for p in Document(one).paragraphs] == [p.text for p in Document(job.copy).paragraphs])

# I-4: the set numbers its sections I, II, III and the draft does not yet
PG.change(std, "body", "look", "upperRoman")
by = {r["name"]: r for r in PC.rows(one, std)}
check("the headings are the cause", by["1 Management"]["says"] == "Should read I-1. Reads 1-1." and "headings are numbered 1, 2, 3" in by["1 Management"]["why"], by["1 Management"])
job, now = PC.put_right(one, out, std, open_list=[])
check("I-1 to IV-1 in the copy, the headings too", [r["name"] for r in now][-5:] == ["I Management", "II Technical", "III Staffing", "IV Cost Notes", "A Resumes"] and all(r["ok"] for r in now),
      [(r["name"], r["says"], r["why"]) for r in now])

# a heading with no section break before it
PG.change(std, "body", "look", "decimal")
d = draft(("Management", "Heading 1", [PAGE], RIGHT))
doc = Document(d); doc.add_paragraph("Technical", "Heading 1"); doc.add_paragraph("The approach is described here."); doc.save(d)
R = PC.rows(d, std)
check("a heading inside the section before it", R[-1]["name"] == "Technical" and not R[-1]["ok"] and "no section break" in R[-1]["why"], R[-1])
job, now = PC.put_right(d, out, std, open_list=[])
check("gets its section", now[-1]["name"] == "2 Technical" and now[-1]["says"] == "Should read 2-1. Reads 2-1." and now[-1]["why"] == "Put right.", now[-1])

# no page number in the footer: said, and where it is fixed
d = draft(("Management", "Heading 1", ["Kestrel"], RIGHT)); r = PC.rows(d, std)[-1]
check("no page number at all: said, with the tool that builds it", not r["ok"] and not r["fix"] and "built first" in r["why"] and "Reads no page number." in r["says"], r)
print(f"TEST PAGE CHECK {'PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
sys.exit(0 if all(ok) else 1)
