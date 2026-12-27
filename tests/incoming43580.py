"""What the 4.358.0 tests share: Word drafts written from short lines. Fictional (Kestrel)."""
import io, os, zipfile

from PIL import Image, ImageDraw

import docxw

W_R = '<w:r><w:t xml:space="preserve">%s</w:t></w:r>'


def ref(shown, code="REF _Ref1 \\h"):
    """A live cross-reference showing `shown`, as Word writes it."""
    return ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> %s </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>%s<w:r><w:fldChar w:fldCharType="end"/></w:r>') % (code, W_R % shown)


def draft(path, lines):
    """'# ' a heading; '|a|b' a table row (rows together are one table); '<' raw Word XML; else a paragraph."""
    d, rows = docxw.Doc(), []

    def flush():
        if rows:
            d.table(rows[0], rows[1:], [3000] * len(rows[0]))
            rows.clear()
    for x in lines:
        if x.startswith("|"):
            rows.append(x[1:].split("|"))
            continue
        flush()
        if x.startswith("#"):
            n = len(x) - len(x.lstrip("#"))
            d.heading(x[n:].strip(), n)
        elif x.startswith("<"):
            d.body.append(x)
        else:
            d.para(x)
    flush()
    d.save(path)
    return path


D1 = ["# 2 Technical Approach",
      "The Kestrel ground station tracks four satellites at once. Each pass is planned a day ahead. The team keeps a log of every pass.",
      "## 2.1 Operations",
      "Two operators staff the console on every shift. A supervisor reviews the log each morning.",
      "Spare parts are kept on site for ninety days.",
      "## 2.2 Reliability",
      "The antenna controller has a backup. Faults are cleared within eight hours.",
      "|Item|Hours", "|Controller|8", "|Receiver|12",
      "The plan is reviewed every quarter by the program manager."]


def swap(lines, *pairs):
    out = list(lines)
    for a, b in pairs:
        n = sum(a in x for x in out)
        assert n == 1, (a, n)
        out = [x.replace(a, b) for x in out]
    return [x for x in out if x]


def answered(path, accept=True):
    """The body's paragraphs [text] after Word's Accept All (or Reject All) on the file, read from its own XML. Raises when
    a tracked piece is not one Word can settle."""
    import zipfile
    from lxml import etree
    import acrfix as F
    w = F._w
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
    gone, stays = (w("del"), w("ins")) if accept else (w("ins"), w("del"))
    body = root.find(w("body"))
    for p in list(body.iter(w("p"))):                       # a paragraph's own mark: it goes with its paragraph
        mark = p.find(f"{w('pPr')}/{w('rPr')}/{gone}")
        if mark is not None:
            left = [t for t in p.iter(w("t")) if not any(a.tag == gone for a in t.iterancestors())]
            left = [t for t in left if t.text]
            assert not left, "a paragraph whose mark goes still has words"
            p.getparent().remove(p)
    for el in list(body.iter(gone)):
        if el.getparent() is not None:
            el.getparent().remove(el)
    for el in list(body.iter(stays)):
        if el.getparent().tag == w("rPr"):
            continue
        for k in list(el):
            el.addprevious(k)
        el.getparent().remove(el)
    out = []
    for p in body.iter(w("p")):
        tx = "".join(t.text or "" for t in p.iter(w("t"), w("delText")))
        if tx.strip():
            out.append(tx.strip())
    for tc in body.iter(w("tc")):
        assert len(tc) and tc[-1].tag == w("p"), "a cell must end in a paragraph"
    return out


def remarks(path):
    """[(the paragraph's words, the comment)] of a file, in the text's order."""
    import zipfile
    from lxml import etree
    import acrfix as F
    w = F._w
    with zipfile.ZipFile(path) as z:
        if "word/comments.xml" not in z.namelist():
            return []
        root, com = etree.fromstring(z.read("word/document.xml")), etree.fromstring(z.read("word/comments.xml"))
    said = {c.get(w("id")): "\n".join("".join(t.text or "" for t in p.iter(w("t"))) for p in c.iter(w("p"))) for c in com}
    out = []
    for r in root.iter(w("commentReference")):
        p = next(r.iterancestors(w("p")))
        out.append((F._text(p), said[r.get(w("id"))]))
    return out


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


PIC = ('<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
       '<wp:extent cx="%d" cy="%d"/><wp:docPr id="%d" name="Picture %d" descr="The flow of a pass"/><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
       '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
       '<pic:nvPicPr><pic:cNvPr id="0" name="x"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rIdP%d"/>%s<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
       '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
       '</wp:inline></w:drawing></w:r></w:p>')
CX = 5486400


def with_pictures(folder, name, datas, crop="", cy=3200400, lines=D1):
    """D1 (or lines) with each picture and its caption after it."""
    lines = list(lines)
    for k, _d in enumerate(datas, 1):
        lines += [PIC % (CX, cy, k, k, k, crop, CX, cy), f"Figure 3-{k}. A made-up figure"]
    p = draft(os.path.join(folder, name), lines)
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
