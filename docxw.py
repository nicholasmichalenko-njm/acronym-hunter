"""Minimal Word (.docx) writer: headings 1-6, paragraphs and tables, written as Office XML directly.
No add-in, no macros, no third-party library. Used for the compliance outline (2.8.0)."""
import re, zipfile

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _x(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _runs(parts):
    """Runs for a list of (text, format) parts; line breaks inside a part become Word line breaks."""
    out = []
    for text, f in parts:
        f = f or {}
        props = (("<w:b/>" if f.get("bold") else "") + ("<w:i/>" if f.get("italic") else "")      # schema order (2.37.0)
                 + ("<w:strike/>" if f.get("strike") else "")
                 + (f'<w:color w:val="{f["color"]}"/>' if f.get("color") else "")
                 + (f'<w:sz w:val="{int(f["size"])}"/>' if f.get("size") else "")
                 + ('<w:u w:val="single"/>' if f.get("underline") else "")
                 + (f'<w:shd w:val="clear" w:color="auto" w:fill="{f["fill"]}"/>' if f.get("fill") else ""))
        rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
        for i, ln in enumerate(str(text).split("\n")):
            if i:
                out.append("<w:r><w:br/></w:r>")
            out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{_x(ln)}</w:t></w:r>')
    return "".join(out)


def _run(text, bold=False, color=None):
    props = ("<w:b/>" if bold else "") + (f'<w:color w:val="{color}"/>' if color else "")
    rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
    lines = str(text).split("\n")
    out = []
    for i, ln in enumerate(lines):
        if i:
            out.append("<w:r><w:br/></w:r>")
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{_x(ln)}</w:t></w:r>')
    return "".join(out)


def _box(color):
    c = color or "808080"
    return "<w:pBdr>" + "".join(f'<w:{b} w:val="single" w:sz="6" w:space="4" w:color="{c}"/>' for b in ("top", "left", "bottom", "right")) + "</w:pBdr>"


class Doc:
    def __init__(self):
        self.body = []
        self.props = {}          # custom document properties (File > Info > Properties > Advanced > Custom)
        self.marking = None      # 2.92.0: (text, color): a marking centered in every page's header and footer (CUI)
        self.landscape = False   # 2.98.0: wide pages (the customer Q&A table)
        self.styles = {}         # 3.24.0: {kind: style id}: written on a template, a kind takes its style, not colors
        self.skip = set()        # 3.33.0: kinds the content map leaves out of the file
        self.kind_at = {}        # 4.63.0: {index in body: kind} of the paragraphs written with one (setuporder)
        self.final_sect = None   # 4.13.0: the last section's own sectPr (Redline's copy: the PDF's page size and margins)
        self.font, self.half_points = "Calibri", 22   # 4.13.0: the body text's font and size (Redline's copy: the PDF's)
        self.ppr_default = ""    # 4.15.0: the paragraph defaults (Redline's copy: single lines, no space after, as Word's own PDF had)

    def _kind(self, kind):
        """3.33.0: the content map row a kind follows: a capture ("cap:win_theme") takes the capture row unless it has its own."""
        if kind and kind.startswith("cap:") and kind not in self.styles and kind not in self.skip:
            return "capture"
        return kind

    def left_out(self, kind):
        return bool(kind) and self._kind(kind) in self.skip

    def heading(self, text, level=1):
        level = max(1, int(level))
        if level > 9:                                  # 3.30.0: Word has nine heading levels; deeper ones are bold run-in
            self.body.append(f'<w:p><w:pPr><w:keepNext/></w:pPr>{_run(text, True)}</w:p>')   # paragraphs, numbered by us
            return
        self.body.append(f'<w:p><w:pPr><w:pStyle w:val="Heading{level}"/></w:pPr>{_run(text)}</w:p>')

    def para(self, text, bold=False, color=None, kind=None):
        if self.left_out(kind):
            return
        self.kind_at[len(self.body)] = kind or ""
        sid = self.styles.get(self._kind(kind)) if kind else None
        if sid:                                    # 3.24.0: the kind's style carries the look (and hides it when it is hidden)
            self.body.append(f'<w:p><w:pPr><w:pStyle w:val="{_x(sid)}"/></w:pPr>{_run(text, bold, None)}</w:p>')
            return
        self.body.append(f"<w:p>{_run(text, bold, color)}</w:p>")

    def page_break(self):
        """Start a new page (2.43.0: one author brief per page)."""
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def rich(self, parts, indent=None, border=None, kind=None, box=False):
        """One paragraph of several runs: parts = [(text, {"bold", "italic", "underline", "color", "fill", "size"})]
        (2.29.0; underline 2.31.0). fill shades the run's background (a highlighter in any color); size is in half-points.
        2.52.0: indent (twentieths of a point) moves the paragraph in from the left; border draws a line down its left
        edge in that color (a support paragraph tied to the requirement above it). 3.87.1: box draws all four sides (a
        format rule for the section), with or without a setup style."""
        if self.left_out(kind):
            return
        self.kind_at[len(self.body)] = kind or ""
        sid = self.styles.get(self._kind(kind)) if kind else None
        if sid:                                    # 3.24.0: the style holds color, indent and border
            parts = [(t, {k: v for k, v in (f or {}).items() if k != "color"}) for t, f in parts]
            bx = _box(border) if box else ""
            self.body.append(f'<w:p><w:pPr><w:pStyle w:val="{_x(sid)}"/>{bx}</w:pPr>' + _runs(parts) + "</w:p>")
            return
        ppr = ""
        if indent or border:
            bd = _box(border) if box else (f'<w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="{border}"/></w:pBdr>' if border else "")
            ppr = f"<w:pPr>{bd}" + (f'<w:ind w:left="{int(indent)}"/>' if indent else "") + "</w:pPr>"
        self.body.append("<w:p>" + ppr + _runs(parts) + "</w:p>")

    def table(self, header, rows, widths, fills=None):
        """fills (RG-A): one fill per row (None for plain); a filled row is shaded in every cell."""
        def cell(text, w, bold=False, shade=None):
            sh = f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else ""
            return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{sh}</w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:before="20" w:after="20"/></w:pPr>'
                    f'{_runs(text) if isinstance(text, list) else _run(text, bold)}</w:p></w:tc>')
        border = "".join(f'<w:{b} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
                         for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
        trs = ['<w:tr><w:trPr><w:tblHeader/></w:trPr>' + "".join(cell(h, w, True, "D9E2F3") for h, w in zip(header, widths)) + "</w:tr>"]
        fills = list(fills or []) + [None] * len(rows)
        trs += ["<w:tr><w:trPr><w:cantSplit/></w:trPr>" + "".join(cell(v, w, False, f) for v, w in zip(r, widths)) + "</w:tr>"
                for r, f in zip(rows, fills)]
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        self.body.append(f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders>'
                         f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>' + "".join(trs) + "</w:tbl><w:p/>")

    def band(self, cells, widths, borders=False):
        """One row of shaded boxes (2.40.0: the stage track and the summary tiles in the effort status report).
        cells = [(parts, fill)] where parts is [(text, format)] as in rich(); text is centered."""
        tcs = []
        for (parts, fill), w in zip(cells, widths):
            sh = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else ""
            tcs.append(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{sh}<w:vAlign w:val="center"/></w:tcPr>'
                       f'<w:p><w:pPr><w:spacing w:before="60" w:after="60"/><w:jc w:val="center"/></w:pPr>{_runs(parts)}</w:p></w:tc>')
        b = "".join(f'<w:{x} w:val="{"single" if borders else "single"}" w:sz="{8 if borders else 18}" w:space="0" w:color="{"D0D7E2" if borders else "FFFFFF"}"/>'
                    for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        self.body.append(f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblBorders>{b}</w:tblBorders>'
                         f'<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid><w:tr><w:trPr><w:cantSplit/></w:trPr>'
                         + "".join(tcs) + "</w:tr></w:tbl><w:p/>")

    def save(self, path):
        R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
        hf = ('<w:headerReference w:type="default" r:id="rIdH"/><w:footerReference w:type="default" r:id="rIdF"/>'
              if self.marking else "")
        size = '<w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>' if self.landscape else '<w:pgSz w:w="12240" w:h="15840"/>'
        sect = (f'<w:sectPr>{hf}{size}<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" '
                'w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>')
        if self.final_sect:
            sect = self.final_sect
        body = "".join(self.body)
        if "SKSectionMark" in body:                    # 3.30.1: Word sections of their own: each mark becomes a break
            land = sect.replace('<w:pgSz w:w="12240" w:h="15840"/>', '<w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>')
            port = sect.replace('<w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>', '<w:pgSz w:w="12240" w:h="15840"/>')
            body = re.sub(r'<w:p><w:pPr><w:pStyle w:val="SKSectionMark"/></w:pPr><w:r><w:t xml:space="preserve">(start|end):(\w+)</w:t></w:r></w:p>',
                          lambda m: f'<w:p><w:pPr>{land if (m.group(1) == "end" and m.group(2) == "landscape") else port}</w:pPr></w:p>', body)
        doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W} {R}><w:body>{body}{sect}</w:body></w:document>'
        heads = "".join(
            f'<w:style w:type="paragraph" w:styleId="Heading{i}"><w:name w:val="heading {i}"/><w:basedOn w:val="Normal"/>'
            f'<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="{240 - 20 * i}" w:after="80"/>'
            f'<w:outlineLvl w:val="{i - 1}"/></w:pPr><w:rPr><w:b/><w:sz w:val="{max(22, 34 - 2 * i)}"/></w:rPr></w:style>'
            for i in range(1, 10))                          # 3.30.0: all nine heading levels
        styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}>'
                  f'<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{_x(self.font)}" w:hAnsi="{_x(self.font)}" w:cs="{_x(self.font)}"/>'
                  f'<w:sz w:val="{int(self.half_points)}"/></w:rPr></w:rPrDefault>'
                  + (f'<w:pPrDefault><w:pPr>{self.ppr_default}</w:pPr></w:pPrDefault>' if self.ppr_default else "")
                  + '</w:docDefaults>'
                  '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
                  + heads
                  + "".join(f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="AppendixHeading{i}"><w:name w:val="Appendix Heading {i}"/>'
                            f'<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="{240 - 20 * i}" '
                            f'w:after="80"/><w:outlineLvl w:val="{i - 1}"/></w:pPr><w:rPr><w:b/><w:sz w:val="{max(22, 34 - 2 * i)}"/></w:rPr></w:style>'
                            for i in range(1, 10))                  # 3.30.1: the appendices' own heading styles
                  + '<w:style w:type="paragraph" w:styleId="TOCHeading"><w:name w:val="TOC Heading"/><w:basedOn w:val="Normal"/>'
                    '<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120"/></w:pPr>'
                    '<w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style>' + "</w:styles>")
        ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="xml" ContentType="application/xml"/>'
              '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
              '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
              + ('<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
                 if self.props else "")
              + ('<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
                 '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
                 if self.marking else "") + '</Types>')
        rel = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{t}" Target="{g}"/></Relationships>')
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", ct)
            if self.props:
                z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                           '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                           '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
                           '</Relationships>')
                items = "".join(f'<property fmtid="{{D5CDD505-2E9C-101B-9397-08002B2CF9AE}}" pid="{i}" name="{_x(k)}"><vt:lpwstr>{_x(v)}</vt:lpwstr></property>'
                                for i, (k, v) in enumerate(self.props.items(), start=2))
                z.writestr("docProps/custom.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                           '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
                           'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">' + items + '</Properties>')
            else:
                z.writestr("_rels/.rels", rel.format(t="officeDocument", g="word/document.xml"))
            z.writestr("word/document.xml", doc)
            z.writestr("word/styles.xml", styles)
            if self.marking:
                text, color = self.marking
                para = (f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:b/><w:color w:val="{color}"/><w:sz w:val="22"/></w:rPr>'
                        f'<w:t xml:space="preserve">{_x(text)}</w:t></w:r></w:p>')
                z.writestr("word/header1.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr {W}>{para}</w:hdr>')
                z.writestr("word/footer1.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {W}>{para}</w:ftr>')
                z.writestr("word/_rels/document.xml.rels",
                           '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                           '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                           '<Relationship Id="rIdH" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>'
                           '<Relationship Id="rIdF" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
                           '</Relationships>')
            else:
                z.writestr("word/_rels/document.xml.rels", rel.format(t="styles", g="styles.xml"))
