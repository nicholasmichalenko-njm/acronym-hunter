"""4.129.1 offscreen: a suggested meaning on a term's card can be taken (Nicholas 2026-12-06 20:29 MT: "I'm unable to
select one of the found definitions when doing acronyms. I click on use this or the whole card for the suggestion").
Use this set a choice the card never showed and Add to effort list never read, so nothing changed on the screen. Now a
click on a suggestion picks it (its meaning in the Definition box, the suggestion marked); Use this adds the term to the
effort list with that meaning and the card moves on, as on the other possibilities. Fictional content (the Kestrel
program)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["AH_OCR_ENGINE"] = "tesseract"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard   # 4.158.0: the PDF library's teardown can crash on exit (0xC0000409) after every check passed
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFrame, QMessageBox, QPushButton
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
d0 = os.path.join(tmp, "Kestrel"); os.makedirs(d0)
L = E.EffortList(os.path.join(d0, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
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
AL.pick_count(ap, "To decide"); app.processEvents()
todo = [t for t in ap.terms if P.passes(s.results[t], "To decide", AL.kind_of(s.results[t]))]
t5 = todo[2]                             # past four known meanings: the rest under other possibilities
s.results[t5].update({"in_db": True, "definitions": [f"Kestrel {t5} meaning {i}" for i in range(1, 7)]})
for t in todo[:2]:                       # several known meanings, as the customer and the Acronym Database give them
    s.results[t].update({"custdef_all": [{"definition": f"Kestrel {t} first meaning", "where": "RFP p. 4"}],
                         "customer_definitions": [f"Kestrel {t} first meaning"], "in_db": True,
                         "definitions": [f"Kestrel {t} first meaning", f"Kestrel {t} second meaning", f"Kestrel {t} third meaning"]})
ap.fill(); app.processEvents()
with_sugg = []
for t in todo:
    ap.select(t); app.processEvents()
    if ap.suggest_rows:
        with_sugg.append(t)
check("the Kestrel scan has terms to decide with suggestions", len(with_sugg) >= 2, (len(todo), with_sugg))


def frames():
    return [f for f in ap.card_area.findChildren(QFrame) if f.objectName() == "sugg"]


# a click on the suggestion itself takes it and moves on (20:32 MT: "Doing so should also auto advance to the next one")
toasts = []
_toast = w.toast
w.toast = lambda m, *a, **k: (toasts.append(m), _toast(m, *a, **k))
t0 = with_sugg[0]
ap.select(t0); app.processEvents()
want = ap.suggest_rows[-1]["definition"]
f = frames()[len(ap.suggest_rows) - 1]
from PySide6.QtWidgets import QLabel
lab = [x for x in f.findChildren(QLabel) if want in x.text()][0]          # on the meaning's words, as he clicks
QTest.mouseClick(lab, Qt.LeftButton, Qt.NoModifier, lab.rect().center()); app.processEvents()
check("a click on a suggestion adds the term with that meaning", s.effort.rows.get(t0, {}).get("Definition") == want
      and s.effort.rows[t0].get("Status") == "In the list", s.effort.rows.get(t0))
check("... the card moves on to the next term", ap.current() not in (None, t0), ap.current())
check("... and the message says plainly what went in", toasts and t0 in toasts[-1] and want in toasts[-1], toasts[-1:])
# Use this takes it at once
t1 = [t for t in with_sugg if t != t0 and not s.results[t].get("effort")][0]
ap.select(t1); app.processEvents()
want1 = ap.suggest_rows[0]["definition"]
f1 = frames()[0]
b = [x for x in f1.findChildren(QPushButton) if x.text() == "Use this"][0]
b.click(); app.processEvents()
check("Use this adds the term to the effort list with that meaning", s.effort.rows.get(t1, {}).get("Status") == "In the list"
      and s.effort.rows[t1].get("Definition") == want1, s.effort.rows.get(t1))
check("... and the card moves on to the next term", ap.current() != t1, ap.current())

# a meaning past the first four, under other possibilities
ap.select(t5); app.processEvents()
rows = [b for b in ap.card_area.findChildren(QPushButton) if b.text() == "Use this"
        and not any(b in f.findChildren(QPushButton) for f in frames())]
check("the meanings past four have their own Use this", len(rows) == 2, len(rows))
rows[-1].click(); app.processEvents()
check("... which adds the term with that meaning too", s.effort.rows.get(t5, {}).get("Definition") == f"Kestrel {t5} meaning 6",
      s.effort.rows.get(t5))

print(f"\n{sum(checks)}/{len(checks)} passed")
hangguard.end(0 if all(checks) else 1)
