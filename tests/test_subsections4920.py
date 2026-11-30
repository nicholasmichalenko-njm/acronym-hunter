"""4.92.0 the Submission Check's three sections (subsections.py), without a window: Deliverables for the whole effort,
one line per deliverable under its kind (no file is a fail; a redline with nothing marked and a form as it arrived need
a person; never a false pass with no list); Outline (a volume's headings against our outline: missing, renamed, out of
order, added); Template (no template picked needs a person; the starting pages there and in order; a style the template
does not have). Fictional content."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import compliance as C, docxw, finalcheck as FC, subsections as SS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


class M:                                                       # a stand-in for the matrix: its outline and its setup
    name = "Kestrel"
    outline = C.parse_outline("1 Technical Approach\n1.1 Bus Design\n1.2 Payload\n2 Risk")
    setup = None


def doc(name, heads, extra=None):
    d = docxw.Doc()
    for lvl, t in heads:
        d.heading(t, lvl); d.para("The Kestrel bus carries the payload.")
    if extra:
        extra(d)
    p = os.path.join(tmp, name); d.save(p)
    return p


def first(lines, section):
    return next((x for x in lines if x["section"] == section), None)


# ---- Outline
ok = doc("Volume I Technical.docx", [(1, "1 Technical Approach"), (2, "1.1 Bus Design"), (2, "1.2 Payload"), (1, "2 Risk")])
vol = {"name": "Volume I Technical", "docx": ok}
ctx = {"matrix": M, "n_volumes": 1}
ln = SS.outline_lines(vol, ctx)[0]
check("every outline heading in the volume, in our order: a pass that names the outline", ln["status"] == SS.PASS and "4 headings" in ln["detail"] and ln["open"] == "outline", ln)
bad = doc("bad.docx", [(1, "Table of Contents"), (1, "1 Technical Approach"), (2, "1.2 Payload"), (2, "1.1 Bus Layout"), (1, "3 Schedule")])
ln = SS.outline_lines({"name": "Volume I", "docx": bad}, ctx)[0]
check("a heading missing, renamed, out of order and added are each said, as one fail", ln["status"] == SS.FAIL
      and "Not in the volume: 2 Risk" in ln["detail"] and "Renamed: 1.1 Bus Design reads" in ln["detail"]
      and "Out of order:" in ln["detail"] and "Not in our outline: 3 Schedule" in ln["detail"], ln["detail"])
check("... the contents heading before the first outline heading is not counted as added", "Table of Contents" not in ln["detail"])
plain = doc("plain.docx", [(1, "Technical Approach"), (2, "Bus Design"), (3, "Thermal"), (2, "Payload"), (1, "Risk")])
ln = SS.outline_lines({"name": "v", "docx": plain}, ctx)[0]
check("headings Word numbers by itself match by their title; a heading deeper than our outline is not added", ln["status"] == SS.PASS, ln["detail"])


class None_:
    outline = []
    name = ""


check("no outline: Needs a person, never a pass", SS.outline_lines(vol, {"matrix": None_})[0]["status"] == SS.HUMAN
      and SS.outline_lines(vol, {})[0]["status"] == SS.HUMAN)
check("no Word file: Needs a person", SS.outline_lines({"name": "Volume I", "docx": ""}, ctx)[0]["status"] == SS.HUMAN)


class Two(M):
    outline = C.parse_outline("Volume I Technical\n1 Technical Approach\nVolume II Management\n1 Management Approach")
    setup = None


ln = SS.outline_lines({"name": "Cost narrative", "docx": ok}, {"matrix": Two, "n_volumes": 2})[0]
check("a file whose name is no volume of our outline: Needs a person, and it names the volumes", ln["status"] == SS.HUMAN and "Volume II Management" in ln["detail"], ln)
check("a file's name picks its volume (Volume II by its number)", SS.volume_for("Vol II Mgmt draft 3", ["Volume I Technical", "Volume II Management"], 2) == "Volume II Management")

# ---- Template
ln = SS.template_lines(vol, ctx)
check("no template picked: one line, Needs a person, opening Setup", len(ln) == 1 and ln[0]["status"] == SS.HUMAN and ln[0]["open"] == "setups", ln)
tpl = doc("Kestrel Template.dotx", [(1, "Heading")])
cover = docxw.Doc(); cover.para("Kestrel Systems Proposal Cover"); cover.para("Submitted to the Fictional Space Agency")
cover_p = os.path.join(tmp, "cover.docx"); cover.save(cover_p)
mark = docxw.Doc(); mark.para("This page holds the restriction on disclosure of data")
mark_p = os.path.join(tmp, "mark.docx"); mark.save(mark_p)
pics = docxw.Doc(); pics.para("[Title]")
pics_p = os.path.join(tmp, "pics.docx"); pics.save(pics_p)
T = {"Kestrel": {"name": "Kestrel RFP Volume", "path": tpl, "starts": [("cover", cover_p, "Cover"), ("cui", mark_p, "Marking page")]}}
tctx = dict(ctx, templates=T)


def front(d):
    pass


def with_front(name, order, style=None):
    d = docxw.Doc()
    for t in order:
        d.para(t)
    d.heading("1 Technical Approach", 1); d.para("The Kestrel bus carries the payload.")
    p = os.path.join(tmp, name); d.save(p)
    return p


A, B = "Kestrel Systems Proposal Cover", "This page holds the restriction on disclosure of data"
good = with_front("good.docx", [A, "Submitted to the Fictional Space Agency", B])
ln = SS.template_lines({"name": "Kestrel", "docx": good}, tctx)
sp = next(x for x in ln if x["check"] == "Starting pages")
check("the starting pages there, in the template's order: a pass that names them", sp["status"] == SS.PASS and "Cover, Marking page" in sp["detail"], sp)
st = next(x for x in ln if x["check"] == "Styles in use")
check("every style in use is the template's: a pass", st["status"] == SS.PASS, st)
swap = with_front("swap.docx", [B, A, "Submitted to the Fictional Space Agency"])
sp = next(x for x in SS.template_lines({"name": "Kestrel", "docx": swap}, tctx) if x["check"] == "Starting pages")
check("out of the template's order is a fail", sp["status"] == SS.FAIL and "Out of the template's order: Marking page" in sp["detail"], sp)
none = with_front("none.docx", [A, "Submitted to the Fictional Space Agency"])
sp = next(x for x in SS.template_lines({"name": "Kestrel", "docx": none}, tctx) if x["check"] == "Starting pages")
check("a starting page not found is a fail that names it", sp["status"] == SS.FAIL and "Not found: Marking page" in sp["detail"], sp)
T2 = {"Kestrel": dict(T["Kestrel"], starts=[("cover", cover_p, "Cover"), ("title", pics_p, "Title page")])}
sp = next(x for x in SS.template_lines({"name": "Kestrel", "docx": good}, dict(ctx, templates=T2)) if x["check"] == "Starting pages")
check("a starting page with no words of its own cannot be told: Needs a person, not a pass", sp["status"] == SS.HUMAN and "Title page" in sp["detail"], sp)
# a style the template does not have
z = zipfile.ZipFile(good); parts = {n: z.read(n) for n in z.namelist()}; z.close()
parts["word/styles.xml"] = parts["word/styles.xml"].replace(b"</w:styles>", b'<w:style w:type="paragraph" w:customStyle="1" w:styleId="Pasted"><w:name w:val="Pasted Body"/></w:style></w:styles>')
parts["word/document.xml"] = parts["word/document.xml"].replace(b"<w:p><w:r><w:t xml:space=\"preserve\">The Kestrel bus", b"<w:p><w:pPr><w:pStyle w:val=\"Pasted\"/></w:pPr><w:r><w:t xml:space=\"preserve\">The Kestrel bus", 1)
odd = os.path.join(tmp, "odd.docx")
with zipfile.ZipFile(odd, "w") as z2:
    for n, b in parts.items():
        z2.writestr(n, b)
import setupread as SRD
if any("Pasted Body" in p["styles_used"] for p in SRD.paragraphs(odd)[0]):
    st = next(x for x in SS.template_lines({"name": "Kestrel", "docx": odd}, tctx) if x["check"] == "Styles in use")
    check("a style in use that the template does not have is a fail that names it", st["status"] == SS.FAIL and "Pasted Body (1 paragraph)" in st["detail"], st)
else:
    check("the fixture carries a pasted style", False, parts["word/document.xml"][:600])
gone = dict(ctx, templates={"Kestrel": dict(T["Kestrel"], path=os.path.join(tmp, "nothing.dotx"))})
ln = SS.template_lines({"name": "Kestrel", "docx": good}, gone)
check("the template's file gone: Needs a person", len(ln) == 1 and ln[0]["status"] == SS.HUMAN and "make the template again" in ln[0]["detail"], ln)

# ---- a volume's part leads with Outline and Template, then the eight
r = FC.run(vol, {"templates": T, "n_volumes": 1})          # no matrix: the stand-in has no pieces
secs = []
for x in r["lines"]:
    if x["section"] not in secs:
        secs.append(x["section"])
check("a volume's part: Outline, Template, then the eight sections in their order", secs[:2] == list(FC.FIRST)
      and secs[2:] == [s for s in FC.SECTIONS if s in secs], secs)
check("the counts take them in", r["counts"][FC.PASS] >= 1 and sum(r["counts"].values()) == len(r["lines"]))
check("each of the three has one plain name, and says whether the macros could carry it", set(SS.NAMES) == {"Deliverables", "Outline", "Template"}
      and SS.NAMES["Deliverables"][1] == "app only")


# ---- Deliverables
class Rec:
    def __init__(self, items):
        self.data = {"deliverables": items}


class Lib:
    def __init__(self, docs):
        self.docs = docs

    def doc(self, i):
        return self.docs.get(i)

    def path_of(self, v):
        return v.get("path", "")


rep = SS.deliverables(Rec([]))
check("no deliverable on the list: one line, Needs a person, never a pass; it leads the report", rep["lead"] and rep["whole"] and rep["volume"] == "Deliverables"
      and [x["status"] for x in rep["lines"]] == [SS.HUMAN] and rep["lines"][0]["open"] == "deliverables", rep)
import docversions as DV
form_p = doc("Pricing Form.docx", [(1, "Pricing")])
red_p = doc("SOW.docx", [(1, "Statement of Work")])
sub_p = os.path.join(tmp, "Certificate.pdf"); open(sub_p, "wb").write(b"%PDF-1.4 fictional")
lib = Lib({"f1": {"id": "f1", "name": "Pricing Form", "versions": [{"id": "v1", "path": form_p, "sha256": DV.sha256(form_p)}]},
           "r1": {"id": "r1", "name": "SOW", "versions": [{"id": "v1", "path": red_p, "sha256": DV.sha256(red_p)}]},
           "s1": {"id": "s1", "name": "Certificate", "versions": [{"id": "v1", "path": sub_p, "sha256": "x"}]},
           "g1": {"id": "g1", "name": "Gone", "versions": [{"id": "v1", "path": os.path.join(tmp, "gone.pdf"), "sha256": "x"}]}})
items = [{"id": "1", "name": "Volume I Technical", "shred_kind": "write"},
         {"id": "2", "name": "Volume III Cost", "shred_kind": "write"},
         {"id": "3", "name": "Pricing Form", "shred_kind": "form", "doc_id": "f1"},
         {"id": "4", "name": "Redlined SOW", "shred_kind": "redline", "doc_id": "r1"},
         {"id": "5", "name": "Signed certificate", "shred_kind": "file", "our_doc": "s1"},
         {"id": "6", "name": "Small business plan", "shred_kind": "file"},
         {"id": "7", "name": "Insurance letter", "shred_kind": "file", "our_doc": "g1"},
         {"id": "8", "name": "Representations", "shred_kind": "form"}]
rep = SS.deliverables(Rec(items), lib, "", [vol], tmp)
by = {x["check"]: x for x in rep["lines"]}
check("one line per deliverable, under its kind, each opening Deliverables", len(rep["lines"]) == 8
      and by["Pricing Form"]["section"] == "Form We Fill In" and by["Redlined SOW"]["section"] == "Redline We Return"
      and by["Volume I Technical"]["section"] == "Document We Write" and by["Small business plan"]["section"] == "File We Submit"
      and all(x["open"] == "deliverables" for x in rep["lines"]))
check("a document we write whose volume is in the report passes and says where it is checked", by["Volume I Technical"]["status"] == SS.PASS
      and "Checked below as Volume I Technical" in by["Volume I Technical"]["detail"])
check("... and one with no Word file in the report is a fail", by["Volume III Cost"]["status"] == SS.FAIL)
check("a form as it arrived needs a person: nothing is filled in", by["Pricing Form"]["status"] == SS.HUMAN and "as it arrived" in by["Pricing Form"]["detail"], by["Pricing Form"])
check("a redline with nothing marked needs a person", by["Redlined SOW"]["status"] == SS.HUMAN and "no tracked change or comment" in by["Redlined SOW"]["detail"], by["Redlined SOW"])
check("a file we submit that is here passes; one with no file, or whose file is gone, fails", by["Signed certificate"]["status"] == SS.PASS
      and by["Small business plan"]["status"] == SS.FAIL and by["Insurance letter"]["status"] == SS.FAIL and "not where Documents keeps it" in by["Insurance letter"]["detail"])
check("a form with no file attached is a fail", by["Representations"]["status"] == SS.FAIL)
d2 = docxw.Doc(); d2.heading("Pricing", 1); d2.para("Unit price: 1,200"); d2.save(form_p)        # the form filled in
rep = SS.deliverables(Rec(items), lib, "", [vol], tmp)
by = {x["check"]: x for x in rep["lines"]}
check("the form changed since the blank arrived: a pass that says so, never done", by["Pricing Form"]["status"] == SS.PASS
      and "changed since the blank" in by["Pricing Form"]["detail"] and "done" not in " ".join(x["detail"].lower() for x in rep["lines"]))
check("a file kept outside the effort's folder is said, and needs a person", SS.deliverables(Rec(items[4:5]), lib, "", [], os.path.join(tmp, "elsewhere"))["lines"][0]["status"] == SS.HUMAN)
check("the counts are finalcheck's four", set(rep["counts"]) == set(FC.STATUSES) and rep["counts"][FC.FAIL] == 4, rep["counts"])
states = [dict(i) for i in items]
SS.deliverables(Rec(items), lib, "", [vol], tmp)
check("the report changes nothing on the list", items == states)

print(f"SUBSECTIONS 4920 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
