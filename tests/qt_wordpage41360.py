"""4.136.0 (P1, claude/stationkeeper-acronyms-direction.md): page numbers for Word places, offscreen.

A Word place gets its page from the page copy Word makes on the PC (office_pdf, the effort's page copies folder): each
paragraph found on the copy's pages by its first words, in order. Said "page 2", or "page 2 (printed 2-2)" when the
footer prints another number; "page not known yet" before the copy is made. On the preview's place line and in the
acronym report's Locations. Word is stood in for by a PDF written here. Fictional (Kestrel) content."""
import csv, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw
import office_pdf as OP
import wordpages as WPG

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def pdf(path, pages):
    """Pages of lines, each page with its printed number in the footer (Helvetica)."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines, foot in pages:
        esc = [l.replace("(", "\\(").replace(")", "\\)") for l in lines]
        body = "BT /F1 11 Tf 72 740 Td 14 TL " + " ".join(f"({l}) Tj T*" for l in esc) + f" ET BT /F1 10 Tf 300 36 Td ({foot}) Tj ET"
        objs.append(f"<< /Length {len(body)} >>\nstream\n{body}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objs)} 0 R /Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(len(objs))
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    open(path, "wb").write(out)


P1 = ["Kestrel overview of the ground segment and its sites.", "The approach is set out in the pages that follow."]
P2 = ["The KGS router sends frames to the operations centre.", "Each pass is kept for ninety days."]
P3 = ["The KGS archive answers the customer's questions.", "Kestrel closes the section here."]
d = docxw.Doc()
for k, ps in enumerate((P1, P2, P3)):
    if k:
        d.page_break()
    for p in ps:
        d.para(p)
path = os.path.join(tmp, "Kestrel_Ground_Volume.docx"); d.save(path)
chunks = []
A.extract_docx(path, os.path.basename(path), lambda m: None, "", chunks)
locs = [lbl for lbl, text in chunks if "KGS" in text]
check("the scan names the passage with KGS", len(locs) == 1, [c[0] for c in chunks])
loc = locs[0]
folder = os.path.join(tmp, "page copies"); os.makedirs(folder)
check("before Word makes the page copy: page not known yet", WPG.page_label(path, loc, folder, "KGS") == "page not known yet")
check("a PDF place names its page already: nothing added", WPG.page_label(os.path.join(tmp, "x.pdf"), "x.pdf (p.3)", folder) == "")
pdf(OP.copy_path(path, folder), [(P1, "2-1"), (P2, "2-2"), (P3, "3")])
check("the find's page, with the number printed on it", WPG.page_label(path, loc, folder, "KGS") == "page 2 (printed 2-2)",
      WPG.page_label(path, loc, folder, "KGS"))
check("the second find in the same passage: its own page; a printed number that is the page's is said once",
      WPG.page_label(path, loc, folder, "KGS", 1) == "page 3", WPG.page_label(path, loc, folder, "KGS", 1))
check("a place's page with no term: its passage's first paragraph", WPG.page_label(path, loc, folder) == "page 1 (printed 2-1)",
      WPG.page_label(path, loc, folder))

# the acronym report
rep = os.path.join(tmp, "report.csv")
res = {"KGS": {"category": "Acronym", "count": 2, "status": "Needs Review", "selected_definition": "", "locations": [loc]}}
A.write_acronym_report(rep, ["KGS"], res, lambda t, d: "", WPG.with_page(lambda n: path if n == os.path.basename(path) else None, folder))
row = list(csv.DictReader(open(rep, encoding="utf-8-sig")))[0]
check("the acronym report's Locations say each Word place's page", row["Locations"].startswith(loc + ", page "), row["Locations"])

# the preview's place line
from PySide6.QtWidgets import QApplication
app = QApplication([])
from skqt.foundview import FoundView
fv = FoundView("KGS", [loc], lambda n: path, copies=lambda: folder); fv.show(); app.processEvents()
check("the preview's place line says the page", fv.where.text().endswith("page 2 (printed 2-2)"), fv.where.text())
fv.step(1); app.processEvents()
check("... and the next find's page", fv.where.text().endswith("page 3"), fv.where.text())
fv2 = FoundView("KGS", [loc], lambda n: path); fv2.show(); app.processEvents()
# 4.144.1: outside an effort the copy goes in this PC's folder; with Word on the PC it is being made meanwhile
check("outside an effort: page not known yet (or Word is making the copy)", fv2.where.text().endswith(("page not known yet", "page not known yet (Word is making the page copy)")), fv2.where.text())
print(f"QT WORDPAGE 41360 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)   # 4.144.1: the preview's page copy job (Word, on its own thread) can still run at exit; Qt's teardown then aborts (0xC0000409)
