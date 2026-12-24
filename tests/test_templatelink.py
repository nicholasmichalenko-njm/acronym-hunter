"""QP-2 a document made from a template carries the link to it: Word's attached template, the template's name, both still
there after the setup's comments and section designs are written; a second link takes the place of the first; settings
stay in the order Word asks for; a path with spaces, a share and other letters reads back as it was; a Word document is
never attached as a template."""
import os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.setdefault("SK_DATA_DIR", tempfile.mkdtemp())
import prodrules as PRL, prodtemplate as PT, templatelink as TL
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


for p in ("C:\\Efforts\\Kestrel Bid\\Templates\\Kestrel v1.dotx", "\\\\share\\Kestrel 100%\\a#b.dotx", "D:\\Vol\u00e9\\t.dotx"):
    check(f"a path reads back as it was ({p[:12]})", TL.path_of(TL.target(p)) == p and " " not in TL.target(p) and "#" not in TL.target(p), TL.target(p))
check("Word's own form of the address", TL.target("C:\\A B\\t.dotx") == "file:///C:\\A%20B\\t.dotx", TL.target("C:\\A B\\t.dotx"))

d = tempfile.mkdtemp()
std = PRL.for_effort(tempfile.mkdtemp())
std["_template_name"], std["_template_version"] = "Kestrel Volume I", 1
tpl = PT.make(dict(std), os.path.join(d, "Kestrel Bid", "Templates")).copy
import workbooksetup as WS, setuptemplate as ST
doc = os.path.join(d, "doc.docx")
with zipfile.ZipFile(tpl) as z, zipfile.ZipFile(doc, "w") as o:
    for i in z.infolist():
        o.writestr(i, z.read(i.filename).replace(ST.TEMPLATE_CT.encode(), ST.DOCUMENT_CT.encode()))
check("no link yet", TL.linked(doc) == "")
before = {n: zipfile.ZipFile(doc).read(n) for n in zipfile.ZipFile(doc).namelist()}
check("linked", TL.link(doc, tpl) and TL.linked(doc) == os.path.abspath(tpl), TL.linked(doc))
check("the template's name is in the file", TL.name_in(doc) == "Kestrel Volume I" == TL.name_of(tpl), TL.name_in(doc))
z = zipfile.ZipFile(doc)
s = z.read("word/settings.xml").decode()
rid = re.search(r'<w:attachedTemplate[^>]*r:id="([^"]+)"', s)
rels = z.read("word/_rels/settings.xml.rels").decode()
check("the settings point at the relationship, which is outside the file", rid and f'Id="{rid.group(1)}"' in rels and 'TargetMode="External"' in rels, rels)
check("it comes before the tab stops, as Word's order asks", s.index("attachedTemplate") < s.index("defaultTabStop"))
check("styles are not updated on opening (a document keeps its own)", "linkStyles" not in s)
check("nothing else in the file changed", all(z.read(n) == b for n, b in before.items() if n not in ("word/settings.xml", "docProps/custom.xml")))
check("no part is in the file twice", len(z.namelist()) == len(set(z.namelist())))
z.close()
two = os.path.join(d, "Other template.dotx")
import shutil
shutil.copyfile(tpl, two)
TL.link(doc, two)
z = zipfile.ZipFile(doc)
check("a second link takes the first one's place", TL.linked(doc) == two and z.read("word/settings.xml").count(b"attachedTemplate") == 1
      and z.read("word/_rels/settings.xml.rels").count(b"<Relationship ") == 1)
z.close()
w = os.path.join(d, "old.docx"); shutil.copyfile(doc, w)
keep = open(doc, "rb").read()
check("a Word document is not attached as a template, and nothing is written", TL.link(doc, w) is False and open(doc, "rb").read() == keep)
check("a template that is not there is not attached", TL.link(doc, os.path.join(d, "gone.dotx")) is False and open(doc, "rb").read() == keep)

# the template's own name, when it was made elsewhere and holds none: its file name
bare = os.path.join(d, "House Look.dotx")
with zipfile.ZipFile(tpl) as z, zipfile.ZipFile(bare, "w") as o:
    for i in z.infolist():
        if i.filename != "docProps/custom.xml":
            b = z.read(i.filename)
            if i.filename == "[Content_Types].xml":
                b = re.sub(rb'<Override PartName="/docProps/custom.xml"[^>]*/>', b"", b)
            if i.filename == "_rels/.rels":
                b = re.sub(rb'<Relationship [^>]*custom-properties"[^>]*/>', b"", b)
            o.writestr(i, b)
check("a template made elsewhere goes by its file name", TL.name_of(bare) == "House Look", TL.name_of(bare))
TL.link(doc, bare)
check("and the document says that name, not the old one", TL.name_in(doc) == "House Look" and TL.linked(doc) == bare, TL.name_in(doc))

# ---------------------------------------------------------------- Word calls a file damaged when two properties share a number
nums = os.path.join(d, "numbers.docx")
with open(doc, "rb") as f:
    data = PT.with_properties(f.read(), {"StationkeeperMatrix": "Kestrel", "StationkeeperSetupPart": "Volume I"})
with open(nums, "wb") as f:
    f.write(data)
TL.link(nums, tpl)
with zipfile.ZipFile(nums) as z:
    cx = z.read("docProps/custom.xml").decode()
pids, held = [int(n) for n in re.findall(r'pid="(\d+)"', cx)], re.findall(r' name="([^"]+)"', cx)
check("every property has a number of its own", len(pids) == len(held) == len(set(pids)) and min(pids) >= 2, cx)
check("the setup's own properties are kept, each once", len(held) == len(set(held)) and {"StationkeeperMatrix", "StationkeeperSetupPart", TL.NAME} <= set(held), held)
# ---------------------------------------------------------------- a copy beside the document, for an author on another PC
far = os.path.join(d, "Templates"); os.makedirs(far)
from_ = os.path.join(far, "Kestrel far.dotx"); shutil.copyfile(tpl, from_)
got = TL.beside(doc, from_)
check("the template is kept beside the document too, whole", got == os.path.join(os.path.dirname(doc), "Kestrel far.dotx") and open(got, "rb").read() == open(from_, "rb").read(), got)
check("one already there is used as it is", TL.beside(doc, from_) == got and TL.beside(doc, got) == got)
with open(got, "wb") as f:
    f.write(b"someone's own file")
check("another file of that name is never written over", TL.beside(doc, from_) == "" and open(got, "rb").read() == b"someone's own file")
os.remove(got)
check("a Word document used as the template is not copied", TL.beside(os.path.join(far, "x.docx"), w) == "" and os.listdir(far) == ["Kestrel far.dotx"])
check("a template that is not there leaves nothing", TL.beside(doc, os.path.join(far, "gone.dotx")) == "" and not [f for f in os.listdir(d) if f.endswith(".part")])
# ---------------------------------------------------------------- the setups the app makes
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
