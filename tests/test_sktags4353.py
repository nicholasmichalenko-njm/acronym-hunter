"""4.353.0, HT-1 (open item 274): Stationkeeper's own hidden tags come out of the copy that goes out, and Leftovers lists them
in a file that was not stripped. The bookmarks Word keeps for the contents and the cross-references stay. Fictional files."""
import hashlib, os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
import leftovers as LO, setupstrip as SS, templatelink as TK
from pefix.fixtures_doc import Builder
from prodtemplate import with_properties

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
PART, PART2, ROLES = "_SKP_0a1b2c3d_4e5f6071", "_SKP_0a1b2c3d_4e5f6071_2", "_SKA3FC01B77A2"


def parts(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def marks(path):
    """{part: (names of the bookmarks that start, ids that start, ids that end)}"""
    out = {}
    for n, b in parts(path).items():
        if n.startswith("word/") and n.endswith(".xml") and b"bookmark" in b:
            s = b.decode("utf-8")
            out[n] = (re.findall(r'<w:bookmarkStart[^>]*w:name="([^"]*)"', s), sorted(re.findall(r'<w:bookmarkStart[^>]*w:id="(\d+)"', s)),
                      sorted(re.findall(r'<w:bookmarkEnd[^>]*w:id="(\d+)"', s)))
    return out


def volume(path):
    b = Builder()
    h = b.p("Approach", "Heading 1"); b.bm_end(h, b.bm_start(h, "_Toc100000001"))
    c = b.p(); b.caption(c, "Table", "1", 1, "Crew hours", bookmark="_Ref300000001")
    x = b.p("Item"); b.bm_end(x, b.bm_start(x, PART))
    x = b.p("Hours"); b.bm_end(x, b.bm_start(x, ROLES))
    b.field(b.p("See "), "REF _Ref300000001 \\h", "Table 1-1")
    b.doc.sections[0].footer.is_linked_to_previous = False
    f = b.doc.sections[0].footer.paragraphs[0]; f.add_run("Kestrel"); b.bm_end(f, b.bm_start(f, PART2))
    b.doc.save(path)
    data = with_properties(open(path, "rb").read(), {TK.NAME: "Kestrel Volume", TK.VERSION: "3", "Program Office": "Kestrel"})
    open(path, "wb").write(data)
    return path


src = volume(os.path.join(tmp, "Volume I.docx"))
was = hashlib.sha256(open(src, "rb").read()).hexdigest()

# ---- a file not stripped: Leftovers says so
got = LO.check(src)
said = [i["text"] for i in got["items"] if i["kind"] == LO.PROPS]
check("the template's name in the file is listed", sum(t.startswith("SK Template") for t in said) == 2, said)
check("the Quick Part tags are one line, counted, headers and footers too", sum("Quick Part" in t and "2 hidden tags" in t for t in said) == 1, said)
check("so are the tables' own", sum("table" in t and "1 hidden tag " in t for t in said) == 1, said)
check("Word's own bookmarks and the person's own property are not", not any("_Ref" in t or "_Toc" in t or "Program Office" in t for t in said) and len(said) == 4, said)

# ---- stripped
r = SS.strip(src)
m = marks(r["out"])
names = [n for v in m.values() for n in v[0]]
check("no tag of ours is left in any part", not any(n.startswith("_SK") for n in names) and r["tags"] == 3, (names, r))
check("the contents and the references keep theirs", "_Toc100000001" in names and "_Ref300000001" in names, names)
check("every bookmark that starts still ends", all(v[1] == v[2] for v in m.values()), m)
p = parts(r["out"])
cust = p["docProps/custom.xml"].decode("utf-8")
check("the template's name is out of the file, a person's own property stays", "SK Template" not in cust and "Program Office" in cust, cust)
check("the words are all there", all(w in p["word/document.xml"].decode("utf-8") for w in ("Approach", "Crew hours", "Item", "Hours", "REF _Ref300000001")))
check("Leftovers finds nothing of ours in it", LO.check(r["out"])["counts"][LO.PROPS] == 0, LO.check(r["out"])["items"])
check("the volume itself is unchanged", hashlib.sha256(open(src, "rb").read()).hexdigest() == was)

# ---- Word lets two bookmarks share an id: only ours goes
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
twice = os.path.join(tmp, "Volume II.docx")
with zipfile.ZipFile(twice, "w") as z:
    z.writestr("word/document.xml", f'<w:document {W}><w:body><w:p><w:bookmarkStart w:id="5" w:name="{PART}"/><w:r><w:t>One</w:t></w:r><w:bookmarkEnd w:id="5"/></w:p>'
               f'<w:p><w:bookmarkStart w:id="5" w:name="_Toc7"/><w:r><w:t>Two</w:t></w:r><w:bookmarkEnd w:id="5"/></w:p></w:body></w:document>')
r2 = SS.strip(twice)
x = parts(r2["out"])["word/document.xml"].decode("utf-8")
check("a bookmark with the same id as ours keeps its start and its end", "_SKP_" not in x and x.count("bookmarkEnd") == 1
      and x.index("One") < x.index("_Toc7") < x.index("Two") < x.index("bookmarkEnd"), x)
plain = os.path.join(tmp, "Plain.docx"); b = Builder(); b.p("Approach", "Heading 1"); b.doc.save(plain)
check("a file with no tag has nothing listed and nothing taken out", LO.check(plain)["counts"][LO.PROPS] == 0 and SS.strip(plain)["tags"] == 0)

hurt = os.path.join(tmp, "Hurt.docx")
with zipfile.ZipFile(hurt, "w") as z:
    z.writestr("word/header1.xml", "<w:hdr _SKP_ ")
    z.writestr("word/document.xml", f'<w:document {W}><w:body><w:p><w:bookmarkStart w:id="1" w:name="{PART}"/><w:bookmarkEnd w:id="1"/></w:p></w:body></w:document>')
import sktags
check("a damaged part does not stop the others being read", sktags.found(hurt) == {PART: 1}, sktags.found(hurt))

n = sum(checks)
print(f"SK TAGS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
