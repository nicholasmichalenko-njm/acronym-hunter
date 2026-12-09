"""4.168.3 (NU1, with his words of 2026-12-09 12:58 MT: "clicking show where it was found does not accurately take me
to the spot ... I don't need it to take me to that page but knowing where it was found section wise and page wise could
be helpful"). Each place a term is found, said by its file, its section and its page, and the line the preview shows
while stepping through them: "3 of 12: file, section, p. 17". Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrwhere as WH

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


W = "Kestrel_Technical_Volume.docx (section '3.1.4 Ground Segment', para 40-44)"
pages = {W: "page 17"}
pg = lambda loc: pages.get(loc, "")
check("a Word place: file, section, page (the page from Word's page copy)", WH.parts(W, pg) == {"file": "Kestrel_Technical_Volume.docx",
      "section": "3.1.4 Ground Segment", "page": "p. 17", "in": ""}, WH.parts(W, pg))
check("... in one line", WH.line(W, pg) == "Kestrel_Technical_Volume.docx, 3.1.4 Ground Segment, p. 17", WH.line(W, pg))
check("... with no page copy yet, the page is left out, not guessed", WH.line(W) == "Kestrel_Technical_Volume.docx, 3.1.4 Ground Segment", WH.line(W))
check("a PDF page", WH.line("Kestrel_Program_Manual.pdf (p.3)") == "Kestrel_Program_Manual.pdf, p. 3", WH.line("Kestrel_Program_Manual.pdf (p.3)"))
check("a slide", WH.line("Kestrel_PDR_Briefing.pptx (Slide 4)") == "Kestrel_PDR_Briefing.pptx, slide 4", WH.line("Kestrel_PDR_Briefing.pptx (Slide 4)"))
check("a picture says so", WH.line("Kestrel_Program_Manual.pdf p.2 (Image)") == "Kestrel_Program_Manual.pdf, p. 2, in a picture",
      WH.line("Kestrel_Program_Manual.pdf p.2 (Image)"))
T = "Kestrel_Technical_Volume.docx (section '2. KEY PERFORMANCE PARAMETERS', table, para 11-20)"
check("a table says so", WH.line(T) == "Kestrel_Technical_Volume.docx, 2. KEY PERFORMANCE PARAMETERS, in a table", WH.line(T))
check("text before the first heading has no section", WH.line("Kestrel_Notes.docx (para 1-3)") == "Kestrel_Notes.docx", WH.line("Kestrel_Notes.docx (para 1-3)"))
check("an OCR fix noted after the place is not part of it", WH.line("Kestrel_Program_Manual.pdf (p.3) [OCR fix: S0W to SOW]") == "Kestrel_Program_Manual.pdf, p. 3")
check("stepping: which use of how many", WH.step(3, 12, W, pg) == "3 of 12: Kestrel_Technical_Volume.docx, 3.1.4 Ground Segment, p. 17", WH.step(3, 12, W, pg))
check("... one file only: the file's name is left out", WH.step(1, 2, W, pg, one_file=True) == "1 of 2: 3.1.4 Ground Segment, p. 17", WH.step(1, 2, W, pg, one_file=True))
locs = ["Kestrel_Program_Manual.pdf (p.3)", W, "Kestrel_Program_Manual.pdf (p.2)", "Kestrel_Program_Manual.pdf (p.10)", W]
check("the uses in reading order, file by file, each place once", WH.ordered(locs) == ["Kestrel_Program_Manual.pdf (p.2)", "Kestrel_Program_Manual.pdf (p.3)",
      "Kestrel_Program_Manual.pdf (p.10)", W], WH.ordered(locs))
check("every use as lines, for the list's side", WH.lines(locs, pg) == ["Kestrel_Program_Manual.pdf, p. 2", "Kestrel_Program_Manual.pdf, p. 3",
      "Kestrel_Program_Manual.pdf, p. 10", "Kestrel_Technical_Volume.docx, 3.1.4 Ground Segment, p. 17"], WH.lines(locs, pg))
n = sum(checks)
print(f"WHERE 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
