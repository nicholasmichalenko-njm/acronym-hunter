"""UP-A (4.279.0, open item 221; claude/stationkeeper-technical-editing-direction.md, "Unit powers written with a caret"; his
words 2026-12-21 16:34 MT and his cards 16:42 "After a unit only", 16:43 "Superscript formatting", 16:44 "Yes, the unit with
its power"). Copy Review flags in^3, m^2, ft^2 and s^-1 under Units with the raised form suggested, x^2 left alone; a Word
run set Superscript after a unit reads raised (in³, not in3), in Copy Review and the acronym scan; the scan finds a unit
with its power whole (5 ft^2 is not ft), with a meaning built from the unit's own; in^3 is a wrong form of in³. Fictional
(Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrsuggest as AS, acrwrong as WR, ruleset as RS, techedit as T, textcheck as TC, unitpower as UP

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- the rule (card 1: after a unit only)
for t, want in (("in^3", "in\u00b3"), ("m^2", "m\u00b2"), ("ft^2", "ft\u00b2"), ("s^-1", "s\u207b\u00b9"), ("cm^2", "cm\u00b2"),
                ("x^2", None), ("m^ 2", None), ("in^", None), ("e^x", None), ("in3", None), ("in\u00b3", None), ("km^2.5", None)):
    check(f"right({t!r}) is {want!r}", UP.right(t) == want, UP.right(t))
for t, want in (("in\u00b3", "cubic inch"), ("m^2", "square meter"), ("s\u207b\u00b9", "per second"), ("s^2", "second squared"),
                ("m\u207b\u00b2", "per square meter"), ("m^4", "meter to the power 4"), ("in", "")):
    check(f"meaning({t!r}) is {want!r}", UP.meaning(t) == want, UP.meaning(t))


def para(i, text, heading=False, table=False):
    return {"i": i, "text": text, "style": "", "heading": heading, "table": table, "outline": 0 if heading else None, "list": False}


def review(ps, off=()):
    return T.review(([para(i, t) if isinstance(t, str) else t for i, t in enumerate(ps)], {"tracked": 0, "comments": 0, "hidden": 0}),
                    "full", {"terms": {}, "off": list(off), "skips": [], "words": [], "values": {}}, {})


f = review(["The Kestrel tank holds 40 in^3 of fuel; the bay is 12 m^2 and the rate 3 s^-1.", "Solve x^2 + 2 = 6 and e^x.",
            para(2, "Area (ft^2)", table=True), "The spare holds 40 in\u00b3 and the hatch is 3 cm2."])
up = [(x["hit"], x["fix"], x["level"], x["group"]) for x in f if x["rule"] == "unit_power"]
check("Copy Review flags in^3, m^2, s^-1 under Units, a Fix with the raised form", up[:3] == [
    ("in^3", "in\u00b3", "Fix", "Units"), ("m^2", "m\u00b2", "Fix", "Units"), ("s^-1", "s\u207b\u00b9", "Fix", "Units")], up)
check("... in a table too; x^2 and e^x are left alone; in³ and cm2 are not flagged",
      [x[0] for x in up] == ["in^3", "m^2", "s^-1", "ft^2"], up)
check("... the why names NIST SP 811", all("NIST SP 811" in x["why"] for x in f if x["rule"] == "unit_power"))
check("... off on Rules: nothing", not [x for x in review(["40 in^3"], off=["unit_power"]) if x["rule"] == "unit_power"])
rs = {r["id"]: r for r in RS.writing(A.CONFIG_DIR)}
r = rs.get("unit_power") or {}
check("Rules: the rule's guide is NIST (SP 811), on by default, in Units", r.get("shown") == "NIST 6.1" and r.get("on")
      and T.RULE["unit_power"]["group"] == "Units", r)
check("... kept by Copy Review and Word's Fix Dashes and Numbers (Unit powers)", "Unit powers" in (r.get("kept") or ""), r.get("kept"))

# ---- a Word run set Superscript (card 2's other side: a right in³ in Word reads in³)
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
SUP = '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>{}</w:t></w:r>'
body = ('<w:p><w:r><w:t xml:space="preserve">The spare holds 40 in</w:t></w:r>' + SUP.format("3") +
        '<w:r><w:t xml:space="preserve"> and 4 s</w:t></w:r>' + SUP.format("-1") +
        '<w:r><w:t xml:space="preserve"> of the Kestrel plan</w:t></w:r>' + SUP.format("2") +
        '<w:r><w:t xml:space="preserve"> and 40 in^3.</w:t></w:r></w:p>')
DOC = os.path.join(tmp, "Kestrel_Draft.docx")
with zipfile.ZipFile(DOC, "w") as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
               '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType='
               '"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    z.writestr("word/document.xml", f'<?xml version="1.0"?><w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
paras, _left = T.read(DOC)
want = "The spare holds 40 in\u00b3 and 4 s\u207b\u00b9 of the Kestrel plan2 and 40 in^3."
check("Copy Review reads a raised run after a unit raised; a raised note mark after a word stays as it was",
      paras[0]["text"] == want, paras[0]["text"])
from lxml import etree
p = etree.fromstring(f'<w:p xmlns:w="{W}">{body.replace("<w:p>", "").replace("</w:p>", "")}</w:p>')
check("the scan's reader (textcheck.w_text) reads it the same, the same length", TC.w_text(p, owner=p) == want, TC.w_text(p, owner=p))
f = review([paras[0]["text"]])
check("... so a right in³ in Word is not flagged; in^3 is", [x["hit"] for x in f if x["rule"] == "unit_power"] == ["in^3"])

# ---- the acronym scan (card 3: the unit with its power)
got = {}
A.match_chunks(got, [("Kestrel_Draft.docx (section 'x', para 1-1)", "The tank holds 40 in^3, the bay 5 ft^2 and 12 m\u00b2; "
                      "the rate is 3 s\u207b\u00b9. The spare is 40 in\u00b3. Solve x^2. The KSE weighs 5 kg.")], A.build_matcher())
for t in ("in^3", "ft^2", "m\u00b2", "s\u207b\u00b9", "in\u00b3"):
    check(f"the scan finds {t} whole, as a unit", got.get(t, {}).get("category") == "Unit (Candidate)" and got[t]["count"] == 1, got.get(t))
got1 = {}
A.match_chunks(got1, [("Kestrel_Draft.docx (section 'x', para 2-2)", "The KSE weighs 5 kg\u00b9 at launch.")], A.build_matcher())
check("a raised 1 after a unit is a note mark: kg\u00b9 is not a unit power; Word's raised 1 stays 1",
      "kg\u00b9" not in got1 and UP.raised_run("5 kg", "1") == "1", sorted(got1))
check("... 5 ft^2 is not ft; x^2 is nothing; 5 kg is still kg", "ft" not in got and "x" not in got and "kg" in got, sorted(got))
check("the meaning offered is built from the unit's own: cubic inch", [x["definition"] for x in AS.suggestions(got["in\u00b3"])] == ["cubic inch"]
      and AS.suggestions(got["in\u00b3"])[0]["why"] == "Built from the unit and its power", AS.suggestions(got["in\u00b3"]))
check("in^3 is a wrong form of in³ with no Wall of Truth row; the reason says ^", WR.wrong_of("in^3", []) == "in\u00b3"
      and WR.reason("in^3", "in\u00b3") == WR.POWER and WR.wrong_of("in\u00b3", []) is None and WR.wrong_of("KSE", []) is None)
check("... a Wall of Truth rule still wins", WR.wrong_of("in^3", [("cu in", ["in^3"])]) == "cu in")

print(f"\n{sum(checks)} of {len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
