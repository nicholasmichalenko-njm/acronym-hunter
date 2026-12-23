"""4.303.0 (SF-1): the customer's formatting sentences read into parts (what, value, applies to, where, exceptions), the
faults found on 2026-12-22 fixed, and rules the app only read held back until a person confirms them."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import formatread as FT, subreq as S

ok = bad = 0


def check(what, cond, got=None):
    global ok, bad
    if cond:
        ok += 1
    else:
        bad += 1
        print("FAIL", what, "" if got is None else got)


def finds(text, *want):
    got = [g for g in S.find(text) if g[0] in ("Page limit", "Format")]
    check(text[:70], got == list(want), got)


# ---------------------------------------------------------------- page limits: whose they are
finds("Volume I, Technical, shall not exceed 25 pages.", ("Page limit", "Volume I", "25 pages"))
finds("The proposal shall not exceed 50 pages.", ("Page limit", "Proposal", "50 pages"))
finds("The Executive Summary shall not exceed 2 pages.", ("Page limit", "Executive Summary", "2 pages"))
finds("Section 3.2 is limited to 5 pages.", ("Page limit", "Section 3.2", "5 pages"))
finds("The Staffing Plan in Volume II shall not exceed ten (10) pages.", ("Page limit", "Staffing Plan (Volume II)", "10 pages"))
finds("Each resume shall not exceed 2 pages.", ("Page limit", "Each resume", "2 pages"))
finds("The page limit for Volume I is 40.", ("Page limit", "Volume I", "40 pages"))
finds("The page limit for Volume II is thirty (30) pages.", ("Page limit", "Volume II", "30 pages"))
finds("Offerors shall limit their proposals to 30 pages.", ("Page limit", "Proposal", "30 pages"))
finds("Volume III shall be no longer than 15 pages.", ("Page limit", "Volume III", "15 pages"))
finds("Volume I shall not exceed 25 pages and Volume II shall not exceed 10 pages.",
      ("Page limit", "Volume I", "25 pages"), ("Page limit", "Volume II", "10 pages"))
finds("The Past Performance Volume shall not exceed 20 pages, and each past performance reference shall be limited to 3 pages.",
      ("Page limit", "Past Performance volume", "20 pages"), ("Page limit", "Each past performance reference", "3 pages"))
finds("Proposals must be single-sided and shall not exceed 60 pages.", ("Page limit", "Proposal", "60 pages"))
finds("Offerors shall not submit more than 5 pages for the cover letter.", ("Page limit", "Cover letter", "5 pages"))
finds("The Transition Plan is limited to 15 pages and is not included in the page count for Volume I.",
      ("Page limit", "Transition Plan", "15 pages"), ("Format", "Not counted in the page limit", "Transition Plan"))
finds("Resumes shall not exceed two pages each and do not count against the page limit.",
      ("Page limit", "Resumes", "2 pages"), ("Format", "Not counted in the page limit", "Resumes"))
finds("Volume II shall not exceed twenty-five pages.", ("Page limit", "Volume II", "25 pages"))
finds("Tables shall not exceed one page.")
finds("The Contractor shall review 40 pages of drawings each week.")
check("a section's limit is never a file's limit", not S.match_volume("Staffing Plan (Volume II)", "Kestrel_Vol_2_Management.docx"))
check("... a volume's still is", S.match_volume("Volume II", "Kestrel_Vol_2_Management.docx"))

# ---------------------------------------------------------------- type: whose text, one face or a list
finds("Text shall be 12-point Times New Roman.", ("Format", "Font", "12-point Times New Roman"))
finds("Text within tables shall be at least 10-point.", ("Format", "Font in tables and figures", "10-point"))
finds("Tables and figures may use 10-point Arial font.", ("Format", "Font in tables and figures", "10-point Arial"))
finds("Font size shall be no smaller than 11 point in Arial, Calibri or Times New Roman.",
      ("Format", "Font", "11-point Arial, Calibri or Times New Roman"))
finds("Text shall be 12-point; text in tables and graphics may be 9-point.",
      ("Format", "Font", "12-point"), ("Format", "Font in tables and figures", "9-point"))
finds("All text shall be 12-point, except captions, which may be 9-point.",
      ("Format", "Font", "12-point"), ("Format", "Font in tables and figures", "9-point"))
finds("Text in headers and footers may be 8-point.", ("Format", "Font in headers and footers", "8-point"))
finds("Arial Narrow and condensed fonts shall not be used.", ("Format", "Fonts not allowed", "Arial Narrow, condensed fonts"))
finds("The offeror shall attend 3 point of contact meetings.")

# ---------------------------------------------------------------- margins, paper, spacing, headers, foldouts
finds("Margins shall be 1\u201d on all sides.", ("Format", "Margins", "1-inch margins"))
finds('Pages shall have 1" margins.', ("Format", "Margins", "1-inch margins"))
finds("Margins shall be no less than one (1) inch.", ("Format", "Margins", "1-inch margins"))
finds("One-half inch margins are required.", ("Format", "Margins", "0.5-inch margins"))
finds("Foldouts may be used on 11 x 17 paper and count as two pages.",
      ("Format", "Foldouts", "11 x 17, each counts as 2 pages"))
finds("Foldout pages are not permitted.", ("Format", "Foldouts", "Not allowed"))
finds("Each page shall include the solicitation number in the footer.",
      ("Format", "Headers and footers", "Each page shall include the solicitation number in the footer"))
finds("There shall be 6 points between paragraphs.", ("Format", "Space between paragraphs", "6 points"))
finds("The cover page, table of contents and acronym list do not count toward the page limit.",
      ("Format", "Not counted in the page limit", "cover page, table of contents and acronym list"))
finds("The satellite shall operate within a margin of 3 dB and point at the ground station.")

# ---------------------------------------------------------------- parts


def parts(text, n=0, value=None):
    k, subj, v = [g for g in S.find(text) if g[0] in ("Page limit", "Format")][n]
    return FT.parts({"kind": k, "subject": subj, "value": value or v, "sentence": text})


p = parts("Volume I shall not exceed 25 pages, excluding the cover page and table of contents.")
check("a page limit's parts", (p["what"], p["sense"], p["value"], p["where"], p["except"]) ==
      ("Page limit", "at most", "25 pages", "Volume I", "the cover page and table of contents"), p)
p = parts("The Executive Summary shall not exceed 2 pages.")
check("... a section's", (p["where"], p["scope"]) == ("Executive Summary", "section"), p)
p = parts("Body text shall be no smaller than 11-point Arial or Calibri, except for text in graphics.")
check("a font's parts", (p["what"], p["sense"], p["applies"], p["where"], p["except"]) ==
      ("Font", "at least", "Body text", "Whole proposal", "text in graphics"), p)
check("... the list of faces", p["list"] == ["Arial", "Calibri"], p)
check("exactly when nothing else is said", parts("Text shall be 12-point.")["sense"] == "exactly")
check("... at most", parts("Headings shall be no larger than 14-point.")["sense"] == "at most")
check("a volume named with a font is where it applies", parts("In Volume II, text shall be 10-point.")["where"] == "Volume II")
check("said in words", FT.say(parts("Text shall be at least 11-point.")) == "at least 11-point", FT.say(parts("Text shall be at least 11-point.")))

# ---------------------------------------------------------------- what is a formatting sentence
for t, w in (("The proposal shall not exceed 50 pages.", True), ("Text shall be 12-point Times New Roman.", True),
             ("Margins shall be 1 inch.", True), ("Foldouts are not permitted.", True),
             ("The Offeror shall submit a Management Plan not to exceed 10 pages.", False),
             ("The Offeror shall describe its staffing approach.", False),
             ("The Contractor shall maintain 1-inch margins on all drawings delivered.", True)):
    check(f"formatting only: {t[:50]}", FT.only(t) is w, FT.only(t))

# ---------------------------------------------------------------- what the values set: a list, never one long face
import effortformat as EFM, prodrules as PRL
rows = [{"kind": "Format", "subject": "Font", "value": "11-point Arial, Calibri or Times New Roman"}]
over, _said = PRL.from_rfp(rows)
check("a list of faces sets the first and allows them all", over["variables"]["body_font"] == "Arial"
      and over["fonts"]["body"]["fonts"] == ["Arial", "Calibri", "Times New Roman"], over)
m = EFM.rfp(rows)
check("... any of them meets the rule", not EFM.breaks("Calibri", "body_font", m) and EFM.breaks("Garamond", "body_font", m))
over, _said = PRL.from_rfp([{"kind": "Format", "subject": "Font", "value": "no larger than 12-point"}])
check("a largest size is never taken as the smallest", "fonts" not in over or "min_size" not in over["fonts"].get("body", {}), over)

# ---------------------------------------------------------------- the register: read, not confirmed; nothing confirmed is lost
import docversions as DV
d = tempfile.mkdtemp()
lib = DV.Library(os.path.join(d, "documents"))
src = os.path.join(d, "Kestrel_L.txt")
SENT = ["The Executive Summary shall not exceed 2 pages.", "The proposal shall not exceed 50 pages.",
        "Text within tables shall be at least 10-point.", "Margins shall be 1 inch.",
        "Proposals are due no later than December 15, 2026."]
open(src, "w").write("\n".join(SENT))
lib.add(src, DV.snapshot("Kestrel_L.txt", [("p. 3", t) for t in SENT]), doc_name="Section L", who="tester", when="2026-10-02T09:00")
by = lambda: {r["key"]: r for r in S.Register(lib).rows()}
rows = by()
check("found, nobody confirmed: it holds nothing", rows["Page limit | Proposal"]["holds"] is False and rows["Format | Margins"]["holds"] is False)
check("... a due date is not a formatting rule", rows["Due | Proposal"]["holds"] is True)
check("holding() leaves them out", {r["key"] for r in S.holding(rows.values())} == {"Due | Proposal"})
S.Register(lib).confirm("Page limit | Proposal", who="tester")
check("confirmed: it holds", by()["Page limit | Proposal"]["holds"] is True)
S.Register(lib).edit("Format | Margins", "1-inch margins on all sides", who="tester")
check("edited: it holds", by()["Format | Margins"]["holds"] is True)
S.Register(lib).add("Page limit", "Volume II", "15 pages", who="tester")
check("typed or marked: it holds", by()["Page limit | Volume II"]["holds"] is True)
lib3 = DV.Library(os.path.join(d, "third", "documents"))
lib3.add(src, DV.snapshot("Kestrel_L.txt", [("p. 3", t) for t in SENT]), doc_name="Section L", who="tester", when="2026-10-02T09:00")
S.Register(lib3).add("Format", "Margins", "1-inch margins", who="tester")
two = [r for r in S.Register(lib3).rows() if r["key"] == "Format | Margins"]
check("marked on its piece with the same value: what the app read is confirmed too", len(two) == 2 and all(r["holds"] for r in two), two)
check("a row made by hand, with no flag, holds", S.holding([{"kind": "Page limit", "subject": "Volume I", "value": "9 pages"}]) != [])

# an effort read by 4.302.0: the section's limit stood as the proposal's, the table text as the body's, both confirmed
lib2 = DV.Library(os.path.join(d, "older", "documents"))
_doc, v = lib2.add(src, DV.snapshot("Kestrel_L.txt", [("p. 3", t) for t in SENT]), doc_name="Section L", who="tester", when="2026-10-02T09:00")
os.makedirs(os.path.join(lib2.folder, "found"), exist_ok=True)
old = {"Page limit | Proposal": ["Page limit", "Proposal", "2 pages", SENT[0], ""],
       "Format | Font": ["Format", "Font", "10-point", SENT[2], ""],
       "Format | Margins": ["Format", "Margins", "1-inch margins", SENT[3], ""],
       "Page limit | Volume IX": ["Page limit", "Volume IX", "7 pages", "A line the new reader finds nothing in.", ""]}
json.dump({"rules": 2, "sha": v.get("sha256", ""), "found": old}, open(os.path.join(lib2.folder, "found", v["id"] + ".json"), "w"))
json.dump({"v": 1, "items": {k: {"confirmed": "2026-12-01 tester"} for k in old}, "manual": []},
          open(os.path.join(lib2.folder, "register.json"), "w"))
for turn in ("first opening", "again, from what was kept"):
    S._FOUND.clear(); S._BUILT.clear()
    rows = {r["key"]: r for r in S.Register(DV.Library(lib2.folder).load()).rows()}
    check(f"{turn}: a confirmed limit follows its sentence to the section", rows["Page limit | Executive Summary"]["confirmed"], rows.keys())
    check(f"{turn}: ... and the proposal's own, never confirmed, holds nothing", rows["Page limit | Proposal"]["value"] == "50 pages"
          and not rows["Page limit | Proposal"]["holds"])
    check(f"{turn}: ... the table text too", rows["Format | Font in tables and figures"]["holds"] is True)
    check(f"{turn}: ... what did not move stays confirmed", rows["Format | Margins"]["holds"] is True)
    check(f"{turn}: ... and a confirmed limit the new reader does not find is kept", rows.get("Page limit | Volume IX", {}).get("value") == "7 pages"
          and rows["Page limit | Volume IX"]["holds"] and [r["key"] for r in S.Register(DV.Library(lib2.folder).load()).rows()].count("Page limit | Volume IX") == 1)
R = S.Register(DV.Library(lib2.folder).load())
R.confirm("Page limit | Proposal", who="tester")
S._FOUND.clear(); S._BUILT.clear()
rows = {r["key"]: r for r in S.Register(DV.Library(lib2.folder).load()).rows()}
check("a later decision is not moved again", rows["Page limit | Proposal"]["holds"] and rows["Page limit | Executive Summary"]["holds"])

print(f"{ok} passed, {bad} failed")
sys.exit(1 if bad else 0)
