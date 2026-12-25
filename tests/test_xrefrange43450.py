"""RF-1 (4.345.0, open item 270; claude/stationkeeper-cross-references-direction.md, "References that hold, ranges, and fields
by what they do", point 6): ranges and lists of tables and figures in Copy Review's Cross-references. A typed range is listed
with its targets named; so is one with one end linked, one that runs backwards, mixes kinds or names a number that is not
there, and one joined another way than Rules says ("through", his pick 2026-12-23 22:38 MT). Also Fig., Table A-1, Appendix
and Volume, and Choose target ranking a caption's words before its number. Made-up Kestrel drafts."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SK_SANDBOX_TEMP", "temp_xrefrange")
import ruleset as RS
import techedit as T
import worklines as WL
import xrefreview as X
from tests.pefix.fixtures_doc import Builder

ok = []
def check(name, cond, detail=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))

d = tempfile.mkdtemp(prefix="xrange_")
N = [0]
TITLES = ("Kestrel staffing", "Antenna sites", "Pass schedule", "Spare parts", "Training plan", "Cost by year")
def bm(k):
    return f"_Ref30000000{k}"
def draft(*paras, tables=6, plain=False, extra=None):
    """A draft with Tables 2-1 to 2-<tables> (1 to <tables> when plain) and Figures 2-1 and 2-2, then the paragraphs: text, or a list of text
    and (bookmark number, shown) live references (7 and 8 are the figures)."""
    N[0] += 1
    b = Builder()
    b.p("Introduction", "Heading 1"); b.p("Approach", "Heading 1")
    for k in range(1, tables + 1):
        if plain:
            p = b.p(style="Caption"); i = b.bm_start(p, bm(k)); p.add_run("Table "); b.field(p, "SEQ Table \\* ARABIC", str(k)); b.bm_end(p, i)
            p.add_run(". " + TITLES[k - 1])
        else:
            b.caption(b.p(), "Table", "2", k, TITLES[k - 1], bookmark=bm(k))
    b.caption(b.p(), "Figure", "2", 1, "Operations concept", bookmark=bm(7))
    b.caption(b.p(), "Figure", "2", 2, "Ground segment", bookmark=bm(8))
    for t in paras:
        p = b.p()
        for bit in ([t] if isinstance(t, str) else t):
            if isinstance(bit, str):
                p.add_run(bit)
            else:
                b.field(p, f"REF {bm(bit[0])} \\h", bit[1])
    if extra:
        extra(b)
    path = os.path.join(d, f"Kestrel_{N[0]}.docx"); b.doc.save(path)
    return path
STATE = {v[0]: s for s, v in X.STATES.items()}
def seen(*paras, **k):
    kw = {x: k.pop(x) for x in ("join", "on") if x in k}
    return [f for f in X.findings(draft(*paras, **k), **kw) if f["level"] != "OK"]
def one(*paras, **k):
    fs = seen(*paras, **k)
    return fs[0] if len(fs) == 1 else {"rule": f"{len(fs)} findings: {[(f['rule'], f['hit']) for f in fs]}", "hit": "", "fix": "", "why": "", "level": "", "xref": {}}

# ------------------------------------------------------------ typed ranges and lists
f = one("The plan is in Tables 2-1 to 2-6 of this volume.")
check("a typed range is one finding", f["rule"] == "xref_range" and f["hit"] == "Tables 2-1 to 2-6", f)
check("... naming both targets", "Kestrel staffing" in f["xref"].get("points", "") and "Cost by year" in f["xref"].get("points", ""), f["xref"])
check("... written the way Rules says", f["xref"].get("will") == "Tables 2-1 through 2-6" and "Tables 2-1 through 2-6" in f["fix"], f)
r = X.fix_of(f) if f["xref"] else None
check("... sent to Word as one range, both targets with it", r and r["do"] == "range" and r["typed"] == "Tables 2-1 to 2-6"
      and [(p.get("text"), (p.get("target") or {}).get("bookmark")) for p in r["parts"]] ==
      [("Tables ", None), ("2-1", bm(1)), (" through ", None), ("2-6", bm(6))], r)
for said in ("Tables 2-1 through 2-6", "Tables 2-1\u20132-6", "Table 2-1 through Table 2-6", "Table 2-1 to 2-6"):
    f = one(f"The plan is in {said}.")
    check(f"typed: {said}", f["rule"] == "xref_range" and f["hit"] == said and f["xref"].get("will") == "Tables 2-1 through 2-6", f)
f = one("See Tables 2-1, 2-3, and 2-4 for the plan.")
check("a typed list is one finding, every target named", f["rule"] == "xref_range" and f["hit"] == "Tables 2-1, 2-3, and 2-4"
      and f["xref"]["points"].count("Table 2-") == 3 and f["xref"]["will"] == "Tables 2-1, 2-3, and 2-4", f)
f = one("See Figures 2-1 and 2-2 for the plan.")
check("a list of two", f["rule"] == "xref_range" and f["xref"].get("will") == "Figures 2-1 and 2-2", f)
f = one("See Tables 2-1, 2-2, and 2-4 to 2-6.")
check("a list with a range in it", f["rule"] == "xref_range" and f["xref"].get("will") == "Tables 2-1, 2-2, and 2-4 through 2-6", f)
f = one("The plan is in Tables 3-5.", plain=True)
check("Tables 3-5 in a draft numbered 1, 2, 3 is a range", f["rule"] == "xref_range" and f["xref"].get("will") == "Tables 3 through 5", f)
f = one("The plan is in Table 3 through 5.", plain=True)
check("plain numbers", f["rule"] == "xref_range" and f["xref"].get("will") == "Tables 3 through 5", f)
f = one("The plan is in Tables 2-1 to 6.")
check("Tables 2-1 to 6 is 2-1 through 2-6", f["rule"] == "xref_range" and f["xref"].get("will") == "Tables 2-1 through 2-6", f)

# ------------------------------------------------------------ live ones
check("a range with both ends live, joined as Rules says, is fine",
      seen(["See Tables ", (1, "2-1"), " through ", (6, "2-6"), "."], ["See ", (1, "Table 2-1"), " through ", (6, "Table 2-6"), "."]) == [])
f = one(["See Tables ", (1, "2-1"), " through 2-6."])
check("only one end linked", f["rule"] == "xref_range" and "2-6" in f["why"] and "2-1" not in f["why"].split(".")[0], f)
r = X.fix_of(f) if f["xref"] else None
check("... the fix keeps the live one's bookmark", r and [p["target"]["bookmark"] for p in r["parts"] if p.get("target")] == [bm(1), bm(6)], r)
f = one(["See Tables ", (1, "2-1"), " to ", (6, "2-6"), "."])
check("both live, joined another way than Rules says", f["rule"] == "xref_range_word" and f["xref"].get("will") == "Tables 2-1 through 2-6", f)
f = one(["See Table ", (1, "2-1"), " through ", (6, "2-6"), "."])
check("Table before two numbers", f["rule"] == "xref_range_word" and "Tables" in f["fix"], f)
check("the word is the Rules row's", seen(["See Tables ", (1, "2-1"), " to ", (6, "2-6"), "."], join="to") == []
      and one(["See Tables ", (1, "2-1"), " through ", (6, "2-6"), "."], join="En dash")["xref"].get("will") == "Tables 2-1\u20132-6")
fs = seen(["See Tables ", (1, "2-1"), " through ", (6, "2-5"), "."])
check("a live end showing an old number is Out of date alone: the range is read by its targets", [x["rule"] for x in fs] == ["xref_stale"], fs)

# ------------------------------------------------------------ ends that are wrong
f = one("See Tables 2-6 through 2-1.")
check("backwards", f["rule"] == "xref_range_ends" and f["level"] == "Fix" and "backwards" in f["why"] and f["xref"]["will"] == "Tables 2-1 through 2-6"
      and X.fix_of(f)["do"] == "range", f)
f = one(["See Tables ", (6, "2-6"), " through ", (1, "2-1"), "."])
check("backwards, both live", f["rule"] == "xref_range_ends", f)
f = one("See Table 2-1 through Figure 2-2.")
check("ends of two kinds", f["rule"] == "xref_range_ends" and "table" in f["why"].lower() and "figure" in f["why"].lower() and X.fix_of(f) is None, f)
f = one(["See Tables ", (1, "2-1"), " through ", (8, "2-2"), "."])
check("... live, though the words say Tables", any(x["rule"] == "xref_range_ends" for x in [f]), f)
f = one("See Tables 2-1 through 2-9.")
check("an end that is not there", f["rule"] == "xref_range_ends" and "2-9" in f["why"] and X.fix_of(f) is None, f)
def gap(b):
    b.caption(b.p(), "Table", "2", 9, "Late table", typed=True)
f = one("See Tables 2-1 through 2-9.", extra=gap)
check("numbers between them that are not there, each named", f["rule"] == "xref_range_ends" and all(x in f["why"] for x in ("2-7", "2-8")) and "2-9" not in f["why"], f)
f = one("See Tables 2-1, 2-3, and 2-8.")
check("a list naming one that is not there", f["rule"] == "xref_range_ends" and "2-8" in f["why"], f)

# ------------------------------------------------------------ what is not a range of ours
check("another document's tables", seen("As in Tables 7-1 through 7-4 of the request.") == [])
check("compare one with another: two references, not a range", [x["hit"] for x in seen("Compare Table 2-1 to Table 2-6.")] == ["Table 2-1", "Table 2-6"])
check("from and between keep their own words", seen(["The plan runs from ", (1, "Table 2-1"), " to ", (6, "Table 2-6"), "."],
      ["It is between Tables ", (1, "2-1"), " and ", (6, "2-6"), "."]) == [])
check("a count after a table is not a second table", [x["hit"] for x in seen("See Table 2-1 and 40 hours of work.", "Table 2-1, 2027 costs, is late.")] == ["Table 2-1"]*2,
      [x["hit"] for x in seen("See Table 2-1 and 40 hours of work.", "Table 2-1, 2027 costs, is late.")])
check("a dash in the sentence is not a range", [x["hit"] for x in seen("See Table 2-1 - 40 hours.")] == ["Table 2-1"])
check("Sections: ours only", seen("Follow Sections 3.1 through 3.4 of the SOW.", "Follow Sections L.4 through L.6.") == [])
check("a count after to or a dash is not a second table", [x["hit"] for x in seen("Add Table 3 to 9 volumes.", "Table 3 - 4 shifts.", plain=True)] == ["Table 3"] * 2,
      [x["hit"] for x in seen("Add Table 3 to 9 volumes.", "Table 3 - 4 shifts.", plain=True)])
check("a number with a letter after it is not read by half", not any(x["rule"].startswith("xref_range") for x in seen("See Tables 2-1a and 2-1b.")))
check("a reference that shows a caption with a range in it", seen(["See ", (1, "Table 2-1. Tables 2-2 through 2-9"), "."], join="to") == []
      or not any(x["rule"].startswith("xref_range") for x in seen(["See ", (1, "Table 2-1. Tables 2-2 through 2-9"), "."])))
f = [x for x in seen(["See Tables ", (1, "2-1"), " and ", (8, "2-2"), "."])]
check("a list whose words name another kind than a target", [x["rule"] for x in f] == ["xref_range_ends"] and "figure" in f[0]["why"] and X.fix_of(f[0]) is None, f)
f = one("Read Sections 1 through 2.")
check("... and ours is a range", f["rule"] == "xref_range" and "Introduction" in f["xref"].get("points", "") and f["xref"]["will"] == "Sections 1 through 2", f)

# ------------------------------------------------------------ forms it missed
f = one("See Fig. 2-1 for the flow.")
check("Fig. 2-1", f["rule"] == "xref_typed" and f["hit"] == "Fig. 2-1" and f["xref"]["target"]["label"] == "Figure", f)
f = one("See Figs. 2-1 and 2-2.")
check("Figs. 2-1 and 2-2", f["rule"] == "xref_range" and f["xref"].get("will") == "Figures 2-1 and 2-2", f)
def appendix(b):
    b.p("Acronyms", "Heading 7")
    b.caption(b.p(), "Table", "A", 1, "Kestrel acronyms", chap_field="STYLEREF 7 \\n \\t", bookmark="_Ref300000009")
    b.caption(b.p(), "Table", "A", 2, "Kestrel units", chap_field="STYLEREF 7 \\n \\t", bookmark="_Ref300000010")
f = one("Terms are in Table A-1.", extra=appendix)
check("Table A-1", f["rule"] == "xref_typed" and f["hit"] == "Table A-1" and (f["xref"]["target"] or {}).get("text", "").endswith("Kestrel acronyms"), f)
f = one("Terms are in Tables A-1 and A-2.", extra=appendix)
check("Tables A-1 and A-2", f["rule"] == "xref_range" and "Kestrel units" in f["xref"].get("points", ""), f)
f = one("Terms are in Appendix A.", extra=appendix)
check("Appendix A, one of this draft's", f["rule"] == "xref_typed" and f["hit"] == "Appendix A" and f["xref"]["target"]["text"] == "Acronyms", f)
f = one("Terms are in Appendix B.", extra=lambda b: b.p("Appendix B. Terms", "Heading 1"))
check("... or a heading that says so", f["rule"] == "xref_typed" and f["xref"]["target"]["text"] == "Appendix B. Terms", f)
f = one("The cost is in Volume II.", extra=lambda b: b.p("Volume II: Cost", "Heading 1"))
check("Volume II, one of this draft's headings", f["rule"] == "xref_typed" and f["hit"] == "Volume II", f)
only_b = lambda b: b.p("Appendix B: Costs", "Heading 7")
check("a heading that names its own letter is not found under another (review of PR 165)", seen("Terms are in Appendix A.", extra=only_b) == [] and
      one("Costs are in Appendix B.", extra=only_b)["xref"].get("target", {}).get("text") == "Appendix B: Costs", seen("Terms are in Appendix A.", extra=only_b))
check("an appendix or a volume of another document is left alone", seen("See Appendix C and Volume IV.", extra=appendix) == [])

# ------------------------------------------------------------ Choose target: words before number
moved = draft(["The staffing in ", (0, "Table 2-2"), " covers three shifts."])
f = next(x for x in X.findings(moved) if x["rule"] == "xref_broken")
first = X.closest(X.targets(moved), f)[0]
check("Choose target: the caption with the sentence's words before the one with the old number", first["text"].endswith("Kestrel staffing"), first["text"])
moved = draft(["The numbers in ", (0, "Table 2-3"), " are final."])
f = next(x for x in X.findings(moved) if x["rule"] == "xref_broken")
check("... and the number when no words say", X.closest(X.targets(moved), f)[0]["number"] == "2-3", X.closest(X.targets(moved), f)[0]["text"])

# ------------------------------------------------------------ Rules and Copy Review
cfg = os.path.join(d, "cfg"); os.makedirs(cfg)
r = RS.get(cfg, "xref_range_word")
check("the Rules row: through, and Ours", r and r["value"] == "through" and r["shown"] == RS.OURS and "through" in r["text"] and r["kind"] == RS.CHOICE, r)
check("... through, to or an en dash", RS.readable("xref_range_word", "To") == "to" and RS.readable("xref_range_word", "en dash") == "En dash"
      and RS.readable("xref_range_word", "\u2013") == "En dash")
check("... or a word or mark of his own (4.349.0)", RS.readable("xref_range_word", " up to ") == "up to" and RS.readable("xref_range_word", "-") == "-"
      and [RS.readable("xref_range_word", x) for x in ("and", "or", ",", "2", "to 6", "x" * 21, ";")] == [None] * 7)
check("... said on the row", RS.set_value(cfg, "xref_range_word", "up to") == "up to" and "Tables 2-1 up to 2-6" in RS.get(cfg, "xref_range_word")["text"], RS.get(cfg, "xref_range_word")["text"])
RS.set_value(cfg, "xref_range_word", "-")
check("... a mark sits against the numbers", "Tables 2-1-2-6" in RS.get(cfg, "xref_range_word")["text"], RS.get(cfg, "xref_range_word")["text"])
RS.set_value(cfg, "xref_range_word", "through")
check("the two others have their sentence", all(RS.get(cfg, x)["text"] != T.RULE[x]["finds"] for x in ("xref_range", "xref_range_ends")))
check("they count on the cross-references line", {"xref_range", "xref_range_ends", "xref_range_word"} <= set(next(x for x in WL.CHECKED if x[1] == "xrefs")[3]))
p = draft(["See Tables ", (1, "2-1"), " to ", (6, "2-6"), "."])
got = lambda s: [x["rule"] for x in T.review(p, "last", s, {}) if x["group"] == X.GROUP and x["level"] != "OK"]
check("Copy Review reads the word from Rules", got({}) == ["xref_range_word"] and got({"values": {"xref_range_word": "to"}}) == [], (got({}), got({"values": {"xref_range_word": "to"}})))
own = {"values": {"xref_range_word": "up to"}}
q = draft(["See Tables ", (1, "2-1"), " up to ", (6, "2-6"), "."])
check("a range joined with his own word is read as one, and right", got(own) == ["xref_range_word"] and
      [x["rule"] for x in T.review(q, "last", own, {}) if x["group"] == X.GROUP and x["level"] != "OK"] == [], T.review(q, "last", own, {}))
f = next(x for x in T.review(draft("See Tables 2-1 up to 2-6."), "last", own, {}) if x["rule"] == "xref_range")
check("... typed, it is made live with that word", f["xref"]["will"] == "Tables 2-1 up to 2-6", f["xref"])
p = draft("See Tables 2-1 to 2-6.")
check("a rule turned off leaves the others", got({"off": ["xref_range"]}) == ["xref_range_word"] and got({"off": ["xref_range", "xref_range_word"]}) == [], got({"off": ["xref_range"]}))
check("nothing else in Copy Review corrects the same words", [x["rule"] for x in T.review(p, "full", {}, {}) if x["hit"] and x["hit"] in "Tables 2-1 to 2-6"] == ["xref_range"],
      [(x["rule"], x["hit"]) for x in T.review(p, "full", {}, {})])

print(f"{sum(ok)}/{len(ok)} passed")
print(f"TEST XREF RANGE {'PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
sys.exit(0 if all(ok) else 1)
