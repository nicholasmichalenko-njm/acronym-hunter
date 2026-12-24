"""RF-4 (4.347.0): Rules > Field recipes > Field by What It Does..., offscreen, with a made-up Kestrel effort. A list in plain
words; the picked one asks what it needs, shows its sample and hides its code until asked; Add to Quick Parts puts it on the
effort's Quick Parts and recipes; one made in Word only cannot be added here. Fictional content."""
import os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, fieldneeds as FN, fieldrecipes as FR, hangguard, templatelib as TL
from PySide6.QtWidgets import QApplication, QMessageBox, QLabel
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
w.open_effort("Kestrel"); app.processEvents()
rv = w.rules_page.recipes; rv.refresh(); n0 = rv.table.rowCount()
d = rv.by_need(run=False); d.show(); app.processEvents()
check("the list holds every need, in plain words", d.list.count() == len(FN.NEEDS) and d.list.item(1).text() == "Page 3 of 12 for this volume")
check("the first one asks nothing and can be added", not d.boxes and d.b_add.isEnabled() and d.shows.text() == "It shows: 3", d.shows.text())
d.pick("heading"); app.processEvents()
words = " ".join(x.text() for x in d.findChildren(QLabel) if x.isVisibleTo(d))
check("a header field asks one thing and shows no code", list(d.boxes) == ["style"] and "STYLEREF" not in words and "Technical Approach" in d.shows.text(), words)
d.see_code(); app.processEvents()
check("See the code shows it", d.code.isVisibleTo(d) and d.code.text() == "{ STYLEREF 1 }" and d.b_code.text() == "Hide the code", d.code.text())
d.boxes["style"].setCurrentText(""); app.processEvents()
check("an empty answer says why and cannot be added", not d.b_add.isEnabled() and "style" in d.shows.text())
d.pick("caption_chapter"); d.boxes["label"].setCurrentText("Figure"); app.processEvents()
check("the sample follows the answers", d.shows.text() == "It shows: Figure 2-3", d.shows.text())
d.pick("range"); app.processEvents()
check("one made in Word only says so", not d.b_add.isEnabled() and "Insert a Field" in d.note.text() and not d.b_code.isVisibleTo(d) and not d.code.isVisibleTo(d), d.note.text())
d.pick("heading"); d.boxes["style"].setCurrentText("Heading 2"); got = d.add(); app.processEvents()
lib = TL.Library(cfg)
check("Add to Quick Parts: on the effort's Quick Parts, and it says so", got and got["name"] in [lib.base_of(i) for i in lib.shelf("quickpart")] and "is on Quick Parts" in d.note.text(), (got, d.note.text()))
check("... pressed again, there is still one", d.add()["had"] and "already" in d.note.text())
d.close(); rv.refresh()
check("... and one more recipe on the page", rv.table.rowCount() == n0 + 1 and any(r["name"] == got["name"] for r in FR.load(cfg)))
w.go("parts") if "parts" in getattr(w, "pages", {}) else None
app.processEvents()
print(f"QT FIELD NEED {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
