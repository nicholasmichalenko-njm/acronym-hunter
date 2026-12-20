"""XR1 to XR3 (4.253.0): cross-references as a Copy Review check. Every reference in a fictional Kestrel draft is one
finding with where it is, what it points to, what it shows now and will show, and its state; typed references and the
mismatch warning; Choose target (closest first); and the fix file Word reads (xref_fixes.json)."""
import json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SK_SANDBOX_TEMP", "temp_xref")
import techedit as T
import xrefreview as X
from tests import xreffix as F

ok = []
def check(name, cond, detail=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))

d = tempfile.mkdtemp(prefix="xref_")
path = os.path.join(d, "Kestrel_Vol2_draft3.docx")
expected = F.make(path)
fs = X.findings(path)
got = [(f["xref"] and f["title"] and next(s for s, v in X.STATES.items() if v[0] == f["rule"]), f["hit"]) for f in fs]
for g in got:
    print("  ", g)
check("one finding per reference, in reading order, with its state", got == expected, got)
by = {(next(s for s, v in X.STATES.items() if v[0] == f["rule"]), f["hit"]): f for f in fs}

ok1 = by[("OK", "Figure 1-1")]
check("where: the section and the sentence around it", ok1["section"] == "Introduction"
      and ok1["sentence"].startswith("As shown in Figure 1-1, the station"), (ok1["section"], ok1["sentence"]))
check("points to: the caption's text", ok1["xref"]["points"].startswith("Figure 1-1") and "ground station" in ok1["xref"]["points"],
      ok1["xref"]["points"])
check("the words of the reference sit where the text reads them", ok1["sentence"][ok1["start"] - ok1["start"]:] and
      T.read(path)[0][ok1["para"]]["text"][ok1["start"]:ok1["end"]] == "Figure 1-1")
st = by[("Out of date", "Figure 2-4")]
check("out of date: shows now and will show", st["xref"]["shows"] == "Figure 2-4" and st["xref"]["will"] == "Figure 2-1"
      and st["level"] == "Fix" and st["xref"]["do"] == "update", st["xref"])
br = by[("Broken", "Table 2-9")]
check("broken: the target is gone, no target until one is chosen", br["xref"]["target"] is None and X.fix_of(br) is None
      and br["level"] == "Fix", br["xref"])
mm = by[("Mismatch", "Table 2-1")]
check("mismatch: the words say Table, the target is a figure (Check)", mm["level"] == "Check" and mm["xref"]["words"] == "Table"
      and "Operations concept" in mm["xref"]["points"], mm["xref"])
ty = by[("Typed", "Section 2.1")]
check("typed Section 2.1 found the heading counted by level", ty["xref"]["target"] and ty["xref"]["target"]["text"] == "Ground segment"
      and ty["xref"]["do"] == "link" and ty["xref"]["typed"] == "2.1", ty["xref"])
ty2 = by[("Typed", "Figure 2-1")]
check("typed Figure 2-1 found its caption", ty2["xref"]["target"]["label"] == "Figure" and ty2["xref"]["target"]["number"] == "2-1")
check("Section L.4, Section 2.1 of the SOW and a section we do not have are not typed references",
      not any(f["hit"] in ("Section L.4", "Section 7.4") for f in fs) and sum(f["hit"] == "Section 2.1" for f in fs) == 1)
er = by[("Shows an error", "Error! Reference source not found.")]
check("shows an error: the target is there, an update fixes it", er["xref"]["will"] == "Table 2-1" and er["xref"]["do"] == "update",
      er["xref"])
hd = by[("Out of date", "Mission planning")]
check("a heading renamed since: out of date, will show the new words", hd["xref"]["will"] == "Mission planning and scheduling", hd["xref"])
check("captions and headings are not typed references", not any(f["rule"] == "xref_typed" and f["section"] == "" for f in fs))

# Choose target: closest first
tg = X.targets(path)
check("targets: the draft's captions and headings", {t["kind"] for t in tg} == {"caption", "heading"} and len(tg) == 7, len(tg))
first = X.closest(tg, br)[0]
check("Choose target for 'Table 2-9': a table comes first", first["label"] == "Table", first)
first_mm = X.closest(tg, mm)[0]
check("Choose target for the mismatch: Table 2-1 first", first_mm["label"] == "Table" and first_mm["number"] == "2-1", first_mm)
ch = X.choose(br, first)
check("choosing a target points the finding at it", ch["xref"]["target"]["text"] == first["text"] and ch["fix"].startswith("Point to")
      and X.fix_of(ch)["do"] == "relink" and ch["xref"]["will"] == "Table 2-1", ch["xref"])
check("choose leaves the finding it was given alone", br["xref"]["target"] is None)

# the fix file Word reads
acc = [ch, st, ty, ty2, er, by[("OK", "Figure 1-1")]]
out = X.write_fixes(os.path.join(d, "Stationkeeper Data"), path, path.replace(".docx", " - edited.docx"), acc)
data = json.load(open(out, encoding="utf-8"))
rows = data["drafts"]["Kestrel_Vol2_draft3.docx"]["fixes"]
check("xref_fixes.json: format 1, by draft, with the copy's name", data["format"] == 1
      and data["drafts"]["Kestrel_Vol2_draft3.docx"]["copy"] == "Kestrel_Vol2_draft3 - edited.docx")
check("a fine reference sends nothing; the others one row each", [r["do"] for r in rows] == ["relink", "update", "link", "link", "update"],
      [r["do"] for r in rows])
r0 = rows[0]
check("a relink row names the old bookmark, the new target and how it shows", r0["old"] == "_Ref299999999"
      and r0["target"]["bookmark"] == "_Ref200000003" and r0["as"] == "label_number" and r0["context"].startswith("See Table 2-9"), r0)
check("a link row names the typed words and the target", rows[2]["typed"] == "2.1" and rows[2]["target"]["kind"] == "heading"
      and rows[2]["as"] == "number", rows[2])
X.write_fixes(os.path.join(d, "Stationkeeper Data"), os.path.join(d, "Other.docx"), "", [st])
data = json.load(open(out, encoding="utf-8"))
check("another draft's fixes are kept beside", set(data["drafts"]) == {"Kestrel_Vol2_draft3.docx", "Other.docx"})

# in Copy Review: the group, the rules (the style sheet can turn them off), every level
check("Copy Review lists the group", X.GROUP in T.GROUPS and all(X.GROUP in g for _t, g in T.LEVELS.values()))
rv = T.review(path, "last", {}, {})
xr = [f for f in rv if f["group"] == X.GROUP]
check("the review carries every reference, fine ones as OK", len(xr) == len(expected) and sum(f["level"] == "OK" for f in xr) == 2,
      len(xr))
rv = T.review(path, "full", {"off": ["xref_typed"]}, {})
check("a rule turned off on the style sheet drops its findings", not any(f["rule"] == "xref_typed" for f in rv))
rv = T.review(path, "full", {"skips": [ty["key"]]}, {})
check("a skipped place stays skipped", not any(f["key"] == ty["key"] for f in rv))
check("the rules are listed for the style sheet's switches", {"xref_broken", "xref_typed", "xref_mismatch"} <= {r["id"] for r in T.rules()})
from tests.pefix.fixtures_doc import Builder
b = Builder(); b.p("Kestrel", "Heading 1"); b.p("The station keeps passes."); x = b.p("Left behind: ")
x.add_run("Error! Reference source not found."); x.add_run(" in the text.")
plain = os.path.join(d, "plain.docx"); b.doc.save(plain)
pf = X.findings(plain)
check("a reference turned into plain text with its error: Broken, linked once a target is chosen",
      [(f["rule"], f["xref"]["do"]) for f in pf] == [("xref_broken", "link")] and X.fix_of(pf[0]) is None, pf)
h = X.choose(pf[0], X.targets(plain)[0])
check("its chosen heading shows as text", X.fix_of(h)["as"] == "text" and X.fix_of(h)["typed"].startswith("Error!"), X.fix_of(h))
b = Builder(); b.p("Nothing to point at."); none = os.path.join(d, "none.docx"); b.doc.save(none)
check("a draft with no references gives none", X.findings(none) == [])

print(f"{sum(ok)}/{len(ok)} passed")
print(f"TEST XREF REVIEW {'PASS' if all(ok) else 'FAIL'} ({sum(ok)}/{len(ok)})")
sys.exit(0 if all(ok) else 1)
