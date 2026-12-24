"""4.252.0 (AM2, open items 184 and 206; his C7 of 2026-12-16 18:07 MT: "I want to be able to add the database, add
multiple, remove one or all. And even if they are loaded, toggle ones on or off for processed docs to run against"; C8:
"Adding Acronym database files should be in the Settings since they are global"). acrdbs keeps this PC's acronym
databases: Acronym Database and any number added, each ticked on or off; the scan reads only the ticked ones. An
added database is read where it is and never written. Fictional (Kestrel)."""
import csv, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui as A
import acrdbs as DB
import formats

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
DB.PATH = os.path.join(tmp, "acronym_databases.json")
mine = os.path.join(tmp, "acronym_database.csv")
A.DB_FILE = mine
with open(mine, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["Term", "Category", "Definition", "Action"])
    w.writerow(["KMOC", "Acronym", "Kestrel Mission Operations Center", "Include"])
team = os.path.join(tmp, "Kestrel team database.csv")
with open(team, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["Term", "Category", "Definition", "Action"])
    w.writerow(["KGS", "Acronym", "Kestrel Ground Segment", "Include"])
    w.writerow(["KMOC", "Acronym", "Kestrel Mission Ops Cell", "Include"])

check("at first only Acronym Database, ticked", DB.entries() == [(DB.MINE, "Acronym Database", True)], DB.entries())
check("1 of 1 in use", DB.in_use() == (1, 1) and DB.summary() == "1 of 1 in use", DB.summary())
DB.add([team, team])
check("a database added once, ticked, named by its file", DB.entries()[1:] == [(team, "Kestrel team database", True)], DB.entries())
inc = A.load_database()[0]
check("the scan reads both: a term only in the added one is known", "KGS" in inc, sorted(inc))
check("a term in both has both meanings", sorted(inc["KMOC"]["definitions"]) == ["Kestrel Mission Operations Center", "Kestrel Mission Ops Cell"], inc.get("KMOC"))
DB.set_on(team, False)
inc = A.load_database()[0]
check("ticked off: the scan no longer reads it", "KGS" not in inc and inc["KMOC"]["definitions"] == ["Kestrel Mission Operations Center"], sorted(inc))
check("1 of 2 in use", DB.summary() == "1 of 2 in use", DB.summary())
DB.set_on(DB.MINE, False); DB.set_on(team, True)
inc = A.load_database()[0]
check("The Acronym Database ticked off: only the added one is read", "KGS" in inc and inc["KMOC"]["definitions"] == ["Kestrel Mission Ops Cell"], inc.get("KMOC"))
DB.set_on(DB.MINE, True)
with open(team, encoding="utf-8") as fh:
    before = fh.read()
A.load_database()
with open(team, encoding="utf-8") as fh:
    check("an added database is never written", fh.read() == before)
gone = os.path.join(tmp, "Moved away.csv")
DB.add([gone])
check("a database whose file is gone is listed, and the scan carries on", any(e[1].startswith("Moved away") for e in DB.entries())
      and "KGS" in A.load_database()[0])
check("its words say the file is missing", "not found" in DB.label_of(gone), DB.label_of(gone))
DB.remove(gone)
check("Remove takes one off", [e[0] for e in DB.entries()] == [DB.MINE, team], DB.entries())
DB.remove_all()
check("Remove all leaves The Acronym Database alone", [e[0] for e in DB.entries()] == [DB.MINE], DB.entries())
with open(DB.PATH, encoding="utf-8") as fh:
    saved = json.load(fh)
check("kept in acronym_databases.json with its format number", saved.get("format") == 1 and "acronym databases" in formats.FORMATS
      and formats.FORMATS["acronym databases"][2] == 1, saved)
with open(DB.PATH, "w", encoding="utf-8") as fh:
    fh.write("not json")
check("a damaged file reads as The Acronym Database alone", [e[0] for e in DB.entries()] == [DB.MINE], DB.entries())

n = sum(checks)
print(f"AM2 DATABASES 42520 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
