"""QP-3 (open item 269): a Quick Part edited in Word and saved back loses nothing: its styles, its list, its picture, its
own header, what Word knows about it (the description, how it goes in) and its place in the menus are as they were, only
the words changed. A file saved with nothing changed is not a new version. Fictional files."""
import base64, os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import partedit as PE, partstyles as PS, partvariant as PV, prodquickparts as QP, templatelib as TL
from _qpfixture import W, part
from _partsfixture import put, st, t
from prodengine.engine.pkg import NS, Package

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
tmp = tempfile.mkdtemp(); cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
src = os.path.join(tmp, "Parts.docx")
NUM = (f'<w:numbering xmlns:w="{W}"><w:abstractNum w:abstractNumId="7"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/>'
       '<w:lvlText w:val="(%1)"/></w:lvl></w:abstractNum><w:num w:numId="5"><w:abstractNumId w:val="7"/></w:num></w:numbering>')
BODY = (f'<w:p><w:pPr><w:pStyle w:val="Note9"/></w:pPr>{t("Read thsi first")}</w:p>'
        f'<w:p><w:pPr><w:pStyle w:val="Note9"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="5"/></w:numPr></w:pPr>{t("First step")}</w:p>'
        '<w:p><w:r><w:drawing><a:blip xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" r:embed="rIdPic"/></w:drawing></w:r></w:p>'
        '<w:p><w:pPr><w:sectPr><w:headerReference w:type="default" r:id="rIdHd"/><w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/></w:sectPr></w:pPr></w:p><w:p/>')
x = part("Safety note", "Callouts", "docParts", "@@", "C1111111-1111-1111-1111-111111111111").replace(
    "<w:behaviors>", '<w:types><w:type w:val="bbPlcHdr"/></w:types><w:behaviors>').replace(
    '<w:guid', '<w:description w:val="For any page"/><w:guid')
x = re.sub(r"<w:docPartBody>.*?</w:docPartBody>", lambda _m: f"<w:docPartBody>{BODY}</w:docPartBody>", x, flags=re.S)
put(src, [x, part("Other part", "Callouts", "docParts", "Not in the file", "C2222222-2222-2222-2222-222222222222")],
    [st("Note9", "Safety Note", '<w:rPr><w:b/></w:rPr>')], numbering=NUM)
zin = zipfile.ZipFile(src); items = {i.filename: zin.read(i.filename) for i in zin.infolist()}; zin.close()
rels = items.get("word/glossary/_rels/document.xml.rels", f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>'.encode()).decode()
items["word/glossary/_rels/document.xml.rels"] = rels.replace("</Relationships>", f'<Relationship Id="rIdPic" Type="{R}/image" Target="../media/pic.png"/>'
                                                              f'<Relationship Id="rIdHd" Type="{R}/header" Target="header9.xml"/></Relationships>').encode()
items["word/media/pic.png"] = PNG
items["word/glossary/header9.xml"] = f'<w:hdr xmlns:w="{W}"><w:p><w:pPr><w:pStyle w:val="Note9"/></w:pPr>{t("Kestrel header")}</w:p></w:hdr>'.encode()
ct = items["[Content_Types].xml"].decode()
if 'Extension="png"' not in ct:
    ct = ct.replace("</Types>", '<Default Extension="png" ContentType="image/png"/></Types>')
items["[Content_Types].xml"] = ct.replace("</Types>", '<Override PartName="/word/glossary/header9.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/></Types>').encode()
with zipfile.ZipFile(src, "w") as z:
    for n, b in items.items():
        z.writestr(n, b)

lib = TL.Library(cfg)
k = lib.keep_file(src, "Parts.docx")
it = lib.add("quickpart", "Safety note", {"entry": "Safety note", "category": "Callouts", "gallery": "docParts", "source": k, "source_sha": k}, source="Parts.docx")[0]
lib.rename(it["id"], "Kestrel Safety Note"); lib.set_menu(it["id"], "05 Callouts")
it = lib.get(it["id"])

out = PV.export(lib, it, os.path.join(tmp, "open"))
check("the file to edit goes by the name on the row", os.path.basename(out) == "Kestrel Safety Note.docx", out)
with zipfile.ZipFile(out) as z:
    names = z.namelist(); doc = z.read("word/document.xml").decode(); rl = z.read("word/_rels/document.xml.rels").decode(); cts = z.read("[Content_Types].xml").decode()
    check("it holds the part and only the part", "Read thsi first" in doc and "Not in the file" not in doc and "glossary" not in " ".join(names), names)
    check("its list, its styles, its picture and its header came along", b"lowerLetter" in z.read("word/numbering.xml") and b"Safety Note" in z.read("word/styles.xml")
          and any(z.read(n) == PNG for n in names if "media" in n) and any(b"Kestrel header" in z.read(n) for n in names if "header" in n), names)
    targets = {m.group(1): m.group(2) for m in re.finditer(r'Id="([^"]+)"[^>]*Target="([^"]+)"', rl)}
    check("every link inside it points at a part it holds", targets and all(("word/" + v) in names for v in targets.values()), targets)
    check("every part has its kind", all(f'"/{n}"' in cts or n.endswith((".rels", ".png")) for n in names if n != "[Content_Types].xml"), cts)
check("nothing changed in Word: not a new version", PV.bring_back(lib, it, out) == (it, "same"))


# 4.379.0 (D6): the part names a style only the file's own text has; the file to edit holds it, and what it is based on
src6 = os.path.join(tmp, "Loose.docx")
put(src6, [part("Loose", "Callouts", "docParts", "@@", "C3333333-3333-3333-3333-333333333333").replace("@@", "x")], [st("Note9", "Safety Note")])
with zipfile.ZipFile(src6) as z:
    items6 = {n: z.read(n) for n in z.namelist()}
MAIN_ST = (f'<w:styles xmlns:w="{W}"><w:style w:type="paragraph" w:styleId="Base7"><w:name w:val="Callout Base"/></w:style>'
           '<w:style w:type="paragraph" w:styleId="Only7"><w:name w:val="Callout Only Here"/><w:basedOn w:val="Base7"/></w:style>'
           '<w:style w:type="paragraph" w:styleId="Spare7"><w:name w:val="Not Used"/></w:style></w:styles>')
items6["word/styles.xml"] = MAIN_ST.encode()
gd = items6["word/glossary/document.xml"].decode()
items6["word/glossary/document.xml"] = re.sub(r"<w:docPartBody>.*?</w:docPartBody>", lambda _m: '<w:docPartBody><w:p><w:pPr><w:pStyle w:val="Only7"/></w:pPr>'
                                              + t("A callout") + "</w:p></w:docPartBody>", gd, flags=re.S).encode()
with zipfile.ZipFile(src6, "w") as z:
    for n, b in items6.items():
        z.writestr(n, b)
import partvariant as PVR
got6 = PVR.load(src6, "Loose")
out6 = PE.out(got6, os.path.join(tmp, "edit6", "Loose.docx"))
st6 = zipfile.ZipFile(out6).read("word/styles.xml").decode()
check("D6: a style only the file's own text has comes along, with what it is based on", "Callout Only Here" in st6 and "Callout Base" in st6 and "Safety Note" in st6, st6)
check("D6: ... and no other", "Not Used" not in st6)


def saved_in_word(path, to, change):
    """As Word saves it: the parts renamed its way, the last section's properties, the words changed."""
    with zipfile.ZipFile(path) as z, zipfile.ZipFile(to, "w", zipfile.ZIP_DEFLATED) as o:
        for n in z.namelist():
            b = z.read(n)
            if n == "word/document.xml":
                b = change(b.decode()).encode()
            o.writestr(n, b)
    return to


done = saved_in_word(out, os.path.join(tmp, "done.docx"), lambda d: d.replace("thsi", "this"))
new, state = PV.bring_back(lib, it, done, label="typo")
path, name = PV.source_of(lib, new)
check("saved back: a new version of the same part", state == "version" and new["family"] == it["family"] and new["label"] == "typo")
check("its first words are the new ones", new["summary"].startswith("Read this first"), new.get("summary"))
check("with its name and place in Word's menus", lib.base_of(new) == "Kestrel Safety Note" and lib.menu_of(new) == ("05 Callouts", "docParts"))
e = QP.read(path)
check("the file kept holds the one part", [(p["name"], p["category"], p["description"]) for p in e] == [("Safety note", "Callouts", "For any page")], e)
body = PV.body(PV.load(path, name)[4])
words = "".join(x.text or "" for x in body.iter(f"{{{W}}}t"))
check("only the words changed", "Read this first" in words and "First step" in words)
check("its styles are still known by name", PS.of_item(lib, new) == PS.of_item(lib, it) == ["Safety Note"], PS.of_item(lib, new))
pkg = Package(path)
check("its list is still a list, (a)", b"lowerLetter" in zipfile.ZipFile(path).read("word/glossary/numbering.xml") and body.find(".//w:numPr", NS) is not None)
with zipfile.ZipFile(path) as z:
    n = z.namelist(); rl = z.read("word/glossary/_rels/document.xml.rels").decode()
    check("its picture and header are still there", any(z.read(x) == PNG for x in n if "media" in x) and any(b"Kestrel header" in z.read(x) for x in n if "header" in x), n)
check("the fixed part goes into a template whole", bool(QP.read(path)) and body.find(".//w:headerReference", NS) is not None)
empty = saved_in_word(out, os.path.join(tmp, "empty.docx"), lambda d: re.sub(r"<w:body>.*</w:body>", "<w:body><w:p/></w:body>", d, flags=re.S))
check("a file with nothing in it is not saved back", PV.bring_back(lib, it, empty) == (None, "empty"))
bad = os.path.join(tmp, "bad.docx"); open(bad, "w").write("x")
check("a file that is not a Word file is said so", PV.bring_back(lib, it, bad) == (None, "missing"))
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
