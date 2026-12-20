"""3.22.0 the team's data never reaches GitHub: no Stationkeeper Data file, team pack, template library, standards file,
dictionary, phrase list, author list or acronym list (other than the generic starter in base\\) is tracked by git, and
the ignore list names them. A tracked one fails the build before anything is published.

Nicholas 2026-12-14: "Is the production datum making it to GitHub, if so it needs to never reach GitHub";
"Including acronyms. Never to be stored on GitHub. Nothing": the Production Datum in any form (a Global Standards
version file .skgs, a Global Standards folder, its manifest and notice, the values file) and any acronym list are named
here too, the generic starter in base/ must stay empty (header only), and no tracked archive may hold a Datum's files."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD_EXT = (".skdata", ".skteam", ".sklib", ".skknow", ".sktrain", ".skgs", ".skupdate")
BAD_NAMES = ("custom_dictionaries.json", "production_standards.json", "Company Standards.xlsx", "Global Standards.xlsx", "global_standards.json", "global_notice.json", "team_library_state.json", "team_bins.json", "banned_words.csv", "author_list.json",
             "wall_of_truth.json", "wall_of_truth.moved.json", "Global Wall of Truth.xlsx", "suggestion_rules.json", "acronym_database.csv", "datum_values.json",
             "acronym_not_terms.json", "acronym_history.csv")
BAD_DIRS = ("production_parts/", "template_library/", "data_backups/", "team_backups/", "knowledge_backups/", "Team library/")
BAD_WORDS = ("production datum", "global standards version")      # 2026-12-14: a Datum's file or folder, by its name
ACRONYM_DATA = (".csv", ".xlsx", ".xls", ".xlsm", ".docx", ".doc", ".txt", ".json", ".zip")   # 2026-12-14: an acronym list in any form
DATUM_MEMBERS = ("global_standards.json", "manifest.json", "datum_values.json")     # what a Datum's archive holds
STARTER = "base/acronym_database.csv"
STARTER_HEADER = "Term,Definition,Category,Action"
ALLOWED = ("base/",                       # the generic starter data shipped with the program
           "tests/golden/")
FICTIONAL = ALLOWED + ("test_samples/", "tests/")   # 2026-12-14: the Kestrel fixtures and the tests' own fictional files                 # 3.38.1: fictional golden files (tools/make_golden.py), never real data

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


try:
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout.splitlines()
except (OSError, subprocess.SubprocessError):
    files = None
if files is None or not files:
    check("not a git checkout: nothing to guard here", True)
else:
    bad = [f for f in files if not f.startswith(ALLOWED) and (f.lower().endswith(BAD_EXT) or os.path.basename(f) in BAD_NAMES
                                                            or any(d in f for d in BAD_DIRS))]
    check("git tracks none of the team's data", not bad, bad[:20])
    low = [(f, os.path.basename(f).lower()) for f in files]
    datum = [f for f, b in low if any(w in f.lower() for w in BAD_WORDS)]
    check("git tracks no Production Datum file or folder", not datum, datum[:20])
    acr = [f for f, b in low if ("acronym" in b or "exclusion lists" in b) and b.endswith(ACRONYM_DATA) and not b.endswith("_sha256.txt")
           and not f.startswith(FICTIONAL)]
    check("git tracks no acronym list", not acr, acr[:20])
    import zipfile
    held = []
    for f in files:
        if f.startswith(ALLOWED) or not os.path.isfile(os.path.join(ROOT, f)):
            continue
        try:
            if zipfile.is_zipfile(os.path.join(ROOT, f)):
                with zipfile.ZipFile(os.path.join(ROOT, f)) as z:
                    names = [n.replace("\\", "/").rsplit("/", 1)[-1].lower() for n in z.namelist()]
                if "global_standards.json" in names or "datum_values.json" in names or any(n.endswith(".skgs") for n in names):
                    held.append(f)
        except (OSError, zipfile.BadZipFile, RuntimeError, ValueError):
            pass
    check("no tracked archive holds a Production Datum's files", not held, held[:20])
    try:
        rows = [ln.strip() for ln in open(os.path.join(ROOT, STARTER), encoding="utf-8-sig") if ln.strip()]
    except OSError:
        rows = []
    check("the starter acronym database in base\\ holds no acronyms (its header only)", rows in ([], [STARTER_HEADER]), rows[:3])
ign = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
check("the ignore list names the team's data files", all(p in ign for p in ("*.skdata", "*.skteam", "*.sklib", "template_library/", "production_parts/")))
check("the ignore list names the Production Datum and acronym lists", all(p in ign for p in (
    "*.skgs", "global_standards.json", "global_notice.json", "datum_values.json", "*Production Datum*", "*Global Standards version*",
    "*[Aa]cronym*.csv", "*[Aa]cronym*.xlsx", "*[Aa]cronym*.docx")))
print(f"DATA GUARD {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
