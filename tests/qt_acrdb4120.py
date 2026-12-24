"""4.120.0 the whole list checked against the Acronym Database (his words, 2026-12-05: "cross ref with a acronym
database I have and suggest too"), offscreen in the Acronym Finder: the terms the database holds one meaning for are
added in one click, named with the reason; a term the customer spells out is left to the customer's link (the
customer's meaning wins); a meaning in the list that is none of the database's is counted and shown on its own; Show all
puts every row back. Units and symbols keep their Unicode characters. Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrsuggest as AS
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrdbcheck as DBC

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- the rules, on their own
R = {"KGS": {"in_db": True, "definitions": ["Kestrel Ground Segment"]},
     "KSF": {"in_db": True, "definitions": ["Kestrel Support Facility"], "customer_definitions": ["Kestrel Service Facility"]},
     "MOC": {"in_db": True, "definitions": ["Mission Operations Center", "Maintenance Operations Center"]},
     "µm": {"in_db": True, "definitions": ["micrometre"], "category": "Unit"},
     "KTV": {"in_db": True, "definitions": ["Kestrel Test Vehicle"], "effort": "In the list", "list_definition": "Kestrel Trial Vehicle"},
     "KRL": {"in_db": True, "definitions": ["Kestrel Rocket Lab"], "effort": "In the list", "list_definition": "Kestrel rocket-lab"},
     "XQ": {"in_db": False, "definitions": []},
     "KXX": {"in_db": True, "definitions": ["Kestrel X"], "excluded": True}}
check("one click adds the terms the database holds exactly one meaning for", AS.one_database(R) == ["KGS", "µm"], AS.one_database(R))
check("... a symbol or unit keeps its character and its meaning", AS.database_meaning(R["µm"]) == "micrometre")
dif = AS.differs_from_database(R)
check("a list meaning that is none of the database's differs; the customer's one meaning too",
      set(dif) == {"KTV", "KSF"} and dif["KTV"] == ("Kestrel Trial Vehicle", ["Kestrel Test Vehicle"]), dif)
check("case, hyphens and punctuation are not a difference", "KRL" not in dif)

# ---- on the page
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
tw = w.open_tool("acronyms"); app.processEvents()
pg = tw.page
base = {"status": "", "count": 1, "locations": ["Kestrel Volume 2.docx (para 3)"], "category": "Acronym"}
for t, d in R.items():
    pg.session.results[t] = dict(base, **d)
pg.fill(); app.processEvents()
txt = pg.bulk.text()
check("the line names the database's terms and why", "Add 2 with one meaning in your database" in txt and "KGS" in txt
      and "µm" in txt and "does not spell" in txt, txt)
check("QF5 (4.149.0): the line no longer counts the meanings that differ", "differ from your database" not in txt, txt)
from skqt import acrlayout as ALY
i = pg.show_box.findData(ALY.DBDIFF)
check("... in the Finder it is a Show choice, Meanings not in the Acronym Database", i >= 0)
pg.show_box.setCurrentIndex(i); pg.show_box.activated.emit(i); app.processEvents()
check("picked, it shows only the terms that differ", sorted(pg.terms) == ["KSF", "KTV"] and pg.show_box.currentIndex() == i, pg.terms)
pg.show_box.setCurrentIndex(0); pg.show_box.activated.emit(0); app.processEvents()
check("Show: every term shows every row again", pg.only is None and len(pg.terms) > 2, pg.terms)
added = DBC.act(pg, "adddb"); app.processEvents()
r = pg.session.results
check("Add: each goes in the list with the database's meaning", added == ["KGS", "µm"] and r["KGS"].get("effort") == "In the list"
      and r["µm"].get("effort") == "In the list", {t: (r[t].get("effort"), r[t].get("selected_definition")) for t in added})
from skqt import acrlayout as _AL
check("... each with that meaning", any(t == "KGS" and m == "Kestrel Ground Segment" for t, m in _AL.list_entries(pg.session)),
      [x for x in _AL.list_entries(pg.session) if x[0] in ("KGS", "µm")])
check("... and the line no longer offers them", "with one meaning in your database" not in pg.bulk.text(), pg.bulk.text())
check("the customer's term is not added from the database", not r["KSF"].get("effort"))

print(f"QT ACRDB 4120 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
