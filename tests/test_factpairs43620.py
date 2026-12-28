"""4.362.0 (FE-1, open item 294): two volumes' newest drafts that give different numbers for the same counted words are a
pair, with no fact on the wall. Digits and spelled-out numbers count alike; what only looks like a count is left out; a
volume that also gives the other's number is not paired; Use This puts the number on the wall and the other sentence is
then a place that disagrees; Both Right holds until a number changes."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AH_TEST"] = "1"
import docxw, effortrec as R, factpairs as FP, walloftruth as WT

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
N = [0]


def counted(text):
    return [(c["key"], c["n"]) for c in FP.counts(text)]


def draft(*paras):
    N[0] += 1
    d = docxw.Doc(); d.heading("Approach", 2)
    for p in paras:
        d.para(p)
    path = os.path.join(tmp, f"d{N[0]}.docx"); d.save(path)
    return path


def wall():
    N[0] += 1
    r = R.Record(os.path.join(tmp, f"e{N[0]}")); os.makedirs(r.folder)
    return r


def said(rec, *vols):
    read = WT.read_drafts([(f"Volume {'I' * k}", draft(*(v if isinstance(v, tuple) else (v,)))) for k, v in enumerate(vols, 1)])
    return FP.pairs(rec, read["paras"])


def short(got):
    return [(p["key"], [(s["n"], s["volumes"]) for s in p["sides"]]) for p in got]


# what is a count
for name, text, want in (
        ("digits and their words", "We bring 142 cleared staff to the program.", [("cleared staff", "142")]),
        ("a spelled-out number is the same number", "Our four ground station sites are ready.", [("ground station site", "4")]),
        ("a number in tens", "Twenty-five test engineers work here.", [("test engineer", "25")]),
        ("hundreds", "One hundred and forty-two cleared staff work here.", [("cleared staff", "142")]),
        ("a number written both ways is read once", "We run four (4) ground sites.", [("ground site", "4")]),
        ("a comma in the number", "It holds 1,200 storage racks.", [("storage rack", "1200")]),
        ("two plural words name one thing", "We have 12 systems engineers.", [("systems engineer", "12")]),
        ("an acronym counted", "The team has 15 FTEs and 3 SMEs.", [("fte", "15"), ("sme", "3")]),
        ("a count in parentheses", "The team (142 cleared staff) is ready.", [("cleared staff", "142")]),
        ("a verb after the words is left out", "142 cleared staff support operations.", [("cleared staff", "142")])):
    check(name, counted(text) == want, counted(text))
for name, text in (("a year", "In 2027 sites will open."), ("a reference", "See Table 3 sites and Section 4 plans."),
                   ("a percent", "We keep 95 percent uptimes and 40% margins."), ("money", "It saves $12 thousands."),
                   ("a time or a measure", "In 18 months it lifts 3,500 kg after 5 business days."),
                   ("a name with a number", "Our Level 3 engineers follow ISO 9001 processes and Tier 1 suppliers."),
                   ("a typed heading", "3 Management Approaches"), ("a range", "We need 3 to 4 sites and 5-6 crews."),
                   ("a compound", "A 10-person team works 24/7 shifts, version 3.1 tools."), ("an ordinal", "The 3rd sites."),
                   ("the word one", "At one site, one team works."), ("a list number", "(3) sites are named."),
                   ("large rounded numbers", "It serves 5 million users.")):
    check(f"not a count: {name}", counted(text) == [], counted(text))
check("words of the next paragraph are not counted", counted("Our staff is 142\ncleared staff are listed.") == [], counted("Our staff is 142\ncleared staff are listed."))

# the pair, with nothing on the wall (W16)
rec = wall()
A, B = "Kestrel runs 3 ground station sites.", "Our four ground station sites are ready."
got = said(rec, A, B)
check("two volumes with 3 and four sites are one pair", short(got) == [("ground station site", [("3", ["Volume I"]), ("4", ["Volume II"])])], got)
check("... each side has its sentence", got and [s["sentence"] for s in got[0]["sides"]] == [A, B], got)
check("the same number is no pair", said(rec, A, "Our three ground station sites.") == [])
check("different counted words are no pair", said(rec, "142 cleared staff work here.", "30 cleared facilities are open.") == [])
check("one volume with two numbers is no pair by itself", said(rec, (A, B)) == [])
check("a volume that also gives the other's number is not paired", said(rec, (A, B), B) == [])
got = said(rec, A, B, "We keep four ground station sites.")
check("three volumes, two numbers: one row, both volumes named", short(got) == [("ground station site", [("3", ["Volume I"]), ("4", ["Volume II", "Volume III"])])], got)
check("a pair in one unread draft and one read is no pair", FP.pairs(rec, []) == [])

# Both Right
check("Both Right is kept", FP.both_right(rec, said(rec, A, B)[0]) is True)
rec = R.Record(rec.folder)
check("... and holds at the next check, in either order", said(rec, A, B) == [] and said(rec, B, A) == [])
check("... and comes back when a number changes", len(said(rec, A, "Our five ground station sites are ready.")) == 1)

# Use This
rec = wall()
p1, p2 = draft(A), draft(B)
vols = [("Volume I", p1), ("Volume II", p2)]
read = WT.read_drafts(vols)
pair = FP.pairs(rec, read["paras"])[0]
tid = FP.use(rec, pair, 0)
t = WT.get(rec, tid)
check("Use This puts the number on the wall, named for the counted words", (t["label"], t["value"], t["kind"]) == ("Ground station sites", "3", "Number"), t)
check("... with where it came from", t["source"].startswith("Volume I"), t["source"])
f = WT.check(rec, vols, pictures={})
check("the other volume's sentence is then a place that disagrees, spelled out or not", [(x["volume"], x["found"]) for x in f] == [("Volume II", "four")] and not f[0].get("look"), f)
check("... and the pair is off the list", FP.pairs(rec, read["paras"]) == [], FP.pairs(rec, read["paras"]))
rec = wall()
FP.use(rec, pair, 1)
check("Use This on the spelled-out side writes the digits", WT.items(rec)[0]["value"] == "4", WT.items(rec))
check("... and the first volume disagrees", [(x["volume"], x["found"]) for x in WT.check(rec, vols, pictures={})] == [("Volume I", "3")])

# spelled-out numbers beside a wall fact
rec = wall(); WT.add(rec, "Sites", "4", "Number", ["sites"])
one = lambda text: [(x["found"], bool(x.get("look"))) for x in WT.check(rec, [("Volume I", draft(text))], pictures={})]
check("the right number spelled out agrees", one("Our four ground sites are ready.") == [])
check("a spelled-out number that counts something else is no disagreement", one("Two teams visit our sites.") == [] and one("At one of the sites, two crews work.") == [])
import numwords as NW
check("fifteen hundred is 1500", [x[2] for x in NW.spelled("We trained fifteen hundred people.")] == ["1500"])
check("... and two thousand five hundred is 2500, one thousand two hundred and six 1206", [x[2] for x in NW.spelled("Two thousand five hundred people, one thousand two hundred and six sites.")] == ["2500", "1206"])
check("a word ending in -oes counts with its singular", FP._single("heroes") == "hero" and FP._single("shoes") == "shoe")
n = sum(checks)
print(f"FACT PAIRS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
