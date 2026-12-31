"""4.378.0 (open item 311): small faults written down over earlier releases, in the core modules. Each check is named by its
row on the open items page. Fictional (Kestrel)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw
import wordedit as WE
import xrefcheck as X

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---------------------------------------------------------------- D104: every place of a term is counted
def count(text, more=""):
    m, out = A.build_matcher(), {}
    A.match_chunks(out, [("a.docx (para 1)", text)] + ([("a.docx (para 2)", more)] if more else []), m)
    return out


THREE = "The Wi-Fi link and the xApp use mA. The Wi-Fi radio, the xApp and eMASS draw mA. U.S. teams (C2) keep eMASS."
MORE = "In the U.S. a Wi-Fi link, an xApp, eMASS and 5G (5G) run at mA near C2 (C2)."
got = count(THREE, MORE)
for t, n in (("Wi-Fi", 3), ("xApp", 3), ("mA", 3), ("eMASS", 3), ("U.S.", 2), ("C2", 2), ("5G", 2)):
    d = got.get(t) or {}
    check(f"D104: {t} is counted at every place", d.get("count") == n, d.get("count"))
    check(f"D104: ... and both paragraphs are listed for {t}", len(d.get("locations") or []) == (1 if t == "5G" else 2), d.get("locations"))
check("D104: a unit after a number is still counted once", count("It draws 30 mA. The mA limit.")["mA"]["count"] == 2)

# ---------------------------------------------------------------- D44: a List of Tables is not captions
TOC = ('<w:p><w:pPr>{style}</w:pPr>{begin}<w:r><w:t>Table 2-1. Kestrel masses</w:t></w:r><w:r><w:tab/><w:t>4</w:t></w:r></w:p>'
       '<w:p><w:pPr>{style}</w:pPr><w:r><w:t>Table 2-2. Kestrel power</w:t></w:r><w:r><w:tab/><w:t>5</w:t></w:r>{end}</w:p>')
BEGIN = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\h \\z \\c "Table" </w:instrText></w:r>'
         '<w:r><w:fldChar w:fldCharType="separate"/></w:r>')
END = '<w:r><w:fldChar w:fldCharType="end"/></w:r>'


def draft(front):
    d = docxw.Doc()
    d.heading("2 Kestrel", 1); d.para("Table 2-1 gives the masses and Table 2-2 the power.")
    for n, t in (("2-1", "masses"), ("2-2", "power")):
        d.para(f"Table {n}. Kestrel {t}"); d.table(["Item", "kg"], [["Radiator", "12"]], [3000, 2000]); d.para("Next.")
    p = os.path.join(tmp, f"d{len(os.listdir(tmp))}.docx"); d.save(p)
    q = p[:-5] + "_toc.docx"
    with zipfile.ZipFile(p) as z, zipfile.ZipFile(q, "w") as out:
        for n in z.namelist():
            b = z.read(n)
            if n == "word/document.xml":
                b = b.replace(b"<w:body>", b"<w:body>" + front.encode(), 1)
            out.writestr(n, b)
    return q


check("the draft with no list has nothing wrong", not X.check(draft(""))["problems"], X.check(draft(""))["problems"])
for how, front in (("a contents field", TOC.format(style="", begin=BEGIN, end=END)),
                   ("the Table of Figures style, its field gone", TOC.format(style='<w:pStyle w:val="TableofFigures"/>', begin="", end=""))):
    r = X.check(draft(front))
    check(f"D44: a List of Tables ({how}) is not a second set of captions", not r["problems"] and r["captions"]["Table"] == ["2-1", "2-2"], r)
    r = X.check(draft(front.replace("2-2", "2-9")))
    check(f"D44: ... nor a mention of a table ({how})", not r["problems"], r["problems"])

# ---------------------------------------------------------------- D67: an old .xls is read from Excel's own copy, no PDF is made
import docintake as DI, office_pdf as OP, oldexcel as OX, openpyxl
asked = []


def excel(cmd, env, timeout):
    """Excel, as far as the script goes: it saves the kind the script asks for."""
    asked.append((cmd[-1], timeout, env["SK_LIST"].split("\t")[1]))
    wb = openpyxl.Workbook(); wb.active.append(["The contractor shall deliver the Kestrel radiator within 30 days."]); wb.save(asked[-1][2] + ".xlsx")


_convert = OX.convert
keep = OX.convert, OP.make
OP.make = lambda *_a, **_k: 1 / 0
old = os.path.join(tmp, "Kestrel prices.xls"); open(old, "wb").write(b"\xd0\xcf\x11\xe0" + b"0" * 600)
OX.convert = lambda path, **k: _convert(path, runner=excel, **k)
got = DI.read(old)
check("D67: an old .xls is read from the copy Excel makes of it", any("Kestrel radiator" in str(x) for x in got), got)
script, wait, book = asked[-1]
check("D67: ... an .xlsx even when the book has macros, since the app reads no .xlsm, and no PDF",
      "SaveAs($out + '.xlsx', 51)" in script and ".xlsm" not in script and "ExportAsFixedFormat" not in script, script[-700:])
check("D67: ... waiting a minute at most, and nothing is left in the temporary folder", wait <= 60 and not os.path.exists(os.path.dirname(book)), (wait, book))
OX.convert = lambda *_a, **_k: (_ for _ in ()).throw(ValueError("Excel is not here"))
check("D67: with no Excel the file is still added, with no text", DI.read(old) == [], DI.read(old))
OX.convert, OP.make = keep

# ---------------------------------------------------------------- D45: a template opens as Windows opens one, a new document
calls = []
was, had, WE.sys_platform = getattr(os, "startfile", None), hasattr(os, "startfile"), "win32"
os.startfile = lambda *a: calls.append(a)
WE.open_in_word(r"C:\Kestrel\Cover.dotx"); WE.open_in_word(r"C:\Kestrel\Cover.docx")
check("D45: a template gives a new document, a document itself", [c[2] for c in calls] == [r'/t"C:\Kestrel\Cover.dotx"', r'"C:\Kestrel\Cover.docx"'], calls)
if had:
    os.startfile = was
else:
    del os.startfile

print(("SMALL FAULTS 43780 PASS" if all(checks) else "SMALL FAULTS 43780 FAIL"), f"({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
