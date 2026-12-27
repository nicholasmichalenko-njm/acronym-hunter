"""4.354.1 (error E27): the copy Strip Setup makes for delivery keeps none of the names in the file's own details: who made
it (the app wrote "Stationkeeper"), who saved it last, the title, the company, the manager, the template. A title or a
company the pages themselves show (a DOCPROPERTY field, a cover's content control) stays, so nothing goes blank when Word
updates its fields. The volume read is never changed. Fictional content."""
import io, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = tempfile.mkdtemp()
import docx
import setupstrip as SS, submithold as SH

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
APP = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/'
       '2006/extended-properties"><Template>Kestrel_Volumes_v3.dotx</Template><Pages>4</Pages><Application>Microsoft Office Word</Application>'
       '<Manager>Robin Vale</Manager><Company>Kestrel Works</Company></Properties>')


def volume(name, change=None):
    d = docx.Document()
    d.add_paragraph("Our approach keeps the ground station on the air.")
    p = d.core_properties
    p.author, p.last_modified_by, p.title, p.subject, p.keywords, p.comments = "Stationkeeper", "Robin Vale", "Kestrel Volumes", "Set 3", "draft", "for Robin"
    b = io.BytesIO(); d.save(b)
    out = os.path.join(tmp, name)
    with zipfile.ZipFile(b) as z, zipfile.ZipFile(out, "w") as o:
        for i in z.infolist():
            data = z.read(i.filename)
            if i.filename == "docProps/app.xml":
                data = APP.encode()
            if change and i.filename == "word/document.xml":
                data = data.replace(b"<w:sectPr", change.encode() + b"<w:sectPr", 1)
            o.writestr(i, data)
    return out


def part(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode("utf-8")


vol = volume("Volume I.docx")
with open(vol, "rb") as f:
    before = f.read()
res = SS.strip(vol)
p = docx.Document(res["out"]).core_properties
check("the author and who saved it last are gone", (p.author, p.last_modified_by) == ("", ""), (p.author, p.last_modified_by))
check("so are the title, the subject, the keywords and the comments", (p.title, p.subject, p.keywords, p.comments) == ("", "", "", ""),
      (p.title, p.subject, p.keywords, p.comments))
check("the company, the manager and the template are gone; Submission Check finds nothing in it", SH.docx_props(res["out"]) == {}, SH.docx_props(res["out"]))
check("Word's page count stays", "<Pages>4</Pages>" in part(res["out"], "docProps/app.xml"))
check("the result says how many were taken out", res.get("details") == 9, res.get("details"))
with open(vol, "rb") as f:
    check("the volume read is not changed", f.read() == before)

FIELD = ('<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> DOCPROP</w:instrText></w:r><w:r>'
         '<w:instrText xml:space="preserve">ERTY "Title" </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Kestrel Volumes'
         '</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
BOUND = ('<w:sdt><w:sdtPr><w:dataBinding w:xpath="/ns0:Properties[1]/ns0:Company[1]" w:storeItemID="{6668398D-A668-4E3E-A5EB-62B293D839F1}"/>'
         '</w:sdtPr><w:sdtContent><w:p><w:r><w:t>Kestrel Works</w:t></w:r></w:p></w:sdtContent></w:sdt>')
shown = SS.strip(volume("Volume II.docx", FIELD + BOUND))["out"]
p = docx.Document(shown).core_properties
check("a title and a company the pages show stay, so a page never goes blank", p.title == "Kestrel Volumes" and SH.docx_props(shown) == {"Company": "Kestrel Works"},
      (p.title, SH.docx_props(shown)))
check("... the rest is gone there too", (p.author, p.last_modified_by, p.subject) == ("", "", ""), (p.author, p.last_modified_by, p.subject))

# 4.356.0 (open item D51): a Word file remembers the folder and name of its template
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/attachedTemplate" '
        'Target="file:///C:\\Users\\rvale\\Kestrel\\Kestrel_Volumes_v3.dotx" TargetMode="External"/></Relationships>')
tied = os.path.join(tmp, "Volume III.docx")
with zipfile.ZipFile(volume("Volume III start.docx")) as z, zipfile.ZipFile(tied, "w") as o:
    for i in z.infolist():
        data = z.read(i.filename)
        if i.filename == "word/settings.xml":
            k = data.index(b"<w:zoom")
            data = data[:k] + b'<w:attachedTemplate xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rId1"/>' + data[k:]
        o.writestr(i, data)
    o.writestr("word/_rels/settings.xml.rels", RELS)
got = SS.strip(tied)
with zipfile.ZipFile(got["out"]) as z:
    everything = b"".join(z.read(n) for n in z.namelist())
    names = z.namelist()
check("the folder and the name of the attached template are gone from the copy", b"rvale" not in everything and b"Kestrel_Volumes_v3" not in everything)
check("... and nothing in it still points to the template", b"attachedTemplate" not in everything, names)
check("... the copy still opens", docx.Document(got["out"]).paragraphs[0].text.startswith("Our approach"))
check("... and it counts as a detail taken out", got["details"] == res["details"] + 1, got["details"])

print(f"{sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
