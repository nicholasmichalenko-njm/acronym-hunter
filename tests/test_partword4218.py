"""4.218.0 (PW2, open item 157): Part of a word... under Not a term... (his words 2026-12-17 15:04 MT: "When selecting not
a term., I don't see a way to say that it's not a term because it's part of an existing word. For example, it detects A
in the word Adjudicate but it's not a term because Adjudicate is an actual word but not a term"). A database term is
found inside a word only where the reading split the word (a picture read as "A djudicate", a large first letter): the
rule now holds there too, the word is guessed whole from the split reading, and a candidate in capitals (ADJ in
"ADJ UDICATE") keeps the rule as a database term does. Fictional content (the Kestrel program)."""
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
    f.write("Term,Definition,Category,Action\nA,ampere,Unit,Include\nKGS,Kestrel Ground Station,Acronym,Include\n")


def read(text):
    out = {}
    A.match_chunks(out, [("Kestrel_Tech.docx (section 'x', para 1-1)", text)], A.build_matcher())
    return out


# the word around a find, from the reading
check("the word a find sits in", WP.around("We Adjudicate the claim.", 3, 4, "A") == "Adjudicate", WP.around("We Adjudicate the claim.", 3, 4, "A"))
check("a split reading is joined: A djudicate is Adjudicate", WP.around("We A djudicate the claim.", 3, 4, "A") == "Adjudicate",
      WP.around("We A djudicate the claim.", 3, 4, "A"))
check("... in capitals too: ADJ UDICATE is ADJUDICATE", WP.around("ADJ UDICATE CLAIMS", 0, 3, "ADJ") == "ADJUDICATE",
      WP.around("ADJ UDICATE CLAIMS", 0, 3, "ADJ"))
check("a term standing alone gives no word", WP.around("Set A to 5 now.", 4, 5, "A") == "", WP.around("Set A to 5 now.", 4, 5, "A"))
check("a full stop after the word is not part of it", WP.around("They A djudicate.", 5, 6, "A") == "Adjudicate",
      WP.around("They A djudicate.", 5, 6, "A"))

# before the rule: the split reading gives a find of A (as his document did)
check("before: A is found in a split reading of Adjudicate", "A" in read("We A djudicate the claim."))
SK.add("A", "Adjudicate")
check("after Part of a word: A is not found in the split reading", "A" not in read("We A djudicate the claim."),
      read("We A djudicate the claim."))
check("... nor with the split written in capitals", "A" not in read("WE A DJUDICATE CLAIMS"), read("WE A DJUDICATE CLAIMS"))
check("... and A standing on its own is still found", "A" in read("The load draws 5 A at start."))
check("... in the same passage as the split word", "A" in read("We A djudicate the claim at 5 A."))
check("another term is not touched", "KGS" in read("The KGS team will A djudicate."))
check("the whole word still gives nothing", "A" not in read("We Adjudicate the claim."))

# a candidate in capitals keeps the same rule
check("before: ADJ is a candidate in a split reading", "ADJ" in read("THE BOARD WILL ADJ UDICATE"))
SK.add("ADJ", "ADJUDICATE")
check("after Part of a word: ADJ is not a candidate there", "ADJ" not in read("THE BOARD WILL ADJ UDICATE"),
      read("THE BOARD WILL ADJ UDICATE"))
check("... and ADJ on its own is still a candidate", "ADJ" in read("Set the ADJ value."))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
