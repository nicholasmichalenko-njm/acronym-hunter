"""LR4 (4.167.0, claude/stationkeeper-acronyms-direction.md): Not a term, learned across efforts. Each Not a term is
noted against its effort on this PC; at three efforts the card asks once; Yes puts the term on the Exclusion List, No
is remembered; taking it back in one effort takes that effort off. Without windows; fictional terms."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrdb
import notterms as NTM

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.DB_FILE = os.path.join(tmp, "acronym_database.csv")
d = os.path.join(tmp, "pc")
NTM.note(["KQZ", "TBD"], "Kestrel A", folder=d)
NTM.note(["KQZ"], "Kestrel B", folder=d)
check("two efforts: the card does not ask yet", NTM.offer("KQZ", folder=d) == 0)
NTM.note(["KQZ"], "Kestrel B", folder=d)
check("the same effort twice counts once", NTM.load(d)["KQZ"]["efforts"] == ["Kestrel A", "Kestrel B"], NTM.load(d))
NTM.note(["KQZ"], "Kestrel C", folder=d)
check("three efforts: the card asks, with the count", NTM.offer("KQZ", folder=d) == 3)
NTM.note(["KQZ"], "Kestrel C", on=False, folder=d)
check("taken back in one effort: that effort comes off and the card does not ask", NTM.offer("KQZ", folder=d) == 0
      and NTM.load(d)["KQZ"]["efforts"] == ["Kestrel A", "Kestrel B"])
NTM.note(["KQZ"], "Kestrel C", folder=d)
check("No is remembered: never asked again", NTM.answer("KQZ", False, folder=d) == "no" and NTM.offer("KQZ", folder=d) == 0
      and NTM.load(d)["KQZ"]["efforts"] == ["Kestrel A", "Kestrel B", "Kestrel C"])
for e in ("Kestrel A", "Kestrel B", "Kestrel C"):
    NTM.note(["TBD"], e, folder=d)
check("Yes puts the term on the Exclusion List and the card never asks again", NTM.answer("TBD", True, folder=d) == "yes"
      and acrdb.on_exclusion_list("TBD") and NTM.offer("TBD", folder=d) == 0)
NTM.note(["XYZ"], "Kestrel A", folder=d); NTM.note(["XYZ"], "Kestrel A", on=False, folder=d)
check("a term with no effort left and never asked leaves the file", "XYZ" not in NTM.load(d))
check("no effort (the Acronym Finder's own space) notes nothing", NTM.note(["KQZ"], "", folder=d) == 0)
print(f"{sum(checks)}/{len(checks)} passed")
print(f"TEST NOTTERMS {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
