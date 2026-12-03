"""4.103.0 Note this, the pin (N1 of claude/stationkeeper-note-this-direction.md), offscreen: it ships turned off and the
key says so; turned on, Ctrl+Shift+F opens a small box in the main window (no window of its own, the page unchanged);
Enter keeps one line and gives the focus back; Esc keeps nothing; the stamp holds the page, the page he came from, the
kind of thing selected and how many, what kind of home is open, the last actions, and nothing of the effort; a line with
a word from the effort is still kept, marked held and left out of Walk notes until reworded; the export is plain text,
the same text the preview shows, and marks its notes exported; reports kept by Issues and ideas come in as notes once;
an effort above CUI keeps no notes."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import issuelog as IL
import walknotes as WN
import formats as F
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, notethis as NT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
import roleaccess as _RA
for _k in _RA.PREVIEW:
    _RA.set_preview(cfg, _k, True)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Osprey Lancer"); f.saved.choose(tmp)
f.create(); app.processEvents()
w.go("record"); app.processEvents(); w.record_page.client.setText("Space Systems Command")
w.record_page.sol.setText("FA8810-26-R-0042"); w.record_page.save_details()

# ---- it ships turned off
check("it ships turned off", not NT.is_on())
check("the two keys are on the main window: Ctrl+Shift+F and Ctrl+Shift+I",
      w.note_this_key.key() == QKeySequence("Ctrl+Shift+F") and w.notes_key.key() == QKeySequence("Ctrl+Shift+I"))
check("turned off, the key opens nothing and says where to turn it on", NT.open_box(w) is None and "Help and support" in w.statusBar().currentMessage(),
      w.statusBar().currentMessage())
from skqt import helpcenter as HC
card = HC.support_card(w)
check("the Help and support card has the switch, off, and Walk notes... (no Issues and ideas)",
      not card.note_on.isChecked() and any(b.text() == "Walk notes..." for b in card.findChildren(type(w.note_btn)))
      and not any("Issues" in b.text() for b in card.findChildren(type(w.note_btn))))
card.note_on.setChecked(True)
check("ticking it turns Note this on, and it is kept", NT.is_on() and A.load_settings().get("note_this") is True)
check("the shortcuts list names both keys", {"Ctrl+Shift+F", "Ctrl+Shift+I"} <= {k for _a, k, _t in HC.SHORTCUTS})

# ---- the box: where he is working, no window, the page as it was
w.go("library"); app.processEvents()
w.go("record"); app.processEvents()
w.record_page.client.setFocus(); app.processEvents()
page_before, wins_before = w.stack.currentWidget(), len([x for x in app.topLevelWidgets() if x.isVisible()])
box = NT.open_box(w); app.processEvents()
check("the key opens a small box inside the main window, not a window of its own",
      box is not None and box.isVisible() and box.parentWidget() is w and not box.isWindow() and not isinstance(box, QDialog)
      and len([x for x in app.topLevelWidgets() if x.isVisible()]) == wins_before)
check("the page did not change, and the box sits inside the window", w.stack.currentWidget() is page_before
      and w.rect().contains(box.geometry()), box.geometry())
check("kind is offered and starts empty", box.kind.currentData() == "" and box.kind.count() == len(WN.KINDS) + 1)
QTest.keyClick(box.line, Qt.Key_Escape); app.processEvents()
check("Esc leaves: no box, no note", not box.isVisible() and WN.notes() == [])
box = NT.open_box(w); app.processEvents()
QTest.keyClick(box.line, Qt.Key_Return); app.processEvents()
check("Enter on an empty line keeps nothing", WN.notes() == [])
box.line.setText("The due date is asked for here and again on the calendar page")
QTest.keyClick(box.line, Qt.Key_Return); app.processEvents()
items = WN.notes()
n1 = items[0][1] if items else {}
s = n1.get("stamp") or {}
check("Enter keeps the line as note 1 and the box goes", len(items) == 1 and n1["n"] == 1 and not box.isVisible()
      and n1["text"].startswith("The due date is asked") and n1["kind"] == "" and n1["held"] == [], n1)
check("the status line says it was noted", "Noted (1)" in w.statusBar().currentMessage(), w.statusBar().currentMessage())
check("the stamp: number, time, version, the page by key and by name", s.get("n") == 1 and s.get("version") == A.APP_VERSION
      and len(s.get("time", "")) == 19 and s.get("page") == "record" and s.get("page_title"), s)
check("the stamp: the page he came from and how long ago", s.get("from_page") == "library" and isinstance(s.get("from_s"), int)
      and s.get("from_title"), s)
check("the stamp: an effort is open, not its name", s.get("home") == "an effort" and "Osprey" not in json.dumps(n1), s)
check("the stamp: the last actions, by name only", isinstance(s.get("recent_actions"), list) and len(s["recent_actions"]) <= 20
      and all(isinstance(x, str) and " " not in x for x in s["recent_actions"]), s.get("recent_actions"))
check("the note's file is in the data folder's feedback\\notes, with its format number",
      os.path.dirname(items[0][0]) == os.path.join(os.environ["SK_DATA_DIR"], "feedback", "notes")
      and json.load(open(items[0][0], encoding="utf-8"))["format"] == F.number("walk note") == WN.FORMAT)

# ---- a kind, and a thing selected
w.go("settings"); app.processEvents()
w.go("tasks"); app.processEvents()
box = NT.open_box(w); app.processEvents()
box.line.setText("This list needs a way to sort by owner"); box.kind.setCurrentIndex(box.kind.findData("Missing"))
n2 = box.keep(); app.processEvents()
check("a kind picked is kept; the page before is the one he came from", n2 and n2["kind"] == "Missing" and n2["n"] == 2
      and n2["stamp"].get("from_page") == "settings", n2)
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem
t = QTableWidget(3, 1, w.stack.currentWidget())
for r in range(3):
    t.setItem(r, 0, QTableWidgetItem("Kestrel thermal row"))
t.show(); t.selectRow(1); t.setFocus(); app.processEvents()
got = NT.where(w)
check("what is selected goes in as a kind and a count, never its words", got.get("selected") == "row" and got.get("selected_n") == 1
      and "Kestrel" not in json.dumps(got), got)
t.setParent(None)

# ---- a line that holds content: kept, held, out of the export
box = NT.open_box(w); app.processEvents()
box.line.setText("Osprey Lancer shows twice in the menu")
n3 = box.keep(); app.processEvents()
check("a line with the effort's name is still kept, and marked held", n3 and n3["n"] == 3 and any("Osprey" in x for x in n3["held"])
      and len(WN.notes()) == 3, n3)
check("... and the status line says it stays out of Walk notes until reworded", "until reworded" in w.statusBar().currentMessage())

# ---- reports from Issues and ideas come in once
IL.save({"type": "Bug", "title": "Make the fixed copy stops", "text": "The progress stayed at Updating fields.", "feature": "Other"},
        IL.Guard(), path=None)
d = w.open_notes(run=False); app.processEvents()
check("Ctrl+Shift+I's window is Walk notes, with the report brought in as note 4 (Broken)", d.windowTitle() == "Walk notes"
      and d.table.rowCount() == 4 and [n["kind"] for _p, n in WN.notes()][-1] == "Broken"
      and WN.notes()[-1][1]["text"].startswith("Make the fixed copy stops. The progress"), d.msg.text())
check("... the report's own file is left where it was, and it comes in only once", len(IL.reports()) == 1
      and w.open_notes(run=False).table.rowCount() == 4)
check("the held note says so in the list, with the words to take out on hover",
      any(d.table.item(r, 4).text() == "Held: reword it" and "Osprey" in d.table.item(r, 4).toolTip() for r in range(d.table.rowCount())))
check("three commands: Export Walk notes..., Reword..., Remove", [b.text() for b in (d.export_btn, d.reword_btn, d.remove_btn)]
      == ["Export Walk notes...", "Reword...", "Remove"])

# ---- the export: shown in full, then written as plain text
p = d.preview(run=False); app.processEvents()
text = p.text.toPlainText()
check("the preview is the whole text: notes 1, 2 and 4, not the held one", "Note 1 |" in text and "Note 2 |" in text and "Note 4 |" in text
      and "Note 3 |" not in text and "Held back until reworded: note 3." in text, text[:400])
check("nothing of the effort is in it", all(x not in text for x in ("Osprey", "Lancer", "FA8810", "Space Systems")))
check("each note says where, where he came from, what is open and the last actions",
      "Where: " in text and "Came from: " in text and "Open: an effort" in text and "Last actions: " in text and "| Missing" in text, text[:900])
out = os.path.join(tmp, "walk.txt")
n = p.save(out)
on_disk = open(out, encoding="utf-8", newline="").read() if os.path.isfile(out) else ""
check("Save writes one plain text file holding exactly what was shown", n == 3 and on_disk.replace("\r\n", "\n") == text, (n, len(on_disk)))
check("its notes are marked exported; the held one is not", sorted(nn["n"] for _p, nn in WN.notes() if nn["exported"]) == [1, 2, 4])
p2 = d.preview(run=False)
check("the next export has nothing new, until Include notes already exported is ticked", not p2.save_btn.isEnabled() and not p2.paths)
p2.again.setChecked(True); app.processEvents()
check("... then the three are offered again", len(p2.paths) == 3 and p2.save_btn.isEnabled())
check("a file that is already there is not written over", p2.save(out) == 0 and "already there" in p2.note.text(), p2.note.text())

# ---- reword lets a held note go out
row = next(r for r in range(d.table.rowCount()) if d.table.item(r, 0).text() == "3")
d.table.selectRow(row)
got = d.reword("The effort's name shows twice in the menu", "Duplicate")
check("reworded without the effort's words, the note is no longer held", got and got["held"] == [] and got["kind"] == "Duplicate")
p3 = d.preview(run=False)
check("... and it is in the next export", "Note 3 |" in p3.text.toPlainText() and len(p3.paths) == 1 and "Held back" not in p3.text.toPlainText())
d.table.selectRow(0); first = d.table.item(0, 0).text(); d.remove()
check("Remove takes a note away", d.table.rowCount() == 3 and all(d.table.item(r, 0).text() != first for r in range(3)))

# ---- an effort above CUI keeps no notes
import secure, sensitivity as S
secure.EFFORT_LEVEL = S.CUI + 1
check("with an effort above CUI open the key keeps nothing and says why", NT.open_box(w) is None and "not kept" in w.statusBar().currentMessage(),
      w.statusBar().currentMessage())
d4 = w.open_notes(run=False)
check("... and the list says so", "not kept" in d4.msg.text() and not d4.export_btn.isEnabled(), d4.msg.text())
secure.EFFORT_LEVEL = S.CUI

n = sum(checks)
print(f"QT NOTETHIS 41030 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
