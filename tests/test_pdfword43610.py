"""4.361.0 (PW-1, open item 291): the final PDF against its Word file, every word in order. Fictional content."""
import hashlib
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
import docxw   # noqa: E402
import finalcheck as FC   # noqa: E402
import finalpdf as PW   # noqa: E402
from pdfmake import make_pdf   # noqa: E402

tmp = tempfile.mkdtemp()
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  [{info}]"))


SUBJ = ("orbit crew", "ground team", "launch lead", "flight cell", "cargo group", "safety board", "test staff", "array shop")
VERB = ("plans", "reviews", "measures", "records", "repeats", "reports", "checks", "signs")
OBJ = ("the pass schedule", "each antenna mast", "the battery margin", "every valve seal", "the thermal blanket", "a spare pump",
       "the star tracker", "the fuel gauge", "the docking ring")


def sentence(n):
    return f"In week {n + 3} the {SUBJ[n % 8]} {VERB[(n // 3) % 8]} {OBJ[(n * 5) % 9]} before contact {n * 7 + 11}."


MARK = "Use or disclosure of data contained on this sheet is subject to the restriction on the title page. "
NUM = '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'


def word(path, pages, edit=None, extra=None):
    """The pages' content in one Word file. Headings are ("h", number, text): Word numbers them, so the file holds no number."""
    d = docxw.Doc()
    for p in pages:
        for x in p:
            if isinstance(x, tuple) and x[0] == "h":
                d.body.append(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/>{NUM}</w:pPr><w:r><w:t>{x[2]}</w:t></w:r></w:p>')
            elif isinstance(x, tuple) and x[0] == "raw":
                d.body.append(x[1])
            elif isinstance(x, tuple):
                continue                                       # ("pdf", ...): only on the PDF's page
            else:
                d.para(edit(x) if edit else x)
    for x in extra or ():
        d.body.append(x)
    d.save(path)
    return path


def sheet(p, label):
    out = ["Volume I Technical | NOIA-00-R-0001", ""]
    for x in p:
        if isinstance(x, tuple) and x[0] == "h":
            out.append(f"{x[1]} {x[2]}")
        elif isinstance(x, tuple) and x[0] == "pdf":
            out += list(x[1:])
        elif isinstance(x, tuple):
            continue
        else:
            words, line = x.split(), ""
            for w in words:                                    # wrapped, as a page is
                if len(line) + len(w) > 70:
                    out.append(line); line = ""
                line = (line + " " + w).strip()
            out.append(line)
    out += [""] * (49 - len(out)) + [MARK + label]
    return out


HEADS = ("Technical Approach", "Vehicle Design", "Cargo Handling", "Ground Operations", "Risk")
content = []
for i in range(10):
    page = [("h", i // 2 + 1, HEADS[i // 2])] if i % 2 == 0 else []
    page += [" ".join(sentence(i * 12 + k + j) for j in range(3)) for k in range(0, 12, 3)]
    content.append(page)
LABELS = [f"{i // 2 + 1}-{i % 2 + 1}" for i in range(10)]
TOC = ["Table of Contents"] + [f"{i + 1} {h} ........ {i + 1}-1" for i, h in enumerate(HEADS)]
toc_word = ["Table of Contents"] + TOC[1:]
sheets = [["Volume I Technical", "", "", "Kestrel Works answers the call for cargo service"], TOC] + [sheet(p, lb) for p, lb in zip(content, LABELS)]
docx = word(os.path.join(tmp, "Volume I.docx"), [["Volume I Technical", "Kestrel Works answers the call for cargo service"], toc_word] + content)


def marked(path, src=None, titles=None, order=None, blank=None, comment=None, extra=None):
    """The PDF with a bookmark on each heading; titles: {title: page} in place of the right ones."""
    pages = [(src or sheets)[i] for i in order or range(len(src or sheets))]
    at = lambda n: n + (blank is not None and n >= blank)                                       # noqa: E731
    marks = titles if titles is not None else {f"{i + 1} {h}": 2 + 2 * i for i, h in enumerate(HEADS)}
    if blank is not None:
        pages.insert(blank, [])
    return make_pdf(path, pages, marks={t: at(n) for t, n in marks.items()}, comment=None if comment is None else (at(comment), "Rita", "is this still true?"))


def report(d, p, **ctx):
    r = FC.run({"name": "Volume I", "docx": d, "pdf": p}, dict({"first": False}, **ctx))
    return [x for x in r["lines"] if x["section"] == "PDF against Word"]


def bad(rows):
    return [x for x in rows if x["status"] != FC.PASS]


def said(rows):
    return " | ".join(f"{x['status']}: {x['detail']}" for x in bad(rows))


# ------------------------------------------------------------------ the clean PDF
clean = marked(os.path.join(tmp, "clean.pdf"))
rows = report(docx, clean)
check("the section is on the report", rows and FC.SECTIONS.index("PDF against Word") == FC.SECTIONS.index("Structure") + 1, rows)
check("the clean PDF gives no line to fix: numbers Word makes, headers and markings are left out", rows and not bad(rows), said(rows))
none = report(docx, "")
check("with no PDF it says Needs the PDF, once", [x["status"] for x in none] == [FC.NEEDPDF], none)

# ------------------------------------------------------------------ words
one = word(os.path.join(tmp, "later.docx"), [["Volume I Technical", "Kestrel Works answers the call for cargo service"], toc_word] + content,
           edit=lambda x: x.replace("before contact 291", "before contact 292"))
os.utime(one, (time.time() + 90, time.time() + 90))
rows = report(one, clean)
where = next(i for i, p in enumerate(content) if any("contact 291" in x for x in p if isinstance(x, str))) + 3
check("a one-word edit in Word after the PDF is named on its page", len(bad(rows)) == 1 and f"Different words in 1 place: page {where}." in said(rows), said(rows))
check("... and that the Word file was saved later", "The Word file was saved after the PDF was made." in said(rows), said(rows))
pl = (bad(rows) or [{}])[0].get("places") or [{}]
check("... with the place on the page and the words on both sides", pl[0].get("page") == where and pl[0].get("spans") and "291" in pl[0].get("pdf", "")
      and any("292" in q["text"][a:b] for q in pl[0].get("word") or () for a, b in q["marks"]), pl[0])

raw = '<w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t>Setup words nobody sees</w:t></w:r></w:p>'
rows = report(word(os.path.join(tmp, "hidden.docx"), [["Volume I Technical", "Kestrel Works answers the call for cargo service"], toc_word] + content, extra=[raw]), clean)
check("text hidden in Word raises nothing", rows and not bad(rows), said(rows))
raw = raw.replace("<w:rPr><w:vanish/></w:rPr>", "")
rows = report(word(os.path.join(tmp, "more.docx"), [["Volume I Technical", "Kestrel Works answers the call for cargo service"], toc_word] + content, extra=[raw]), clean)
check("... the same words shown are missing from the PDF", "Different words in 1 place: page 12." in said(rows), said(rows))

# a table over two pages: its heading row is printed again
T = docxw.Doc(); T.table(["Risk item", "Owner"], [[f"Loss of pump {k}", f"Lead {k}"] for k in range(8)], [3000, 3000])
head = ["Risk item", "Owner"]
rowsof = lambda a, b: [c for k in range(a, b) for c in (f"Loss of pump {k}", f"Lead {k}")]      # noqa: E731
c2 = [list(p) for p in content]
c2[4].append(("raw", T.body[0])); c2[4].append(("pdf", *head, *rowsof(0, 4)))
c2[5].insert(0, ("pdf", *head, *rowsof(4, 8)))
tdoc = word(os.path.join(tmp, "table.docx"), [["Volume I Technical", "Kestrel Works answers the call for cargo service"], toc_word] + c2)
rows = report(tdoc, marked(os.path.join(tmp, "table.pdf"), sheets[:2] + [sheet(p, lb) for p, lb in zip(c2, LABELS)]))
check("a table's repeated heading row raises nothing", rows and not bad(rows), said(rows))

hy = [list(s) for s in sheets]
k = next(i for i, x in enumerate(hy[5]) if "thermal" in x)
before, after = hy[5][k].split("thermal", 1)
hy[5][k:k + 1] = [before + "ther-", "mal" + after]; del hy[5][-2]
rows = report(docx, marked(os.path.join(tmp, "hyphen.pdf"), hy))
check("a word broken over two lines with a hyphen is the same word", rows and not bad(rows), said(rows))

# ------------------------------------------------------------------ pages
order = list(range(12)); order[6], order[7] = order[7], order[6]
rows = report(docx, marked(os.path.join(tmp, "swap.pdf"), order=order))
check("two pages swapped are named, and not as words", "Pages 7 and 8 are swapped." in said(rows) and "Different words" not in said(rows), said(rows))
rows = report(docx, marked(os.path.join(tmp, "gone.pdf"), order=[i for i in range(12) if i != 7], titles={}))
check("a missing page is named by the page before it", "A page is missing after page 7." in said(rows) and "Different words" not in said(rows), said(rows))
rows = report(docx, marked(os.path.join(tmp, "twice.pdf"), order=[0, 1, 2, 3, 4, 5, 6, 6, 7, 8, 9, 10, 11], titles={}))
check("a repeated page is named", "Page 8 repeats page 7." in said(rows) and "Different words" not in said(rows), said(rows))
moved = [0, 1, 2, 9, 3, 4, 5, 6, 7, 8, 10, 11]
rows = report(docx, marked(os.path.join(tmp, "moved.pdf"), order=moved, titles={}))
check("a page out of its place is named with where it belongs", "Page 4 is out of order: it belongs after page 10." in said(rows), said(rows))
form = ["Representations and Certifications form 1449", "Block one the offeror name and the taxpayer number go here", "Block two states the size of the business",
        "Block three is signed by a person who may bind the company", "Block four holds the date signed"] * 2
rows = report(docx, marked(os.path.join(tmp, "form.pdf"), sheets + [form]))
b = bad(rows)
check("a page that is not in the Word file is for a person, never a fail", len(b) == 1 and b[0]["status"] == FC.HUMAN and "page 13" in b[0]["detail"].lower(), said(rows))
other = [[sentence(k * 31 + 1000).replace("week", "month").replace("contact", "sunrise").replace("the", "our") for k in range(i, i + 9)] for i in range(8)]
rows = report(docx, make_pdf(os.path.join(tmp, "other.pdf"), other))
check("another volume's PDF gets one line, not hundreds", "This PDF does not look like it was made from this Word file." in said(rows)
      and "Different words" not in said(rows) and "missing" not in said(rows), said(rows))

# a scanned page never passes
scan = make_pdf(os.path.join(tmp, "scan1.pdf"), ["scan"])
part = make_pdf(os.path.join(tmp, "part scan.pdf"), ["scan" if i == 6 else p for i, p in enumerate(sheets)])
rows = report(docx, part)
check("a scanned page is said not to be compared, and never passes", any(x["status"] == FC.HUMAN and "Page 7" in x["detail"] and "searchable" in x["detail"] for x in rows), said(rows))
check("... and it is neither blank nor missing", "blank" not in said(rows) and "missing" not in said(rows), said(rows))
check("... nor does the comparison pass", not any(x["check"] == PW.WORDS and x["status"] == FC.PASS for x in rows), rows)
rows = report(docx, scan)
check("a PDF that is all scans never passes", rows and not any(x["check"] == PW.WORDS and x["status"] == FC.PASS for x in rows) and "searchable" in said(rows), said(rows))

# ------------------------------------------------------------------ what the PDF alone can tell
rows = report(docx, marked(os.path.join(tmp, "comment.pdf"), comment=9))
check("a comment left in is named by page and person", "1 comment left in: page 10, Rita." in said(rows), said(rows))
rows = report(docx, marked(os.path.join(tmp, "blank.pdf"), blank=5, titles={}))
check("a blank page is named, and is not a page missing", "Page 6 is blank." in said(rows) and "Different" not in said(rows), said(rows))
rows = report(docx, marked(os.path.join(tmp, "left.pdf"), sheets + [["", "", "This page intentionally left blank"]]))
check("a page left blank on purpose is not named", rows and not bad(rows), said(rows))
t = {f"{i + 1} {h}": 2 + 2 * i for i, h in enumerate(HEADS)}
gone = dict(t); gone.pop("2 Vehicle Design")
rows = report(docx, marked(os.path.join(tmp, "nomark.pdf"), titles=gone))
check("a heading in the contents with no bookmark is named", said(rows).count("No bookmark for 2 Vehicle Design.") == 1 and len(bad(rows)) == 1, said(rows))
rows = report(docx, marked(os.path.join(tmp, "wrongmark.pdf"), titles=dict(t, **{"3 Cargo Handling": 2})))
check("a bookmark that goes to the wrong page is named", "The bookmark 3 Cargo Handling goes to page 3; the heading is on page 7." in said(rows), said(rows))
rows = report(docx, marked(os.path.join(tmp, "nomarks.pdf"), titles={}))
check("no bookmarks at all is one line", said(rows).count("bookmark") == 1 and "This PDF has no bookmarks." in said(rows), said(rows))

ch = [list(s) for s in sheets]
ch[1][3] = "3 Cargo Handling ........ 3-4"
cdoc = word(os.path.join(tmp, "contents.docx"), [["Volume I Technical", "Kestrel Works answers the call for cargo service"],
                                               [x.replace("3-1", "3-4") if "Cargo" in x else x for x in toc_word]] + content)
rows = report(cdoc, marked(os.path.join(tmp, "contents.pdf"), ch))
check("chapter page numbers are read, on the marking's own line", "Contents says 3-4 for 3 Cargo Handling; it is on 3-1." in said(rows) and len(bad(rows)) == 1, said(rows))
check("... and the older place for this line does not say it twice", sum("3-4" in x["detail"] for x in FC.run({"name": "V", "docx": cdoc, "pdf": os.path.join(tmp, "contents.pdf")}, {"first": False})["lines"]) == 1)

solo = marked(os.path.join(tmp, "solo.pdf"), comment=9, blank=5, titles=gone)
for d, ctx, name in (("", {"one_file": True}, "one file from Quick Tools"), (os.path.join(tmp, "price.xlsx"), {}, "a volume that is not a Word file")):
    if d:
        open(d, "wb").close()
    try:
        rows = report(d, solo, **ctx)
    except Exception as ex:  # noqa: BLE001
        rows = [{"status": "Fail", "check": "", "detail": repr(ex)}]
    s = said(rows)
    check(f"{name}: comments, blank pages and bookmarks, with no comparison", "comment left in" in s and "is blank" in s and "No bookmark for 2" in s
          and not any(x["check"] in (PW.WORDS, PW.PAGES) for x in rows), rows)

# ------------------------------------------------------------------ the rules, the export, the files
import submithold as SH   # noqa: E402
rows = report(one, marked(os.path.join(tmp, "all.pdf"), order=order, blank=11, comment=9, titles=gone))
SH.mark(tmp, None, [{"lines": rows}])
holds = {x["check"] for x in rows if x.get("holds")}
check("different words, pages and comments hold Submit", holds == {PW.WORDS, PW.PAGES, PW.COMMENTS}, holds)
check("blank pages and bookmarks are flagged and do not", all(x["strength"] == "Not required" for x in rows if x["check"] in (PW.BLANK, PW.MARKS)), rows)
import ruleguard as RG   # noqa: E402
ids = [x["id"] for x in RG.submission(tmp)]
check("three rows on Rules", {"S-pdf_word", "S-pdf_comments", "S-pdf_marks"} <= set(ids), ids)
from openpyxl import load_workbook   # noqa: E402
# ------------------------------------------------------------------ the review of 4.361.0: nothing is passed over in silence
H0 = [["Volume I Technical", "Kestrel Works answers the call for cargo service"], toc_word]
tail = "Every crew keeps a written log."
long = "The night crew walks the pad with the safety lead before each cargo flight."
src = [list(p) for p in sheets]
at = next(i for i, x in enumerate(src[4]) if i > 3 and not x.strip())            # the first empty line under page 5's text
src[4][at:at + 2] = [tail.replace("written", "technical written"), long]
said_pdf = marked(os.path.join(tmp, "said.pdf"), src)
both = [list(p) for p in content]; both[2] = both[2] + [tail.replace("written", "technical written"), long]
rows = report(word(os.path.join(tmp, "both.docx"), H0 + both), said_pdf)
check("the longer page is clean", not bad(rows), said(rows))
src2 = [list(p) for p in src]; src2[4][at] = tail
gone_pdf = marked(os.path.join(tmp, "gone.pdf"), src2)
rows = report(os.path.join(tmp, "both.docx"), gone_pdf)
check("one word gone from the PDF is named, though the page's header has the same word", "Different words in 1 place: page 5." in said(rows), said(rows))
pic = ("raw", "<w:p><w:r><w:drawing><a:blip xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\"/></w:drawing></w:r></w:p>")
cut = [list(p) for p in both]; cut[2] = cut[2][:-1] + [pic]
rows = report(word(os.path.join(tmp, "cut.docx"), H0 + cut), said_pdf)
check("a sentence taken out of Word beside a picture is named, not taken for words in the picture", "Different words in 1 place: page 5." in said(rows), said(rows))
src3 = [list(p) for p in src]; src3[4][at + 1] = "Pad   Crew   Lead"
rows = report(os.path.join(tmp, "cut.docx"), marked(os.path.join(tmp, "labels.pdf"), src3))
check("... and the short words inside a picture still raise nothing", not bad(rows), said(rows))
last = [list(p) for p in sheets]
at = next(i for i, x in enumerate(last[-1]) if i > 3 and not x.strip())
last[-1][at] = "Nobody approved this closing sentence before the volume was printed today."
rows = report(docx, marked(os.path.join(tmp, "after.pdf"), last))
check("words after the Word file's last word are named on their page", "Different words in 1 place: page 12." in said(rows), said(rows))
# ------------------------------------------------------------------ PDFs made by Word itself (the PC's try of 2026-12-28)
import zipfile   # noqa: E402
W14 = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
NOTE = "The count is the one in the customer's own schedule."
REF = '<w:r><w:footnoteReference w:id="2"/></w:r>'


def noted(path, pages):
    """A Word file with one footnote."""
    word(path, H0 + pages)
    with zipfile.ZipFile(path, "a") as z:
        z.writestr("word/footnotes.xml", f'<w:footnotes {W14}><w:footnote w:id="2"><w:p><w:r><w:t>{NOTE}</w:t></w:r></w:p></w:footnote></w:footnotes>')
    return path


def put(page, *more):
    out = [list(p) for p in sheets]
    at = next(i for i, x in enumerate(out[page]) if i > 3 and not x.strip())
    out[page][at:at + len(more)] = more
    return out


para = lambda a, b="": ("raw", f'<w:p><w:r><w:t>{a}</w:t></w:r>{REF}<w:r><w:t>{b}</w:t></w:r></w:p>')     # noqa: E731
fn = [list(p) for p in content]; fn[2] += [para("The plan holds 118 units", "."), "The crew follows these steps in order."]
fdoc = noted(os.path.join(tmp, "note.docx"), fn)
rows = report(fdoc, marked(os.path.join(tmp, "note.pdf"), put(4, "The plan holds 118 units1.", "The crew follows these steps in order.", "1 " + NOTE)))
check("a footnote's mark just before a paragraph's last period raises nothing", rows and not bad(rows), said(rows))
rows = report(fdoc, marked(os.path.join(tmp, "note7.pdf"), put(4, "The plan holds 118 units1.", "The crew follows 7 these steps in order.", "1 " + NOTE)))
check("... and a number put into the next paragraph is still named", "Different words in 1 place: page 5." in said(rows), said(rows))
rows = report(fdoc, marked(os.path.join(tmp, "note9.pdf"), put(4, "The plan holds 118 units1.", "9 The crew follows these steps in order.", "1 " + NOTE)))
check("... and one put before the next paragraph", "Different words in 1 place: page 5." in said(rows), said(rows))
fn = [list(p) for p in content]; fn[2] += [para("The crew keeps the log"), "The valve is closed in step 120"]
fdoc = noted(os.path.join(tmp, "step.docx"), fn)
for name, more in (("on the note's line", ("1 " + NOTE,)), ("on a line of its own", ("1", NOTE)), ("left out as a page number", (NOTE,))):
    rows = report(fdoc, marked(os.path.join(tmp, "step.pdf"), put(4, "The crew keeps the log1", "The valve is closed in step 120", *more)))
    check(f"a number just above a footnote is the sentence's own, with the note's number {name}", rows and not bad(rows), said(rows))
rows = report(fdoc, marked(os.path.join(tmp, "step2.pdf"), put(4, "The crew keeps the log1", "The valve is closed in step", "1 " + NOTE)))
check("... and is named when the PDF does not have it", "Different words in 1 place: page 5." in said(rows), said(rows))

# Microsoft Print to PDF: joined letters come back as one wrong letter (ff as U+01AF in Aptos, ft as U+014C in Calibri)
LIG = ("The officer sets off after the shift and the staff offers fifty minutes.", "A second officer signs off on the draft after the staff effort.")
lg = [list(p) for p in content]; lg[2] += list(LIG)
ldoc = word(os.path.join(tmp, "lig.docx"), H0 + lg)
GLYPH = {"\u00a7": "\u01af", "\u00b6": "\u014c"}
printed = lambda name, lines: make_pdf(os.path.join(tmp, name), put(4, *[x.replace("ff", "\u00a7").replace("ft", "\u00b6") for x in lines]), glyphs=GLYPH)     # noqa: E731
words = lambda rows: [x for x in bad(rows) if x["check"] == PW.WORDS]     # noqa: E731
lp = printed("lig.pdf", LIG)
import pdfword as PDW   # noqa: E402
check("the made-up printed PDF holds the wrong letters", "o\u01aficer" in PDW.read(lp)["pages"][4]["text"], PDW.read(lp)["pages"][4]["text"][-300:])
rows = report(ldoc, lp)
check("joined letters in a printed PDF are the letters they stand for", rows and not words(rows), said(rows))
find = [x for x in rows if x["check"] == "Searching in the PDF"]
check("... and the report warns that searching may miss them, by page, with what to do (4.378.0, D81)", len(find) == 1 and find[0]["status"] == FC.HUMAN
      and "on page 5, such as officer" in find[0]["detail"] and "Save the PDF from Word instead of Microsoft Print to PDF" in find[0]["detail"]
      and [q["page"] for q in find[0]["places"]] == [5] and len(find[0]["places"][0]["spans"]) > 3, find)
check("... and not for a PDF whose letters are right", not [x for x in report(ldoc, make_pdf(os.path.join(tmp, "okwords.pdf"), put(4, *LIG))) if x["check"] == "Searching in the PDF"])
rows = report(ldoc, printed("lig2.pdf", (LIG[0].replace("offers", "loses"), LIG[1])))
check("... a word that differs there is still named", "Different words in 1 place: page 5." in said(rows), said(rows))
rows = report(ldoc, printed("lig3.pdf", (LIG[0].replace("shift", "shaft"), LIG[1])))
check("... and so is one that has the joined letters itself", "Different words in 1 place: page 5." in said(rows), said(rows))
off = [list(p) for p in lg]; off[2][-2] = LIG[0].replace("officer", "pilot")
places = [q for x in report(word(os.path.join(tmp, "off.docx"), H0 + off), lp) for q in x.get("places") or () if x["check"] == PW.WORDS]
check("... and is said as a person sees it, not with the wrong letter", [q["pdf"] for q in places] == ["officer"], places)
fj = [list(p) for p in lg]; fj[2] += ["Crews cross the narrow bay at dawn."]
fd = word(os.path.join(tmp, "fj.docx"), H0 + fj)
got = make_pdf(os.path.join(tmp, "fj.pdf"), put(4, *[x.replace("ff", "\u00a7").replace("ft", "\u00b6") for x in LIG], "Crews cross the narrow \u00aford at dawn."),
               glyphs={**GLYPH, "\u00af": "\u01ad"})
places = [q for x in report(fd, got) for q in x.get("places") or () if x["check"] == PW.WORDS]
check("... and where no other word tells which letters, a question mark stands for them (4.379.0, D81)", [q["pdf"] for q in places] == ["?ord"], places)
ac = make_pdf(os.path.join(tmp, "accent.pdf"), put(4, LIG[0].replace("officer", "o\u00a7zer"), LIG[1]), glyphs={"\u00a7": "\u0153"})
check("... and a letter that stands for nothing in the Word file", "Different words in 1 place: page 5." in said(report(ldoc, ac)), said(report(ldoc, ac)))
asks = marked(os.path.join(tmp, "asks.pdf"), comment=5)
import finalpdf as FP
import pdfcomments as PCM
real = PCM.read
PCM.read = lambda p: [dict(c, note="Please confirm:") for c in real(p)]
got = [q for x in report(docx, asks) if x["check"] == FP.COMMENTS for q in x.get("places") or ()]
PCM.read = real
check("a comment is said in its own words, a colon at its end too", got and got[0]["say"].endswith(": Please confirm:"), got)
keep = PCM.read
PCM.read = lambda p: 1 / 0
try:
    rows = report(docx, clean)
finally:
    PCM.read = keep
check("a PDF whose comments cannot be read still gives the report, and asks a person", rows and any(x["status"] == FC.HUMAN for x in rows) and rows[0]["status"] == FC.PASS, said(rows))
res = FC.run({"name": "Volume I", "docx": one, "pdf": clean}, {"first": False})
x = FC.export(os.path.join(tmp, "r.xlsx"), [res])
check("the section is in the Excel export", any(row[0] == "PDF against Word" for sh in load_workbook(x) for row in sh.iter_rows(values_only=True)))
sums = lambda: [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (one, clean)]     # noqa: E731
before = sums(); report(one, clean)
check("both files are unchanged byte for byte", before == sums())

if os.environ.get("KEEP"):
    print(tmp)
n = sum(checks)
print(f"PDF AGAINST WORD {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
