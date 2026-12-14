"""2026-12-14 the release guard (tools/release_guard.py) refuses any file to be published that is, or holds, a Production
Datum or an acronym list (Nicholas 2026-12-14: "Including acronyms. Never to be stored on GitHub. Nothing"). Fictional
files only, made here."""
import os, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import release_guard as G

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()


def make(name, members):
    p = os.path.join(tmp, name)
    with zipfile.ZipFile(p, "w") as z:
        for m in members:
            z.writestr(m, "fictional")
    return p


ok = make("Stationkeeper_US_9.9.9.zip", ["Stationkeeper_US_9.9.9\\Stationkeeper.exe", "Stationkeeper_US_9.9.9\\_internal\\docs\\README.txt",
                                          "Stationkeeper_US_9.9.9\\About Stationkeeper\\CHECKSUM.txt"])
check("a program zip with no data passes", G.check(ok) == [] and G.main([ok]) == 0)
for label, member in (("a Global Standards version file", "X\\_internal\\Global Standards version 13.skgs"),
                      ("its manifest", "X\\_internal\\global_standards.json"),
                      ("the values file", "X/config/datum_values.json"),
                      ("a Production Datum folder", "X\\Production Datum\\rules.json"),
                      ("a Global Standards folder", "X/Global Standards/v13/manifest.json"),
                      ("the acronym database", "X\\_internal\\acronym_database.csv"),
                      ("an acronym list workbook", "X\\Kestrel Acronym List.xlsx"),
                      ("a team data file", "X\\Team.skdata"),
                      ("a data folder", "X\\Stationkeeper Data\\notes.txt")):
    p = make(f"bad_{len(checks)}.zip", ["X\\Stationkeeper.exe", member])
    check(f"a zip holding {label} is refused", G.check(p) and G.main([p]) == 1, G.check(p))
inner = make("inner.zip", ["acronym_database.csv"])
outer = os.path.join(tmp, "Stationkeeper_US_Update_9.9.9.skupdate")
with zipfile.ZipFile(outer, "w") as z:
    z.writestr("update_info.json", "{}"); z.write(inner, "files/inner.zip")
check("a pack holding a zip that holds an acronym list is refused", G.check(outer), G.check(outer))
dat = os.path.join(tmp, "Global Standards version 14.skgs"); open(dat, "wb").write(b"x")
check("a Datum file itself is refused", G.main([dat]) == 1)
for f in ("Stationkeeper_US_9.9.9_SBOM.cdx.json", "AcronymHunter_SHA256.txt"):
    q = os.path.join(tmp, f); open(q, "w").write("{}")
    check(f"{f} (a release's own record) passes", G.main([q]) == 0)
print(f"RELEASE GUARD {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
