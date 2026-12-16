"""RG-A offscreen (open item 183). Nicholas, 2026-12-16 10:58 MT: "For some items, I have potential definitions that I
want to add but still need them reviewed. Can I have select items highlighted in green upon exportn so they are flagged
as needing review". His cards: RG1 "Author review turns green", RG2 "The list's Word and Excel", RG3 "The whole row".
A term marked Author review (acrreview) is a green row (C6EFCE, every cell) in each Word list and in the workbook's
Acronym list tab that Export the list... writes, and in Choose columns and volumes... and Every effort's list...; the
About this list tab says what green means; a cleared mark exports plain. Fictional content (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
import acrreview as AR
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


GREEN = "C6EFCE"
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_green.docx")
d = Document()
for ln in ("The Kestrel Ground Station (KGS) sends to the KTV link.", "The KRP plan and the KGS team own the KTV tests."):
    d.add_paragraph(ln)
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
check("the scan found the terms", {"KGS", "KTV", "KRP"} <= set(s.results), sorted(s.results))
s.add(["KGS"], "Kestrel Ground Station"); s.add(["KTV"], "Kestrel Test Vehicle"); s.add(["KRP"], "Kestrel Range Plan")
ap.fill(); app.processEvents()
AR.mark(w.ws, "KTV", "Kestrel Test Vehicle")
check("KTV is marked Author review", AR.is_marked(w.ws, "KTV"))

import openpyxl, docx as DX
from docx.oxml.ns import qn


def word_rows(made):
    out = {}
    for p in made:
        if p.endswith(".docx"):
            for t in DX.Document(p).tables:
                for r in t.rows[1:]:
                    fills = []
                    for c in r.cells:
                        sh = c._tc.tcPr.find(qn("w:shd")) if c._tc.tcPr is not None else None
                        fills.append(sh.get(qn("w:fill")) if sh is not None else None)
                    out[r.cells[0].text] = fills
    return out


def xl_rows(path, sheet):
    ws = openpyxl.load_workbook(path)[sheet]
    out = {}
    for row in ws.iter_rows(min_row=2):
        out[str(row[0].value)] = [(c.fill.fgColor.rgb or "")[-6:] if c.fill and c.fill.fill_type == "solid" else None for c in row]
    return out


out = os.path.join(tmp, "out"); os.makedirs(out)
made = w.acrlist_page.export(folder=out, scope="whole") or []
wr = word_rows(made)
check("Word: the Author review row is green, every cell", wr.get("KTV") == [GREEN, GREEN], wr)
check("... the other rows are plain", wr.get("KGS") == [None, None] and wr.get("KRP") == [None, None], wr)
xp = next(p for p in made if p.endswith(".xlsx"))
xr = xl_rows(xp, "Acronym list")
check("Excel: the Author review row is green, every cell", xr.get("KTV") and set(xr["KTV"]) == {GREEN}, xr.get("KTV"))
check("... the other rows are plain", set(xr.get("KGS") or [1]) == {None} and set(xr.get("KRP") or [1]) == {None}, xr)
check("... the header row keeps its look (not green)",
      all(not (c.fill and c.fill.fill_type == "solid") for c in openpyxl.load_workbook(xp)["Acronym list"][1]))
check("... no new column: the colour is the flag", [c.value for c in openpyxl.load_workbook(xp)["Acronym list"][1]][:2] == ["Term", "Definition"]
      and "Author review" not in [c.value for c in openpyxl.load_workbook(xp)["Acronym list"][1]])
about = [list(r) for r in openpyxl.load_workbook(xp)["About this list"].iter_rows(values_only=True)]
check("About this list says what green means", ["Green rows", "The meaning is marked Author review and not confirmed yet"] in about, about)
check("... the rows stay in A to Z with their meanings", list(wr) == ["KGS", "KRP", "KTV"], list(wr))

from skqt import effortlistextras as LX
for ext in ("xlsx", "docx"):
    px = os.path.join(out, "picked." + ext)
    LX.export_picker(w.acrlist_page, path=px, columns=["Term", "Definition", "Status"])
    if ext == "xlsx":
        pr = xl_rows(px, "Acronyms")
        check("Choose columns and volumes... (Excel): the same row green", set(pr.get("KTV") or [None]) == {GREEN}
              and set(pr.get("KGS") or [1]) == {None}, pr)
    else:
        pr = word_rows([px])
        check("Choose columns and volumes... (Word): the same row green", pr.get("KTV") == [GREEN, GREEN] and pr.get("KGS") == [None, None], pr)
ax = os.path.join(out, "all.xlsx")
LX.export_all(w.acrlist_page, path=ax)
ar = xl_rows(ax, "Kestrel")
check("Every effort's list...: the effort's own marked row green", set(ar.get("KTV") or [None]) == {GREEN} and set(ar.get("KGS") or [1]) == {None}, ar)

AR.clear(w.ws, "KTV")
made = w.acrlist_page.export(folder=out, scope="whole") or []
wr = word_rows(made)
xr = xl_rows(next(p for p in made if p.endswith(".xlsx")), "Acronym list")
check("the mark cleared: the next export writes the row plain (Word)", wr.get("KTV") == [None, None], wr)
check("... and plain in Excel", set(xr.get("KTV") or [1]) == {None}, xr.get("KTV"))
w.close()
n = sum(checks)
print(f"QT REVIEW GREEN 42080 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
