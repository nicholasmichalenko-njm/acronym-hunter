"""4.144.1 (his words 2026-12-07: "why does it say page not known yet when I asked to add the page number? None of the
options are actually showing the page number that this find was on"), offscreen.

Before: a Word file's page copy was made only when one of its finds was looked at in the preview, so the acronym
report said "page not known yet" for every Word place of a file not yet previewed, and a preview outside an effort
(Check first use) had no folder for a copy at all. Now the report has Word make every missing copy first, a preview
with no effort folder uses this PC's own page copies folder, and a copy Word cannot make is said with its reason.
Word is stood in for by a PDF written here from the file's own paragraphs. Fictional (Kestrel) content."""
import csv, os, re, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import office_pdf as OP
import wordpages as WPG
import wordplace as WP
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def pdf(path, pages):
    """Pages of lines (Helvetica), as Word's page copy would hold them."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines in pages:
        esc = [l.encode("latin-1", "replace").decode("latin-1").replace("\\", " ").replace("(", "\\(").replace(")", "\\)") for l in lines]
        body = "BT /F1 9 Tf 36 760 Td 11 TL " + " ".join(f"({l}) Tj T*" for l in esc) + " ET"
        objs.append(f"<< /Length {len(body.encode('latin-1'))} >>\nstream\n{body}\nendstream")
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


PER_PAGE = 4
made = []


def word(paths, folder):
    """Stands in for Word: the copy's pages hold the file's paragraphs, PER_PAGE to a page."""
    out = {}
    for p in paths:
        made.append(p)
        texts = [q["text"][:150] for q in WP.paragraphs(p) if q["text"].strip()]
        os.makedirs(folder, exist_ok=True)
        c = OP.copy_path(p, folder)
        pdf(c, [texts[i:i + PER_PAGE] for i in range(0, len(texts), PER_PAGE)] or [[""]])
        out[p] = c
    return out


src = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")
doc = os.path.join(tmp, "Kestrel_Technical_Volume.docx"); shutil.copy(src, doc)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([])
from skqt import design as theme
theme.apply(app)
from skqt.mainwin import MainWindow
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
tw = w.open_tool("acronyms"); app.processEvents()
tw.page.scan([doc])
t0 = time.time()
while tw.page.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = tw.page.session
word_locs = [x for d in s.results.values() for x in d.get("locations", []) if WP.SPAN.search(x)]
check("the scan found terms in the Word file's paragraphs", len(word_locs) > 3, len(word_locs))

# ---- the acronym report, no find looked at first: every Word place says its page
tw.page.copy_maker = word
rep = tw.page.export(os.path.join(tmp, "report.csv"))
rows = list(csv.DictReader(open(rep, encoding="utf-8-sig")))
places = [l for r in rows for l in r["Locations"].split("\n") if WP.SPAN.search(l)]
check("Word made the page copy before the report was written (once)", made == [doc], made)
check("every Word place in the report says its page", places and all(re.search(r", page \d+", l) for l in places),
      [l for l in places if ", page " not in l][:3])
check("no Word place in the report says page not known yet", not any(WPG.NOT_YET in l for l in places))
pg = sorted({int(l.rsplit(", page ", 1)[1].split()[0]) for l in places})
check("the places are on more than one page", len(pg) > 1, pg)

# ---- again: the copy is there, Word is not asked twice
made.clear()
tw.page.export(os.path.join(tmp, "report2.csv"))
check("an unchanged file's copy is used again (Word not asked)", made == [])

# ---- Word cannot make the copy: the place says why
doc2 = os.path.join(tmp, "Kestrel_Second_Volume.docx"); shutil.copy(src, doc2)
folder = os.path.join(tmp, "copies b")
WPG.make_copies([doc2], folder, maker=lambda ps, f: {p: RuntimeError("Microsoft Word is not installed on this PC") for p in ps})
loc2 = word_locs[0].replace("Kestrel_Technical_Volume.docx", "Kestrel_Second_Volume.docx")
said = WPG.page_label(doc2, loc2, folder)
check("a copy Word could not make: the place says why, not 'not known yet'",
      said == "page not known (Microsoft Word is not installed on this PC)", said)

# ---- a preview with no effort folder (Check first use): this PC's own page copies folder
from skqt.foundview import FoundView
pcf = WPG.pc_folder()
check("this PC's page copies folder is in Stationkeeper Data", pcf.startswith(os.environ["SK_DATA_DIR"]), pcf)
word([doc], pcf)
term = next(t for t, d in s.results.items() if any(WP.SPAN.search(x) for x in d.get("locations", [])) and len(t) > 1)
loc = next(x for x in s.results[term]["locations"] if WP.SPAN.search(x))
fv = FoundView(term, [loc], lambda n: doc); fv.show(); app.processEvents()
check("a preview outside an effort says the find's page", " page " in fv.where.text() and WPG.NOT_YET not in fv.where.text(),
      fv.where.text())
print(f"QT WORDPAGE 41441 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
