"""4.141.0 (WD1): letters inside a plain word are not the term (Nicholas 2026-12-06 21:39 MT: "I also get acronym
candidates hat do match what I have in the database but they are often inside other words simply because that is how
the word is spelled"), and Part of a word keeps a rule so the scan never reports that term inside that word again.
Fictional content (the Kestrel program)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrskip as SK
import wordparts as WP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as f:
    f.write("Term,Definition,Category,Action\nst,Street,Abbreviation,Include\nth,Thousand,Abbreviation,Include\n"
            "co,Company,Abbreviation,Include\nion,Ion,Unit,Include\nNASA,National Aeronautics and Space Administration,Acronym,Include\n"
            "KGS,Kestrel Ground Station,Acronym,Include\nRFP,Request for Proposal,Acronym,Include\nkm,kilometre,Unit,Include\n")


def found(text):
    m = A.build_matcher()
    out = {}
    A.match_chunks(out, [("Kestrel.docx (section 'x', para 1-1)", text)], m)
    return {t for t, d in out.items() if d.get("count")}


got = found("The 1st and 4th passes run from the KGS on 22 Main st, then co-located with the RFPs; ions drift 10 km.")
check("an ordinal ending after a digit is not a find (1st, 4th)", "th" not in got and "st" not in found("The 1st and 21st passes"), got)
check("... while st on its own still is", "st" in got, got)
check("the front of a hyphenated plain word is not a find (co-located)", "co" not in got, got)
check("a plain word with s is not a find (ions)", "ion" not in got, got)
check("terms in capitals stay finds, a plural too (KGS, RFPs), and a unit after a number (10 km)", {"KGS", "RFP", "km"} <= got, got)
got2 = found("The co founder signed. Then CO-located? NASA-STD-8739.8 applies.")
check("co as its own word is still a find; capitals before a hyphen are terms (NASA in NASA-STD-8739.8)", "co" in got2 and "NASA" in got2, got2)
# Part of a word: a rule kept, the scan leaves the term out inside that word only
got3 = found("The KGSX unit and the KGS site.")
check("before a mark: (KGSX is not KGS by the database rule; checked as the control)", "KGS" in got3, got3)
SK.add("KGS", word="KGS/LT")
got4 = found("Read KGS/LT then go.")
got5 = found("Read KGS/LT and the KGS site.")
check("Part of a word: the term is not reported inside that word", "KGS" not in got4, got4)
check("... and still is where it stands alone", "KGS" in got5, got5)
check("word_at takes the word a find sits in, its last full stop off", WP.word_at("Use co-located.", 4, 6) == "co-located"
      and WP.word_at("(KGS/LT)", 1, 4) == "KGS/LT")
res = {"KGS": {"locations": []}}
SK.part_of_word(res, "KGS", "KGS/LT")
check("Part of a word on the card: left out of To decide until the next scan", res["KGS"].get("known") and SK.is_skipped(res["KGS"]))
import acrsay as SAY
check("... its Status reads Excluded (4.190.0, EL3: was Left out always)", SAY.decided(res["KGS"]) == "Excluded")
SK.remove("KGS", None); SK.apply(res)
check("Take off Left out always removes its marks too", not res["KGS"].get("part_of_word") and not res["KGS"].get("known") and not WP.rules())
k = sum(checks)
print(f"{k}/{len(checks)} passed")
sys.exit(0 if k == len(checks) else 1)
