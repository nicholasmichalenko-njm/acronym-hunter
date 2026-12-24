"""4.339.0 (TW-1 of claude/stationkeeper-technical-editing-direction.md, "One Technical Edit window in Word, and where every
macro belongs"; his words 2026-12-23 20:23 MT, "finding and correctly using straight quotes vs smart quotes"): the Quotation
marks rule, its check in Copy Review, and the Word tool each Rules row names. Fictional (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import ruleset as RS, techedit as T, techquotes as TQ, worklines as WL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  ({info})"))


def fixed(text, way="Smart", hide=()):
    """The text with every mark the check finds made right."""
    out = text
    for a, b, new, _why in reversed(TQ.marks(text, way, hide)):
        out = out[:a] + new + out[b:]
    return out


# ---- Smart
SMART = (
    ("a quotation", 'The plan says "ready to fly" twice.', "The plan says \u201cready to fly\u201d twice."),
    ("one at each end of the paragraph", '"Ready"', "\u201cReady\u201d"),
    ("after a parenthesis and a dash", '("ready") the team\u2014"all of it"\u2014met', "(\u201cready\u201d) the team\u2014\u201call of it\u201d\u2014met"),
    ("one inside another", "\"She said 'go' today\"", "\u201cShe said \u2018go\u2019 today\u201d"),
    ("one right inside another", "\"'Go' was the word\"", "\u201c\u2018Go\u2019 was the word\u201d"),
    ("an apostrophe", "Kestrel's plan doesn't change the crews' hours.", "Kestrel\u2019s plan doesn\u2019t change the crews\u2019 hours."),
    ("a decade", "Since the '90s and in '27 it held.", "Since the \u201990s and in \u201927 it held."),
    ("a decade written with the wrong curl", "Since the \u201890s it held.", "Since the \u201990s it held."),
    ("a word that starts with an apostrophe", "'Tis so; get 'em all.", "\u2019Tis so; get \u2019em all."),
    ("a single word in single quotes that looks like none", "The 'em dash' rule.", "The \u2018em dash\u2019 rule."),
    ("an apostrophe after a numeral", "The 1990's plan and the 7's.", "The 1990\u2019s plan and the 7\u2019s."),
    ("a quotation that ends in a numeral", 'See "Phase 2" and "Phase 3" there.', "See \u201cPhase 2\u201d and \u201cPhase 3\u201d there."),
    ("a quotation that ends in a numeral, then an inch mark", 'In "Phase 2" the 12" pipe', "In \u201cPhase 2\u201d the 12\" pipe"),
)
for name, a, b in SMART:
    check(f"Smart: {name}", fixed(a) == b, fixed(a))
STAY = ('A 12" pipe, 5\' long.', "The mast is 6'2\" tall.", 'A 3/4" bolt and a 2.5" one.', "\u201cReady\u201d and the crew\u2019s \u201990s plan", "40\u00b0 26' 46\" N")
for t in STAY:
    check(f"Smart: left as it is: {t}", TQ.marks(t, "Smart") == [], TQ.marks(t, "Smart"))
check("Smart: an inch mark inside a quotation stays", fixed('He said "a 12" pipe is fine" twice.') == "He said \u201ca 12\" pipe is fine\u201d twice.",
      fixed('He said "a 12" pipe is fine" twice.'))
check("Smart: hidden words are never touched", TQ.marks('see "this" and "that"', "Smart", ((4, 10),)) == TQ.marks('see "this" and "that"', "Smart")[2:]
      and len(TQ.marks('see "this" and "that"', "Smart", ((4, 10),))) == 2)

check("Smart: a mark after a tab or a line break the text leaves out opens", TQ.marks('Item"ready"now"go"', "Smart", (), (4, 14))
      == [(4, 5, "\u201c", TQ.WHY["Smart"]), (10, 11, "\u201d", TQ.WHY["Smart"]), (14, 15, "\u201c", TQ.WHY["Smart"]), (17, 18, "\u201d", TQ.WHY["Smart"])],
      TQ.marks('Item"ready"now"go"', "Smart", (), (4, 14)))

# ---- Straight
check("Straight: every curl is made straight", fixed("\u201cReady\u201d and the crew\u2019s \u201890s \u2018plan\u2019", "Straight") == "\"Ready\" and the crew's '90s 'plan'")
check("Straight: straight ones are left", TQ.marks("\"Ready\" and the crew's 5' mast", "Straight") == [])


# ---- the rule
def para(i, text, **k):
    return dict({"i": i, "text": text, "style": "", "heading": False, "table": False, "outline": None, "list": False}, **k)


def run(ps, values=None, off=()):
    return T.review((ps, {"tracked": 0, "comments": 0, "hidden": 0}), "full",
                    {"terms": {}, "off": list(off), "skips": [], "words": [], "values": values or {}}, {})


cfg = A.CONFIG_DIR
r = {x["id"]: x for x in RS.writing(cfg)}["quotes"]
check("Rules has the row: Smart, from Chicago 6.117", (r["value"], r["shown"]) == ("Smart", "Chicago 6.117"), (r["value"], r["shown"]))
check("... Smart or Straight", RS.readable("quotes", "straight") == "Straight" and RS.readable("quotes", "curly") is None)
RS.set_value(cfg, "quotes", "Straight")
r2 = RS.get(cfg, "quotes")
check("... Straight is ours, and the Rules tab the macros read carries it", r2["shown"] == RS.OURS and next(x for x in RS.sheet_rows(cfg) if x["ID"] == "quotes")["Value"] == "Straight", r2["shown"])
RS.set_value(cfg, "quotes", "Smart")
f = [x for x in run([para(0, 'The "plan" is the crew\'s.')]) if x["rule"] == "quotes"]
check("Copy Review finds each mark, as a Fix, in Punctuation", [(x["hit"], x["fix"]) for x in f] == [('"', "\u201c"), ('"', "\u201d"), ("'", "\u2019")]
      and all(x["level"] == T.FIX and x["group"] == "Punctuation" for x in f), f)
check("... in headings and tables too", len([x for x in run([para(0, 'The "Plan"', heading=True), para(1, "crew's", table=True)]) if x["rule"] == "quotes"]) == 3)
check("... with the way Rules says", [x["fix"] for x in run([para(0, "\u201cplan\u201d")], {"quotes": "Straight"}) if x["rule"] == "quotes"] == ['"', '"'])
check("... and not when the rule is off", not [x for x in run([para(0, '"plan"')], off=("quotes",)) if x["rule"] == "quotes"])
both = [x for x in run([para(0, 'The team is "ready".')]) if x["rule"] in ("quotes", "quote_punct")]
check("a mark the period rule moves is found once, by that rule, with the right curl", [(x["rule"], x["hit"], x["fix"]) for x in both]
      == [("quotes", '"', "\u201c"), ("quote_punct", '".', ".\u201d")] or [(x["rule"], x["hit"], x["fix"]) for x in both]
      == [("quote_punct", '".', ".\u201d"), ("quotes", '"', "\u201c")], [(x["rule"], x["hit"], x["fix"]) for x in both])
check("it counts on the line for punctuation", "quotes" in next(x for x in WL.CHECKED if x[1] == "numbers")[3])

# ---- hidden words, from a file
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
doc = os.path.join(tmp, "Kestrel Volume 1.docx")
with zipfile.ZipFile(doc, "w") as z:
    z.writestr("word/document.xml", f'<w:document {W}><w:body><w:p><w:r><w:t xml:space="preserve">The </w:t></w:r><w:r><w:rPr><w:vanish/></w:rPr><w:t>"note"</w:t></w:r>'
               '<w:r><w:rPr><w:vanish w:val="0"/></w:rPr><w:t xml:space="preserve"> "plan"</w:t></w:r></w:p></w:body></w:document>')
got = [x for x in T.review(doc) if x["rule"] == "quotes"]
check("hidden words in a draft are left; shown ones are read", [x["start"] for x in got] == [11, 16], [(x["start"], x["hit"]) for x in got])

# ---- each row names a tool that does it
SIX = ("doubled", "spaces", "space_punct", "serial_comma", "numbers_small", "numbers_large")
check("the six rows, and quotes, name the Technical Edit window", all("Word: Technical Edit window" in RS.WRITING_META[x][2] for x in SIX + ("quotes",)),
      [RS.WRITING_META[x][2] for x in SIX])
check("no row says only Technical Edit", not [k for k, m in RS.WRITING_META.items() if m[2].endswith("Word: Technical Edit")])

# ---- the numbers and spaces the Technical Edit window fixes: only what reads right once it is fixed
def says(rule, text):
    return [(x["hit"], x["fix"]) for x in run([para(0, text)]) if x["rule"] == rule]


for text, want in (("We keep twelve crews.", [("twelve", "12")]), ("We keep one hundred crews and Two hundred kits.", [("one hundred", "100"), ("Two hundred", "200")]),
                   ("We keep several hundred crews.", []), ("We keep a hundred crews.", []), ("We fly twenty thousand hours.", []), ("We fly one hundred and ten hours.", []),
                   ("We fly one hundred twenty hours.", []), ("We fly twenty-five hours.", []), ("A ten-day course runs.", [("ten", "10")]), ("Between ten and twenty crews fly.", [("ten", "10"), ("twenty", "20")])):
    check(f"Numbers 10 and up: {text}", says("numbers_large", text) == want, says("numbers_large", text))
for text, want in (("We keep 7 engineers here.", [("7", "seven")]), ("The mast is 6' tall and 5\u201d wide.", []), ("It turns 5\u00b0 left.", []), ("It turns 5 \u00b0 left at 3 % power.", []), ("We fly 3\u20135 hours.", []), ("We fly 3\u2014at most\u2014hours.", [])):
    check(f"Numbers one to nine: {text}", says("numbers_small", text) == want, says("numbers_small", text))
check("A space before punctuation: spaced dots are left", says("space_punct", "and so on . . . then it ends .") == [(" .", ".")], says("space_punct", "and so on . . . then it ends ."))
check("A number touching its unit: 5kg, never the 1990s or the '90s", [h for h, _x in says("unit_space", "In the 1990s and the '90s it held 5kg for 30ms and 45s.")] == ["5kg", "30ms", "45s"],
      says("unit_space", "In the 1990s and the '90s it held 5kg for 30ms and 45s."))

# ---- feet and inches (his pick 2026-12-23 21:19 MT, "Set it on Rules"): straight marks or words
SIZES = (                                                  # the text, with straight marks, in words
    ('A 12" pipe.', 'A 12" pipe.', "A 12 in pipe."),
    ("A 12\u201d pipe and 6\u2019 of cable.", "A 12\" pipe and 6' of cable.", "A 12 in pipe and 6 ft of cable."),
    ("The mast is 6\u20192\u201d tall.", "The mast is 6'2\" tall.", "The mast is 6 ft 2 in tall."),
    ("It is 6' 2\" or 6'-2\" tall.", "It is 6' 2\" or 6'-2\" tall.", "It is 6 ft 2 in or 6 ft 2 in tall."),
    ('A 5 1/2" bolt, 3/4" thick, 1,200\' away.', 'A 5 1/2" bolt, 3/4" thick, 1,200\' away.', "A 5 1/2 in bolt, 3/4 in thick, 1,200 ft away."),
    ("Panels are 12\u2033 by 8\u2032.", "Panels are 12\" by 8'.", "Panels are 12 in by 8 ft."),
    ('A 12"x14" plate.', 'A 12"x14" plate.', "A 12 in x14 in plate."),
    ("The \u201c12\u201d pipe\u201d is here.", "The \u201c12\" pipe\u201d is here.", "The \u201c12 in pipe\u201d is here."),
    ("See \u201cBlock 12\u201d and \u201cBlock 14\u201d here.",) * 3,
    ("We call it \u2018Phase 3\u2019 now.",) * 3,
    ("They wrote it \u201cin 2024\u201d and left in 2025\u201d again.",) * 3,
    ("Point it at 45\u00b030'15\" north.",) * 3,
    ("The 1990's and the '90s and A12\" too.",) * 3,
)


def sized(text, way):
    out = text
    for a, b, new, _why in reversed(TQ.measures(text, way)):
        out = out[:a] + new + out[b:]
    return out


for text, marks, words in SIZES:
    check(f"Feet and inches, straight marks: {text}", sized(text, "Straight marks") == marks, sized(text, "Straight marks"))
    check(f"Feet and inches, words: {text}", sized(text, "Words") == words, sized(text, "Words"))
r = {x["id"]: x for x in RS.writing(cfg)}["feet_inches"]
check("Feet and inches is a row of ours that starts on straight marks", r["shown"] == RS.OURS and next(x for x in RS.sheet_rows(cfg) if x["ID"] == "feet_inches")["Value"] == "Straight marks", r)
two = [(x["rule"], x["hit"], x["fix"]) for x in run([para(0, "\u201cReady\u201d on a 12\u201d pipe.")], {"quotes": "Straight", "feet_inches": "Words"}) if x["rule"] in ("quotes", "feet_inches")]
check("one place has one finding, whichever way quotes are", sorted(two) == [("feet_inches", "12\u201d", "12 in"), ("quotes", "\u201c", '"'), ("quotes", "\u201d", '"')], two)
check("off means off", not [x for x in run([para(0, "A 12\u201d pipe.")], off=("feet_inches",)) if x["rule"] == "feet_inches"])
check("hidden words are left", TQ.measures("A 12\u201d pipe", hide=[(0, 13)]) == [])
opened = lambda t: [x for x in run([para(0, t)]) if x["rule"] == "unmatched"]
check("an inch mark is no open quotation", not opened('A 12" pipe.') and not opened("\u201cGo\u201d on a 12\u201d pipe.") and opened('A 12" pipe is "ready.') and opened("\u201cGo on."))

print(f"{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
