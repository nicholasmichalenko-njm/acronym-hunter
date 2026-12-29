"""4.369.0 (RP-1, open item 301): a resume read by the headings of a blank template (resumeread), the Global list of those
headings (resumeheads) and what an effort keeps of each resume (resumecheck). Every person here is made up."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import app_gui as A  # noqa: F401  the engine first, as the program does
import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
import globalstd as GS, resumecheck as RC, resumeheads as RH, resumeread as RR, workspace as W

checks = []
tmp = tempfile.mkdtemp()
P = lambda n: os.path.join(tmp, n)


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


NAMES = ["Education", "Certifications", "Summary of Experience", "Clearance"]
HEADS = [{"id": n[:3].lower(), "name": n} for n in NAMES]


def styled(path, parts, top=("A. Example", "Program Manager"), style="Heading 2"):
    d = docx.Document()
    for t in top:
        d.add_paragraph(t)
    for h, body in parts:
        if style:
            d.add_paragraph(h, style=style)
        else:
            d.add_paragraph().add_run(h).bold = True
        for b in body:
            d.add_paragraph(b)
    d.save(path)
    return path


def got(path, heads=HEADS, renamed=None):
    r = RR.cells(RR.lines(path), heads, renamed or {})
    return r, {k: (c["st"], c["text"]) for k, c in r["cells"].items()}


FULL = [("Education", ["B.S., Mechanical Engineering, 2004"]), ("Certifications", ["PMP, 2015"]),
        ("Summary of Experience", ["18 years leading test teams", "Kestrel, 2012 to 2020"]), ("Clearance", ["Secret, active"])]
WANT = {"edu": ("text", "B.S., Mechanical Engineering, 2004"), "cer": ("text", "PMP, 2015"),
        "sum": ("text", "18 years leading test teams\nKestrel, 2012 to 2020"), "cle": ("text", "Secret, active")}

# ------------------------------------------------------------------ reading
r, c = got(styled(P("a.docx"), FULL))
check("heading styles: the text under each heading, and what stands above the first", c == WANT and r["top"] == ["A. Example", "Program Manager"], (c, r["top"]))
r, c = got(styled(P("b.docx"), list(reversed(FULL)), style=None))
check("bold lines, in another order", c == WANT, c)
r, c = got(styled(P("c.docx"), [("Education", ["BS"]), ("Summary of Experience", []), ("EDUCATION:", ["MS"])]))
check("a heading that is not there, one with nothing under it, and one used twice", c == {"edu": ("text", "BS\nMS"), "cer": ("missing", ""), "sum": ("empty", ""), "cle": ("missing", "")}, c)

d = docx.Document()                                      # 4.371.0: doubled spaces in the bold words of a line
q = d.add_paragraph(); q.add_run("Summary   of   Experience").bold = True; q.add_run(" Python for test benches")
d.save(P("gap.docx")); c = got(P("gap.docx"))[1]
check("a bold heading with doubled spaces: the words after it are whole", c["sum"] == ("text", "Python for test benches"), c)
d = docx.Document(); d.add_paragraph("B. Sample")
t = d.add_table(rows=0, cols=2)
for h, b in FULL:
    row = t.add_row().cells; row[0].text = h; row[1].text = "\n".join(b)
d.save(P("t.docx"))
check("a table with the headings down its first column", got(P("t.docx"))[1] == WANT, got(P("t.docx"))[1])
d = docx.Document()
t = d.add_table(rows=2, cols=4)
for i, (h, b) in enumerate(FULL):
    t.rows[0].cells[i].text = h; t.rows[1].cells[i].text = "\n".join(b)
d.add_paragraph("After the table"); d.save(P("across.docx"))
c = got(P("across.docx"))[1]
check("a table with the headings across its top row", {k: c[k] for k in ("edu", "cer", "sum")} == {k: WANT[k] for k in ("edu", "cer", "sum")} and c["cle"][1].startswith("Secret, active"), c)
d = docx.Document()
t = d.add_table(rows=1, cols=2)
t.rows[0].cells[0].text = "Education\nBS\nClearance\nSecret"; t.rows[0].cells[1].text = "Certifications\nPMP\nSummary of Experience\nTen years"
d.save(P("side.docx"))
check("a table used as two columns of a page", got(P("side.docx"))[1] == {"edu": ("text", "BS"), "cer": ("text", "PMP"), "sum": ("text", "Ten years"), "cle": ("text", "Secret")}, got(P("side.docx"))[1])

d = docx.Document()
p = d.add_paragraph(); p.add_run("Education: ").bold = True; p.add_run("BSEE, Example State")
p = d.add_paragraph(); p.add_run("Clearance").bold = True; p.add_run("\tInterim Secret")
p = d.add_paragraph(); p.add_run("Certifications").bold = True; p.add_run().add_break(); p.add_run("CSEP")
d.add_paragraph("Education is the reason they joined the field.")
d.save(P("run.docx"))
c = got(P("run.docx"))[1]
check("a heading with its words on the same line, after a colon, a tab or a line break; a sentence that starts with one is text",
      c["edu"] == ("text", "BSEE, Example State") and c["cle"] == ("text", "Interim Secret") and c["cer"] == ("text", "CSEP\nEducation is the reason they joined the field."), c)

d = docx.Document()
d.add_paragraph("Education", style="Heading 1")
p = d.add_paragraph("MS ")
p._p.append(parse_xml(f'<w:ins {nsdecls("w")} w:id="1" w:author="R"><w:r><w:t>Physics</w:t></w:r></w:ins>'))
p._p.append(parse_xml(f'<w:del {nsdecls("w")} w:id="2" w:author="R"><w:r><w:delText>Chemistry</w:delText></w:r></w:del>'))
d.add_paragraph("Clearance", style="Heading 1")
d.element.body.insert(len(d.element.body) - 1, parse_xml(f'<w:sdt {nsdecls("w")}><w:sdtPr><w:showingPlcHdr/></w:sdtPr><w:sdtContent><w:p><w:r><w:t>Click or tap here to enter text.</w:t></w:r></w:p></w:sdtContent></w:sdt>'))
d.add_paragraph("Certifications", style="Heading 1")
d.add_paragraph("PMP")
d.save(P("trk.docx"))
c = got(P("trk.docx"))[1]
check("tracked changes read as accepted; a box nobody filled in is nothing", c["edu"] == ("text", "MS Physics") and c["cle"] == ("empty", ""), c)

d = docx.Document()
d.add_paragraph("Summary of Experience", style="Heading 1"); d.add_paragraph("Ten years")
box = ('<w:r %s xmlns:v="urn:schemas-microsoft-com:vml"><w:pict><v:shape><v:textbox><w:txbxContent><w:p><w:r><w:t>Clearance</w:t></w:r></w:p>'
       '<w:p><w:r><w:t>Secret</w:t></w:r></w:p></w:txbxContent></v:textbox></v:shape></w:pict></w:r>') % nsdecls("w")
d.add_paragraph("Led teams").runs[0]._r.addnext(parse_xml(box)); d.add_paragraph("Then Osprey")
d.save(P("box.docx"))
c = got(P("box.docx"))[1]
check("a text box holds its own headings, and the page's text goes on after it", c["cle"] == ("text", "Secret") and c["sum"] == ("text", "Ten years\nLed teams\nThen Osprey"), c)

r, c = got(styled(P("ren.docx"), [("Education", ["BS"]), ("Professional Certifications", ["CSEP"]), ("Summary of Experience", ["Ten years"]), ("Kestrel Program", ["Lead"]), ("Clearance", ["Secret"])]))
check("a close heading is offered, never taken: its words are not put under the heading above it",
      c["cer"] == ("missing", "") and r["cells"]["cer"]["maybe"] == "Professional Certifications" and c["edu"] == ("text", "BS"), r["cells"])
check("any other heading of the file stays in the text", c["sum"] == ("text", "Ten years\nKestrel Program\nLead"), c)
c = got(P("ren.docx"), renamed={"cer": "Professional Certifications"})[1]
check("taken once he says so", c["cer"] == ("text", "CSEP"), c)
r, c = got(styled(P("no.docx"), [("Education", ["BS"]), ("Hobbies", ["Rowing"]), ("Clearance", ["Secret"])]))
check("a heading that is not close is not offered", not r["cells"]["cer"]["maybe"] and not r["cells"]["sum"]["maybe"], r["cells"])


def pdf(path, pages):
    """A plain text PDF: pages of (x, y from the top, size, font, words)."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"]
    kids = []
    for rows in pages:
        s = "\n".join(f"BT /F{2 if b else 1} {z} Tf {x} {792 - y} Td ({t}) Tj ET" for x, y, z, b, t in rows)
        objs.append(f"<< /Length {len(s)} >>\nstream\n{s}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objs)} 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, at = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        at.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    x = len(out)
    out += (f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{a:010d} 00000 n \n" for a in at) + f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF").encode()
    open(path, "wb").write(out)
    return path


page = [(72, 60, 14, True, "C. Fictional"), (72, 110, 11, True, "Education"), (72, 126, 11, False, "BSEE, Example State"),
        (72, 160, 11, True, "Clearance"), (240, 160, 11, False, "Interim Secret"), (72, 190, 11, True, "Certifications"), (72, 206, 11, False, "CSEP"),
        (72, 760, 9, False, "Page 1 of 2")]
two = [(72, 100, 11, False, "INCOSE, 2019"), (72, 130, 11, True, "Summary of Experience"), (72, 146, 11, False, "12 years"), (72, 760, 9, False, "Page 2 of 2")]
r, c = got(pdf(P("r.pdf"), [page, two]))
check("a PDF: headings alone or with their words across the page; page numbers left out; a section goes on to the next page",
      c == {"edu": ("text", "BSEE, Example State"), "cle": ("text", "Interim Secret"), "cer": ("text", "CSEP\nINCOSE, 2019"), "sum": ("text", "12 years")} and r["top"] == ["C. Fictional"], (c, r["top"]))
# 4.372.0 (D96): a line the page wrapped is one line; lines ended on purpose, and bullets, stay apart
full = "Led the ground test campaign for a made-up vehicle from planning through the final"
wrapped = [(72, 60, 14, True, "D. Example"), (72, 110, 11, True, "Summary of Experience"), (72, 126, 11, False, full + " report"),
           (72, 140, 11, False, "including its review board, then wrote the lessons for the next one."), (72, 154, 11, False, "Kestrel, 2012 to 2020"),
           (72, 168, 11, False, "Osprey, 2020 to 2024"), (72, 200, 11, True, "Certifications"), (72, 216, 11, False, "- " + full + " report"),
           (72, 230, 11, False, "- PMP, 2015"), (72, 244, 11, False, "CSEP")]
r, c = got(pdf(P("wrap.pdf"), [wrapped]))
check("a PDF's wrapped line reads as one", c["sum"][1].split("\n") == [full + " report including its review board, then wrote the lessons for the next one.", "Kestrel, 2012 to 2020", "Osprey, 2020 to 2024"], c["sum"])
check("... a bullet after a full line starts its own", c["cer"][1].split("\n") == ["- " + full + " report", "- PMP, 2015", "CSEP"], c["cer"])
plain = [(72, 60, 14, True, "F. Example"), (72, 110, 11, False, "EDUCATION"), (72, 126, 11, False, full + " report"), (72, 140, 11, False, "Certifications"), (72, 154, 11, False, "PMP, 2015")]
said = [ln.text for ln in RR.lines(pdf(P("plain.pdf"), [plain]))]
check("a plain heading right under a full line with no full stop stays a line of its own", "Certifications" in said, said)
under = [(72, 60, 14, True, "E. Example"), (72, 110, 11, False, "EDUCATION"), (72, 126, 11, False, full + " report."), (72, 140, 11, False, "Certifications"),
         (72, 154, 11, False, full + " report"), (72, 168, 11, False, "CLEARANCE:"), (72, 182, 11, False, "Secret, active")]
r, c = got(pdf(P("under.pdf"), [under]))
check("... and a heading in plain type right below a full line is still a heading", c == {"edu": ("text", full + " report."), "cer": ("text", full + " report"), "sum": ("missing", ""), "cle": ("text", "Secret, active")}, c)
for name, path, want in (("a scan", pdf(P("scan.pdf"), [[]]), "scan"), ("an old Word file", P("old.doc"), "Word 97"), ("a file that is not what its name says", P("bad.docx"), "opened")):
    if not os.path.exists(path):
        open(path, "wb").write(b"nothing")
    try:
        RR.lines(path); said = ""
    except RR.CannotRead as e:
        said = str(e)
    check(f"{name} says why it was not read", want in said, said)

# ------------------------------------------------------------------ a blank template
d = docx.Document()
d.add_paragraph("Resume", style="Title"); d.add_paragraph("[Name]"); d.add_paragraph("[Proposed role]")
for n in NAMES:
    d.add_paragraph(n, style="Heading 1"); d.add_paragraph("[Add yours here]")
d.save(P("tpl.docx"))
hs = RR.headings_in(RR.lines(P("tpl.docx")))
check("the headings of a template set up with heading styles", [h for h, sure in hs if sure] == NAMES, hs)
d = docx.Document(); t = d.add_table(rows=0, cols=2)
for n in NAMES:
    row = t.add_row().cells; row[0].text = n; row[1].text = "[Add yours here]"
d.save(P("tpl2.docx"))
hs = RR.headings_in(RR.lines(P("tpl2.docx")))
check("... with plain labels in a table's first column", [h for h, sure in hs if sure] == NAMES, hs)
hs = RR.headings_in(RR.lines(styled(P("tpl3.docx"), [(n, ["[Add yours here]"]) for n in NAMES], top=("[Name]",), style=None)))
check("... with bold lines", [h for h, sure in hs if sure] == NAMES, hs)

# ------------------------------------------------------------------ the Global list
cfg = P("config"); os.makedirs(cfg)
check("no list yet", RH.load(cfg) == [] and RH.writable(cfg))
RH.save(cfg, RH.with_ids([], NAMES)); one = RH.load(cfg)
check("kept in order, each with an id", [h["name"] for h in one] == NAMES and len({h["id"] for h in one}) == 4, one)
again = RH.with_ids(one, ["Clearance", "EDUCATION", "Awards", "awards", " "])
check("the same heading keeps its id when a template is picked again; no heading twice, none empty",
      [h["name"] for h in again] == ["Clearance", "EDUCATION", "Awards"] and again[0]["id"] == one[3]["id"] and again[1]["id"] == one[0]["id"], again)
check("part of the Global Standards", "resumeheads" in GS.parts(cfg) and "config/resume_headings.json" in GS.parts(cfg)["resumeheads"][1], GS.parts(cfg).keys())
open(os.path.join(cfg, RH.FILE), "w").write("{half a fi")
check("a list that can't be read is not written over", not RH.writable(cfg) and RH.load(cfg) == [] and not RH.save(cfg, one) and open(os.path.join(cfg, RH.FILE)).read() == "{half a fi")

# ------------------------------------------------------------------ what the effort keeps
ws = W.Workspace(P("data"), "Kestrel")
S = RC.Store(ws)
S.add("d1", "Resume A"); S.add("d1", "Resume A"); S.add("d2", "Resume B")
check("a resume is listed once", [f["doc"] for f in S.files] == ["d1", "d2"])
f = S.of("d1")
check("not read yet: every cell says so, and none is missing", [RC.cell(f, h)["st"] for h in HEADS] == ["unread"] * 4 and RC.counts(S.files, HEADS)["unread"] == 8)


def put(doc, path, ver="v1"):
    RC.take(S.of(doc), RR.cells(RR.lines(path), HEADS, S.of(doc)["renamed"]), HEADS, ver, "Draft 1"); S.save()


put("d1", P("a.docx")); put("d2", P("ren.docx"))
check("who it is comes from the lines above the first heading", RC.who(f) == ("A. Example", "Program Manager"), RC.who(f))
f["who"] = "Avery Example, Program Manager"
check("... unless he wrote it", RC.who(f)[0] == "Avery Example, Program Manager")
S.mark("d1", "edu", RC.OK, by="N"); S.mark("d1", "sum", RC.CHANGE, "say which programs", by="N"); S.mark("d2", "cer", RC.NOT, by="N")
n = RC.counts(S.files, HEADS)
check("counted: missing or empty, needs a change, not looked at", (n["missing"], n["change"], n["open"]) == (0, 1, 5), n)
check("in words", RC.says(n) == "None missing or empty, 1 needs a change, 5 not looked at yet.", RC.says(n))
check("OK is not offered where there is nothing to look at", not S.mark("d2", "cer", RC.OK, by="N") and RC.cell(S.of("d2"), HEADS[1])["mark"] == RC.NOT)
S = RC.Store(ws); f = S.of("d1")
check("kept with the effort", RC.cell(f, HEADS[0])["mark"] == RC.OK and RC.cell(f, HEADS[2])["note"] == "say which programs")
FULL2 = [("Education", ["B.S.,  Mechanical Engineering, 2004"]), ("Certifications", ["PMP, 2015"]), ("Summary of Experience", ["18 years on Kestrel"]), ("Clearance", ["Secret, active"])]
put("d1", styled(P("a2.docx"), FULL2), "v2"); f = S.of("d1")
check("the next version: a mark stays while the words are the same, spaces aside", RC.cell(f, HEADS[0])["mark"] == RC.OK)
check("... and is asked again when they change, saying what it was", RC.cell(f, HEADS[2])["mark"] == "" and RC.cell(f, HEADS[2])["was"] == RC.CHANGE and RC.cell(f, HEADS[2])["note"] == "say which programs", RC.cell(f, HEADS[2]))
more = HEADS[:1] + [{"id": "awa", "name": "Awards"}, {"id": "cle", "name": "Clearances"}]
check("a heading added or renamed since the file was read is not read yet, never missing", [RC.cell(f, h)["st"] for h in more] == ["text", "unread", "unread"])
S.accept("d2", "cer", "Professional Certifications"); put("d2", P("ren.docx"))
check("a renamed heading is kept for that file", RC.cell(S.of("d2"), HEADS[1])["text"] == "CSEP" and not S.of("d1")["renamed"])
S.of("d1")["error"] = ""; RC.failed(S.of("d1"), "It is open in Word.", "v3", "Draft 3"); S.save()
check("a file that can't be read now keeps what was read before", RC.cell(RC.Store(ws).of("d1"), HEADS[0])["st"] == "text" and RC.Store(ws).of("d1")["error"] == "It is open in Word.")
out = RC.export(P("list.xlsx"), S.files, HEADS)
import openpyxl
rows = [[x.value for x in r] for r in openpyxl.load_workbook(out).active.iter_rows()]
check("the Excel list: a row for each heading of each resume", rows[0] == ["Person", "File", "Version", "Heading", "What the RFP asks for", "What it says", "Decision", "Note"] and len(rows) == 9
      and rows[1][3:7] == ["Education", None, "B.S., Mechanical Engineering, 2004", "OK"] and rows[1][0] == "Avery Example, Program Manager", rows[:3])
g = RC.export(P("l3.xlsx"), [{"doc": "x", "name": "X", "who": "X", "error": "", "renamed": {}, "marks": {}, "read": dict(S.of("d1")["read"], cells={h["id"]: {"st": s, "text": x, "maybe": "", "under": ""} for h, s, x in zip(HEADS, (RR.TEXT, RR.MISSING, RR.EMPTY, RR.TEXT), ("a", "", "", "b"))})}], HEADS)
g = [r[6] for r in openpyxl.load_workbook(g).active.iter_rows(min_row=2, values_only=True)]
check("4.371.0: a missing or empty heading is not called not looked at yet", g == ["Not looked at yet", None, None, "Not looked at yet"], g)
S.of("d1")["read"]["cells"]["edu"]["text"] = "=HYPERLINK(1)"; RC.export(P("l2.xlsx"), S.files, HEADS)
c2 = openpyxl.load_workbook(P("l2.xlsx")).active["F2"]
check("words that start with = stay words", c2.data_type == "s" and c2.value == "=HYPERLINK(1)", (c2.data_type, c2.value))
S.take_out("d2")
check("taken out of the list", [f["doc"] for f in RC.Store(ws).files] == ["d1"])
open(ws.p(RC.FILE), "w").write("{half")
S3 = RC.Store(ws); S3.add("d9", "x")
check("a damaged file is kept beside the new one", any(n.startswith("resume_check.damaged") for n in os.listdir(ws.root)) and RC.Store(ws).files[0]["doc"] == "d9", os.listdir(ws.root))
json.dump({"format": 99, "files": []}, open(ws.p(RC.FILE), "w"))
S4 = RC.Store(ws); ok = S4.add("d9", "x")
check("a file from a newer version is not written over", not S4.saved and json.load(open(ws.p(RC.FILE)))["format"] == 99)

n = sum(checks)
print(f"RESUMES {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
