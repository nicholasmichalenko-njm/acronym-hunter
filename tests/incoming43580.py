"""What the 4.358.0 tests share: Word drafts written from short lines. Fictional (Kestrel)."""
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
