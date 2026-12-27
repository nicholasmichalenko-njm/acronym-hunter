"""4.358.0 (ID-2): a picture in a draft that is older than the approved one is named, and swapped in the Word copy
(oldpics.py; W19 of the workflow study); a version's number is the one in its file's name (grnum.py). Pictures drawn here."""
import hashlib, io, os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from PIL import Image, ImageDraw
import acrfix as F, draftlost as DL, grmodel as G, grnum, grstore, oldpics as OP, putback as PB
from incoming43580 import D1, draft, remarks

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()


def png(im):
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def figure(boxes, size=(1200, 700)):
    im = Image.new("RGB", size, "white"); d = ImageDraw.Draw(im)
    for i, (word, color) in enumerate(boxes):
        x, y = 60 + (i % 4) * 285, 80 + (i // 4) * 300
        d.rectangle((x, y, x + 220, y + 170), fill=color, outline="black", width=4)
        d.text((x + 16, y + 60), word, fill="black", font_size=34)
        if i % 4 < 3:
            d.line((x + 220, y + 85, x + 285, y + 85), fill="black", width=4)
    return im


def shrunk(data, k=.5, q=75):
    """As Word keeps a picture after Compress Pictures: smaller, a JPEG."""
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "JPEG", quality=q); return b.getvalue()


B = [("Antenna", "#dbe9ff"), ("Receiver", "#ffe9cc"), ("Console", "#d8f5d8"), ("Log", "#eeeeee"), ("Crew", "#dbe9ff"), ("Power", "#ffe9cc")]
V1 = png(figure(B)); V2 = png(figure(B[:2] + [("Display", "#d8f5d8")] + B[3:]))
V3 = png(figure(B[:2] + [("Display", "#ffc9c9")] + B[3:]))
OTHER = png(figure([("Site", "#dbe9ff"), ("Road", "#ffe9cc"), ("Gate", "#d8f5d8"), ("Fence", "#eeeeee")]))
store = grstore.Store(os.path.join(tmp, "graphics_review")); eid = store.new_effort("Kestrel"); store.set_current(eid)
st = store.load(eid); G.add_person(st, "Dana", "Designer"); G.add_person(st, "Lee", "Author")


def add(data, name, pid=None):
    t = store.take_bytes(eid, data)
    a = (name, t["file"], t["w"], t["h"], "Dana")
    return G.add_version(st, pid, *a) if pid else G.add_picture(st, *a)


def approve(pid, n, how=G.APPROVED_AS_IS):
    G.version(st, pid, n)["decisions"]["Lee"] = how


flow = add(V1, "Kestrel flow v1.png"); add(V2, "Kestrel flow v2.png", flow); add(V3, "Kestrel flow v3.png", flow)
approve(flow, 3)
site = add(OTHER, "Site.png")                                # never decided
store.save(eid, st)
folder = store.home

PIC = ('<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
       '<wp:extent cx="%d" cy="%d"/><wp:docPr id="%d" name="Picture %d" descr="The flow of a pass"/><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
       '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
       '<pic:nvPicPr><pic:cNvPr id="0" name="x"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rIdP%d"/>%s<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
       '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
       '</wp:inline></w:drawing></w:r></w:p>')
CX = 5486400


def with_pictures(name, datas, crop="", cy=3200400):
    lines = list(D1)
    for k, _d in enumerate(datas, 1):
        lines += [PIC % (CX, cy, k, k, k, crop, CX, cy), f"Figure 3-{k}. A made-up figure"]
    p = draft(os.path.join(tmp, name), lines)
    with zipfile.ZipFile(p) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    rels = ""
    for k, d in enumerate(datas, 1):
        ext = "jpg" if d[:2] == b"\xff\xd8" else "png"
        parts[f"word/media/image{k}.{ext}"] = d
        rels += (f'<Relationship Id="rIdP{k}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image{k}.{ext}"/>')
    parts["word/_rels/document.xml.rels"] = parts["word/_rels/document.xml.rels"].replace(b"</Relationships>", rels.encode() + b"</Relationships>")
    ct = parts["[Content_Types].xml"]
    parts["[Content_Types].xml"] = ct.replace(b"</Types>", b'<Default Extension="png" ContentType="image/png"/><Default Extension="jpg" ContentType="image/jpeg"/></Types>')
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in parts.items():
            z.writestr(n, d)
    return p


def found(p):
    return [(q["name"], q["is"], q["approved"]) for q in OP.old(p, folder)]


p2 = with_pictures("two.docx", [V2])
check("W19: the picture is version 2 and version 3 is approved", found(p2) == [("Figure 3-1", "2", "3")], found(p2))
check("the approved one is not said", found(with_pictures("three.docx", [V3])) == [])
for k, q in ((1, 90), (.5, 75), (.35, 60)):
    f = with_pictures("small.docx", [shrunk(V2, k, q), shrunk(V3, k, q), shrunk(V1, k, q)])
    check(f"... also when Word made it smaller ({k}, quality {q})", found(f) == [("Figure 3-1", "2", "3"), ("Figure 3-3", "1", "3")], found(f))
check("a picture never reviewed is not mentioned", found(with_pictures("o.docx", [OTHER, png(figure(B, (900, 900)))])) == [])
near = png(figure(B[:2] + [("Screens", "#d8f5d8")] + B[3:]))
check("a picture that is none of the versions is not mentioned", found(with_pictures("n.docx", [near])) == [], found(with_pictures("n.docx", [near])))
check("no review: nothing, and none is made", OP.old(p2, os.path.join(tmp, "none")) == [] and not os.path.exists(os.path.join(tmp, "none")))

approve(flow, 3, G.NOT_APPROVED); approve(flow, 2, G.WITH_CHANGES); store.save(eid, st)
check("the newest approved version counts, not the newest", found(p2) == [] and found(with_pictures("one.docx", [V1])) == [("Figure 3-1", "1", "2")])
approve(flow, 3); store.save(eid, st)

# ------------------------------------------------------------------ the copy
sha = hashlib.sha256(open(p2, "rb").read()).hexdigest()
out = os.path.join(tmp, "copy.docx")
did = PB.write(p2, out, [DL.read(p2)], [], ["Draft 3"], OP.old(p2, folder))
with zipfile.ZipFile(out) as z:
    xml, names = z.read("word/document.xml").decode(), z.namelist()
    rels = z.read("word/_rels/document.xml.rels").decode()
    new = re.search(r"<w:ins [^>]*>.*?r:embed=\"([^\"]+)\"", xml, re.S).group(1)
    part = "word/" + re.search(r'<Relationship [^>]*Id="%s"[^>]*>' % new, rels).group(0).split('Target="')[1].split('"')[0]
    check("the copy has the approved picture, inserted", z.read(part) == V3 and did["pictures"] == 1, did)
check("... the old one is a tracked deletion", re.search(r"<w:del [^>]*>\s*<w:r>.{0,40}<w:drawing>", xml, re.S) is not None)
check("... at the same width and height, with its alt text", xml.count(f'cx="{CX}" cy="3200400"') == 4 and xml.count("The flow of a pass") == 2, xml.count(f'cx="{CX}" cy="3200400"'))
ids = re.findall(r'<wp:docPr id="(\d+)"', xml)
check("... each drawing has its own number", len(ids) == len(set(ids)) == 2, ids)
r = remarks(out)
check("... and a comment that says which is which", len(r) == 1 and "version 2" in r[0][1] and "Version 3 is approved" in r[0][1] and "height" not in r[0][1], r)
check("the draft is as it was", hashlib.sha256(open(p2, "rb").read()).hexdigest() == sha)
check("the copy checked again: its picture is the approved one", OP.old(out, folder) == [])

tall = png(figure(B, (1200, 1000)))
add(tall, "Kestrel flow v5.png", flow); approve(flow, 4); store.save(eid, st)
check("a version is called by the number in its file's name", found(p2) == [("Figure 3-1", "2", "5")], found(p2))
c = with_pictures("crop.docx", [V2], '<a:srcRect l="10000" r="10000"/>')
for f, was in ((p2, 3200400 * (1000 / 1200) / (700 / 1200)), (c, CX * 1000 / 1200)):
    PB.write(f, out, [DL.read(f)], [], ["Draft 3"], OP.old(f, folder))
    xml = zipfile.ZipFile(out).read("word/document.xml").decode()
    ins = re.search(r"<w:ins .*?</w:ins>", xml, re.S).group(0)
    got = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"', ins)
    check("another shape: the width stays, the height follows, no crop, and the comment says so", int(got.group(1)) == CX and abs(int(got.group(2)) - was) < 2000
          and "srcRect" not in ins and "height" in remarks(out)[0][1], (got.groups(), was))

svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>'
add(svg, "Kestrel flow v6.svg", flow); approve(flow, 5); store.save(eid, st)
did = PB.write(p2, out, [DL.read(p2)], [], ["Draft 3"], OP.old(p2, folder))
check("an approved picture Word cannot take is named in the comment, not swapped", did["pictures"] == 0 and "by hand" in remarks(out)[0][1] and "<w:ins " not in zipfile.ZipFile(out).read("word/document.xml").decode())

# ------------------------------------------------------------------ the number of a version
def nums(*names):
    return [grnum.no({"versions": [{"n": i + 1, "name": n} for i, n in enumerate(names)]}, i + 1) for i in range(len(names))]


for names, want in ((("a.png", "b.png"), [1, 2]), (("Fig v3.png", "Fig_V4.png"), [3, 4]), (("flow ver 2.png", "flow version-5.png"), [2, 5]),
                    (("flow rev3.png", "flow final.png"), [3, 4]), (("flow v3.png", "flow v3 (1).png"), [3, 4]), (("flow v3.png", "flow v2.png"), [3, 4]),
                    (("nav12.png", "x v3.2.png", "level4.png"), [1, 2, 3]), (("Kestrel_Figure_1_v2",), [2]), (("v7 flow.png",), [7])):
    check(f"numbers of {names}", nums(*names) == want, nums(*names))

print(f"OLD PICTURES {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
