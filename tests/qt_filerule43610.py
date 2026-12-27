"""4.361.0 (G10, LU-3), offscreen: Checks in detail offers the words of the customer's file name rule; one press confirms the rule
and fills the field; what a person typed is kept with the effort. Fictional content."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
for name in ("Osprey", "Kestrel"):
    w.go("home"); app.processEvents()
    f = w.home_page.start; f.name.setText(name); f.saved.choose(tmp); f.create(); app.processEvents()
import docversions as DV
src = os.path.join(tmp, "Section L Instructions.docx")
import docxw
d = docxw.Doc(); d.heading("L.4 Files", 2)
d.para("File names shall follow the convention KES-26-R-0042_<Offeror Name>_Vol<Roman numeral>.pdf."); d.save(src)
from skqt.custdocs import Ctx
import docintake as DI
Ctx(w).lib.add(src, DI.read(src))
w.go("checks"); app.processEvents(); pg = w.checks_page; pg.refresh()
check("the rule is quoted", "KES-26-R-0042" in pg.naming.text(), pg.naming.text())
check("its words are offered, not yet held", pg.names_offer.isVisibleTo(pg) and "KES-26-R-0042 and Vol" in pg.names_offer.say.text() and pg.contain.text() == "",
      (pg.names_offer.say.text(), pg.contain.text()))
pg.names_offer.button.click(); app.processEvents()
check("one press fills the field", pg.contain.text() == "KES-26-R-0042, Vol", pg.contain.text())
row = next(r for r in pg._rows() if r["subject"] == "File naming")
check("... confirms the rule", bool(row["confirmed"]) and row["holds"], row)
check("... and the offer goes", not pg.names_offer.isVisibleTo(pg))
pg.contain.setText("KES-26-R-0042"); pg.contain.editingFinished.emit(); pg.refresh()
check("what a person types instead is kept", pg.contain.text() == "KES-26-R-0042" and w.ws.get("final_names") == "KES-26-R-0042")
w.open_effort("Osprey")
app.processEvents(); w.go("checks"); app.processEvents(); pg.refresh()
check("another effort does not take over the words", pg.contain.text() == "", pg.contain.text())
print(f"QT FILE RULE 43610 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if all(checks) else 1)
