"""4.134.1 (F1, claude/stationkeeper-acronyms-direction.md): the preview shows a Word find where it is, offscreen.
4.135.0 (T1): highlighted words, then a right-click, Add selected as a term.

The scan names a passage ("table, para 5-12") counted with empty paragraphs too; the preview shows the find's own
paragraph inside it: a table find shows its whole row with the table's heading row and the caption above the table, not
three cells and not the first place in the file with the term. Find > steps to the next find in the same passage.
Running text shows the paragraph with the one before and after; a caption shows the paragraph before it. Fictional
(Kestrel) content."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw
import wordplace as WP
from PySide6.QtWidgets import QApplication

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


d = docxw.Doc()
d.para("Kestrel overview: the KGS ground segment is introduced here first.")      # the same term earlier in the file
d.heading("2 Ground segment")
d.para("The approach below lists each part of the ground segment.")
d.para("")                                                                          # an empty paragraph before the table
d.para("Table 3. Kestrel ground segment parts")
d.table(["Item", "What it does"], [["Antenna", "Tracks the Kestrel craft in each pass"],
                                   ["Modem", "Turns the signal into frames"],
                                   ["KGS router", "Sends the frames from the KGS to the operations centre"],
                                   ["Archive", "Keeps every pass for 90 days"]], [2000, 6000])
d.para("Figure 4. KGS layout at the north site")
d.para("After the figure, the text goes on about the KGS once more.")
path = os.path.join(tmp, "Kestrel_Ground_Volume.docx"); d.save(path)

chunks = []
A.extract_docx(path, os.path.basename(path), lambda m: None, "", chunks)
tab = next((lbl for lbl, text in chunks if "table, para" in lbl and "KGS" in text), None)
cap = next((lbl for lbl, text in chunks if "caption, para" in lbl and "KGS" in text), None)
run = next((lbl for lbl, text in chunks if "para" in lbl and "table" not in lbl and "caption" not in lbl and "once more" in text), None)
check("the scan names a table passage, a caption and running text", tab and cap and run, [c[0] for c in chunks])

pl = WP.place(path, tab, "KGS")
check("a table find: its own row, whole", pl and pl["kind"] == "table" and pl["row"] == ["KGS router", "Sends the frames from the KGS to the operations centre"], pl)
check("with the table's heading row", pl and pl["header"] == ["Item", "What it does"], pl and pl.get("header"))
check("and the caption above the table", pl and pl["above"] == "Table 3. Kestrel ground segment parts", pl and pl.get("above"))
check("the passage's finds are counted: the term twice in that row", pl and pl["count"] == 2 and pl["row_no"] == 4 and pl["rows"] == 5, pl)
pc = WP.place(path, cap, "KGS")
check("a caption shows with the paragraph before it", pc and pc["kind"] == "caption" and pc["find"].startswith("Figure 4.")
      and pc["before"] == "Keeps every pass for 90 days" and not pc["after"], pc)
pr = WP.place(path, run, "KGS")
check("running text: the paragraph with the one before it", pr and pr["kind"] == "text" and "once more" in pr["find"]
      and pr["before"].startswith("Figure 4."), pr)
first = WP.place(path, "Kestrel_Ground_Volume.docx (para 1-1)", "KGS")
check("the place the scan named, not the first in the file", first and "introduced here first" in first["find"] and pl["find"] != first["find"])
check("a passage without the term in its exact case still shows its find", (WP.place(path, tab, "kgs") or {}).get("count") == 2)

app = QApplication([])
from skqt import design as theme
theme.apply(app)
from skqt.foundview import FoundView
fv = FoundView("KGS", [run, tab], lambda n: path if n == os.path.basename(path) else None)
fv.show(); app.processEvents()
fv.show_place(1); app.processEvents()
txt = fv.text.toPlainText()
check("the preview shows the heading row, the row and the caption", fv.state == "text" and "What it does" in txt and "KGS router" in txt
      and "Sends the frames from the KGS" in txt and "Table 3." in txt, txt)
check("not the first place in the file with the term", "introduced here first" not in txt, txt)
check("Find 1 of 2 here", fv.find_lab.text() == "Find 1 of 2 here", fv.find_lab.text())
fv.step(1); app.processEvents()
check("Find > goes to the next find in the same passage", fv.k == 1 and fv.find_k == 1 and fv.find_lab.text() == "Find 2 of 2 here", (fv.k, fv.find_k))
fv.step(1); app.processEvents()
check("past the last, the next place", fv.k == 0 and "once more" in fv.text.toPlainText(), fv.k)
fv.step(-1); app.processEvents()
check("Find < from there lands on the last find of the place before", fv.k == 1 and fv.find_k == 1, (fv.k, fv.find_k))
# 4.135.0 (T1): words highlighted in the preview's text, then a right-click
from PySide6.QtCore import QPoint
from PySide6.QtGui import QTextCursor
check("a preview with no way to add shows no Add selected as a term", fv.text.contextMenuPolicy() != __import__("PySide6.QtCore", fromlist=["Qt"]).Qt.CustomContextMenu)
got = {}
fv2 = FoundView("KGS", [tab], lambda n: path, on_add_term=lambda t, loc, read, crop: got.update(t=t, loc=loc, read=read, crop=crop))
fv2.show(); app.processEvents()
plain = fv2.text.toPlainText(); a = plain.index("KGS router")
c = fv2.text.textCursor(); c.setPosition(a); c.setPosition(a + len("KGS router"), QTextCursor.KeepAnchor); fv2.text.setTextCursor(c)
m = fv2.text.show_menu(QPoint(4, 4), run=False)
acts = [x for x in m.actions() if x.text() == "Add selected as a term"]
check("right-click on highlighted words: Add selected as a term, first", acts and m.actions()[0] is acts[0] and acts[0].isEnabled(), [x.text() for x in m.actions()])
acts[0].trigger() if acts else None
check("... it adds those words with this place and no picture", got.get("t") == "KGS router" and got.get("loc") == tab and got.get("crop") is None, got)
c.clearSelection(); fv2.text.setTextCursor(c)
m = fv2.text.show_menu(QPoint(4, 4), run=False)
check("nothing highlighted: the item is greyed", not m.actions()[0].isEnabled() and "select words first" in m.actions()[0].text(), m.actions()[0].text())
check("the Add as a term... button is gone", not hasattr(fv2, "b_addterm"))
print(f"QT FINDPLACE 41341 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)   # 4.144.1: the preview's page copy job (Word, on its own thread) can still run at exit; Qt's teardown then aborts (0xC0000409)
