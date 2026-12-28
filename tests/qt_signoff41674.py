"""SF1 and SF2 (4.167.4; his hands-on sign-off of acronyms, 2026-12-08). SF1: "I clicked on a found SoH and the
Candidate filled was SOH ... the square stayed yellow": where SOH and SoH are both found, a click on SoH selects SoH,
and adding SOH leaves SoH to decide. SF2: "THe finder found OC but it was part of OC-N. I cant seem to select the full
OC-N": selecting OC-N in the text offers OC-N as the term, and adding it makes OC part of OC-N here. Offscreen; invented
terms in a fictional document."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP, docxw
OP.available = lambda: False
from PySide6.QtGui import QTextCursor
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB
import acrpages as AG

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
DOC = os.path.join(tmp, "Kestrel Link Plan.docx")
d = docxw.Doc(); d.heading("Links", 1)
d.rich([("The SOH packet carries the battery State of Health (SoH). The SoH drops slowly. The OC-Nx link closes each pass, as OC-N does. Read the WARNING before the pass.", None)])
d.save(DOC)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
ap.scan([DOC])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
check("SOH and SoH both found", "SOH" in s.results and "SoH" in s.results, sorted(s.results))
op.go(AG.place_of(s.results["SoH"]["locations"][0])); op.wait(); app.processEvents()
got = [(x["term"], x["line"]) for x in op.items if x["term"] in ("SOH", "SoH")]
check("SF1: each marked only where written its way", sorted(got) == [("SOH", "SOH"), ("SoH", "SoH"), ("SoH", "SoH")], got)
i = next(i for i, x in enumerate(op.items) if x["line"] == "SoH")
op.select([i]); app.processEvents()
check("SF1: a click on SoH fills Candidate with SoH", op.bar is not None and op.bar.cand is not None and op.bar.cand.text() == "SoH",
      op.bar.cand.text() if op.bar is not None and op.bar.cand is not None else None)
j = next(i for i, x in enumerate(op.items) if x["line"] == "SOH")
op.select([j]); app.processEvents(); SB.key(op, "enter"); op.wait(); app.processEvents()
check("SF1: adding SOH leaves SoH to decide", AG.state_of(s.results["SOH"]) == "list" and AG.state_of(s.results["SoH"]) == "decide",
      (AG.state_of(s.results["SOH"]), AG.state_of(s.results["SoH"])))
# SF2: select OC-N in the text
if "OC" in s.results:
    op.go(AG.place_of(s.results["OC"]["locations"][0])); op.wait(); app.processEvents()
    plain = op.text.toPlainText(); a = plain.find("OC-Nx")
    cur = op.text.textCursor(); cur.setPosition(a); cur.setPosition(a + 5, QTextCursor.KeepAnchor); op.text.setTextCursor(cur)
    op.text_selected(); app.processEvents()
    check("SF2: selecting OC-Nx offers OC-Nx as the term", op.bar is not None and op.bar.kind == "new" and op.bar.term.text() == "OC-Nx",
          (getattr(op.bar, "kind", None), op.bar.term.text() if op.bar is not None and hasattr(op.bar, "term") else None))
    SB.add_new(op, op.bar); op.wait(); app.processEvents()
    check("SF2: OC-Nx in the list and OC part of it here", "OC-Nx" in s.effort.rows and AG.state_of(s.results["OC"]) != "decide"
          and "part of OC-Nx" in op.undo_lab.text(), (AG.state_of(s.results["OC"]), op.undo_lab.text()))
else:
    check("SF2: the scan found OC inside OC-Nx", False, sorted(s.results))
check("SF2: OC-N, letters and one letter, is found whole by itself (4.356.0, D57)", "OC-N" in s.results, sorted(s.results))
# SF9: ordinary words in capitals
from skqt import acrlayout as AL
check("SF9: WARNING is found, to decide", AG.state_of(s.results.get("WARNING") or {}) == "decide", sorted(s.results))
check("SF9: it is in Likely Ordinary Words, and only such words (4.365.0; was a Show choice)", ap.ordinary_group.terms() == ["WARNING"] and "WARNING" not in ap.terms
      and ap.show_box.findData(AL.CAPS) < 0, ap.ordinary_group.terms())
AL.show(ap, None); app.processEvents()
op.go(AG.place_of(s.results["WARNING"]["locations"][0])); op.wait(); app.processEvents()
k = next(i for i, x in enumerate(op.items) if x["term"] == "WARNING")
op.select([k]); app.processEvents()
check("SF9: its card says it is an ordinary word in capitals", getattr(op.bar, "caps_word", None) is not None
      and op.bar.caps_word.text() == SB.CAPS_WORD)
op.select([next(i for i, x in enumerate(op.items) if x["term"] == "SoH")]); app.processEvents()
check("SF9: a term's card does not", getattr(op.bar, "caps_word", None) is None)
# SF12: the page fits a narrow window; columns can be hidden and shown
from skqt import colpick as CP, acrmargin as MG
check("SF12: On the page fits a narrow window (its least width under 600)", op.minimumSizeHint().width() < 600, op.minimumSizeHint().width())
check("SF12: the Acronyms page's least width leaves room for the menu on a small screen", ap.minimumSizeHint().width() < 820,
      ap.minimumSizeHint().width())
before = CP.shown(ap.table)
m = CP.menu(ap.table, run=False)
check("SF12: right-click a heading lists every column with a tick", len([a for a in m.actions() if a.isCheckable()]) == ap.table.columnCount()
      and any(a.text() == CP.USUAL for a in m.actions()))
CP.toggle(ap.table, 1, True); app.processEvents()
check("SF12: a column ticked shows", 1 in CP.shown(ap.table))
CP.toggle(ap.table, 6, False); app.processEvents()
check("SF12: a column unticked hides", 6 not in CP.shown(ap.table))
check("SF12: the table never scrolls sideways", ap.table.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff)
CP.usual(ap.table); app.processEvents()
check("SF12: Show the usual columns puts them back", CP.shown(ap.table) == before, CP.shown(ap.table))
# SF13: move the card, then pin it to the right
op.select([0]); app.processEvents()
check("SF13: the card moves (4.187.11: from any empty spot) and Pin to the right shows once it was moved",
      op.bar is not None and op.bar.mover is not None and op.bar.pin_btn.text() == MG.PIN and not op.bar.pin_btn.isVisibleTo(op.bar))
MG.set_size((MG.CARD_W, 300)); MG.place(op); app.processEvents()   # 4.282.0 (CS-A): one steady size; a card as tall
                                                                   # as the view has no room to move down
got = MG.move_to(op, (20, 30)); app.processEvents()
v = MG.host(op)
check("SF13: moved, the card stays where it was put and leaves no margin", got == (20, 30) and op.bar.pos().x() == 20
      and MG.free_at() == (20, 30) and v.viewportMargins().right() == 0 and op.bar.pin_btn.isEnabled(), (got, MG.free_at()))
op.select([0]); app.processEvents()
check("SF13: the next card opens where it was put", op.bar.pos().x() == 20 and op.bar.pos().y() == 30, op.bar.pos())
MG.pin(op); MG.set_size(None); app.processEvents()
check("SF13: Pin to the right puts it back in the margin", MG.free_at() is None and v.viewportMargins().right() == MG.margin()
      and op.bar.pos().x() > v.viewport().geometry().right(), (op.bar.pos(), v.viewport().geometry()))
# SF14: select words in the text and define them as an acronym, abbreviation, unit or symbol
op.go(AG.place_of(s.results["SoH"]["locations"][0])); op.wait(); app.processEvents()
plain = op.text.toPlainText(); a = plain.find("packet")
cur = op.text.textCursor(); cur.setPosition(a); cur.setPosition(a + 6, QTextCursor.KeepAnchor); op.text.setTextCursor(cur)
op.text_selected(); app.processEvents()
check("SF14: selected words open a card with It is: Acronym, Abbreviation, Unit, Symbol", op.bar is not None and op.bar.kind == "new"
      and sorted(op.bar.type_btns) == sorted(["Acronym", "Abbreviation", "Unit", "Symbol"]), getattr(op.bar, "kind", None))
op.bar.type_btns["Unit"].click(); op.bar.term.setText("packet"); SB.add_new(op, op.bar); op.wait(); app.processEvents()
check("SF14: added as the kind picked", "packet" in s.results and AG.type_of(s.results["packet"]) == "Unit", AG.type_of(s.results.get("packet") or {}))
# SF15: PSRs. at the end of a sentence is the plural of PSR, the full stop dropped
check("SF15: PSRs. is read as the plural of PSR", s.singular_guess("PSRs.") == "PSR" and s.singular_guess("PSRs") == "PSR"
      and s.singular_guess("approx.") == "", s.singular_guess("PSRs."))
check("SF15: the card says Plural of PSR (drops the full stop)", SB.plural_label("PSRs.", "PSR") == "Plural of PSR (drops the full stop)"
      and SB.plural_label("CDRLs", "CDRL") == "Plural of CDRL" and SB.plural_label("XYZ", "") == "Plural of...")
import copy
s.results["PSRs."] = copy.deepcopy(s.results["SoH"]); s.results["PSRs."].pop("selected_definition", None)
ap.plural("PSRs.", "PSR"); app.processEvents()
check("SF15: set, PSRs. is tied to PSR and never its own row", s.results["PSRs."].get("plural_of") == "PSR", s.results["PSRs."].get("status"))
w.close()
n = sum(checks)
print(f"QT SIGNOFF 41674 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
