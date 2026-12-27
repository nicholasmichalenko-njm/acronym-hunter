"""4.356.0 (D56): what the customer's documents say we hand in. Every volume of the customer's table or headings is
offered, with its title; an attachment a sentence only refers to is not; the one that says what it is wins over a bare
mention; a name shows once. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import deliverables as DL
import docversions as DV
import subreq as SR
import tablelimits as TL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def cells(rows, loc="Section L.docx (section 'L.3', table, para 12-35)"):
    return [{"s": "L.3", "t": "", "x": c, "l": loc} for r in rows for c in r]


def said(x, t="", loc="Section L.docx (section 'L.5', para 40)"):
    return {"s": "L.5", "t": t, "x": x, "l": loc}


def owed(s):
    return [v for k, _s, v in SR.find(s) if k == "Deliverable"]


T = [["Volume", "Title", "Page limit", "Copies"], ["I", "Technical", "40 pages", "1 electronic"], ["II", "Management", "25 pages", "2"],
     ["III", "Past Performance", "No limit (3 references)", "1"], ["IV", "Price", "No limit", "1 PDF and 1 Excel"]]
ALL = [("Volume I", "Volume I: Technical"), ("Volume II", "Volume II: Management"), ("Volume III", "Volume III: Past Performance"),
       ("Volume IV", "Volume IV: Price")]
vols = lambda sents: [(s, v) for _k, s, v, _x, _l in TL.volumes(sents)]
check("every volume of the table, with its title", vols(cells(T)) == ALL, vols(cells(T)))
check("... volumes written in words, the title in the same cell",
      vols(cells([["Proposal Volume", "Pages"], ["Volume 1 - Technical", "30"], ["Volume 2 - Management", "20"]])) == ALL[:2])
gap = [T[0], ["I", "", "40 pages", "2"], *T[2:]]
check("... one with no title in its row leaves the others", vols(cells(gap)) == ALL[1:], vols(cells(gap)))
heads = [said("Describe the approach.", "Volume I: Technical"), said("Name the lead.", "Volume II: Management"), said("More.", "Volume II: Management")]
check("... or named only in headings", vols(heads) == ALL[:2], vols(heads))
check("a table of anything else names no volume", vols(cells([["Item", "Title", "Copies"], ["1", "Status report", "2"], ["2", "Plan", "1"]])) == [])
check("a table of cargo volumes names none", vols(cells([["Volume", "Mass"], ["40 m3", "900 kg"], ["50 m3", "1,000 kg"]])) == [])

check("an attachment the sentence only maps to is not owed",
      owed("Each volume shall include a cross-reference matrix, in the format of Attachment L-1, mapping each paragraph of Sections L and M "
           "and Attachment J-1 to the proposal paragraph that addresses it.") == ["Attachment L-1: cross-reference matrix"],
      owed("Each volume shall include a cross-reference matrix, in the format of Attachment L-1, mapping each paragraph of Sections L and M "
           "and Attachment J-1 to the proposal paragraph that addresses it."))
check("... nor one whose requirements we meet", owed("The plan shall include how it meets the requirements of Attachment J-2.") == [])
check("... nor the form for questions", owed("Questions shall be submitted in Excel using the template at Attachment L-2 no later than December 4, 2026.") == [])
check("one we fill in or return is", owed("Offerors shall provide a redlined version of Attachment J-7, Model Contract Clauses.") == ["Attachment J-7: Model Contract Clauses"])
check("... and says what its form is for", owed("Offerors shall submit a subcontracting plan using the form at Attachment J-10.") == ["Attachment J-10: subcontracting plan"])

lib = DV.Library(os.path.join(tempfile.mkdtemp(), "documents"))
lib.add(__file__, [said("Volume IV shall be submitted as the Excel file of Attachment J-5.")] + cells(T) +
        [said("The offeror shall complete Attachment J-5, Price Schedule, for every line item."), said("Volume V shall contain the signed form.")],
        doc_name="Section L", who="t")


class Rec:
    data = {"deliverables": []}


rows = SR.Register(lib).rows()
got = {r["subject"]: r["value"] for r in DL.suggestions(Rec, rows)}
check("the register offers every volume", [v for s, v in got.items() if s.startswith("Volume")].sort() is None and
      {s for s in got if s.startswith("Volume")} == {"Volume I", "Volume II", "Volume III", "Volume IV", "Volume V"}, got)
check("a later sentence that says what an attachment is wins over a bare mention", got.get("Attachment J-5") == "Attachment J-5: Price Schedule", got)
Rec.data = {"deliverables": [{"id": "1", "name": "Volume 1 Technical"}, {"id": "2", "name": "Management Volume"}]}
left = [r["subject"] for r in DL.suggestions(Rec, rows)]
check("a volume already on the page, however it is written, is not offered again", not {"Volume I", "Volume II"} & set(left) and "Volume III" in left, left)
check("a name shows once", [DL.offer_words({"subject": s, "value": v}) for s, v in
      (("Attachment J-1", "Attachment J-1"), ("Attachment J-7", "Attachment J-7: Clauses"), ("Representations And Certifications", "representations and certifications"),
       ("SF 33", "signed form"))] == ["Attachment J-1", "Attachment J-7: Clauses", "Representations And Certifications", "SF 33: signed form"])
print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
