"""4.168.2 (LO2; Nicholas 2026-12-09 11:05 MT: "Inc and Inc. are the same and I want to be able to say that both are right
and both are to be omitted"; card T19: "The period by itself, the rest by hand"). A left-out term and the same term
with a final period are one entry; any other form is joined to the entry by hand; the saved file is format 2 (a forms
field) and a format 1 file is read, its Inc and Inc. becoming one entry. Fictional content."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ.setdefault("SK_DATA_DIR", os.path.join(tempfile.mkdtemp(), "data"))
import acrskip as SK, formats as F

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


d = tempfile.mkdtemp()
check("leaving out Inc adds it", SK.add("Inc", folder=d) is True)
check("... and Inc. is then left out too, with no second entry", "Inc." in SK.terms(d) and "Inc" in SK.terms(d) and len(SK.load(d)) == 1, SK.load(d))
check("... leaving out Inc. again adds nothing", SK.add("Inc.", folder=d) is False and len(SK.load(d)) == 1, SK.load(d))
check("the reverse: leaving out e.g. also leaves out e.g without its last period", SK.add("e.g.", folder=d) and "e.g" in SK.terms(d), SK.terms(d))
res = {"Inc": {"status": "Review"}, "Inc.": {"status": "Review"}, "KGS": {"status": "Review"}}
n = SK.apply(res, d)
check("a scan marks both writings left out, and nothing else", n == 2 and SK.is_skipped(res["Inc"]) and SK.is_skipped(res["Inc."])
      and not SK.is_skipped(res["KGS"]), res)

check("another form is joined by hand: Incorporated is a form of Inc", SK.add_form("Inc", "Incorporated", folder=d) is True)
check("... and is left out, with its own period twin", {"Incorporated", "Incorporated."} <= SK.terms(d), SK.terms(d))
check("... once only", SK.add_form("Inc.", "Incorporated", folder=d) is False)
check("... a form of a term that is not left out is refused", SK.add_form("KGS", "Kgs", folder=d) is False and "Kgs" not in SK.terms(d))
check("a form that had its own entry joins and its entry goes", SK.add("Corp", folder=d) and SK.add_form("Inc", "Corp", folder=d)
      and [r["term"] for r in SK.load(d) if not r["word"]] == ["Inc", "e.g."], SK.load(d))
row = [r for r in SK.load(d) if r["term"] == "Inc"][0]
check("the entry reads with its forms: Inc (Inc., Incorporated, Corp)", SK.display(row) == "Inc (Inc., Incorporated, Corp)", SK.display(row))
check("... an entry with a period shows the other writing: e.g. (e.g)", SK.display([r for r in SK.load(d) if r["term"] == "e.g."][0]) == "e.g. (e.g)")
check("which entry a writing belongs to", SK.entry_of("Incorporated.", d) == "Inc" and SK.entry_of("Inc.", d) == "Inc" and SK.entry_of("KGS", d) == "")
check("a form is taken off by itself", SK.remove_form("Inc", "Corp", folder=d) and "Corp" not in SK.terms(d) and "Incorporated" in SK.terms(d))
check("Take off by either writing takes the whole entry off", SK.remove("Inc.", folder=d) is True and not ({"Inc", "Inc.", "Incorporated"} & SK.terms(d)), SK.terms(d))
res2 = dict(res)
SK.apply(res2, d)
check("... and both writings are to decide again", not SK.is_skipped(res2["Inc"]) and not SK.is_skipped(res2["Inc."]), res2)
import exclusionlists as XL                       # 4.188.0 (EL1): the entries live on the workbook's first tab
book = XL.read(d)[XL.ACRONYMS]
check("the entries are rows of Exclusion Lists.xlsx, Acronyms, Abbreviations, Units, each with its forms",
      os.path.isfile(XL.path(d)) and [r["term"] for r in book] == ["e.g."] and SK.FORMAT == 3 == F.number("acronym skips"), book)

old = tempfile.mkdtemp()
with open(SK.path(old), "w", encoding="utf-8") as f:
    json.dump({"format": 1, "skips": [{"term": "Inc", "word": "", "added": "2026-12-06", "note": ""},
                                      {"term": "Inc.", "word": "", "added": "2026-12-07", "note": ""},
                                      {"term": "Dr.", "word": "", "added": "2026-12-06", "note": "before a name"},
                                      {"term": "RE", "word": "REVIEW", "added": "2026-12-06", "note": ""}]}, f)
rows = SK.load(old)
check("a format 1 file is read: Inc and Inc. are one entry, the first kept", [r["term"] for r in rows] == ["Inc", "Dr.", "RE"]
      and rows[0]["added"] == "2026-12-06" and rows[0]["forms"] == [], rows)
check("... its note and its Part of a word mark are kept", rows[1]["note"] == "before a name" and rows[2]["word"] == "REVIEW"
      and "RE" not in SK.terms(old), rows)
after = json.load(open(SK.path(old), encoding="utf-8"))
check("... its whole-term entries move to the workbook once; the file keeps the Part of a word rule, format 3",
      after["format"] == 3 and [r["term"] for r in after["skips"]] == ["RE"]
      and [r["term"] for r in XL.read(old)[XL.ACRONYMS]] == ["Inc", "Dr."], after)
check("... and the file as it was is kept beside it", os.path.isfile(SK.path(old)[:-5] + ".before-4.188.0.json"))
SK.add("etc.", folder=old)
check("... a later add goes to the workbook", [r["term"] for r in XL.read(old)[XL.ACRONYMS]] == ["Inc", "Dr.", "etc."])
n = sum(checks)
print(f"TEST LEFTOUTFORMS 41682 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
