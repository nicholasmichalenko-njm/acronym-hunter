"""4.23.0 offscreen: the acronym review, decide and move on (Nicholas 2026-11-12 13:51). Add to effort list moves to
the next term to decide, as Not a term does; the bar's main button is Add a term; Next to decide, In our drafts and the
report are off the face (In our drafts and the report in More); the counts row shows To decide and In the list, the
other filters are in More; no Copy button on the card; one export, the list (whole, or one per volume); Acros & Abs
Finder sends its list to an effort. Fictional content (the Kestrel program)."""
import os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["AH_OCR_ENGINE"] = "tesseract"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
import acrpage as P
from skqt import acrlayout as AL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
for nm in ("Kestrel", "Osprey"):
    d = os.path.join(tmp, nm); os.makedirs(d)
    L = E.EffortList(os.path.join(d, f"{nm}_Effort_List.xlsx"), nm); L.pending = True; L.save()
    E.Registry(os.path.join(cfg, "efforts.json")).put(nm, path=L.path)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
S = os.path.join(A.BASE_DIR, "test_samples")
ap.scan([os.path.join(S, "Kestrel_Technical_Volume.docx"), os.path.join(S, "Kestrel_Program_Manual.pdf")])
while ap.worker is not None and ap.worker.isRunning():
    app.processEvents()
app.processEvents()
s = ap.session
ap.tabs.setCurrentIndex(1); app.processEvents()
check("4.372.0 (D95): the line beside the bar names every file just read, the PDF too", "Kestrel_Program_Manual.pdf" in ap.read_said.text(), ap.read_said.text())
# ---- the bar and the face
labels = ap.bar.labels()
check("the bar's main button is Add a term, once", ap.bar.main is ap.b_addterm and labels.count("Add a term") == 1 and "Add a term..." not in labels, labels)
check("4.169.0 (NT1): Next to decide is the main button of Decide's one bar", ap.decide_bar.main is ap.b_next and ap.b_next.text() == "Next to decide")
# 4.142.0 (TP1, his words 2026-12-06 23:01 MT, "too many options"): rewritten as test code only
check("In our drafts, the report and the export are off Head start (a tab, The list's one export)", ap.bar.action("In our drafts") is None
      and ap.bar.action("Export the report...") is None and not [a.text() for a in ap.bar.export_menu.actions()])
shown = [n for n, b in ap.count_btns.items() if not b.isHidden()]
# 4.140.0 (OL1, his words 2026-12-06 21:39 MT, "I just want one list I can sort"): rewritten as test code only; no chips
check("no counts row: one list, the line over it says how many are left to decide", shown == [] and re.search(r"to decide (and \d+ likely ordinary words? )?of", ap.showing.text().lower())
      or ap.showing.text().startswith("Nothing left"), (shown, ap.showing.text()))
items = [ap.show_box.itemText(i) for i in range(ap.show_box.count())]
check("the filters are one Show list beside the search, with their counts", all(any(m.startswith(f"Show: {n} (") for m in items)
      for n in ("Needs a choice", "No definition yet", "On pictures")) and not any(a.text().startswith("Show") for a in ap.bar.more_menu.actions()), items)
k = ap.show_box.findData("On pictures"); ap.show_box.setCurrentIndex(k); ap.show_box.activated.emit(k); app.processEvents()
check("a kind picked in Show filters the list and stays picked", AL.current_count(ap) == "On pictures" and ap.show_box.currentData() == "On pictures")
ap.show_box.setCurrentIndex(0); ap.show_box.activated.emit(0); app.processEvents()
check("... Show: every term shows every term", AL.current_count(ap) is None and ap.show_box.currentIndex() == 0)
# ---- decide and move on
AL.pick_count(ap, "To decide"); app.processEvents()
todo = [t for t in ap.terms if P.passes(s.results[t], "To decide", AL.kind_of(s.results[t]))]
check("there are terms to decide", len(todo) >= 4, len(todo))
ap.select(todo[0]); app.processEvents()
check("the card has no Copy button", "Copy" not in [b.text() for b in ap.card_area.findChildren(QPushButton)])
add_btn = [b for b in ap.card_area.findChildren(QPushButton) if b.text() == "Add to effort list"][0]
add_btn.click(); app.processEvents()
check("Add to effort list adds the term", todo[0] in s.effort.rows and s.effort.rows[todo[0]]["Status"] == "In the list")
check("... and moves to the next term to decide", ap.current() == todo[1], (ap.current(), todo[1]))
nt = [b for b in ap.card_area.findChildren(QPushButton) if b.text() == "Not a term"][0]   # 4.56.0: was Ignore in this effort
nt.click(); app.processEvents()
check("Not a term moves to the next one too", s.effort.rows[todo[1]]["Status"] == "Not a term" and ap.current() == todo[2], (ap.current(), todo[2]))
AL.add_current(ap); app.processEvents()
check("Enter adds and moves one term on, not two", todo[2] in s.effort.rows and ap.current() == todo[3], (ap.current(), todo[3]))
AL.not_term_current(ap); app.processEvents()
check("X says Not a term and moves one term on", s.effort.rows[todo[3]]["Status"] == "Not a term"
      and ap.current() == (todo[4] if len(todo) > 4 else ap.current()), ap.current())
# several at once stay where they are
many = [t for t in ap.terms if P.passes(s.results[t], "To decide", AL.kind_of(s.results[t]))][:2]
if len(many) == 2:
    ap.add(many); app.processEvents()
    check("several added at once: both in the list", all(t in s.effort.rows for t in many))
# ---- Acros & Abs Finder: its list into an effort
tw = w.open_tool("acronyms"); app.processEvents()
said = []
tw.host.status = lambda m: said.append(m)
check("the Finder has Add to an effort on its tab row (EF1 4.168.2: was the button Save to an effort...)", tw.effort_tag.add.text() == "Add to an effort or program" and not hasattr(tw, "b_move"))
check("... and nothing to move before a scan", tw.move_to_effort({"into": "Osprey"}) is None and "scan files first" in said[-1], said[-1:])
tw.page.scan([os.path.join(S, "Kestrel_Technical_Volume.docx")])
while tw.page.worker is not None and tw.page.worker.isRunning():
    app.processEvents()
app.processEvents()
from skqt.acrtool import list_rows
rows = list_rows(tw.page.session)
tw.page.session.add([rows[0][0]], "a meaning typed in the Finder"); tw.page.session.flush()
got = tw.move_to_effort({"into": "Osprey", "what": "reference"}); app.processEvents()
O = E.EffortList(E.Registry(os.path.join(cfg, "efforts.json")).get("Osprey")["path"], "Osprey").load()
check("Move to an effort: the decided term is in that effort's list with its meaning; undecided ones are not (4.95.0, D19)",
      got == "Osprey" and O.rows.get(rows[0][0], {}).get("Definition") == "a meaning typed in the Finder" and len(O.rows) == 1, (got, len(O.rows)))
check("... and the effort's Acronyms page holds the finds", w.effort_name == "Osprey" and len(w.acronym_page.session.results) >= len(rows) > 3 and len(w.acronym_page.terms) > 3, (len(rows), len(w.acronym_page.terms)))
k = sum(checks)
print(f"QT ACR DECIDE 4230 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
sys.exit(0 if k == len(checks) else 1)
