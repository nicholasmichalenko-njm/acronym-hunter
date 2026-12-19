"""4.227.0 offscreen (his words 2026-12-19 02:22 UTC: "when I'm reviewing the effort list (which is a representation of
what the exported list will look like), everything is in proper alphabetical order ... what I'm seeing is in
alphabetical order, like it is in the application"). The Lists tab, the exported Word list and workbook, and the
effort workbook's Acronyms tab hold the terms in one order: acrtypelists.sort_key (letters, case, periods, hyphens and
spaces ignored; a Greek letter by its English name; another symbol by its meaning's first word). Before this the Lists
tab sorted the plain way (str.casefold), so a symbol, a Greek letter or a term with a period or hyphen stood in a
different place in the app than in the export. Fictional content (the Kestrel program)."""
import os, sys, tempfile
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
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
import acrtypelists as AL
import effortbookacr as EBA
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


ROWS = [("Ω", "ohm", "Symbol"), ("°", "degree", "Symbol"), ("dB", "decibel", "Unit"),
        ("TT&C", "Telemetry, Tracking and Command", "Acronym"), ("approx.", "approximately", "Abbreviation"),
        ("α", "angle of attack", "Symbol"), ("KSE", "Kestrel Space Element", "Acronym"),
        ("e.g.", "for example", "Abbreviation"), ("±", "plus or minus", "Symbol"),
        ("E-O", "Electro-Optical", "Acronym"), ("EA", "Environmental Assessment", "Acronym"),
        ("ECO", "Engineering Change Order", "Acronym"), ("kg", "kilogram", "Unit"), ("KGS", "Kestrel Ground Station", "Acronym"),
        ("Kbps", "kilobits per second", "Unit"), ("I&T", "Integration and Test", "Acronym"), ("IT", "Information Technology", "Acronym")]
WANT = [t for t, m, _ty in sorted(ROWS, key=lambda r: AL.sort_key(r[0], r[1]))]

cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel")
for t, m, ty in ROWS:
    L0.add_or_update(t, Definition=m, Status="In the list", Type=ty)
L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
s = w.acronym_page.session
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
lp.fill(); app.processEvents()

check("the plain way and the list's way differ for these terms (the test can fail)", WANT != sorted(WANT, key=str.casefold))
check("the Lists tab is in the exported list's order", lp.terms == WANT, lp.terms)
shown = [lp.table.item(i, 0).text() for i in range(lp.table.rowCount())]
check("... row by row on the screen", shown == WANT, shown)

out = os.path.join(tmp, "out"); os.makedirs(out)
made = s.export_effort_lists(folder=out, scope="whole") or []
import openpyxl
from docx import Document
xl = next((p for p in made if p.endswith(".xlsx")), None)
col = [r[0] for r in openpyxl.load_workbook(xl).active.iter_rows(min_row=2, values_only=True)] if xl else []
check("the exported workbook is in the same order as the Lists tab", col == lp.terms, col)
dx = next((p for p in made if p.endswith(".docx")), None)
wd = [r.cells[0].text for r in Document(dx).tables[0].rows[1:]] if dx else []
check("the exported Word list is in the same order as the Lists tab", wd == lp.terms, wd)

items = [{"term": t, "definition": m} for t, m, _ty in reversed(ROWS)]
got = [x["term"] for x in sorted(items, key=EBA.TABS[0].order)]
check("the effort workbook's Acronyms tab is in the same order", got == WANT, got)

print(f"QT LISTORDER 42270 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
