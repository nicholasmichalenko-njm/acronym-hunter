"""4.290.0 offscreen: titles and button text in title case. His words 2026-12-21: "I want first letter capitalized titles
and button text. Example, This Effort, This Document etc."; his card 2026-12-22 02:12Z "Chicago: small words lower".
The style draws button, tab, group box, menu and title words in title case while the code keeps its words (text()
unchanged); window title bars, check boxes, sentences and data are left as written. Fictional."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
from PySide6.QtCore import QPoint
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QGroupBox, QHBoxLayout, QMenu, QPushButton, QTabBar,
                               QToolButton, QVBoxLayout, QWidget)
from skqt import design as D
from skqt import titlecase as TC
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tc = TC.tc
CASES = [("Add to effort list", "Add to Effort List"), ("This effort", "This Effort"), ("This document", "This Document"),
         ("Not a term: this effort", "Not a Term: This Effort"), ("Edit the find...", "Edit the Find..."),
         ("Leave out", "Leave Out"), ("Write it out here", "Write It Out Here"), ("Take out of this section", "Take Out of This Section"), ("Open in Word", "Open in Word"), ("Go to page", "Go to Page"),
         ("Pre-award look at the KSAT link", "Pre-Award Look at the KSAT Link"), ("5 more", "5 More"),
         ("Back to this version's list", "Back to This Version's List"), ("Scan again \u2014 include comments", "Scan Again \u2014 Include Comments"),
         ("Export as Excel...\tCtrl+E", "Export as Excel...\tCtrl+E"), ("It is: acro.", "It Is: Acro."), ("+ Topic", "+ Topic")]
check("Chicago title case: small words lower inside, first, last and after a colon capitalized",
      all(tc(a) == b for a, b in CASES), [(a, tc(a)) for a, b in CASES if tc(a) != b])
KEPT = ["Use v4.2", "Import from kestrel_plan.docx", "Add \"ksat\" here", "e.g. this", "Open C:\\Kestrel\\plan", "in^3 to in\u00b3"]
check("data kept as written: a version, a file name, a quoted word, e.g., a path, a unit power",
      [tc(x).split(" ")[0] if x.startswith("e.g.") else tc(x) for x in KEPT] ==
      ["Use v4.2", "Import from kestrel_plan.docx", "Add \"ksat\" Here", "e.g.", "Open C:\\Kestrel\\plan", "in^3 to in\u00b3"],
      [tc(x) for x in KEPT])
check("a capital in the code is never lowered", tc("Add To The List") == "Add To The List" and tc("Wall of Truth") == "Wall of Truth")

app = QApplication.instance() or QApplication(sys.argv)
D.apply(app)


def same_look(a, b):
    """Two widgets of one size draw the same pixels."""
    w = max(a.sizeHint().width(), b.sizeHint().width()); h = max(a.sizeHint().height(), b.sizeHint().height())
    a.resize(w, h); b.resize(w, h)
    return a.grab().toImage() == b.grab().toImage()


host = QWidget(); lay = QVBoxLayout(host)
b = D.button("Add to effort list", "primary"); lay.addWidget(b)
ref = TC.keep(D.button("Add to Effort List", "primary")); lay.addWidget(ref)
chk = QCheckBox("include comments"); lay.addWidget(chk)
chk_ref = QCheckBox("include comments"); lay.addWidget(chk_ref)
chk_up = QCheckBox("Include Comments"); lay.addWidget(chk_up)
data = TC.keep(QPushButton("zone quality watch")); lay.addWidget(data)
data_ref = TC.keep(QPushButton("zone quality watch")); lay.addWidget(data_ref)
tool = QToolButton(); tool.setText("more choices"); lay.addWidget(tool)
tool_ref = TC.keep(QToolButton()); tool_ref.setText("More Choices"); lay.addWidget(tool_ref)
title = D.label("words on the page", "title", wrap=False); lay.addWidget(title)
title_ref = TC.keep(D.label("Words on the Page", "title", wrap=False)); lay.addWidget(title_ref)
body = D.label("a sentence stays a sentence", wrap=False); lay.addWidget(body)
body_ref = D.label("a sentence stays a sentence", wrap=False); lay.addWidget(body_ref)
tabs = QTabBar(); tabs.addTab("by document"); tabs.addTab("this effort"); lay.addWidget(tabs)
tabs_ref = TC.keep(QTabBar()); tabs_ref.addTab("By Document"); tabs_ref.addTab("This Effort"); lay.addWidget(tabs_ref)
grp = QGroupBox("what to read"); QHBoxLayout(grp); lay.addWidget(grp)
grp_ref = TC.keep(QGroupBox("What to Read")); QHBoxLayout(grp_ref); lay.addWidget(grp_ref)
from PySide6.QtCore import Qt
for w_ in host.findChildren(QWidget):
    w_.setFocusPolicy(Qt.NoFocus)          # no focus ring, so two widgets compare by their words alone
host.show(); app.processEvents()

check("the code's words stay as written: text() is unchanged", b.text() == "Add to effort list" and tabs.tabText(0) == "by document"
      and title.text() == "words on the page")
check("a button is drawn in title case", same_look(b, ref), (b.size(), ref.size(), b.sizeHint(), ref.sizeHint()))
fm = QFontMetrics(b.font())
check("a button is wide enough for its words in title case", b.sizeHint().width() >= ref.sizeHint().width(),
      (b.sizeHint().width(), ref.sizeHint().width()))
check("a tool button is drawn in title case", same_look(tool, tool_ref))
check("a page or card title is drawn in title case", same_look(title, title_ref))
check("tab names are drawn in title case", tabs.grab().toImage() == (tabs_ref.resize(tabs.size()) or tabs_ref).grab().toImage())
check("a group box title is drawn in title case", same_look(grp, grp_ref))
check("a check box keeps its words as a sentence", same_look(chk, chk_ref) and not same_look(chk, chk_up))
check("a label that is not a title is left as written", same_look(body, body_ref))
check("a button marked keep (its text is data, such as a meaning) is left as written", same_look(data, data_ref))

# a title in a tight spot (room for its words only as the code wrote them) is drawn a little tighter, never cut off
seen = []
_item = TC.item_text
TC.item_text = lambda *a: seen.append(_item(*a)) or seen[-1]
tight = D.label("words on the page", "title", wrap=False)
tight.show(); app.processEvents()                  # polished: the title's own type size
tight.setFixedWidth(QFontMetrics(tight.font()).horizontalAdvance("words on the page") + 1)
app.processEvents(); seen.clear(); tight.grab()
TC.item_text = _item
got = [x for x in seen if x[0] in ("Words on the Page", "words on the page")]
check("a title with no spare room is drawn in title case with its letters a little closer",
      got and got[-1][0] == "Words on the Page" and got[-1][1] is not None and got[-1][1].letterSpacing() < 100,
      [(t, f.letterSpacing() if f else None) for t, f in got])
wide = D.label("words on the page", "title", wrap=False)
check("... with its room, the title is wider than the sentence (Qt's layouts give it the room)",
      wide.sizeHint().width() > QFontMetrics(wide.font()).horizontalAdvance("words on the page"))

# window titles
dlg = QDialog(); dlg.setWindowTitle("Start an effort"); app.processEvents()
check("a window's title bar is left as written (it carries names of efforts and files)", dlg.windowTitle() == "Start an effort", dlg.windowTitle())
dlg2 = QDialog(); dlg2.setWindowTitle("Import from kestrel_plan.docx"); app.processEvents()
check("a window title's data is kept", dlg2.windowTitle() == "Import from kestrel_plan.docx", dlg2.windowTitle())

# menu entries: the option the style is handed is in title case
m = QMenu(); m.addAction("export as excel..."); m.addAction("this effort")
from PySide6.QtWidgets import QStyle, QStyleOptionMenuItem
o = QStyleOptionMenuItem(); o.text = "export as excel...\tCtrl+E"
check("a menu entry is drawn in title case, its shortcut kept", TC.menu_option(o, m).text == "Export as Excel...\tCtrl+E")
m2 = TC.keep(QMenu())
check("... a menu marked keep (it lists data) is left as written", TC.menu_option(o, m2).text == o.text)
m.popup(QPoint(0, 0)); app.processEvents()
sz = m.sizeHint().width(); m.hide()
check("a menu is wide enough for its entries in title case", sz >= QFontMetrics(m.font()).horizontalAdvance("Export as Excel..."))

# a list of sections marked "title" (Settings'): its rows in title case; any other list is left as written
from PySide6.QtWidgets import QListWidget, QStyleOptionViewItem
secs = QListWidget(); secs.setProperty("sk_case", "title"); plain = QListWidget()
ov = QStyleOptionViewItem(); ov.text = "keyboard shortcuts"
check("Settings' section list rows are drawn in title case; other lists are not",
      TC.row_option(ov, secs.viewport()).text == "Keyboard Shortcuts" and TC.row_option(ov, plain.viewport()).text == "keyboard shortcuts")
import inspect, skqt.settingspage as SP
check("... Settings marks its section list", 'setProperty("sk_case", "title")' in inspect.getsource(SP))

# the acronym card's tiles paint their own words: in title case, and fits() measures them so
from skqt import cardtiles as CT
import inspect
check("the card's tiles draw and measure their words in title case",
      "tc(self.words)" in inspect.getsource(CT.Tile.paintEvent) and "tc(str(words))" in inspect.getsource(CT.fits))

print(f"{sum(checks)}/{len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
