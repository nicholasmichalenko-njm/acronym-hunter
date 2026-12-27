"""4.361.0 (G10 of the pressure test, W12; LU-3): the customer's file name rule is read into the words every name must hold. A
rule only read is said and holds nothing; one a person confirmed is held. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import filerule as FR, finalcheck as FC, pkgcheck as PK
from pypdfium2 import PdfDocument

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


W = FR.words
check("the fixed parts of a pattern, not what stands in brackets",
      W("File names shall follow the convention KES-26-R-0042_<Offeror Name>_Vol<Roman numeral>.pdf.") == ["KES-26-R-0042", "Vol"],
      W("File names shall follow the convention KES-26-R-0042_<Offeror Name>_Vol<Roman numeral>.pdf."))
check("square brackets too", W("KES-26-R-0042_[Company]_Volume[X].docx") == ["KES-26-R-0042", "Volume"], W("KES-26-R-0042_[Company]_Volume[X].docx"))
check("a part that is a word for something else is no fixed word", W("KES-26-R-0042_OfferorName_VolumeNumber.pdf") == ["KES-26-R-0042"], W("KES-26-R-0042_OfferorName_VolumeNumber.pdf"))
check("an example of one volume's name gives its number alone", W("Name each file as in KES-26-R-0042_Volume1_Technical.pdf") == ["KES-26-R-0042"],
      W("Name each file as in KES-26-R-0042_Volume1_Technical.pdf"))
check("a sentence that asks for the solicitation number gives the effort's", W("File names shall include the solicitation number.", "KES-26-R-0042") == ["KES-26-R-0042"])
check("... and nothing when the number is not known", W("File names shall include the solicitation number.") == [])
check("a rule with no words to hold gives none", W("File names shall be no longer than 40 characters.", "KES-26-R-0042") == [])
check("empty is empty", W("") == [] and W(None) == [])

tmp = tempfile.mkdtemp()


def pdf(name):
    p = os.path.join(tmp, name); d = PdfDocument.new(); d.new_page(612, 792); d.save(p); d.close()
    return p


good, bad = pdf("KES-26-R-0042_Kestrel_VolI.pdf"), pdf("Vol 3 Past Performance FINAL.pdf")
row = lambda **k: dict({"key": "File | File naming", "kind": "File", "subject": "File naming", "value": "KES-26-R-0042_<Offeror>_Vol<Roman numeral>.pdf",
                        "holds": False}, **k)
r = PK.check([good, bad], [row()])
f = {x["file"]: x for x in r["files"]}
b = f[os.path.basename(bad)]
check("a rule only read: the wrong name is said beside the file", any("file name does not hold “KES-26-R-0042”" in n for n in b["notes"]), b["notes"])
check("... as the customer's rule, not confirmed", any("not confirmed" in n for n in b["notes"]), b["notes"])
check("... and is no problem", not any("file name" in p for p in b["problems"]), b["problems"])
check("the right name says nothing", not any("file name" in n for n in f[os.path.basename(good)]["notes"]))
check("the names are listed for the report", r["names"] == [os.path.basename(bad)], r.get("names"))
r = PK.check([good, bad], [row()], must_contain=["KES-26-R-0042", "Vol"])
check("words already held are not said twice", r["names"] == [] and r["files"][1]["problems"].count("file name does not contain “KES-26-R-0042”") == 1, r["files"][1])
r = PK.check([bad], [row(value="File names shall include the solicitation number.")], solicitation="KES-26-R-0042")
check("the solicitation's number reaches the check", r["names"] == [os.path.basename(bad)], r)

whole = FC.whole({"package": {"files": [{}, {}], "problems": 0, "missing": [], "names": [os.path.basename(bad)]}})
ln = next(x for x in whole["lines"] if x["check"] == "The package folder")
check("the report never passes a package with a name the rule refuses", ln["status"] == FC.HUMAN and os.path.basename(bad) in ln["detail"], ln)
check("... and says how to hold it", "Use These Words" in ln["detail"], ln["detail"])
import shutil
real = os.path.join(tmp, "Vol 4 FINAL.pdf")
shutil.copy2(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_samples", "rfp_hard", "Hard_RFP.pdf"), real)
v = FC.run({"name": "Volume IV", "pdf": real}, {"rows": [row()], "one_file": True, "first": False})
ln = next(x for x in v["lines"] if x["check"] == "The PDF as the portal takes it")
check("a volume's own PDF: a person looks at the name", "not confirmed" in ln["detail"] and ln["status"] != FC.PASS, ln)

print(f"FILE RULE 43610 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
