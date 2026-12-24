"""4.168.3 (ME1; Nicholas 2026-12-09 11:58 MT: "I also want to be able to modify meaning options from the app and have it
update the database. I'm seeing some inconsistent capitalization and I want to resolve these as I go"). A meaning in
the Acronym Database is corrected in place: the row keeps its type, its action and its other columns; a correction that
makes it the same as another row of the term leaves one row; loading his own file again does not bring the old
wording back beside it. Fictional content (Kestrel)."""
import csv, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
import app_gui as A
import acrdb, master_db as MD

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def rows(term=None):
    return [(r[0], r[1], r[2], r[3]) for r in A.read_db_rows() if term is None or r[0] == term]


mine = os.path.join(tempfile.mkdtemp(), "The Acronym Database.csv")
with open(mine, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["Term", "Definition", "Category"])
    w.writerow(["KGS", "kestrel ground station", "Acronym"]); w.writerow(["KTV", "Kestrel Test Vehicle", "Acronym"])
    w.writerow(["KTV", "Kestrel Televison", "Acronym"]); w.writerow(["µV", "Microvolt", "Unit"])
    w.writerow(["KSE", "Kestrel Suport Equipment", "Acronym"])
os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
MD.load_master(mine)
check("capitals corrected in place", acrdb.edit_meaning("KGS", "kestrel ground station", "Kestrel Ground Station") == "changed"
      and rows("KGS") == [("KGS", "Acronym", "Kestrel Ground Station", "Include")], rows("KGS"))
check("a misspelling corrected; the term's other meaning is untouched", acrdb.edit_meaning("KTV", "Kestrel Televison", "Kestrel Television") == "changed"
      and sorted(r[2] for r in rows("KTV")) == ["Kestrel Television", "Kestrel Test Vehicle"], rows("KTV"))
check("a unit's row keeps its type and its symbol", acrdb.edit_meaning("µV", "Microvolt", "microvolt") == "changed"
      and [(r[1], r[2]) for r in A.read_db_rows() if A.fold(r[0]) == A.fold("µV")] == [("Unit", "microvolt")], rows())
check("the same wording again: nothing to do", acrdb.edit_meaning("KGS", "Kestrel Ground Station", "Kestrel Ground Station") == "same")
before = rows()                                   # every row, whatever the Acronym Database began with
check("a meaning the database does not hold: nothing is written", acrdb.edit_meaning("KGS", "Kestrel Gate Shed", "x") == "missing"
      and acrdb.edit_meaning("KQZ", "a", "b") == "missing" and rows() == before and len(rows(None)) >= 5, rows())
check("an empty correction is refused", acrdb.edit_meaning("KGS", "Kestrel Ground Station", "  ") == "missing" and rows("KGS")[0][2] == "Kestrel Ground Station")
check("corrected into the term's other meaning: one row is left", acrdb.edit_meaning("KTV", "Kestrel Television", "Kestrel Test Vehicle") == "merged"
      and rows("KTV") == [("KTV", "Acronym", "Kestrel Test Vehicle", "Include")], rows("KTV"))
acrdb.edit_meaning("KSE", "Kestrel Suport Equipment", "Kestrel Support Equipment")
info = MD.load_master(mine)
check("... nor a misspelling his file still has: the corrected row stays, alone", [r[2] for r in rows("KSE")] == ["Kestrel Support Equipment"]
      and info["added"] == 0 and rows("KTV") == [("KTV", "Acronym", "Kestrel Test Vehicle", "Include")], (rows("KSE"), rows("KTV"), info))   # nor the meaning he merged away
defs = sorted(r[2] for r in rows("KGS"))
check("loading his file again does not put the old capitals back beside the corrected row", defs == ["Kestrel Ground Station"], defs)
n = sum(checks)
print(f"TEST MEANINGEDIT 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
