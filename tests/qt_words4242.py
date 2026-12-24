"""4.242.0 (LF3, the look and feel direction, his card L2 2026-12-18 20:14 MT "Titles speak, tooltips explain"): no page
shows a line under its title (the line is the title's tooltip); a card's how-to line is its title's tooltip, while a
card that says what a choice will change keeps its line; an empty state is one heading, at most one short line and its
button, the rest in the heading's tooltip. A page another role holds still says so (a warning stays on the page)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QLabel
from skqt import design as D
from skqt.pagetitles import TITLES

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([])
D.apply(app)
c = D.Card("Leftovers", "What must not go out: the setup's reference text and file properties.")
c.show(); app.processEvents()
check("a card's how-to line is its title's tooltip, not a line on the page", not c.subtitle.isVisible()
      and c.title.toolTip() == "What must not go out: the setup's reference text and file properties."
      and c.subtitle.text().startswith("What must not go out"))
c.subtitle.setText("Each volume's own leftovers.")
check("... a new line goes to the tooltip too", c.title.toolTip() == "Each volume's own leftovers." and not c.subtitle.isVisible())
k = D.Card("Fix a Copy", "Stationkeeper never changes your file.", say=True); k.show(); app.processEvents()
check("a card that says what a choice will change keeps its line", k.subtitle.isVisible())

e = D.EmptyState("No documents yet", "Add the customer's files and your own, or drop files or a folder on this page.",
                 "Add documents...", lambda: None)
e.resize(600, 300); e.show(); app.processEvents()
shown = [l.text() for l in e.findChildren(QLabel) if l.isVisible()]
check("an empty state: a heading, one short line and its button", shown[0] == "No documents yet" and len(shown) == 2
      and len(shown[1]) <= D.SHORT_LINE, shown)
long = D.EmptyState("Nothing to decide yet", "Select the effort's documents to read: the customer's, our drafts or any "
                    "other. Every acronym, abbreviation, unit and symbol found comes here to decide. Files are added on Documents.",
                    "Select a Document...", lambda: None)
long.resize(600, 300); long.show(); app.processEvents()
shown = [l for l in long.findChildren(QLabel) if l.isVisible()]
check("... a long explanation is cut to its first sentence; all of it is the heading's tooltip",
      len(shown) == 2 and shown[1].text() == "Select the effort's documents to read: the customer's, our drafts or any other."
      and "Files are added on Documents." in shown[0].toolTip(), [l.text() for l in shown])
very = D.EmptyState("Pick a section", "Click a section in the structure to see what it is and everything in it, with every "
                    "element, its requirements and its place in the response laid out in full detail for you.")
very.show(); app.processEvents()
shown = [l for l in very.findChildren(QLabel) if l.isVisible()]
check("... a first sentence too long for one line leaves the heading alone", len(shown) == 1 and "Click a section" in shown[0].toolTip())

before = {id(x) for x in app.topLevelWidgets() if x.isVisible()}
D.EmptyState("Nothing yet", "A short line.", "Add...", lambda: None)
check("building an empty state opens no window of its own (its line is shown only inside it)",
      not [x for x in app.topLevelWidgets() if x.isVisible() and id(x) not in before])
from skqt.mainwin import MainWindow
w = MainWindow(app, os.path.join(tmp, "config"), A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
seen, lined = 0, []
for step in ("home", "library", "acronyms", "assign", "settings", "styles", "rules", "refs", "efforts"):
    if step not in TITLES:
        continue
    w.go(step); app.processEvents(); seen += 1
    if w.page_sub.isVisibleTo(w):
        lined.append(step)
check("no page shows a line under its title", seen >= 6 and not lined, lined)
w.go("settings"); app.processEvents()
check("... the line is the title's tooltip", w.page_title.toolTip() == TITLES["settings"][1], w.page_title.toolTip())
w.close()
n = sum(checks)
print(f"QT WORDS4242 PASS ({n}/{len(checks)})" if n == len(checks) else f"QT WORDS4242 FAIL ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
