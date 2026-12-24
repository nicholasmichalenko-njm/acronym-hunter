"""4.336.0 offscreen (GM-2; his card 2026-12-23 18:24 MT: "One page, one table"): Words and Terms is one page. The lists
are at the left under three headings with their counts; the one picked is a table at the right, with the same buttons for
every list. A cell is changed in place and saved at once; Undo takes back the last change; while Excel holds the workbook
the list is read only and says why. Fictional content (Kestrel)."""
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
import banned as BN, customdict as CD, effort as E, exclusionlists as XL, office_pdf as OP, wordlists as WL
OP.available = lambda: False
WL.PROBE[0] = False
from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QAbstractButton, QApplication, QComboBox, QLineEdit, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, globalview as GV
from skqt.mainwin import MainWindow
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = A.CONFIG_DIR; os.makedirs(cfg, exist_ok=True)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    w_ = csv.writer(f); w_.writerow(["Term", "Definition", "Category", "Action"])
    w_.writerow(["KGS", "Kestrel Ground Station", "Acronym", "Include"]); w_.writerow(["KTV", "Kestrel Test Vehicle", "Acronym", "Include"])
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 1000); w.show()
shared = []
GV.share_now = lambda host: shared.append(1) or ""
w.open_effort("Kestrel"); w.go("refs"); app.processEvents()
p = w.refs_page


def shown():
    return [[p.model.data(p.model.index(r, c)) for c in range(p.model.columnCount())] for r in range(p.model.rowCount())]


def put(r, c, text):
    ok = p.model.setData(p.model.index(r, c), text, Qt.EditRole); app.processEvents()
    return ok


def at(first):
    return next(i for i, r in enumerate(shown()) if r[0] == first)


# ---------------------------------------------------------------- the page
tree = [(p.lists.topLevelItem(i).text(0), [p.lists.topLevelItem(i).child(k).text(0) for k in range(p.lists.topLevelItem(i).childCount())])
        for i in range(p.lists.topLevelItemCount())]
check("the lists at the left, under three headings", tree == [("How We Write It", ["Banned Phrases", "Wall of Truth", "Custom Dictionaries"]),
      ("Acronyms", ["Acronym Database", "Exclusion Lists", "Ordinary Words"]), ("Reading Pictures", ["Misread Text Fixes"])], tree)
check("each with its count", p.items["banned"].text(1) == str(len(BN.load())) and p.items["database"].text(1) == "2" and p.items["exclusion"].text(1) == "0")
check("it opens on the first list", p.lst.key == "banned" and p.card.title.text() == "Banned Phrases" and p.table.isVisible() and len(shown()) == len(BN.load()))
bar = lambda: [b.text() for b in p.bar.commands]
want = ["Add", "Remove", "Undo", "Open in Excel"]
check("the same buttons for every list", all((p.open_list(k), bar() == want)[1] for k in p.items), bar())
check("Add is the one orange button", [b.text() for b in p.findChildren(QPushButton) if b.property("kind") == "primary"] == ["Add"])
more = lambda: [a.text() for a in p.bar.more_menu.actions() if a.text()] if not p.bar.b_more.isHidden() else []
p.open_list("banned"); check("More is there only where a list has more", more() == [], more())
p.open_list("database"); check("the database's More", more() == ["Load a Database...", "Save a Copy As...", "Units..."], more())
p.open_list("dictionaries")
check("the dictionaries' More", [x for x in more() if "File Name" not in x] == ["New Dictionary...", "Rename...", "Remove Dictionary...", "Import a .dic...", "Export for Word...",
      "Add the Effort's Acronyms"], more())
p.open_list("banned")
check("it says who reads the list and where it is kept", "Submission Check, Copy Review" in p.read_by.text() and "Global Standards.xlsx" in p.kept.text(), p.kept.text())
check("the bar on top: one set for all, no second Open in Excel", "every effort and program" in w.std_bar.where.text() and not w.std_bar.b_excel.isVisible(), w.std_bar.where.text())
check("no list's text names My database or This PC's", not any("My database" in x.text() or "This PC's" in x.text() for x in p.findChildren(QAbstractButton)))

# ---------------------------------------------------------------- change a cell, add, remove, undo
r = at("etc.")
check("a cell changed in place is saved at once", put(r, 2, "name each one") and next(x for x in BN.load() if x["Phrase"] == "etc.")["Use instead"] == "name each one")
check("... the row stays where it is", shown()[r][0] == "etc." and shown()[r][2] == "name each one")
check("Undo says what it takes back", p.b_undo.isEnabled() and "etc." in p.b_undo.toolTip() and "Banned Phrases" in p.b_undo.toolTip(), p.b_undo.toolTip())
n = len(shown())
p.b_add.click(); app.processEvents()
check("Add puts an empty row at the top, ready to type in", len(shown()) == n + 1 and p.table.currentIndex().row() == 0 and p.table.state() == p.table.State.EditingState)
check("... nothing is saved yet", len(BN.load()) == n)
p.close_editor(); put(0, 0, "Kestrel-class")
check("... saved once it says what it is", len(BN.load()) == n + 1 and shown()[0][:2] == ["Kestrel-class", "Banned"], shown()[0])
check("... and counted", p.items["banned"].text(1) == str(n + 1))
put(0, 1, "Avoid")
check("... its other cells follow", next(x for x in BN.load() if x["Phrase"] == "Kestrel-class")["Level"] == "Avoid")
p.b_add.click(); p.close_editor()
check("the same phrase twice is not added, and the page says so", not put(0, 0, "kestrel-CLASS") and "already on this list" in p.said.text() and p.said.isVisible()
      and len(BN.load()) == n + 1, p.said.text())
p.b_add.click(); app.processEvents(); p.close_editor()
check("Add again does not pile up empty rows", len(shown()) == n + 2)
p.open_list("exclusion"); p.open_list("banned")
check("an empty row left behind is gone, and so is the message", len(shown()) == n + 1 and not p.said.isVisible())
p.table.selectRow(at("Kestrel-class")); app.processEvents()
check("Remove is on only with a row selected", p.b_remove.isEnabled())
p.b_remove.click(); app.processEvents()
check("Remove takes the row off at once", len(BN.load()) == n and "Kestrel-class" not in [x[0] for x in shown()] and not p.b_remove.isEnabled())
p.open_list("exclusion"); p.b_undo.click(); app.processEvents()
check("Undo works from any list and shows the one it changed", p.lst.key == "banned" and "Kestrel-class" in [x[0] for x in shown()] and p.lists.currentItem() is p.items["banned"])
while p.b_undo.isEnabled():
    p.b_undo.click(); app.processEvents()
check("Undo, all the way back", len(BN.load()) == n and next(x for x in BN.load() if x["Phrase"] == "etc.")["Use instead"] == "list the items")

# ---------------------------------------------------------------- search
p.find.setText("commitment"); app.processEvents()
check("search looks in every column", 0 < len(shown()) < n and all("commitment" in " ".join(x).lower() for x in shown()) and f"of {n}" in p.kept.text(), p.kept.text())
k = shown()[0][0]; put(0, 3, "Kestrel says so")
check("a change made while searching reaches the right row", next(x for x in BN.load() if x["Phrase"] == k)["Why"] == "Kestrel says so")
p.b_undo.click(); p.find.clear(); app.processEvents()
p.find.setText("zzz"); check("nothing found is said", "0 of" in p.kept.text() and p.model.rowCount() == 0); p.find.clear()
p.find.setText("very"); p.open_list("database"); check("a search does not follow to another list", p.find.text() == "" and len(shown()) == 2)

# ---------------------------------------------------------------- shared at once
shared.clear()
put(at("KGS"), 2, "Kestrel Ground Segment")
check("a change to a list a Global version carries is on its way", p.share_timer.isActive() and not shared)
w.go("home"); app.processEvents()
check("... and shared when the page is left", shared == [1] and not p.share_timer.isActive(), shared)
w.go("refs"); app.processEvents()
check("the page comes back to the list you were on", p.lst.key == "database" and "Kestrel Ground Segment" in shown()[at("KGS")])
p.open_list("ordinary"); p.b_add.click(); p.close_editor(); put(0, 0, "WILL")
check("a list that is a workbook in the shared folder needs no version", not p.share_timer.isActive() and "WILL" in XL.word_keys())

# ---------------------------------------------------------------- the wall's switch, the dictionaries' chooser
p.open_list("wall")
check("Wall of Truth: a switch, Terms or Facts", [b.text() for b in p.sides if b.isVisible()] == ["Terms", "Facts"] and p.sides[0].isChecked() and not p.pick_box.isVisible())
p.sides[1].click(); app.processEvents()
check("... Facts has its own columns", p.model.headerData(0, Qt.Horizontal) == "What" and p.sides[1].isChecked() and "Facts" in p.kept.text())
p.b_add.click(); p.close_editor(); put(0, 0, "Cleared staff")
import teamsheet as TSH
check("... a fact waits for its value", TSH.facts() == [])
put(0, p.lst.at("Write it as"), "412")
check("... then it is on the Global Wall", [x["value"] for x in TSH.facts()] == ["412"], TSH.facts())
check("a cell the app fills in is not typed in", not (p.model.flags(p.model.index(0, p.lst.at("Confirmed"))) & Qt.ItemIsEditable))
p.open_list("dictionaries")
check("dictionaries: none yet, and how to start one", "New Dictionary" in p.kept.text() and not p.b_add.isEnabled() and not p.b_excel.isEnabled() and "Export for Word" in p.b_excel.toolTip(), p.kept.text())
did = p.new_dict("Kestrel Custom"); app.processEvents()
check("New Dictionary starts one", did and p.pick_box.isVisible() and p.pick_box.currentText() == "Kestrel Custom" and p.b_add.isEnabled())
p.b_add.click(); p.close_editor(); put(0, 0, "CDRL, Talon HERON")
check("several words typed at once are all shown", [x[0] for x in shown()] == ["CDRL", "HERON", "Talon"], shown())
p.new_dict("Second"); check("the chooser says which dictionary is in view", p.pick_box.currentText() == "Second" and shown() == [])
p.pick_box.setCurrentIndex(p.pick_box.findText("Kestrel Custom")); app.processEvents()
check("... and changes it", len(shown()) == 3)
out = os.path.join(tmp, "out.dic")
check("Export for Word", p.export(out) == out and len(CD.read_dic(out)) == 3)
check("rename, and remove", p.rename_dict("Kestrel Words") and p.pick_box.currentText() == "Kestrel Words" and p.remove_dict(sure=True) and p.pick_box.currentText() == "Second")
p.b_undo.click(); app.processEvents()
check("a dictionary removed comes back with Undo", "Kestrel Words" in [p.pick_box.itemText(i) for i in range(p.pick_box.count())])

# ---------------------------------------------------------------- held by Excel, changed outside
p.open_list("ordinary")
book = XL.path(tab=XL.TERMINOLOGY); own = os.path.join(os.path.dirname(book), "~$" + os.path.basename(book))
open(own, "w").close(); p.poll(); app.processEvents()
check("while Excel holds the workbook the list is read only and says why", "Ordinary Words.xlsx is open in Excel" in p.kept.text() and not p.b_add.isEnabled() and not p.b_remove.isEnabled()
      and not (p.model.flags(p.model.index(0, 0)) & Qt.ItemIsEditable) and len(shown()) == 1, p.kept.text())
p.open_list("exclusion"); check("... another list is not", p.b_add.isEnabled())
p.open_list("ordinary")
os.remove(own)
import openpyxl
wb = openpyxl.load_workbook(book); wb[XL.ORDINARY].append(["CAUTION"]); wb.save(book); os.utime(book, (time.time() + 3,) * 2)
p.poll(); app.processEvents()
check("once Excel lets go, what was typed there shows and the list can be changed", [x[0] for x in shown()] == ["CAUTION", "WILL"] and p.b_add.isEnabled(), shown())
p.b_add.click(); app.processEvents(); XL.add(XL.TERMINOLOGY, [{"term": "OF"}]); p.poll()
check("a row being typed is never taken away by a refresh", p.model.rowCount() == 3 and p.table.state() == p.table.State.EditingState)
p.close_editor()

# ---------------------------------------------------------------- keys
p.open_list("banned"); p.table.setFocus(); p.table.selectRow(0); first = shown()[0][0]
app.sendEvent(p.table, QKeyEvent(QEvent.KeyPress, Qt.Key_Delete, Qt.NoModifier)); app.processEvents()
check("Delete removes the selected row", first not in [x[0] for x in shown()])
p.b_undo.click(); app.processEvents()
vis = [x for T in (QAbstractButton, QComboBox, QLineEdit) for x in p.findChildren(T) if x.isVisible()]
check("few controls: search and five commands at most", len(vis) <= 7, [getattr(x, "text", lambda: "")() for x in vis])
if os.environ.get("SK_SHOT"):
    for k in p.items:
        p.open_list(k); app.processEvents(); w.grab().save(os.path.join(os.environ["SK_SHOT"], f"{k}.png"))
n = sum(checks)
print(f"QT WORDS AND TERMS 43360 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
