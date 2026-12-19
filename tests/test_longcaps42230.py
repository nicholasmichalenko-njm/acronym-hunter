"""4.223.0: a run of nine to fifteen capitals is found wherever a shorter one is (Nicholas 2026-12-18: "Acronym scanner
missed TACSATCOM in text, not a graphic"). The long-run reader (4.30.8) dropped the run outright when another capital
word sat beside it (the UHF TACSATCOM terminal), when it stood alone on its line, and when a hyphen joined it to a word
(TACSATCOM-enabled). Short terms in those places were always found, with the heading-word mark deciding later. Now the
long run is read the same way. Words in capitals in a heading stay out. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
from docx import Document
import app_gui as A

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def scan(*lines):
    p = os.path.join(tempfile.mkdtemp(), "Kestrel_long.docx")
    d = Document()
    for ln in lines:
        d.add_paragraph(ln)
    d.save(p)
    return A.analyze_batch([p], lambda *a, **k: None)


def found(r, t):
    return t in r and not r[t].get("excluded")


r = scan("The UHF TACSATCOM terminal links the Kestrel site.")
check("beside another capital word: the UHF TACSATCOM terminal", found(r, "TACSATCOM"), sorted(r))
r = scan("TACSATCOM (UHF) links the Kestrel site.")
check("before a term in brackets: TACSATCOM (UHF)", found(r, "TACSATCOM"), sorted(r))
r = scan("TACSATCOM")
check("alone on its line", found(r, "TACSATCOM"), sorted(r))
r = scan("The TACSATCOM-enabled radio is fielded.")
check("joined by a hyphen to a word: TACSATCOM-enabled", found(r, "TACSATCOM"), sorted(r))
r = scan("The Kestrel non-TACSATCOM radio is fielded.")
check("after a word and a hyphen: non-TACSATCOM", found(r, "TACSATCOM"), sorted(r))
r = scan("Tactical Satellite Communications (TACSATCOM) links the site. The UHF TACSATCOM terminal is used.")
check("each use is counted", found(r, "TACSATCOM") and r["TACSATCOM"]["count"] == 2, r.get("TACSATCOM"))
r = scan("Narrowband TACSATCOM links the site; MILSATCOM too.")
check("what was found before is still found", found(r, "TACSATCOM") and found(r, "MILSATCOM"), sorted(r))
r = scan("SECTION 3 INTEROPERABILITY REQUIREMENTS", "The plan covers interoperability and requirements.")
check("words in a capital heading stay out: INTEROPERABILITY, REQUIREMENTS",
      not found(r, "INTEROPERABILITY") and not found(r, "REQUIREMENTS"), sorted(t for t in r if found(r, t)))
r = scan("KESTREL ENGINEERING TRANSITION PLAN")
check("a heading of long ordinary words gives no long finds", not found(r, "ENGINEERING"), sorted(t for t in r if found(r, t)))
r = scan("2.1 SPACECRAFT FRAMEWORK", "1.0 BACKGROUND")
check("an English word in a capital heading stays out: SPACECRAFT, FRAMEWORK, BACKGROUND",
      not ({"SPACECRAFT", "FRAMEWORK", "BACKGROUND"} & {t for t in r if found(r, t)}), sorted(t for t in r if found(r, t)))
r = scan("KESTREL TACSATCOM OVERVIEW")
check("a term in a capital heading is still found: TACSATCOM", found(r, "TACSATCOM"), sorted(r))
r = scan("The TACSATCOM-UHF link is set.")
check("a capital join is still read as a joined term", "TACSATCOM-UHF" in r or {"TACSATCOM", "UHF"} <= set(r), sorted(r))
n = sum(checks)
print(f"TEST LONGCAPS 42230 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
