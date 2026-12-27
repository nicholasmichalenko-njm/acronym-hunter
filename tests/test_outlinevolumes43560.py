"""4.356.0 (open item D54): a team outline with a Volume column, section numbers, heading levels, headings and Section L and
M references comes in whole: each volume, front matter with no number, every heading at its level, the references on their
sections. Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", tempfile.mkdtemp())
from openpyxl import Workbook
import compliance as C, draftvols as DV, outlinelayouts as OL, outlineversions as OV, outlinewrite as OW, outlinexl as OX, setupdoc as SD, setupmake as SM

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp(); cfg = os.path.join(tmp, "cfg"); eff = os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"); os.makedirs(os.path.dirname(eff))
wb = Workbook(); ws = wb.active
HEAD = ["Volume", "Section number", "Heading level", "Heading", "Section L", "Section M", "Page budget", "Author"]
ROWS = [("I", None, 1, "Cover", None, None, None, "R. Diaz"), ("I", None, 1, "Cross-Reference Matrix", "L.4", None, None, "R. Diaz"),
        ("I", "1", 1, "Technical Approach", "L.5.1", "M.2.1", 1, "J. Okafor"), ("I", "1.1", 2, "Mission Architecture", "L.5.1", "M.2.1", 8, "S. Patel"),
        ("I", "2", 1, "Schedule and Risk", "L.5.2", "M.2.2", 7, "S. Patel"),
        ("II", None, 1, "Cover", None, None, None, "R. Diaz"), ("II", "1", 1, "Organization and Staffing", "L.6.1", "M.3", 8, "A. Reyes"),
        ("II", "A", 1, "Appendix A: Resumes", "L.6.2", None, None, "A. Reyes")]
ws.append(HEAD)
for r in ROWS:
    ws.append(r)
xl = os.path.join(tmp, "Kestrel Outline.xlsx"); wb.save(xl)
book = OX.read(xl); prof = OL.profile(cfg, book)
want = {"Volume": "volume", "Section number": "section_number", "Heading level": "level", "Heading": "section_name", "Section L": "reference_l",
        "Section M": "reference_m", "Page budget": "ignore", "Author": "authors"}
check("each column is known by its heading", prof["columns"] == want, prof["columns"])
p = OX.parse(book, prof)
got = [(s["num"], s["title"], s["level"]) for s in p["sections"]]
check("volumes, front matter and headings, each at its level", got == [
    ("", "Volume I", 1), ("", "Cover", 2), ("", "Cross-Reference Matrix", 2), ("1", "Technical Approach", 2), ("1.1", "Mission Architecture", 3),
    ("2", "Schedule and Risk", 2), ("", "Volume II", 1), ("", "Cover (Volume II)", 2), ("1", "Organization and Staffing", 2),
    ("", "Appendix A: Resumes", 2)], got)
check("nothing is called out of order, or a reference with no requirement, when the workbook has no requirement text", p["problems"] == [
    "Row 7: Cover is in Volume I too; here it is Cover (Volume II)"], p["problems"])
M = SM.start(os.path.join(tmp, "m.xlsx"), "Kestrel", "")
OX.apply(M, p, "Kestrel Outline.xlsx")
check("the effort has the two volumes, so a draft can be filed under one", DV.volumes(M) == ["Volume I", "Volume II"], DV.volumes(M))
by = {C.outline_label(o): o for o in M.outline}
check("the references are on their sections", by["1.1 Mission Architecture"].get("ref") == "L.5.1; M.2.1" and by["Cover"].get("ref", "") == "", by)
check("and the authors", SD.setup_of(M)["owners"]["1 Organization and Staffing"]["lead"] == "A. Reyes")
OV.record(M, p, xl, eff, book["headers"], "")
out = os.path.join(tmp, "Next.xlsx"); OW.write_back(M, out, cfg, eff)
back = OX.read(out); q = OX.parse(back, OL.profile(cfg, back))
check("written back, it reads the same again", [(s["num"], s["title"], s["level"]) for s in q["sections"]] == got, [(s["num"], s["title"], s["level"]) for s in q["sections"]])
check("... with its references", {s["title"]: s.get("ref", "") for s in q["sections"] if s.get("ref")} == {s["title"]: s["ref"] for s in p["sections"] if s.get("ref")},
      [s.get("ref") for s in q["sections"]])

wb = Workbook(); ws = wb.active                          # plain numbers, no volumes: as before
ws.append(["Section number", "Heading", "RFP reference", "Requirement"])
ws.append(["1", "Technical Approach", "L.4.1", "The offeror shall describe its approach."]); ws.append(["1.1", "Architecture", "", ""])
xl2 = os.path.join(tmp, "Plain.xlsx"); wb.save(xl2)
b2 = OX.read(xl2); p2 = OX.parse(b2, OL.profile(cfg, b2))
check("an outline with no Volume column keeps its levels", [(s["num"], s["title"], s["level"]) for s in p2["sections"]] ==
      [("1", "Technical Approach", 1), ("1.1", "Architecture", 2)], p2["sections"])
wb = Workbook(); ws = wb.active                          # a section of the same number and name in each volume
ws.append(HEAD)
for r in (("I", "1", 1, "Introduction", "L.5", None, None, "J. Okafor"), ("II", "1", 1, "Introduction", "L.6", None, None, "A. Reyes"),
          ("II", "1", 1, "Introduction", "L.7", None, None, "S. Patel"), ("I", "1", 1, "Introduction", "L.8", None, None, "R. Diaz")):
    ws.append(r)
xl3 = os.path.join(tmp, "Twice.xlsx"); wb.save(xl3)
b3 = OX.read(xl3); p3 = OX.parse(b3, OL.profile(cfg, b3))
check("the same section in two volumes is two sections, each with its own people and references",
      [(s["num"], s["title"], s["authors"], s.get("ref", "")) for s in p3["sections"] if s["num"]] ==
      [("1", "Introduction", ["J. Okafor", "R. Diaz"], "L.5; L.8"), ("1", "Introduction (Volume II)", ["A. Reyes", "S. Patel"], "L.6; L.7")], p3["sections"])
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
