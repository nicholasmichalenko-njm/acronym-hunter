"""DN-A (4.275.0, open item 218; claude/stationkeeper-acronyms-direction.md, "Document numbers left out by their letters";
his words 2026-12-21 14:26 MT and his card answers DN-Q1 "SF, then a number", DN-Q2 "No, it's a document number",
DN-Q3 "Both ways, no extra question"). One row on the Exclusion Lists, written KF#, leaves out every "KF, then a number"
find in every effort; KF alone stays a find; KF inside a number is not a use of KF; the reader takes a slash-joined
number whole and counts it once a place. Made-up Kestrel numbers only (KF-2201, KF4345, KF-0207/51190/316)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrskip as SK
import docnumbers as DN
import exclusionlists as XL
import effort as E

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


LABEL = "Kestrel_SOW.docx (section 'x', para 1-1)"
TEXT = ("Per KF-2201 and KF4345 and KF-0207/51190/316, the KF team set it. KF2201A and KF-2201.3 are older. "
        "KFX-12, AKF-1, KF 2201 and Kf-2201 are not KF numbers. See RS-422/485.")


def read(text=TEXT):
    out = {}
    A.match_chunks(out, [(LABEL, text)], A.build_matcher())
    return out


# ---- which finds are "letters, then a number" (DN-Q1)
for t, want in (("KF-2201", "KF"), ("KF4345", "KF"), ("KF2201A", "KF"), ("KF-0207/51190/316", "KF"), ("KF-2201.3", "KF"),
                ("KFX-12", "KFX"), ("AKF-1", "AKF"), ("KF 2201", ""), ("KF", ""), ("F-35", ""), ("MIL-STD-1553B", ""),
                ("KF-A12", "")):
    check(f"letters_of({t!r}) is {want!r}", DN.letters_of(t) == want, DN.letters_of(t))
check("a rule row is the letters and #", DN.rule_term("KF") == "KF#" and DN.rule_letters("KF#") == "KF"
      and DN.rule_letters("KF") == "" and DN.rule_letters("KF-2201") == "")

# ---- the reader with no rule: a slash-joined number whole, once a place
got = read()
check("no rule: KF-0207/51190/316 is found whole", got.get("KF-0207/51190/316", {}).get("count") == 1, sorted(got))
check("no rule: KF4345 counts once at its place (was twice)", got.get("KF4345", {}).get("count") == 1, got.get("KF4345"))
check("no rule: RS-422/485 is found whole", "RS-422/485" in got, sorted(got))
check("no rule: KF is still a find, inside numbers too (as before)", got.get("KF", {}).get("count", 0) >= 4, got.get("KF"))

# ---- the rule row on the shared Exclusion Lists (design 1)
n = XL.add(XL.ACRONYMS, [DN.row("KF", "Kestrel")])
rows = XL.read()[XL.ACRONYMS]
check("the rule is one row, KF#, with its note", n == 1 and [(r["term"], r["note"]) for r in rows] == [("KF#", "KF, then a number")], rows)
check("DN.rules reads it", DN.rules(None) == {"KF"}, DN.rules(None))
for t, want in (("KF-2201", XL.ACRONYMS), ("KF4345", XL.ACRONYMS), ("KF-0207/51190/316", XL.ACRONYMS), ("KF", ""),
                ("KFX-12", ""), ("AKF-1", ""), ("Kf-2201", "")):
    check(f"the rule leaves out {t!r}: {bool(want)}", XL._hits(t, None) == want, XL._hits(t, None))
check("the draft checks leave out a KF number too", "KF-2201" in XL.leaves_out() and "KF" not in XL.leaves_out())

# ---- the reader under a rule: KF inside a number is not a use (DN-Q2)
got = read()
check("under the rule KF counts only where written alone (three times)", got.get("KF", {}).get("count") == 3, got.get("KF"))
for t in ("KF-2201", "KF4345", "KF-0207/51190/316", "KF2201A", "KF-2201.3"):
    check(f"under the rule {t} is found once, whole", got.get(t, {}).get("count") == 1, got.get(t))
check("a space after the letters is not a number (call b)", "KF 2201" not in got)
check("other letters are not touched (KFX-12, AKF-1)", "KFX-12" in got and "AKF-1" in got, sorted(got))

# ---- after the scan: numbers marked Excluded, never To decide; KF stays to decide (design 3)
SK.apply(got)
for t in ("KF-2201", "KF4345", "KF-0207/51190/316"):
    check(f"{t} is marked Excluded", SK.is_skipped(got[t]) and got[t].get("status") == SK.SKIPPED, got[t])
check("KF itself is not excluded", not SK.is_skipped(got["KF"]), got["KF"])
check("KFX-12 is not excluded", not SK.is_skipped(got["KFX-12"]))

# ---- a database row written exactly wins (call a)
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as f:
    f.write("Term,Definition,Category,Action\nKF-86,Kestrel Frame 86,Acronym,Include\n")
got = read("The KF-86 frame and KF-2201.")
check("a database KF-86 is read as the database's", got.get("KF-86", {}).get("in_db") and not got["KF-86"].get("excluded"), got.get("KF-86"))
SK.apply(got)
check("... and the rule does not leave it out", not SK.is_skipped(got["KF-86"]) and SK.is_skipped(got["KF-2201"]), got.get("KF-86"))
os.remove(A.DB_FILE)

# ---- a find decided for the effort keeps its decision (call a)
got = read("KF-2201 here.")
got["KF-2201"]["effort"] = "In list"
SK.apply(got)
check("a number on the effort list keeps its decision", not SK.is_skipped(got["KF-2201"]))

# ---- the letters inside a number are not a use in the draft checks and first use (DN-Q2)
import acrheld as H
import firstuse
check("first use skips KF inside KF-2201", firstuse is not None and __import__("re").search(
    r"(?<![A-Za-z0-9])" + H.guard("KF") + "KF" + r"(?![A-Za-z0-9])", "Per KF-2201 only.") is None)
check("... and finds KF written alone", __import__("re").search(
    r"(?<![A-Za-z0-9])" + H.guard("KF") + "KF" + r"(?![A-Za-z0-9])", "Per KF-2201, the KF team.") is not None)

# ---- deleting the row brings the numbers back to decide (design 1)
XL.remove(XL.ACRONYMS, ["KF#"])
got = read()
SK.apply(got)
check("row deleted: KF-2201 comes back to decide", not SK.is_skipped(got["KF-2201"]) and DN.rules(None) == set())
check("row deleted: KF counts inside numbers again", got["KF"]["count"] >= 4, got["KF"])

# ---- an older reading of the row: KF# as a plain term matches nothing
check("a plain-term reading of KF# matches nothing", "KF#" not in got)

# ---- write(): the rule from a number, every effort or this effort (design 4, 5), once
class _L:
    def __init__(self, path, name):
        self.path, self.name, self.rows = path, name, {}


class _S:
    def __init__(self):
        self.effort = _L(os.path.join(tmp, "Kestrel", "Kestrel_Effort_List.xlsx"), "Kestrel")
        self.results, self.forms, self.last_scan = read(), {}, None

    def save(self):
        pass


s = _S()
os.makedirs(os.path.dirname(s.effort.path), exist_ok=True)
import effortbookfile as EBF, openpyxl
wb = openpyxl.Workbook(); wb.active.title = "Read me"; wb.save(EBF.book_path(s.effort.path, "Kestrel"))
added, locked = SK.exclude(s, ["KF-2201"], "every")
check("Exclusion list: every effort on KF-2201 writes KF#, not KF-2201", added == ["KF#"] and not locked
      and [r["term"] for r in XL.read()[XL.ACRONYMS]] == ["KF#"], (added, XL.read()[XL.ACRONYMS]))
check("... added from the effort", XL.read()[XL.ACRONYMS][0]["added_from"] == "Kestrel")
check("... every KF number marked at once", all(SK.is_skipped(s.results[t]) for t in ("KF-2201", "KF4345", "KF-0207/51190/316")))
check("... counted for the card line", DN.count(s.results, "KF") == 5, DN.count(s.results, "KF"))
added, locked = SK.exclude(s, ["KF4345"], "every")
check("a second KF number writes nothing more", added == [] and len(XL.read()[XL.ACRONYMS]) == 1)
SK.unexclude(s, ["KF#"], "every")
check("Undo takes the rule row off and the numbers come back", XL.read()[XL.ACRONYMS] == []
      and not SK.is_skipped(s.results["KF-2201"]))
added, locked = SK.exclude(s, ["KF-2201"], "effort")
book = XL.effort_book(s)
check("this effort: KF# on the effort's own Exclusion List", added == ["KF#"] and [r["term"] for r in XL.read(book)[XL.ACRONYMS]] == ["KF#"]
      and XL.read()[XL.ACRONYMS] == [], XL.read(book)[XL.ACRONYMS])
check("... the effort's numbers marked Excluded in this effort", s.results["KF4345"].get("excluded_here") == XL.ACRONYMS)
check("... and the scan reads this effort's rule", XL.set_current(book) is None and "KF" in DN.letters_now())
SK.unexclude(s, ["KF#"], "effort")
XL.set_current(None)

# ---- hold_now: KF inside the kept text's numbers moves out of KF's count at once
s = _S()
s.last_scan = {"cache": {"x": {"chunks": [(LABEL, TEXT)]}}}
before = s.results["KF"]["count"]
was = DN.hold_now(s, "KF")
check("hold_now takes KF's finds inside numbers off its count", s.results["KF"]["count"] == 3 and before == 6,
      (before, s.results["KF"]))
DN.put_back(s, was)
check("... and put_back gives them back (Undo)", s.results["KF"]["count"] == before)

# ---- a term added that can have numbers (design 4)
check("letters only, two to eight, a capital first, can have a rule", DN.can_rule("KF") and DN.can_rule("DoD")
      and not DN.can_rule("K") and not DN.can_rule("KF-2201") and not DN.can_rule("dB") and not DN.can_rule("ABCDEFGHI"))

print(f"\n{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
