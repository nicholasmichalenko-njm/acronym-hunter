"""Small Word files for the redline tests, written part by part so a test says exactly what is in them. Fictional."""
import zipfile

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
HEAD = (f'<w:document xmlns:w="{W_NS}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:wps="urn:wps">')
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>%s</Types>')
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
OFF = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def docx(path, body, comments="", parts=None, core=""):
    """body: the inside of w:body. comments: the inside of w:comments."""
    over, rels, files = "", "", dict(parts or {})
    if comments:
        files["word/comments.xml"] = f'<w:comments xmlns:w="{W_NS}">{comments}</w:comments>'
        over += '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>'
        rels += f'<Relationship Id="rId9" Type="{OFF}/comments" Target="comments.xml"/>'
    root = f'<Relationship Id="rId1" Type="{OFF}/officeDocument" Target="word/document.xml"/>'
    if core:
        files["docProps/core.xml"] = core
        root += '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT % over)
        z.writestr("_rels/.rels", f'<Relationships xmlns="{PKG}">{root}</Relationships>')
        z.writestr("word/_rels/document.xml.rels", f'<Relationships xmlns="{PKG}">{rels}</Relationships>')
        z.writestr("word/document.xml", HEAD + f"<w:body>{body}</w:body></w:document>")
        for n, x in files.items():
            z.writestr(n, x)
    return path


def r(text, props=""):
    return f'<w:r>{"<w:rPr>" + props + "</w:rPr>" if props else ""}<w:t xml:space="preserve">{text}</w:t></w:r>'


def p(*runs, style="", ppr=""):
    st = f'<w:pStyle w:val="{style}"/>' if style else ""
    return f'<w:p>{"<w:pPr>" + st + ppr + "</w:pPr>" if st or ppr else ""}{"".join(x if x.startswith("<") else r(x) for x in runs)}</w:p>'


def ins(inner, who="Avery Cole", n=1):
    return f'<w:ins w:id="{n}" w:author="{who}" w:date="2026-12-01T09:00:00Z">{inner}</w:ins>'


def dele(text, who="Avery Cole", n=2):
    return (f'<w:del w:id="{n}" w:author="{who}" w:date="2026-12-01T09:00:00Z"><w:r><w:delText xml:space="preserve">{text}</w:delText></w:r></w:del>')
