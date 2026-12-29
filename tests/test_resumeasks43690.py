"""4.369.0 (RP-2, open item 301): what a solicitation asks a resume for (resumeasks), proposed by rules and confirmed by a person;
the marks' line on the Submission Check. Every sentence and person here is made up."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401
import finalcheck as FC, resumeasks as RA, resumecheck as RC, resumeread as RR, workspace as W

checks = []
tmp = tempfile.mkdtemp()


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


HEADS = [{"id": n[:3].lower(), "name": n} for n in ("Education", "Certifications", "Summary of Experience", "Clearance")]


def sents(*rows):
    return [{"s": s, "t": t, "x": x, "l": f"Section L.pdf (p.{p})"} for s, t, x, p in rows]


L = sents(("L.1", "General", "The proposal shall not exceed 50 pages and 10 years of records shall be kept.", 1),
          ("L.4.2", "Key Personnel", "The offeror shall provide a resume for each key person, not to exceed two (2) pages.", 7),
          ("L.4.2", "Key Personnel", "Each resume shall include: a. education and certifications", 7),
          ("L.4.2", "Key Personnel", "Each resume shall include: b. employment history and three references", 7),
          ("L.4.2", "Key Personnel", "The Program Manager shall have a bachelor's degree in engineering and ten (10) years of experience managing test programs.", 8),
          ("L.4.2", "Key Personnel", "The Program Manager shall hold a current PMP certification.", 8),
          ("L.4.2", "Key Personnel", "All key personnel shall hold an active Secret clearance at proposal submission.", 8),
          ("L.4.2", "Key Personnel", "A signed letter of commitment is required for anyone not now employed by the offeror.", 8),
          ("L.5", "Cost", "Labor rates shall be supported by five years of experience data.", 9))
got = RA.propose([("Section L", L)], HEADS)
w = {a["words"]: a for a in got}
check("a minimum, in the solicitation's words, with who it is for", {"Bachelor's degree in engineering for the Program Manager", "10 years for the Program Manager",
      "PMP for the Program Manager", "Active Secret clearance"} <= set(w), list(w))
check("each goes to the heading named for it", [w[k]["head"] for k in ("Bachelor's degree in engineering for the Program Manager", "PMP for the Program Manager", "10 years for the Program Manager", "Active Secret clearance")] == ["edu", "cer", "sum", "cle"])
check("items with no heading are listed with none", all(w[k]["head"] == "" for k in ("No more than 2 pages", "References", "Letter of commitment", "Employment history")), list(w))
check("nothing from sentences that are not about resumes", not any("50" in k or "five" in k for k in w), list(w))
check("a plain name is not repeated beside its minimum", not {"Education", "Certifications", "Experience", "Security clearance"} & set(w), list(w))
check("where it stands, and the sentence", w["PMP for the Program Manager"]["from"] == "Section L, L.4.2, page 8" and w["PMP for the Program Manager"]["text"].endswith("PMP certification."), w["PMP for the Program Manager"])
check("the same item twice is one", len(RA.propose([("Section L", L), ("Amendment 1", L)], HEADS)) == len(got))
check("no solicitation, nothing asked", RA.propose([], HEADS) == [] and RA.propose([("Empty", [])], HEADS) == [])
check("only the plain list, with no minimums", [a["words"] for a in RA.propose([("L", sents(("L", "", "Resumes shall show education, relevant experience and security clearance.", 2)))], HEADS)] == ["Education", "Security clearance", "Experience"],
      [a["words"] for a in RA.propose([("L", sents(("L", "", "Resumes shall show education, relevant experience and security clearance.", 2)))], HEADS)])

kept = [dict(got[0], on=False), RA.made("Osprey experience", "sum")]
m = RA.merge(kept, got)
check("what he unticked stays unticked, his own stays, and the rest is marked new", not m[0]["on"] and m[1]["words"] == "Osprey experience" and all(a["new"] for a in m[2:]) and len(m) == len(got) + 1)
check("the first time nothing is marked new", not any(a["new"] for a in RA.merge([], got)))
check("on a heading, and on none", RA.of(got, "cer", HEADS) == ["PMP for the Program Manager"] and "References" in RA.of(got, "", HEADS))
gone = [h for h in HEADS if h["id"] != "cer"]
check("an item whose heading was taken off the list is on none, not lost", "PMP for the Program Manager" in RA.of(got, "", gone))

# ------------------------------------------------------------------ kept with the effort
ws = W.Workspace(os.path.join(tmp, "ws"), "Kestrel")
S = RC.Store(ws); S.asks = got; S.save()
check("kept with the effort's resumes", RC.Store(ws).asks == got)
x = os.path.join(tmp, "x.xlsx")
f = S.add("d1", "Resume A")
RC.take(f, {"top": ["A. Example"], "cells": {h["id"]: {"st": RR.TEXT, "text": "words", "maybe": "", "under": ""} for h in HEADS}}, HEADS, "v1")
RC.export(x, S.files, HEADS, S.asks)
import openpyxl
r = list(openpyxl.load_workbook(x).active.iter_rows(values_only=True))
check("in the Excel list, beside what the resume says", r[0][4] == "What the RFP asks for" and r[2][4] == "PMP for the Program Manager", r[:3])


# ------------------------------------------------------------------ the Submission Check
def line(files):
    got = [ln for ln in FC.whole({"resumes": RC.counts(files, HEADS) if files else None})["lines"] if ln["check"] == "Resumes"]
    return got[0] if got else None


check("no resumes listed: no line", line([]) is None)
ln = line(S.files)
check("one line says how many are left, for a person", ln["status"] == FC.HUMAN and "4 not looked at yet" in ln["detail"] and ln["open"] == "resumes" and ln["open"] in FC.OPENS, ln)
for h in HEADS:
    S.mark("d1", h["id"], RC.OK)
check("every cell answered OK or Not Needed: it passes", line(S.files)["status"] == FC.PASS, line(S.files))
S.mark("d1", "edu", RC.CHANGE, "year")
check("one that needs a change does not", line(S.files)["status"] == FC.HUMAN and "1 needs a change" in line(S.files)["detail"], line(S.files))
un = [x for x in FC.whole({"resumes": "The resumes can't be read right now."})["lines"] if x["check"] == "Resumes"]
check("resumes or headings that can't be read never pass and are never left out", len(un) == 1 and un[0]["status"] == FC.HUMAN and "can't be read" in un[0]["detail"], un)
more = {a["words"] for a in RA.propose([("L", sents(("L", "Key Personnel", "Key personnel must be U.S. citizens.", 1), ("L", "Key Personnel", "Each resume shall show a B.S. in physics.", 1)))], HEADS)}
check("citizens, and a degree by its letters", more == {"Citizenship", "B.S. in physics"}, more)
# 4.371.0: a document no longer in force asks for nothing
import docversions as DV
wd = tempfile.mkdtemp(); lib = DV.Library(os.path.join(wd, "documents")).load()
for nm in ("Section L", "Section L, cancelled"):
    open(os.path.join(wd, nm + ".txt"), "w").write(nm); lib.add(os.path.join(wd, nm + ".txt"), [{"x": nm, "l": "1", "s": "", "t": ""}], doc_name=nm)
lib.all[1]["withdrawn"] = True; lib.save()
WS = type("WS", (), {"root": wd, "p": lambda self, *a: os.path.join(wd, *a)})()
check("a document no longer in force is not read for what the RFP asks", [x[0] for x in RA.docs(WS)] == ["Section L"], RA.docs(WS))
n = sum(checks)
print(f"RESUME ASKS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
