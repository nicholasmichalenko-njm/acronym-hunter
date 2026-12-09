"""4.168.3 (SR1; Nicholas 2026-12-09 12:48 MT: "I also want a place to type in and search for a candidate found. It
should search the results and have a separate option to search the doc for that specific thing typed. Case
sensitive"). Two searches of what is typed: the found results (results: the terms written exactly so, capitals
counting, then the definitions either way), and the documents themselves (places: every passage of the files read
that holds exactly what is typed, capitals counting, in reading order, with how many times and the words around the
first). Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["AH_TEST"] = "1"
os.environ["SK_DATA_DIR"] = os.path.join(tempfile.mkdtemp(), "Stationkeeper Data")
import acrseek as SK
from docx import Document

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
a, b = os.path.join(tmp, "Kestrel_A.docx"), os.path.join(tmp, "Kestrel_B.docx")
d = Document()
d.add_heading("1. Development", 1)
d.add_paragraph("The DEV team and the Dev lead meet. DEV plans are kept by the dev group, and DEVs vary.")
d.add_heading("2. Ground", 1)
d.add_paragraph("The Kestrel Ground Station (KGS) has no development team of its own.")
d.save(a)
d = Document()
d.add_paragraph("A Dev kit is issued to each DEV member.")
d.save(b)


class S:
    scanned_paths = {"Kestrel_B.docx": b, "Kestrel_A.docx": a}
    results = {"DEV": {"selected_definition": "Development"}, "Dev": {"selected_definition": ""},
               "KGS": {"selected_definition": "Kestrel Ground Station"}, "DEVs": {"selected_definition": ""},
               "MDEV": {"selected_definition": "Mission Development"}}


s = S()
check("the results: the term written exactly so, capitals counting", SK.match("DEV", "DEV", "") and not SK.match("DEV", "Dev", ""))
check("... inside a longer term too", SK.match("DEV", "MDEV", "") and SK.match("DEV", "DEVs", ""))
check("... a definition is found either way", SK.match("ground", "KGS", "Kestrel Ground Station"))
check("... nothing typed finds everything", SK.match("", "KGS", ""))
check("results(s, typed): the terms, as the page will list them (Dev is also in two definitions)",
      SK.results(s, "Dev") == ["DEV", "Dev", "MDEV"] and SK.results(s, "DEV") == ["DEV", "DEVs", "MDEV"] and SK.results(s, "DEVs") == ["DEVs"],
      (SK.results(s, "Dev"), SK.results(s, "DEV")))
check("... 'dev' finds no term (none is written so), only the definitions that hold it",
      SK.results(s, "dev") == ["DEV", "MDEV"], SK.results(s, "dev"))

h = SK.places(s, "DEV")
check("the documents: every passage that holds exactly DEV, capitals counting, file by file in reading order",
      [(x["file"], x["n"]) for x in h] == [("Kestrel_A.docx", 3), ("Kestrel_B.docx", 1)], h)
check("... each with its place as the reader writes it (the preview opens it)", h[0]["loc"].startswith("Kestrel_A.docx (section '1. Development'"), h[0])
check("... and the words around the first", "DEV team" in h[0]["around"], h[0])
check("Dev is its own search (the heading's Development holds it too)",
      [(x["file"], x["n"]) for x in SK.places(s, "Dev")] == [("Kestrel_A.docx", 2), ("Kestrel_B.docx", 1)], SK.places(s, "Dev"))
check("words, not only terms: 'development team'", [x["loc"].split("(")[1][:20] for x in SK.places(s, "development team")] == ["section '2. Ground',"],
      SK.places(s, "development team"))
check("nothing typed, or nothing there: no places", SK.places(s, "  ") == [] and SK.places(s, "KQZ") == [])
check("how many, in words", SK.said(h, "DEV") == "DEV is written 4 times in 2 passages of the files read."
      and SK.said([], "KQZ") == "KQZ is not written in the files read (capitals count; words inside pictures are not searched)."
      and SK.said(SK.places(s, "development team"), "development team") == "development team is written 1 time in 1 passage of the files read.",
      (SK.said(h, "DEV"), SK.said([], "KQZ")))
check("the places, as the preview takes them", SK.locs(h) == [x["loc"] for x in h])
os.remove(b)
check("a file that is gone is passed over", [(x["file"]) for x in SK.places(s, "DEV")] == ["Kestrel_A.docx"])
n = sum(checks)
print(f"SEEK 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
