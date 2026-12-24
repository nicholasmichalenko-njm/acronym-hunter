"""Word files with made-up Quick Parts for the tests and tools/word_parts_gate.py: a table part with a caption row, a
footer with a page number, styles of any name and id. Fictional."""
import os, re, zipfile
from _qpfixture import W, part, with_glossary

HERE = os.path.dirname(os.path.abspath(__file__))


def put(path, parts, styles, numbering=None):
    """A Word file whose Quick Parts are these docPart xmls, with these style xmls."""
    with_glossary(os.path.join(os.path.dirname(HERE), "test_samples", "Kestrel_Technical_Volume.docx"), path, numbered=bool(numbering))
    zin = zipfile.ZipFile(path); items = {i.filename: zin.read(i.filename) for i in zin.infolist()}; zin.close()
    items["word/glossary/document.xml"] = (f'<w:glossaryDocument xmlns:w="{W}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                                           f'<w:docParts>{"".join(parts)}</w:docParts></w:glossaryDocument>').encode()
    items["word/glossary/styles.xml"] = f'<w:styles xmlns:w="{W}">{"".join(styles)}</w:styles>'.encode()
    if numbering:
        items["word/glossary/numbering.xml"] = numbering.encode()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for k, b in items.items():
            z.writestr(k, b)


def st(sid, name, extra="", based="", typ="paragraph"):
    b = f'<w:basedOn w:val="{based}"/>' if based else ""
    return f'<w:style w:type="{typ}" w:customStyle="1" w:styleId="{sid}"><w:name w:val="{name}"/>{b}{extra}</w:style>'


def fld(instr, shown):
    return (f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {instr} </w:instrText></w:r>'
            f'<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>{shown}</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>')


def t(s):
    return f'<w:r><w:t xml:space="preserve">{s}</w:t></w:r>'


def table_part(name, cat, gallery, guid, caption, cell="TT9", tblpr=""):
    x = part(name, cat, gallery, "@@", guid)
    tbl = (f'<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/>{tblpr}</w:tblPr><w:tblGrid><w:gridCol w:w="6000"/><w:gridCol w:w="3000"/></w:tblGrid>'
           f'<w:tr><w:tc><w:tcPr><w:tcW w:w="9000" w:type="dxa"/><w:gridSpan w:val="2"/><w:shd w:val="clear" w:fill="1F3864"/></w:tcPr>'
           f'<w:p><w:pPr><w:pStyle w:val="Cap7"/></w:pPr>{caption}</w:p></w:tc></w:tr>'
           f'<w:tr><w:tc><w:p><w:pPr><w:pStyle w:val="{cell}"/></w:pPr>{t("Item")}</w:p></w:tc><w:tc><w:p><w:pPr><w:pStyle w:val="{cell}"/></w:pPr>{t("Hours")}</w:p></w:tc></w:tr></w:tbl><w:p/>')
    return re.sub(r"<w:docPartBody>.*?</w:docPartBody>", lambda _m: f"<w:docPartBody>{tbl}</w:docPartBody>", x, flags=re.S)
