"""RF-3, the app's half (open item 270): what each cross-reference of a draft points to, read from the draft itself, goes to
Word with the effort data, so Update Field Codes can repair a document with no memory of its own; Copy Review reads the memory
Word keeps in a document and names what a broken reference pointed to; a copy for submission has no memory in it.
Fictional Kestrel files."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import docversions as DV, draftvols as VO, leftovers as LO, partdata as PD, refmemory as RM, setupstrip as SS, workspace as WS, xrefreview as X
from pefix.fixtures_doc import Builder

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def over(b, par, name):                       # a bookmark round a whole paragraph
    b.bm_end(par, b.bm_start(par, name))


def draft(path, lost=False, title="Crew hours"):
    b = Builder()
    b.p("Approach", "Heading 1")
    b.caption(b.p(), "Table", "1", 1, title, **({} if lost else {"bookmark": "_Ref300000001"}))
    b.caption(b.p(), "Table", "1", 2, "Antenna sites", bookmark="_Ref300000002")
    b.caption(b.p(), "Table", "1", 3, "Nothing points here", bookmark="_Ref300000003")
    h = b.p("Staffing plan", "Heading 1"); over(b, h, "_Ref300000004")
    a = b.p("Appendix A: Resumes", "Heading 1"); over(b, a, "_Ref300000005")
    b.caption(b.p(), "Figure", "2", 1, "The bench")
    x = b.p("See ")
    for n, s in (("1", "Table 1-1"), ("2", "Table 1-2"), ("4", "Staffing plan"), ("5", "Appendix A: Resumes")):
        b.field(x, f"REF _Ref30000000{n} \\h", s); x.add_run(" and ")
    b.doc.save(path); return path


def variables(path, **v):                                  # as Word keeps them
    with zipfile.ZipFile(path) as z:
        d = {n: z.read(n) for n in z.namelist()}
    x = "".join(f'<w:docVar w:name="{k.replace("_", " ")}" w:val="{t}"/>' for k, t in v.items()).encode("utf-8")
    s = d["word/settings.xml"]; at = s.index(b"<w:compat>") if b"<w:compat>" in s else s.index(b"</w:settings>")
    d["word/settings.xml"] = s[:at] + b"<w:docVars>" + x + b"</w:docVars>" + s[at:]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        [z.writestr(n, t) for n, t in d.items()]
    return path


# ---- what a draft's references point to
p = draft(os.path.join(tmp, "Kestrel Volume I.docx"))
rows = {r["bookmark"]: r for r in RM.read(p)}
check("a caption: its label, its words without the number, its section", rows.get("_Ref300000001") == {"bookmark": "_Ref300000001", "kind": "Table", "part": "label", "words": "Crew hours", "section": "Approach", "alike": 1}, rows)
check("a heading, and one with its number typed", (rows["_Ref300000004"]["kind"], rows["_Ref300000004"]["part"], rows["_Ref300000004"]["words"]) == ("Heading", "all", "Staffing plan")
      and rows["_Ref300000005"]["words"] == "Resumes", rows)
check("one nothing points to is left out", "_Ref300000003" not in rows)
b = Builder(); b.p("One", "Heading 1"); b.caption(b.p(), "Table", "1", 1, "Same", bookmark="_Ref1"); b.caption(b.p(), "Table", "1", 2, "Same"); b.field(b.p(), "REF _Ref1 \\h", "Table 1-1"); q2 = os.path.join(tmp, "two.docx"); b.doc.save(q2)
check("how many have the same words is said", [r["alike"] for r in RM.read(q2)] == [2], RM.read(q2))

b = Builder(); b.p("One", "Heading 1"); host = b.p("Before "); b.caption(b.p(), "Figure", "1", 1, "Boxed", bookmark="_Ref1"); b.field(b.p("See "), "REF _Ref1 \\h", "Figure 1-1")
cap = b.doc.paragraphs[2]._p; MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
from lxml import etree
import copy
r = etree.SubElement(host._p, RM.W + "r"); ac = etree.SubElement(r, f"{{{MC}}}AlternateContent")
for k in ("Choice", "Fallback"):
    etree.SubElement(etree.SubElement(ac, f"{{{MC}}}{k}"), RM.W + "txbxContent").append(copy.deepcopy(cap))
cap.getparent().remove(cap); host.add_run("after"); q3 = os.path.join(tmp, "box.docx"); b.doc.save(q3)
check("a caption in a text box, which the file holds twice, counts once", [(r["words"], r["part"], r["alike"]) for r in RM.read(q3)] == [("Boxed", "label", 1)], RM.read(q3))
b = Builder(); b.p("One", "Heading 1"); b.caption(b.p(), "Table", "1", 1, "Moved", bookmark="_Ref1"); b.caption(b.p(), "Table", "1", 2, "Moved"); b.field(b.p(), "REF _Ref1 \\h", "Table 1-1")
old = b.doc.paragraphs[2]._p; mv = etree.Element(RM.W + "moveFrom"); [mv.append(x) for x in list(old) if x.tag == RM.W + "r"]; old.append(mv); q4 = os.path.join(tmp, "moved.docx"); b.doc.save(q4)
check("words marked as moved away are not there", [r["alike"] for r in RM.read(q4)] == [1], RM.read(q4))

b = Builder(); b.p("Volume II: Cost", "Heading 1"); over(b, b.doc.paragraphs[-1], "_Ref2"); b.p()
c4 = b.p("Table ", "Caption"); bid = b.bm_start(c4, "_Ref1"); b.field(c4, "SEQ Table \\* ROMAN", "XIV"); b.bm_end(c4, bid); c4.add_run(". Rates")
b.field(b.p(), "REF _Ref1 \\h", "Table XIV"); b.field(b.p(), "REF _Ref2 \\h", "Volume II: Cost"); q5 = os.path.join(tmp, "roman.docx"); b.doc.save(q5)
check("Roman numerals of more than one letter", [(r["kind"], r["part"], r["words"]) for r in RM.read(q5)] == [("Table", "label", "Rates"), ("Heading", "all", "Cost")], RM.read(q5))

# ---- to Word, from the last filed draft
LIST = os.path.join(tmp, "Kestrel_Effort_List.xlsx")
ws = WS.Workspace(WS.data_dir_for(LIST), "Kestrel")
lib = DV.Library(ws.p("documents")).load()
d, _v = lib.add(p, [], doc_name="Volume I", category="ours"); VO.set_draft(lib, d, True); lib.save()
got = PD.build("", {}, ws)["references"]
check("the effort data holds the last filed draft's", sorted(r["bookmark"][-1] for r in got) == ["1", "2", "4", "5"] and got[0]["draft"], got)
h = PD.references_print(ws)
import refmemory
_d = refmemory._drafts; refmemory._drafts = lambda w: [(os.path.join(os.path.dirname(x), "Renamed.docx"), y) for x, y in _d(w)]
check("a renamed draft is noticed", PD.references_print(ws) != h); refmemory._drafts = _d
lib = DV.Library(ws.p("documents")).load(); lib.add(draft(os.path.join(tmp, "Kestrel Volume I b.docx"), lost=True), [], doc_id=d["id"], category="ours"); lib.save()
got = PD.build("", {}, ws)["references"]
check("one lost in the newest is not in it, and a new draft is noticed", "_Ref300000001" not in [r["bookmark"] for r in got] and PD.references_print(ws) != h, got)
with open(os.path.join(tmp, "bad.docx"), "wb") as f:
    f.write(b"not a Word file")
lib = DV.Library(ws.p("documents")).load(); d2, _v = lib.add(os.path.join(tmp, "bad.docx"), [], doc_name="Volume II", category="ours"); VO.set_draft(lib, d2, True); lib.save()
check("a draft that can't be read stops nothing", len(PD.build("", {}, ws)["references"]) == 3)

# ---- the memory Word keeps
ONE = "1\u00b6_Ref300000001\u00a6Table\u00a6label\u00a6Crew hours\u00a6Approach\u00a61"
m = variables(draft(os.path.join(tmp, "m.docx"), lost=True), SK_References=ONE[:20], SK_References_2=ONE[20:], Mine="keep")
check("read back whole from its pieces", RM.kept(m).get("_Ref300000001", {}).get("words") == "Crew hours", RM.kept(m))
check("none, and one in a form this app does not know", RM.kept(p) == {} and RM.kept(variables(draft(os.path.join(tmp, "n.docx")), SK_References="9\u00b6x")) == {})
g = variables(draft(os.path.join(tmp, "g.docx")), SK_References=ONE, SK_References_1="x", SK_References_3="\u00b6_Ref9\u00a6Table\u00a6label\u00a6Lost\u00a6\u00a61")
check("a missing piece ends it, as it does in Word; another's variable is not ours", list(RM.kept(g)) == ["_Ref300000001"], RM.kept(g))
f = next(x for x in X.findings(m) if x["rule"] == "xref_broken")
check("Copy Review: one caption has those words, so it is chosen", (f["xref"]["target"] or {}).get("text", "").endswith("Crew hours") and "Crew hours" in f["why"] and X.fix_of(f)["do"] == "relink", f)
m2 = variables(draft(os.path.join(tmp, "m2.docx"), lost=True, title="Crew hours by site"), SK_References=ONE)
f = next(x for x in X.findings(m2) if x["rule"] == "xref_broken")
check("changed words: said, not chosen; the closest comes first", f["xref"]["target"] is None and "Crew hours" in f["why"] and X.closest(X.targets(m2), f)[0]["text"].endswith("Crew hours by site"), (f, X.closest(X.targets(m2), f)[0]))
f = next(x for x in X.findings(draft(os.path.join(tmp, "o.docx"), lost=True)) if x["rule"] == "xref_broken")
check("no memory: as before", f["xref"]["target"] is None and "no longer in the draft" in f["why"], f)

# ---- a copy for submission
check("Leftovers names it", [i for i in LO.check(m)["items"] if "Update Field Codes" in i["text"]] and not [i for i in LO.check(p)["items"] if "Update Field Codes" in i["text"]], LO.check(m)["items"])
r = SS.strip(m); st = zipfile.ZipFile(r["out"]).read("word/settings.xml").decode("utf-8")
check("Strip setup takes it out, and leaves other variables", "SK References" not in st and 'w:name="Mine"' in st and RM.kept(r["out"]) == {}, st)
check("the volume itself is as it was", RM.kept(m) != {})
check("it says how many it took out", r.get("references", 0) >= 1 and SS.strip(r["out"], os.path.join(tmp, "again.docx")).get("references") == 0, r)
bad = os.path.join(tmp, "damaged_settings.docx")             # settings Word would refuse: the rest of the file is still checked
with zipfile.ZipFile(m) as zi, zipfile.ZipFile(bad, "w") as zo:
    for n in zi.namelist():
        zo.writestr(n, b"<w:settings" if n == "word/settings.xml" else zi.read(n))
try:
    ok = RM.kept(bad) == {} and isinstance(LO.check(bad), (list, dict))
except Exception as e:
    ok = repr(e)
check("a damaged settings part has no memory and does not stop Leftovers", ok is True, ok)
st = zipfile.ZipFile(SS.strip(variables(draft(os.path.join(tmp, "s.docx")), SK_References=ONE))["out"]).read("word/settings.xml").decode("utf-8")
check("no empty list left", "docVars" not in st)
print(f"{sum(checks)} of {len(checks)}"); sys.exit(0 if all(checks) else 1)
