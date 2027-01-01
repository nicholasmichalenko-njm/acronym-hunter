"""4.381.0: a made-up Word attachment whose heading numbers come from Word's own numbering, for the D102 tests."""
import zipfile

NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def lvl(i, text, fmt="decimal", style="", start=1, more=""):
    return (f'<w:lvl w:ilvl="{i}"><w:start w:val="{start}"/><w:numFmt w:val="{fmt}"/>' + (f'<w:pStyle w:val="{style}"/>' if style else "") +
            f'{more}<w:lvlText w:val="{text}"/></w:lvl>')


HEADS = lvl(0, "%1", style="Heading1") + lvl(1, "%1.%2", style="Heading2") + lvl(2, "%1.%2.%3", style="Heading3") + lvl(3, "%1.%2.%3.%4")
LIST = lvl(0, "(%1)", "lowerLetter")
ONES = lvl(0, "%1.")


def p(text, style="", num=None, more=""):
    ppr = (f'<w:pStyle w:val="{style}"/>' if style else "") + (f'<w:numPr><w:ilvl w:val="{num[1]}"/><w:numId w:val="{num[0]}"/></w:numPr>' if num else "") + more
    return f'<w:p><w:pPr>{ppr}</w:pPr><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def table(*cells):
    return "<w:tbl><w:tr>" + "".join(f"<w:tc>{c}</w:tc>" for c in cells) + "</w:tr></w:tbl>"


def docx(path, body, heads=HEADS, numbering=True):
    abstract = "".join(f'<w:abstractNum w:abstractNumId="{i}">{x}</w:abstractNum>' for i, x in enumerate((heads, LIST, ONES)))
    nums = "".join(f'<w:num w:numId="{i + 1}"><w:abstractNumId w:val="{i}"/></w:num>' for i in range(3))
    styles = "".join(f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/><w:pPr><w:numPr><w:ilvl w:val="{n - 1}"/>'
                     f'<w:numId w:val="1"/></w:numPr><w:outlineLvl w:val="{n - 1}"/></w:pPr></w:style>' for n in (1, 2, 3))
    ct = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/word/document.xml" ContentType="{ct}document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{ct}styles+xml"/>'
                   f'<Override PartName="/word/numbering.xml" ContentType="{ct}numbering+xml"/></Types>')
        z.writestr("_rels/.rels", f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="{rel}officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/_rels/document.xml.rels", f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="{rel}styles" Target="styles.xml"/>'
                   f'<Relationship Id="r2" Type="{rel}numbering" Target="numbering.xml"/></Relationships>')
        z.writestr("word/document.xml", f'<w:document xmlns:w="{NS}"><w:body>{body}</w:body></w:document>')
        z.writestr("word/styles.xml", f'<w:styles xmlns:w="{NS}">{styles}</w:styles>')
        if numbering:
            z.writestr("word/numbering.xml", numbering if isinstance(numbering, str) else f'<w:numbering xmlns:w="{NS}">{abstract}{nums}</w:numbering>')
    return path


ATTACHMENT = (
    p("The contractor shall read this attachment with the statement of work.") +
    p("Scope", "Heading1") + p("The contractor shall operate the relay.") +
    p("Reports", "Heading1") + p("Data", "Heading1") + p("Ground Segment", "Heading1") +
    p("Sites", "Heading2") + p("Links", "Heading2") + p("Software", "Heading2") +
    p("Flight Software", "Heading3") +
    p("The contractor shall deliver the flight software with its source code.") +
    p("The contractor shall provide each of the following:") +
    p("a test plan for every build;", num=(2, 0)) + p("a test report for every build.", num=(2, 0)) +
    table(p("The contractor shall fill in this cell.", num=(1, 3)), p("Monthly")) +
    p("The contractor shall keep a build log.", num=(1, 3)) +
    p("Submit the log each month", num=(1, 3)) +
    p("The contractor shall label each disc.", num=(3, 0)) +
    p("GROUND SOFTWARE", "Heading3") +
    p("The contractor shall deliver the ground software."))
