"""4.168.3 offscreen (VS1 and AR1 on the list). VS1 (Nicholas 2026-12-09 11:16 MT: "there needs to be a visual difference
between items identified as acronyms abbs and units and those with or without a definition"; cards T20 "A small letter
tag" and T21 "Hollow until defined"): a two-letter tag AC, AB, UN or SY before the term, its full word on hover; filled
with a definition, an outline without, and the Definition cell reads No definition yet in grey italics. Never by color
alone. AR1 (11:19 MT: "set a definition for an item and tag it as author review"; card T22): the Author review mark on
the term's row with Clear, Show: Author review, and the tick in the define pass. Fictional content (Kestrel)."""
import csv, os, sys, tempfile, time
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
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication, QCheckBox, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrtag as TG, acrdefineui as DU, acrlistbar as LB, effortlistpage as ELP
import acrreview as AR, acrflags as FL
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


check("4.169.0 (his words, 2026-12-09 17:18 MT): the tags read Acro, Abb, Unit, Sym, by the type's first word", [TG.tag_of(x) for x in ("Acronym", "Abbreviation", "Unit", "Symbol", "Acronym (Candidate)", "unit")]
      == ["Acro", "Abb", "Unit", "Sym", "Acro", "Unit"])
check("... no type yet, no tag", TG.tag_of("") == "" and TG.tag_of("Designator") == "" and TG.tag_of(None) == "")
check("... the hover text is the full word and says whether it is defined", TG.tip("Unit", True) == "Unit" and TG.tip("Unit", False) == "Unit, no definition yet"
      and TG.tip("", False) == "No definition yet" and TG.tip("", True) == "")

os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    wr.writerow(["KGS", "Kestrel Ground Station", "Acronym", "Include"])
    wr.writerow(["KTV", "Kestrel Test Vehicle", "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_marks.docx")
d = Document()
d.add_paragraph("The KGS team and the KTV crew test the KQZ panel at 28 VDC.")
d.save(doc)
app = QApplication([]); D.apply(app)


def ink(filled, theme_bg):
    """How much of a drawn tag differs from the cell behind it."""
    im = QImage(60, 24, QImage.Format_ARGB32); im.fill(QColor(theme_bg))
    p = QPainter(im); TG.paint(p, QRect(2, 2, 56, 20), "AC", filled); p.end()
    bg = QColor(theme_bg).rgb()
    return sum(1 for x in range(60) for y in range(24) if im.pixel(x, y) != bg), im


f_n, f_im = ink(True, D.tokens()["surface"] if "surface" in D.tokens() else "#ffffff")
h_n, h_im = ink(False, D.tokens()["surface"] if "surface" in D.tokens() else "#ffffff")
check("a filled tag and an outlined tag are both drawn, and differ in shape, not only in color", f_n > h_n * 1.3 > 0, (f_n, h_n))
check("the tag's width leaves room for the term", 0 < TG.width(app.font()) <= 56, TG.width(app.font()))
for light in (True, False):
    t = D.tokens()
    fg, bg = TG.colors(True, dark=not light)
    check(f"contrast of the filled tag's letters, {'light' if light else 'dark'} theme, at least 4.5 to 1", TG.contrast(fg, bg) >= 4.5, TG.contrast(fg, bg))
    edge, cell = TG.colors(False, dark=not light)
    check(f"... and of the outlined tag against the cell, {'light' if light else 'dark'} theme", TG.contrast(edge, cell) >= 4.5, TG.contrast(edge, cell))

w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
s.add(["KGS", "KTV", "KQZ", "VDC"])
s.effort.add_or_update("KTV", change_note="test", Definition="")
s.effort.add_or_update("KQZ", change_note="test", Definition="", Type="")
s.effort.add_or_update("VDC", change_note="test", Definition="volts, direct current", Type="Unit")
s._save_effort_list(); s.apply_effort()
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
lp.f_status.setCurrentText("All statuses"); app.processEvents()
cell = lambda t, c: lp.table.item(lp.terms.index(t), c)
check("the term's cell still reads the term alone", cell("KGS", 0).text() == "KGS")
check("a defined acronym: tag Acro, filled", cell("KGS", 0).data(TG.TAG) == "Acro" and cell("KGS", 0).data(TG.FILLED) is True
      and cell("KGS", 0).toolTip().startswith("Acronym"), (cell("KGS", 0).data(TG.TAG), cell("KGS", 0).data(TG.FILLED)))
check("a unit: tag Unit", cell("VDC", 0).data(TG.TAG) == "Unit" and cell("VDC", 0).data(TG.FILLED) is True)
check("an acronym with no definition: the same tag, outlined", cell("KTV", 0).data(TG.TAG) == "Acro" and cell("KTV", 0).data(TG.FILLED) is False
      and "no definition yet" in cell("KTV", 0).toolTip(), cell("KTV", 0).toolTip())
check("a term with no type yet has no tag", cell("KQZ", 0).data(TG.TAG) in ("", None), cell("KQZ", 0).data(TG.TAG))
check("the term column draws the tag", isinstance(lp.table.itemDelegateForColumn(0), TG.TagDelegate))
dq = cell("KQZ", 1)
check("with no definition and no known meaning the Definition cell reads No definition yet, grey and italic", dq.text() == "No definition yet"
      and dq.font().italic() and dq.foreground().color() == D.color("faint"), dq.text())
check("... a known meaning is still shown as a suggestion there", cell("KTV", 1).text().startswith("Suggested: "), cell("KTV", 1).text())
check("... the workbook's definition stays empty", not (E.EffortList(LIST).load().rows["KQZ"].get("Definition") or "").strip())

# ---- AR1
acts = [t for t, _f in LB.row_actions(lp)]
check("the row has Author review and Clear Author review", "Author review" in acts and "Clear Author review" in acts and acts == list(LB.ROW), acts)
check("Show has Author review", ELP.REVIEW == "Author review" and lp.f_status.findText("Author review") >= 0)
lp.select(["KGS"]); app.processEvents()
dict(LB.row_actions(lp))["Author review"](); app.processEvents()
check("Author review on the row marks the term, with its definition", AR.is_marked(w.ws, "KGS") and AR.marked(w.ws)["KGS"]["note"] == "Kestrel Ground Station", AR.marked(w.ws))
check("... the row says so by its color (4.187.9: purple, in the legend; was a word in Notes)",
      cell("KGS", 1).background().color().getRgb()[:3] == ELP.ROWFILL[ELP.REVIEW], cell("KGS", 1).background().color().getRgb())
lp.f_status.setCurrentText("Author review"); app.processEvents()
check("... Show: Author review lists it alone", lp.terms == ["KGS"], lp.terms)
lp.f_status.setCurrentText("Flagged"); app.processEvents()
check("... it is among the flagged terms", "KGS" in lp.terms, lp.terms)
lp.f_status.setCurrentText("No definition yet"); app.processEvents()
lp.select(["KTV"]); app.processEvents()
tick = lp.others_view.findChild(QCheckBox)
check("the define pass has the Author review tick", tick is not None and tick.text() == "Author review" and not tick.isChecked())
tick.setChecked(True)
DU.take(lp, 1); app.processEvents()
check("ticked, a pick writes the definition and marks the term", E.EffortList(LIST).load().rows["KTV"]["Definition"] == "Kestrel Test Vehicle"
      and AR.is_marked(w.ws, "KTV") and AR.marked(w.ws)["KTV"]["note"] == "Kestrel Test Vehicle", AR.marked(w.ws))
check("... the tick is off again for the next term", lp.others_view is None or not lp.others_view.findChild(QCheckBox).isChecked())
lp.f_status.setCurrentText("All statuses"); app.processEvents()
lp.select(["KGS"]); app.processEvents()
dict(LB.row_actions(lp))["Clear Author review"](); app.processEvents()
check("Clear Author review on the row takes the mark off", not AR.is_marked(w.ws, "KGS") and AR.is_marked(w.ws, "KTV")
      and not cell("KGS", 5).text().startswith("Author review"))
check("the exported list still includes a marked term", "KTV" in E.EffortList(LIST).load().rows)
n = sum(checks)
print(f"QT LISTMARKS 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
