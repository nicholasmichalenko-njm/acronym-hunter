"""4.187.11 (open item 159; his report, 2026-12-14, via the skip-list thread: the scan finds the plain lowercase word
"will"): a lowercase common word after a number ("Phase 2 will") is not a unit, unless the database knows it or it is a
unit written as a word (bar, gal, mil, ohm, bit). Fictional content (the Kestrel program)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A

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
    return {t: d.get("category") for t, d in out.items() if d.get("count")}


got = found("Phase 2 will start on day 3 and Step 4 begins after 6 weeks. The tank holds 5 gal at 10 bar, weighs 3 kg and "
            "runs 2 km at 40 kHz with 4 ohm and 8 bit words.")
for w in ("will", "and", "begins", "after", "at", "weighs", "runs", "with", "words"):
    check(f"the plain word {w!r} after a number is not found", w not in got, got.get(w))
for u in ("gal", "bar", "kg", "km", "kHz", "ohm", "bit"):
    check(f"the unit {u!r} after a number is still found", u in got, sorted(got))
check("a common word the database holds as a unit is found (ion)", "ion" in found("A beam of 3 ion pulses."), found("A beam of 3 ion pulses."))
def count(text):
    out = {}
    A.match_chunks(out, [("a.pptx (Slide 1)", text)], A.build_matcher())
    return {t: d["count"] for t, d in out.items()}


# 4.372.0 (D96): a unit after a number was counted by the check for a unit alone and again by the one for a number and its unit
for text, want in (("The GSE powers the TTC link and the EPS for 30 kW.", 1), ("The kW rating is set.", 1), ("It uses 30 kW now and 40 kW later.", 2), ("Between 30 kW and the kW limit.", 2)):
    check(f"kW is counted once each place: {text}", count(text).get("kW") == want, count(text))
check("a unit the database holds is counted once each place too (km)", count("It runs 30 km now, near the km limit.").get("km") == 2, count("It runs 30 km now, near the km limit."))
print(f"UNIT WORDS 418711 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
