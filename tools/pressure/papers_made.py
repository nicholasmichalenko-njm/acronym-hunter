"""Papers for W12 to W23, made from the test files at run time: a partner's section, two reviewers' comments, two edits of
one draft, a person's name in a table, a resume and a picture, and PDFs with known faults. Fictional words only.
python-docx, Pillow and pypdf; pypdf is for these tests alone and is not in the app."""
import os
import shutil

import docx
from docx.shared import Pt
from docx.text.paragraph import Paragraph

BODY = ("The crew loads, weighs and seals each pallet before the hatch closes, and the lead signs the record the same day so "
        "that the next shift can start without a question.")


def _rows(d, head, rows):
    t = d.add_table(rows=1, cols=len(head))
    for i, h in enumerate(head):
        t.rows[0].cells[i].text = h
    for r in rows:
        c = t.add_row().cells
        for i, v in enumerate(r):
            c[i].text = v


def say(src, out, lines, heading=None, table=None, picture=None):
    """src with these sentences added at the end, then a table and a picture when given."""
    d = docx.Document(src)
    if heading:
        d.add_heading(heading, 1)
    for x in lines:
        d.add_paragraph(x)
    if table:
        _rows(d, table[0], table[1:])
    if picture:
        from docx.shared import Inches
        d.add_picture(picture, width=Inches(6))
    d.save(out)
    return out


def name_picture(out, *lines):
    """A picture with these words in it, large and clear."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1500, 200 * len(lines) + 100), "white")
    g = ImageDraw.Draw(im)
    font = ImageFont.load_default(64)
    for i, t in enumerate(lines):
        g.rectangle((60, 40 + 200 * i, 1440, 200 + 200 * i), outline="black", width=4)
        g.text((110, 80 + 200 * i), t, fill="black", font=font)
    im.save(out)
    return out


def reworded(src, out, places):
    """src with a sentence of its own put behind these running paragraphs: {number of the paragraph: sentence}."""
    from drafts_made import _body
    d = docx.Document(src)
    body = _body(d)
    for i, words in places.items():
        body[i].runs[0].text = body[i].runs[0].text.rstrip() + " " + words
    d.save(out)
    return {i: body[i].text[:50] for i in places}


def word_comments(src, out, notes):
    """src with Word comments: [(number of the paragraph, who, comment)]."""
    from drafts_made import _body
    d = docx.Document(src)
    body = _body(d)
    said = []
    for i, who, words in notes:
        d.add_comment(body[i].runs, text=words, author=who, initials="".join(w[0] for w in who.split()))
        said.append(body[i].text[:60])
    d.save(out)
    return said


def partner(out):
    """A partner's section in its own fonts and styles, with five acronyms that mean something else than ours."""
    d = docx.Document()
    s = d.styles["Normal"]
    s.font.name, s.font.size = "Calibri", Pt(10)
    h = d.styles.add_style("Partner Heading", 1)
    h.font.name, h.font.size, h.font.bold = "Verdana", Pt(15), True
    b = d.styles.add_style("Partner Body", 1)
    b.font.name, b.font.size = "Calibri", Pt(10)
    d.add_paragraph("Ground Station Operations", style="Partner Heading")
    for full, short in CLASH.items():
        d.add_paragraph("The %s (%s) is reviewed every week. The %s is kept by the site lead. %s" % (full, short, short, BODY), style="Partner Body")
    for _ in range(4):
        d.add_paragraph(BODY, style="Partner Body")
    d.save(out)
    return out


CLASH = {"Interface Management System": "IMS", "Power Distribution Rack": "PDR", "Mission Operations Console": "MOC",
         "Failure Review Record": "FRR", "Critical Data Register": "CDR"}


def sections(src, out, todo):
    """src with sections added at the end: {heading: True when it is still being written}."""
    d = docx.Document(src)
    for head, open_ in todo.items():
        d.add_heading(head, 1)
        d.add_paragraph("[TBD: %s, still being written]" % head if open_ else
                        "Utilize the pallet in order to load the cargo. " + BODY)
        d.add_paragraph("The team will utilize the crane in order to lift the pallet. " + BODY)
    d.save(out)
    return out


# ------------------------------------------------------------------ PDFs
def _pdf(src):
    from pypdf import PdfReader, PdfWriter
    r = PdfReader(src)
    w = PdfWriter()
    return r, w


def spoiled(src, out, swap=(19, 20), blank=None, drop_mark=2, note="Rita: is this still true?"):
    """The final PDF with known faults: two pages in the wrong order, one bookmark gone, a blank page and a comment left in.
    Returns what was done, in words."""
    from pypdf.annotations import Text
    r, w = _pdf(src)
    order = list(range(len(r.pages)))
    a, b = swap
    order[a], order[b] = order[b], order[a]
    for i in order:
        w.add_page(r.pages[i])
    marks = [m for m in r.outline if not isinstance(m, list)]
    gone = marks[drop_mark].title
    for i, m in enumerate(marks):
        if i != drop_mark:
            w.add_outline_item(m.title, r.get_destination_page_number(m))
    w.add_annotation(page_number=9, annotation=Text(rect=(80, 600, 100, 620), text=note))
    if blank:
        w.insert_blank_page(index=blank)
    w.write(out)
    return {"pages swapped": (a + 1, b + 1), "bookmark gone": gone, "comment on page": 10, "blank page": (blank or -1) + 1}


def package(src, folder, offeror="Meridian Orbital Systems"):
    """Five volume files as the customer names them, with two faults: Volume III has the wrong name and Volume II is over
    25 MB. Returns the names of the two."""
    os.makedirs(folder, exist_ok=True)
    good = "NOIA-26-R-0042_%s_Vol%%s.pdf" % offeror
    for v in ("I", "IV", "V"):
        shutil.copy(src, os.path.join(folder, good % v))
    wrong = "Vol 3 Past Performance FINAL v2.pdf"
    shutil.copy(src, os.path.join(folder, wrong))
    r, w = _pdf(src)
    w.append(r)
    w.add_attachment("fill.bin", os.urandom(26 * 1024 * 1024))
    big = good % "II"
    w.write(os.path.join(folder, big))
    return {"wrong name": wrong, "too large": big}


def reviewer_pdf(src, out, notes):
    """The PDF src with one reviewer's notes alone, over the words they mark: [(who, the words, the note)]."""
    import pypdfium2 as P
    from pypdf.annotations import Highlight
    from pypdf.generic import ArrayObject, FloatObject, NameObject, TextStringObject
    d = P.PdfDocument(src)
    r, w = _pdf(src)
    w.append(r)
    w.remove_annotations(None)
    for who, words, note in notes:
        for i in range(len(d)):
            tp = d[i].get_textpage()
            hit = tp.search(words).get_next()
            if hit is None:
                continue
            boxes = [tp.get_rect(n) for n in range(tp.count_rects(*hit))]
            quads = ArrayObject([FloatObject(v) for x1, y1, x2, y2 in boxes for v in (x1, y2, x2, y2, x1, y1, x2, y1)])
            a = Highlight(rect=(min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)),
                          quad_points=quads)
            a[NameObject("/Contents")], a[NameObject("/T")] = TextStringObject(note), TextStringObject(who)
            w.add_annotation(page_number=i, annotation=a)
            break
        else:
            raise ValueError("not in the PDF: " + words)
    d.close()
    w.write(out)
    return out


def without(src, out, heading):
    """src with nothing left under this heading: each section that carries it goes, up to the next heading of its level or above."""
    d = docx.Document(src)
    level, gone, going = None, 0, False
    for x in list(d.iter_inner_content()):       # paragraphs and tables, in the order they stand
        if isinstance(x, Paragraph) and x.style.name.startswith("Heading"):
            n = int(x.style.name.split()[-1])
            if x.text.strip() == heading:
                level, going = n, True
            elif going and n <= level:
                going = False
        if going:
            x._element.getparent().remove(x._element)
            gone += 1
    if not gone:
        raise ValueError("no heading: " + heading)
    d.save(out)
    return gone


def commenters(folder):
    """{Word file: the names its comments and tracked changes carry} for every redline copy under folder."""
    import re
    import zipfile
    out = {}
    for d, _dirs, names in os.walk(folder):
        for n in names:
            if n.endswith(".docx") and ("redline" in n.lower() or "reviewer edits" in n):
                with zipfile.ZipFile(os.path.join(d, n)) as z:
                    t = "".join(z.read(x).decode("utf-8", "replace") for x in z.namelist() if x in ("word/comments.xml", "word/document.xml"))
                out[n] = sorted(set(re.findall(r'w:author="([^"]*)"', t)))
    return out
