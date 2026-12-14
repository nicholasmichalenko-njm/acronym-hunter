"""4.187.4 (SH5 of the Shred walk, claude/stationkeeper-shred-one-menu-direction.md, "Walk 1"): a requirement with two
compliance words side by side ("shall provide") was written to the matrix workbook with a run that is only a space and
has no xml:space, which Excel reads as empty and then will not open the workbook at all. Such a run keeps xml:space now,
each compliance word is still a run of its own, and the words read back the same. Fictional (Kestrel)."""
import os, re, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cwords as W


def run():
    cfg = W.load(tempfile.mkdtemp())
    text = "The Contractor shall provide a thermal design and shall  deliver it."
    v = W.xlsx_value(text, cfg)
    assert not isinstance(v, str), "styled words make rich text"
    parts = [p if isinstance(p, str) else p.text for p in v]
    assert "".join(parts) == text, parts
    assert "shall" in parts and "provide" in parts, ("each word is a run of its own", parts)
    from openpyxl import Workbook
    wb = Workbook(); wb.active["A1"] = v; wb.active["A2"] = W.xlsx_value("  shall provide", cfg)
    p = os.path.join(tempfile.mkdtemp(), "m.xlsx"); wb.save(p)
    x = zipfile.ZipFile(p).read("xl/worksheets/sheet1.xml").decode()
    bare = re.findall(r"<t>(\s*)</t>", x)
    assert not bare, ("runs Excel reads as empty", bare)
    from openpyxl import load_workbook
    got = load_workbook(p, rich_text=True).active["A1"].value
    assert str(got) == text, str(got)
    print("xlsx spaces ok")


if __name__ == "__main__":
    run()
