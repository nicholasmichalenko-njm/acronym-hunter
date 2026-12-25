"""Page Numbers (4.349.0, XP-2 of open item 272): each part of a volume, what its pages read, and the sample pages and
contents lines that follow. Kept in a Global set or as an effort's own. Fictional (Kestrel)."""
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SK_SANDBOX_TEMP", "temp_pagenums")
tmp = tempfile.mkdtemp(); os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import copy
import effort as E, effortset as ES, globalsets as GSS, pagenums as PG, partdata as PD, prodrules as PRL, setvalues as SV

ok = []
def check(name, cond, detail=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail != "" and not cond else ""))

cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
std = copy.deepcopy(PRL.load(cfg)["company"])
row = lambda k, s=None: next(r for r in PG.parts(s or std) if r["key"] == k)
nums = lambda k, s=None: [p["number"] for p in PG.pages(s or std) if p["part"] == k]

check("a real example of each part", [r["example"] for r in PG.parts(std)][:4] == ["None", "i", "4-39", "A-1"], [r["example"] for r in PG.parts(std)])
check("where each starts, in words", [r["starts_words"] for r in PG.parts(std)][:4] == ["the first page", "the Contents heading", "Heading 1", "Heading 7"], [r["starts_words"] for r in PG.parts(std)])
check("the sample pages", nums("body") == ["3-1", "3-2", "4-1", "4-2"] and nums("front") == ["i", "ii"] and nums("cover") == [""] and nums("appendix") == ["A-1", "A-2"], nums("body"))
check("the contents lines", PG.contents(std) == [("3 Management", "3-1"), ("4 Technical", "4-1"), ("Appendix A Resumes", "A-1")], PG.contents(std))

# I-4: the headings change with it
PG.change(std, "body", "look", "upperRoman")
check("I-4: the example and the pages", row("body")["example"] == "IV-39" and nums("body") == ["III-1", "III-2", "IV-1", "IV-2"], (row("body")["example"], nums("body")))
check("the headings change with it", PG.contents(std)[0] == ("III Management", "III-1") and std["heading_numbering"]["on"] and std["heading_numbering"]["levels"][0]["fmt"] == "upperRoman")
check("the appendices do not", row("appendix")["example"] == "A-1")
PG.change(std, "body", "look", "decimal")

for k, v in {"hyphen": "4-39", "enDash": "4\u201339", "emDash": "4\u201439", "period": "4.39", "colon": "4:39"}.items():
    PG.change(std, "body", "separator", k)
    check(f"the mark between: {k}", row("body")["example"] == v, row("body")["example"])
PG.change(std, "body", "separator", "hyphen")

PG.change(std, "body", "restart", "part")
check("starts again only where the part starts", nums("body") == ["3-1", "3-2", "4-3", "4-4"], nums("body"))
PG.change(std, "body", "section", False)
check("no section number", row("body")["example"] == "39" and nums("body") == ["1", "2", "3", "4"] and not row("body")["section"], (row("body")["example"], nums("body")))
PG.change(std, "body", "restart", "never")
check("carries on from the part before", nums("body") == ["3", "4", "5", "6"] and row("body")["restart"] == "never", nums("body"))
PG.change(std, "body", "section", True)
check("back in front: from Heading 1, starting again at each section", row("body")["level"] == 1 and nums("body")[2] == "4-1", nums("body"))
PG.change(std, "front", "fmt", "")
check("no page number", row("front")["example"] == "None" and nums("front") == ["", ""])
PG.change(std, "front", "fmt", "lowerRoman")
check("and back", nums("front") == ["i", "ii"], nums("front"))

PG.change(std, "body", "before", "Page ")
check("words before it in the footer: on the page, not in the contents", nums("body")[0] == "Page 3-1" and PG.contents(std)[0][1] == "3-1" and row("body")["before"] == "Page ", nums("body"))
check("only that part's footer", nums("front")[0] == "i" and nums("appendix")[0] == "A-1")
PG.change(std, "body", "before", "")
check("and off again", nums("body")[0] == "3-1" and row("body")["before"] == "")

# a part with numbers of its own
k = PG.add_part(std, "body", "Cost Notes")
check("a part of his own, after the one picked", [r["key"] for r in PG.parts(std)][:5] == ["cover", "front", "body", k, "appendix"], [r["key"] for r in PG.parts(std)])
PG.change(std, k, "starts", "style:Title"); PG.change(std, k, "fmt", "upperRoman"); PG.change(std, k, "before", "C")
check("it holds its own numbering", nums(k) == ["CI", "CII"] and row(k)["starts_words"] == "Title", (nums(k), row(k)["starts_words"]))
check("Word is told of it", [x["part"] for x in PD.page_numbers(std)][3] == k and PD.page_numbers(std)[3]["format"] == "upperRoman")
check("two parts cannot start at the same place", "Response starts there" in PG.trouble(std, k, "style:Heading 1"), PG.trouble(std, k, "style:Heading 1"))
check("a part of the volume stays; his own can go", not PG.remove_part(std, "body") and PG.remove_part(std, k) and k not in [r["key"] for r in PG.parts(std)])
check("the standard is still sound", not PRL.validate(PRL.engine_ready(copy.deepcopy(std))), PRL.validate(PRL.engine_ready(copy.deepcopy(std))))

# ------------------------------------------------------------------ kept
reg = E.Registry(os.path.join(cfg, "efforts.json"))
d = os.path.join(tmp, "Kestrel"); os.makedirs(d); p = os.path.join(d, "Kestrel_Effort_List.xlsx")
L = E.EffortList(p, "Kestrel"); L.pending = True; L.save(); reg.put("Kestrel", path=p)
GSS.ensure(cfg); GSS.start(cfg, p, "efforts")
import workspace as W
ws = W.Workspace(W.data_dir_for(p), "Kestrel")
g = SV.of_set(cfg, "")
s, own = PG.load(g); PG.change(s, "body", "look", "upperRoman"); PG.save(g, s)
check("a Global set keeps it", row("body", PG.load(g)[0])["example"] == "IV-39")
if True:
    with ES.as_effort(ws.root):
        e = SV.of_effort(cfg, ws, "Kestrel")
        s, own = PG.load(e)
        check("an effort starts from its set", not own)
        PG.change(s, "body", "separator", "period"); PG.save(e, s)
        s, own = PG.load(e)
        check("an effort keeps its own", own and row("body", s)["separator"] == "period")
        PG.reset(e); check("and goes back to its set's", not PG.load(e)[1] and row("body", PG.load(e)[0])["separator"] == "hyphen")
print(f"TEST PAGE NUMBERS PAGE {'PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
sys.exit(0 if all(ok) else 1)
