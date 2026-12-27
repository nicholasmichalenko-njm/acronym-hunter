"""4.298.0 (BD-A): a skip is kept in the effort's work record, by its words, not in the sheet's skips.
3.54.0 Technical Edit in its own space, offscreen: a draft reviewed on Unfiled; filters; the selected finding shown;
Accept, Skip here (kept for the next review), Skip in this effort (the rule off), Add to the style sheet (a term, a word);
Make the edited copy (tracked changes, the draft unchanged); readability by section; the style sheet's terms, rules and
words, exported for authors; Copy review from Quick tools; Technical Edit in the menu. Fictional content."""
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": Drafts has Customer's acronyms after Acronyms.
# 4.114.0: checks rewritten for Acronyms as its own menu item (Head start, Our drafts) and Drafts opening on Status, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
import hashlib, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
import docxw, unfiled as UF, zipfile
d = docxw.Doc()
d.heading("2.1 Kestrel Operations", 2)
d.para("The the operations team staffs the ground station around the clock with 4 controllers.")
d.para("Telemetry reaches the web site within seconds, and the website archives it for the client.")
d.para("The anomly process was reviewed by the board, and the tracking tool logs each fault.")
draft = os.path.join(tmp, "Kestrel Volume II.docx"); d.save(draft)
before = hashlib.sha256(open(draft, "rb").read()).hexdigest()

from skqt import mainwin as MW
te = MW.TABS["techedit"]   # MP1: one Effort entry, Technical Editing, its three pages tabs
check("4.229.0 (TE1): Copy review, Style sheet and Readability are Technical Editing's (MP1: its tabs), not a Drafts tab",
      te == [("techedit", "Copy Review"), ("stylesheet", "Style Sheet"), ("readability", "Readability"), ("truth", "Facts and Numbers")]   # 4.355.0 (LU-1)
      and "techedit" not in [k for k, _t in MW.TABS["drafts"]] and ("techedit", "Technical Editing") in dict(MW.RAIL)["Effort"], te)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
check("4.51.0 from the menu with nothing open: Technical Edit's page, and no Unfiled opened", w.ws is None and w.stack.currentWidget() is pg
      and w.efforts.get(UF.NAME) is None)
w.work_on(UF.NAME); w.rail_go("techedit"); app.processEvents()      # a workspace to review in
found = pg.add_files([draft], run=True)
rules = {f["rule"] for f in found}
check("Review: findings for the draft", {"doubled", "numbers_small", "variants", "passive", "customer_terms", "spelling"} <= rules, rules)
check("... the table lists them, Fix and Check", pg.t.rowCount() == len(found) and "Fix" in pg.sum.text())
w.rail_go("readability"); app.processEvents()
rp = w.readability_page
check("Readability, its own page: the draft offered, read by section", rp.draft.findData(draft) >= 0 and rp.read(draft)
      and rp.t.rowCount() == 1 and rp.t.item(0, 0).text() == "2.1 Kestrel Operations" and "1 section" in rp.sum.text())
w.rail_go("techedit"); app.processEvents()
pg.f_level.setCurrentText("Fix")
check("filter: Fix only", pg.t.rowCount() == sum(1 for f in found if f["level"] == "Fix") and pg.t.rowCount() > 0)
pg.f_level.setCurrentText("Fix and Check")


def row_of(rid):
    return next(i for i in range(pg.t.rowCount()) if next(f for f in pg.found if f["key"] == pg.t.item(i, 0).data(0x0100))["rule"] == rid)


pg.t.selectRow(row_of("doubled")); app.processEvents()
check("the selected finding: its sentence with the words marked, the suggestion", "The the" in pg.detail.toPlainText()
      and "Suggested: The" in pg.detail.toPlainText())
check("Accept", pg.mark("Accepted") == 1 and pg.b_copy.isEnabled())
pg.t.selectRow(row_of("numbers_small")); pg.mark("Accepted")
pg.t.selectRow(row_of("passive")); app.processEvents()
pkey = pg.selected()[0]["key"]
pg.mark("Skipped")
check("Skip here: kept for the next review", any(a["st"] == "Skipped" for a in pg.rec().answers(pg.place(draft))) and not any(f["key"] == pkey for f in pg.run()))
pg.t.selectRow(row_of("customer_terms")); app.processEvents()
pg.rule_off()
check("Skip in this effort: the rule off, and off on the next review", "customer_terms" in pg.sheet()["off"]
      and not any(f["rule"] == "customer_terms" for f in pg.run()))
pg.t.selectRow(row_of("spelling")); app.processEvents()
word = pg.selected()[0]["hit"]
pg.to_sheet()
check("Add to the style sheet: a word the spelling check did not know is known", word in pg.sheet()["words"]
      and not any(f["rule"] == "spelling" and f["hit"] == word for f in pg.run()))
pg.t.selectRow(row_of("variants")); app.processEvents()
pg.to_sheet()
check("... a term: the written form flagged, the right one suggested", pg.sheet()["terms"].get("web site") == "website")
for f in pg.found:
    if f["rule"] in ("doubled", "numbers_small"):
        pg.status[f["key"]] = "Accepted"
out = pg.make_copy(os.path.join(tmp, "edited.docx"))
z = zipfile.ZipFile(out)
doc = z.read("word/document.xml").decode("utf-8")
check("Make the edited copy: tracked changes and comments", out and "<w:del " in doc and "<w:ins " in doc and "word/comments.xml" in z.namelist())
check("... the draft is unchanged", hashlib.sha256(open(draft, "rb").read()).hexdigest() == before)
w.rail_go("stylesheet"); app.processEvents()
pg = w.stylesheet_page
check("Style sheet, its own page: terms and words; rules on or off say how many and open Rules (4.244.0, RU2)",
      w.stack.currentWidget() is pg and pg.terms.rowCount() == 1 and pg.words.count() == 1 and "off in this effort" in pg.rules_said.text(),
      pg.rules_said.text())
pg.add_term("Kestrel bus", "Kestrel spacecraft bus")
check("... Add a term", pg.sheet()["terms"].get("kestrel bus") == "Kestrel spacecraft bus" and pg.terms.rowCount() == 2)
rp = pg.open_rules(); app.processEvents()
check("... Open Rules: the Writing tab for this effort", w.stack.currentWidget() is w.rules_page and rp.view.scope == "effort"
      and rp.view.tab == "Technical Editing")
rp.view.select("customer_terms"); rp.view.switch(True)
check("... a rule turned back on there is on in the style sheet", "customer_terms" not in pg.sheet()["off"])
w.rail_go("stylesheet"); app.processEvents()
sp = pg.export_sheet(os.path.join(tmp, "Style sheet.docx"))
txt = zipfile.ZipFile(sp).read("word/document.xml").decode("utf-8")
check("Export the style sheet: a Word file for authors", "Kestrel spacecraft bus" in txt and "one to nine spelled out" in txt)
# Quick tools
from skqt import toolshome as TH
check("Copy review is offered for a Word file on Quick tools", "copyreview" in {k for k, _t in TH.uses_for([draft])}
      and "copyreview" not in {k for k, _t in TH.uses_for([os.path.join(tmp, "x.pdf")])})
w.go("tools"); app.processEvents()
pg = w.techedit_page
pg.found = []
check("... and runs Technical Edit on it", w.tools_page.files_in([draft], use="copyreview", home=("new_effort", "Kestrel review", tmp)) == "copyreview"
      and w.stack.currentWidget() is pg and pg.found)
check("Technical Edit has a Guide topic", "techedit" in __import__("skqt.guide", fromlist=["TOPIC"]).TOPIC)
w.close()
n = sum(checks)
print(f"QT TECHNICAL EDIT {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
