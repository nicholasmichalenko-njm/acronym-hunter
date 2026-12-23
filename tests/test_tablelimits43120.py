"""4.312.0 (UF-1, G2 of claude/stationkeeper-user-flows.md): page limits the customer gives in a table (Table L-1), read
for each volume; a question sets no limit; a volume's file is matched to its volume of the outline however it is
written (Vol I, Volume 1, L.5 Volume I: Technical). Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import docversions as DV
import finalcheck as FC
import subreq as SR
import subsections as SS
import tablelimits as TL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def cells(rows, loc="Section L.docx (section 'L.3', table, para 12-35)"):
    return [{"s": "L.3", "t": "", "x": c, "l": loc} for r in rows for c in r]


def got(sents):
    return [(s, v) for _k, s, v, _x, _l in TL.find(sents)]


T = [["Volume", "Title", "Page limit", "Copies"], ["I", "Technical", "40 pages", "1 electronic"], ["II", "Management", "25 pages", "1 electronic"],
     ["III", "Past Performance", "No limit (3 references)", "1 electronic"], ["IV", "Price", "No limit", "1 PDF and 1 Excel"]]
check("a table's page limits, one for each volume; no limit sets none", got(cells(T)) == [("Volume I", "40 pages"), ("Volume II", "25 pages")], got(cells(T)))
f = TL.find(cells(T))[0]
check("... with the row as the customer's words, and its place", f[0] == "Page limit" and f[3] == "Volume: I; Title: Technical; Page limit: 40 pages; Copies: 1 electronic"
      and "table" in f[4], f)
check("the limit as a bare number, the volume in words", got(cells([["Proposal Volume", "Maximum pages"], ["Volume 1 Technical", "30"], ["Volume 2 Management", "20 pages"]]))
      == [("Volume I", "30 pages"), ("Volume II", "20 pages")])
check("a table of sections", got(cells([["Section", "Page Limitation"], ["Executive Summary", "2"], ["Transition Plan", "10"]])) == [("Executive Summary", "2 pages"), ("Transition Plan", "10 pages")])
gap = [T[0], ["I", "Technical", "40 pages", "1"], ["II", "Management", "25 pages"], ["III", "Past Performance", "10 pages", "1"]]   # an empty cell is not in the text
check("an empty cell moves the columns: only limits written as pages are taken, each with its own volume",
      got(cells(gap)) == [("Volume I", "40 pages"), ("Volume II", "25 pages"), ("Volume III", "10 pages")], got(cells(gap)))
check("a table with no page limit column sets nothing", got(cells([["CDRL", "Title", "Pages"], ["A001", "Status report", "40 pages"]])) == [])
check("words that are not in a table set nothing", TL.find([{"x": x, "l": "Section L.docx (para 4)"} for r in T for x in r]) == [])
check("two tables, one after the other, are read apart", got(cells(T[:2]) + cells([["Volume", "Page limit"], ["II", "15"]], "Section L.docx (section 'L.9', table, para 50-54)"))
      == [("Volume I", "40 pages"), ("Volume II", "15 pages")])
check("a figure too large for a page limit is no limit", got(cells([["Volume", "Page limit"], ["I", "12000"]])) == [])

check("a question sets no limit", not [x for x in SR.find("Example: Does the 40-page limit for Volume I include the cover page?") if x[0] == "Page limit"])
r = [x for x in SR.find("A resume of no more than two pages shall be provided for each key person, in an appendix to Volume II.") if x[0] == "Page limit"]
check("a resume's limit is the resume's", r and r[0][1].startswith("Resume") and "of" not in r[0][1].split(), r)

# through the register, held until confirmed, and followed by the amendment
tmp = tempfile.mkdtemp()
a = os.path.join(tmp, "L.docx"); open(a, "wb").write(b"1")
b = os.path.join(tmp, "L2.docx"); open(b, "wb").write(b"2")
lib = DV.Library(os.path.join(tmp, "documents")).load()
doc, _v = lib.add(a, cells(T), doc_name="Section L", when="2026-10-02T09:00")
reg = SR.Register(lib)
row = {r["key"]: r for r in reg.rows()}.get("Page limit | Volume I")
check("the register has it, not confirmed", row and row["value"] == "40 pages" and not row["holds"], row)
check("Submission Check names the limit it read", "40 pages (Volume I)" in FC.limit_read(reg.rows(), "A2614 Vol I Technical - Red team"), FC.limit_read(reg.rows(), "A2614 Vol I Technical"))
T2 = [T[0], ["I", "Technical", "45 pages", "1 electronic"]] + T[2:]
lib.add(b, cells(T2), doc_id=doc["id"], when="2026-10-14T09:00")
row = {r["key"]: r for r in SR.Register(lib).rows()}["Page limit | Volume I"]
check("an amendment's table changes it, and says so", row["value"] == "45 pages" and row["changed"] and row["to_review"], row)
SR.Register(lib).confirm("Page limit | Volume I")
check("confirmed, it holds", FC.limit_for(SR.Register(lib).rows(), "A2614 Vol I Technical - Red team") == (45, "Volume I"))

O = ["L.5 Volume I: Technical", "L.6 Volume II: Management", "L.7 Volume III: Past Performance"]
want = {"A2614 Vol I Technical - Red team": O[0], "C2RS_Vol_II_Mgmt": O[1], "VolIII": O[2], "Volume 2": O[1], "Technical Volume v3": O[0],
        "Volume I: Technical": O[0], "Orals": None}
res = {k: SS.volume_for(k, O, 3) for k in want}
check("a file is matched to its volume of the outline", res == want, res)
check("two volumes with the word in both are not guessed", SS.volume_for("Technical Volume", ["Volume I: Technical Approach", "Volume II: Technical Data"], 2) is None)

print(f"TABLELIMITS 43120 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
