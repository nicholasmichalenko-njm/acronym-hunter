"""4.365.0 (OG-A, open item 289; his cards 2026-12-27): which finds go in Decide's Likely Ordinary Words group, and which never
do. The rule only (acrordinary), no window. Fictional content."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrordinary as AO

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def kinds(words, people=()):
    return {w: AO.kind(w, people) for w in words.split()}


def all_are(want, words, people=()):
    got = kinds(words, people)
    return all(v == want for v in got.values()), {k: v for k, v in got.items() if v != want}


for name, want, words in (
        ("words of four letters or more, his three missed ones first", AO.WORD, "BRACKET SURFACE CHECKED DRAWN WARNING OVERVIEW PARK WARD JUNE TORQUE"),
        ("the short words on the fixed list", AO.WORD, "OF PER AND THE FOR KEY"),
        ("people's names", AO.NAME, "PATEL CHEN KOWALSKI NGUYEN SHARON"),
        ("a zero read for the letter O, and two words run together", AO.MISREAD, "T0RQUE B0LT CARGOLATCH"),
        ("short words that are often acronyms stay out", "", "MAX STD EVA ROM IT AT SOW DOE"),
        ("drafting abbreviations stay out", "", "DWG TYP MATL REV ASSY QTY SPEC TEMP"),
        ("acronyms that look like words stay out", "", "NASA CAGE COTS LASER RADAR SONAR SATCOM SWAT SAMS NATO C0TS LASERCAGE"),
        ("real acronyms stay out", "", "PDR KTX TACSATCOM MILSATCOM CDRL SEIT S0W KQ0V"),
        ("small and mixed letters, numbers and marks stay out", "", "Bracket bracket BRACKET-2 R&D T1RQUE PaTEL")):
    ok, bad = all_are(want, words)
    check(name, ok, bad)

check("someone named in the effort is a name, however rare", AO.kind("ZZYVEK") == "" and AO.kind("ZZYVEK", ["Ana Zzyvek"]) == AO.NAME)
check("a surname typed in capitals leaves the rest of that person's name", AO.kind("ZZYVEKA", ["Zzyveka VAN DER BERG"]) == AO.NAME)
check("... three letters too, but not a role or a set of initials typed there", AO.kind("LIM", ["Jo Lim"]) == AO.NAME and AO.kind("TBD", ["TBD"]) == "" and AO.kind("PMO", ["PMO Lead"]) == "")
check("... and a name that is also a word is a word", AO.kind("PARK", ["Jo Park"]) == AO.WORD)
check("a misread says what it reads as", AO.reads_as("T0RQUE") == "TORQUE" and AO.reads_as("CARGOLATCH") == "CARGO LATCH", (AO.reads_as("T0RQUE"), AO.reads_as("CARGOLATCH")))
check("words go to every effort; names and misreads to this one", AO.GOES[AO.WORD] == "every" and AO.GOES[AO.NAME] == AO.GOES[AO.MISREAD] == "effort")


class WS:
    root = tmp

    def __init__(self):
        self.d = {}

    def get(self, k, default=None):
        return self.d.get(k, default)

    def set(self, k, v):
        self.d[k] = v


class S:
    effort = None

    def __init__(self, results):
        self.results, self.ws = results, WS()

    def known_in(self, t, d):
        return ["Master database"] if d.get("on_db") else ["Customer list"] if d.get("client") else []


loc = {"locations": ["A.docx (p.1)"]}
s = S({"BRACKET": dict(loc), "PATEL": dict(loc), "T0RQUE": dict(loc), "PDR": dict(loc),
       "SHIELD": dict(loc, on_db=True), "VALVE": dict(loc, client=True), "PANEL": dict(loc, effort="In the list"),
       "BRIDGE": dict(loc, spelled=[{"definition": "Basic Relay In Digital Ground Equipment", "where": "A.docx (p.1)"}]),
       "ANCHOR": dict(loc, phrases=[{"definition": "Advanced Navigation Control", "where": "A.docx (p.1)", "sure": 1}]),
       "FILTER": dict(loc, phrases=[{"definition": "find it later", "where": "A.docx (p.1)", "sure": 0}]),
       "OF": dict(loc, phrases=[{"definition": "Orbital Flight", "where": "A.docx (p.1)", "sure": 1}]),
       "TRUSS": dict(loc), "HATCH": dict(loc), "SENSOR": dict(loc, plural_of="X"), "MOTOR": dict(loc, excluded=True),
       "COVER": dict(loc, known=True), "[Not scanned]": {"category": "Not Scanned", "locations": []}})
s.ws.set("acronym_later", {"TRUSS": {"reason": "author"}})
got = AO.group(s, reviewed={"HATCH"})
check("the group: what is likely ordinary and still to decide", got == {"BRACKET": AO.WORD, "PATEL": AO.NAME, "T0RQUE": AO.MISREAD, "FILTER": AO.WORD, "OF": AO.WORD}, got)
AO.keep(s, ["BRACKET"])
check("a word unticked does not go back in the group", "BRACKET" not in AO.group(s) and AO.kept(s) == {"BRACKET"}, AO.group(s))
AO.unkeep(s, ["BRACKET"])
check("... until Undo", "BRACKET" in AO.group(s))
check("no session: nothing", AO.group(None) == {})
import acrcarry, acrdocpart, programdocs
check("an unticked word goes with its document and its list", all(AO.KEY in x for x in (acrcarry.SETTINGS, acrdocpart.SETTINGS, programdocs.KEYS)))

# one write for many rows, so Undo of a long list is not one write a word
import exclusionlists as XL
folder = os.path.join(tmp, "lists"); os.makedirs(folder)
XL.add(XL.TERMINOLOGY, [{"term": t} for t in ("BRACKET", "SURFACE", "CHECKED", "DRAWN")], folder)
saves, was = [], XL._save
XL._save = lambda *a, **k: (saves.append(1), was(*a, **k))[1]
n = XL.remove(XL.TERMINOLOGY, ["BRACKET", "SURFACE", "CHECKED", "NOTTHERE"], folder)
XL._save = was
check("three words come off the Ordinary Words list in one write", n == 3 and len(saves) == 1 and XL.word_keys(folder) == {"DRAWN"}, (n, len(saves), XL.word_keys(folder)))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
