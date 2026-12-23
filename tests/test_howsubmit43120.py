"""4.312.0 (UF-1, G6 of claude/stationkeeper-user-flows.md): the due date, the portal, the file size, the file names and
the page format rules are not something to write to. Shred suggests Key Date, How to Submit or Formatting Requirement
for them, never Response Instruction, so they are never sections of the outline. A sentence that asks for content stays
a Response Instruction whatever else it says. Fictional (Kestrel)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import compliance as C
import howsubmit as HS
import subreq as SR
import suggestrules as S

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


M = C.Matrix(os.path.join(HERE, "none.xlsx"))


def cat(text, head="L.2 Submission Instructions"):
    its = C.extract([("Section L.docx", [("Section L.docx (section '%s', para 1)" % head, text)])], [])
    return [S.suggest(M, it)["cat"] for it in its]


WANT = {
    "date": ["Proposals shall be received by the Contracting Officer no later than January 15, 2027, 2:00 p.m. Eastern Time.",
             "Questions shall be submitted no later than December 4, 2026, 2:00 p.m. Eastern Time."],
    "sub": ["Offerors shall submit proposals electronically through the Kestrel Acquisition Portal; proposals sent by e-mail will not be accepted.",
            "Each volume shall be submitted as a separate, text-searchable PDF file; scanned images of text are not acceptable.",
            "File names shall follow the convention KST-26-R-0042_<Offeror Name>_Vol<Roman numeral>.pdf.",
            "No single file shall exceed 25 MB.",
            "Files shall not be password protected, encrypted or contain macros.",
            "Volume IV shall additionally be submitted as the completed Microsoft Excel file of Attachment J-5 with all formulas intact.",
            "The offeror shall submit one electronic copy of the proposal."],
    "fmt": ["Each page shall carry a header with the solicitation number and the offeror name, and a footer with the volume number and a page number.",
            "Pages shall be numbered consecutively within each volume.",
            "Text shall be Times New Roman, no smaller than 12 point, single spaced."],
    "L": ["The offeror shall submit a Management Plan in PDF format.",
          "The offeror shall describe how it will submit monthly reports through the customer's portal.",
          "Offerors shall provide a redlined version of Attachment J-7, identifying every proposed exception.",
          "The offeror shall provide a staffing plan covering each year through December 31, 2028.",
          "The offeror shall submit three past performance references for its proposal team.",
          "The proposal shall include a transition plan showing how phase-in will be complete no later than March 1, 2027."],
}
for k, texts in WANT.items():
    for t in texts:
        got = cat(t)
        check(f"{k}: {t[:70]}", got == [k], got)

check("work after award is not about submitting the proposal", cat("The Contractor shall submit monthly reports in PDF format through the portal.", "C.3 Reports")[0] not in ("sub", "date"),
      cat("The Contractor shall submit monthly reports in PDF format through the portal.", "C.3 Reports"))
check("what the Government does stays the customer's", cat("The Government will upload responses to questions no later than December 10, 2026.") [0] not in ("sub", "date", "L"))
check("a rule he made still wins", S.suggest(M, {"text": "No single file shall exceed 25 MB."}, [{"phrase": "single file", "cat": "L", "scope": "effort"}])["cat"] == "L")

f = {(k, s): v for k, s, v in SR.find("No single file shall exceed 25 MB.")}
check("the size is read", f.get(("File", "File size")) == "25 MB", f)
f = {(k, s): v for k, s, v in SR.find(WANT["sub"][0])}
check("the portal is what is read, not the way that is refused", "Kestrel Acquisition Portal" in f.get(("Delivery", "Delivery"), ""), f)
check("a sentence says what it sets", HS.words("No single file shall exceed 25 MB.") == "file size: 25 MB", HS.words("No single file shall exceed 25 MB."))
check("the categories have names people know", S.CAT_NAME["sub"] == "How to Submit" and S.CAT_NAME["date"] == "Key Date")

print(f"HOWSUBMIT 43120 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
