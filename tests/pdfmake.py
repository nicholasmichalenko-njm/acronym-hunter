"""A plain PDF for the Final Check tests (3.58.0): one page per list of lines, Helvetica. Fictional content."""


def make_pdf(path, pages, title="", marks=None, comment=None, glyphs=None):
    """A plain PDF, one page per list of lines (Helvetica), for the tests. "scan" in place of the lines: a picture of a page.
    4.361.0: marks: {bookmark: page index}; comment: (page index, who, words), a note as a reviewer leaves one;
    glyphs: {letter: what a reader gets for it}, as Microsoft Print to PDF writes joined letters."""
    safe = lambda t: t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")     # noqa: E731
    objs = ["", None, ""]
    uni = ""
    if glyphs:
        rows = "\n".join(f"<{ord(k):02X}> <{ord(v):04X}>" for k, v in glyphs.items())
        cmap = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /T def /CMapType 2 def\n1 begincodespacerange <00> <FF> "
                f"endcodespacerange\n{len(glyphs)} beginbfchar\n{rows}\nendbfchar\nendcmap end end")
        objs.append(f"<< /Length {len(cmap)} >>\nstream\n{cmap}\nendstream")
        uni = f" /ToUnicode {len(objs)} 0 R"
    objs[2] = f"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica{' /Encoding /WinAnsiEncoding' if glyphs else ''}{uni} >>"
    kids = []
    for n, lines in enumerate(pages):
        if lines == "scan":
            body = "q 612 0 0 792 0 0 cm BI /W 1 /H 1 /CS /G /BPC 8 /F /AHx ID DD> EI Q"
        else:
            body = "BT /F1 11 Tf 72 740 Td 14 TL " + " ".join(f"({safe(x)}) Tj T*" for x in lines) + " ET"
        objs.append(f"<< /Length {len(body)} >>\nstream\n{body}\nendstream")
        c, note = len(objs), ""
        if comment and comment[0] == n:
            objs.append(f"<< /Type /Annot /Subtype /Text /Rect [80 600 100 620] /T ({safe(comment[1])}) /Contents ({safe(comment[2])}) >>")
            note = f" /Annots [{len(objs)} 0 R]"
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {c} 0 R /Resources << /Font << /F1 3 0 R >> >>{note} >>")
        kids.append(len(objs))
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
    outline = ""
    if marks:
        top = len(objs) + 1
        objs.append(f"<< /Type /Outlines /First {top + 1} 0 R /Last {top + len(marks)} 0 R /Count {len(marks)} >>")
        for k, (t, n) in enumerate(marks.items(), 1):
            near = (f" /Prev {top + k - 1} 0 R" if k > 1 else "") + (f" /Next {top + k + 1} 0 R" if k < len(marks) else "")
            objs.append(f"<< /Title ({safe(t)}) /Parent {top} 0 R{near} /Dest [{kids[n]} 0 R /Fit] >>")
        outline = f" /Outlines {top} 0 R"
    objs[0] = f"<< /Type /Catalog /Pages 2 0 R{outline} >>"
    if title:
        objs.append(f"<< /Title ({title}) /Author (A. Writer) >>")
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R{f' /Info {len(objs)} 0 R' if title else ''} >>\nstartxref\n{x}\n%%EOF\n".encode()
    with open(path, "wb") as f:
        f.write(out)
    return path


MARK = "Use or disclosure of data contained on this sheet is subject to the restriction on the title page."
filler = "The Kestrel team keeps the network on station with daily orbit planning and ground contact reviews."
body = lambda n, extra=(): [f"{n} Technical Approach Detail", filler, filler, filler] + list(extra) + [MARK, str(n)]
pages = [["Kestrel Constellation Support", "Volume I Technical", "This proposal includes data that shall not be disclosed outside the",
          "Government and shall not be duplicated, used, or disclosed for any purpose other than to evaluate this proposal."],
         ["Table of Contents", "1 Technical Approach ........ 1", "1.1 Orbit Operations ........ 2", "1.2 Ground Contacts ........ 9",
          "Acronyms ........ 5", MARK],
         body(1, ["1 Technical Approach"]), body(2, ["1.1 Orbit Operations"]), body(3, ["1.2 Ground Contacts"]),
         ["Acronyms and Abbreviations", "GS Ground Station used for every contact window in the plan", "TT&C Telemetry tracking "
          "and command for each pass of the constellation", "SOC Space Operations Center staffed every day of the year", MARK],
         ["", MARK]]
PAGES = pages
