"""4.324.0 offscreen: a button's words are never cut off (his words 2026-12-23 13:06 MT: "noticing text getting cut off in
buttons ... make sure buttons and such are shaped and sized to avoid this and that scaling the app doesnt cause this
either"). Run at every Size (90 to 150%), each in its own process, since Qt reads the size at start: a question's own
buttons (Update Now), the button in focus, one that is picked, a round choice with a thicker edge, tabs, a squeezed
button, a drop-down, rows that hold drop-downs. Fictional."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
SIZES = (90, 100, 110, 125, 150)
if len(sys.argv) < 2:                                       # one process a size, all at once
    runs = []
    for s in SIZES:
        env = dict(os.environ, QT_SCALE_FACTOR="%g" % (s / 100), QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_THEME="dark")
        runs.append((s, subprocess.Popen([sys.executable, os.path.abspath(__file__), str(s)], env=env, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT)))
    bad = 0
    for s, p in runs:
        out = p.communicate(timeout=300)[0].decode("utf-8", "replace")
        print(f"--- Size {s}%"); print("\n".join(x for x in out.splitlines() if "propagateSizeHints" not in x))
        bad += p.returncode != 0
    print(f"QT FIT WORDS {'FAIL' if bad else 'OK'} ({len(SIZES) - bad}/{len(SIZES)} sizes)")
    sys.exit(1 if bad else 0)

os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QDialogButtonBox, QHBoxLayout, QMessageBox, QPushButton, QTableWidget,
                               QTabWidget, QToolButton, QVBoxLayout, QWidget)
import cutoff
cutoff.watch()
from skqt import adaptive, design as D
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); D.apply(app)


def drawn(w):
    """What w and its parts draw cut off, after it is laid out."""
    app.processEvents(); app.processEvents()
    cutoff.SEEN.clear()
    w.grab(); app.processEvents()
    return cutoff.cut()


for words in (("Update now", "Not now"), ("Keep mine", "Open theirs"), ("Keep working", "Wait and try again")):
    box = QMessageBox(); box.setText("Efforts, settings and the database are not touched.")
    ok = box.addButton(words[0], QMessageBox.AcceptRole); box.addButton(words[1], QMessageBox.RejectRole)
    box.show(); ok.setFocus(); got = drawn(box)
    check(f"a question's buttons show all their words: {words}", not got, got)
    box.hide()

host = QWidget(); v = QVBoxLayout(host)
row = QHBoxLayout(); v.addLayout(row)
btns = [D.button(t, k) for t in ("Find <", "Up", "Enlarge", "Attach a file...", "Open in outline") for k in (None, "primary", "ghost", "danger")]
bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.button(QDialogButtonBox.Ok).setText("Make the setup"); v.addWidget(bb)
chips = []
for t in ("By requirement", "Global Standards", "This effort", "Authors"):
    b = QPushButton(t); b.setCheckable(True); chips.append(b)
    b.setStyleSheet("QPushButton{border:1px solid #888;border-radius:12px;padding:3px 10px}QPushButton:checked{border:2px solid #36c;font-weight:600}")
tool = QToolButton(); tool.setText("more choices")
for n, b in enumerate(btns + chips + [tool]):
    line = QHBoxLayout(); line.addWidget(b); line.addStretch(1); v.addLayout(line)
host.show(); app.processEvents()
bad = []
for b in btns + chips + [tool]:
    b.setFocus(); bad += drawn(host)
check("a button shows all its words while it is in focus", not bad, bad[:6])
before = [b.sizeHint().width() for b in chips]
for b in chips:
    b.setChecked(True)
check("a picked button shows all its words", not drawn(host), drawn(host))
check("... and does not change size when it is picked", before == [b.sizeHint().width() for b in chips], before)

tabs = QTabWidget()
for t in ("read back", "the list", "to decide"):
    tabs.addTab(QWidget(), t)
tabs.show(); got = drawn(tabs)
check("a set of tabs shows all its words", not got, got)

# squeezed by a page: shortened with "...", never cut through a letter
from skqt import fitwords as FW, titlecase as TC
seen = []
_fit = FW.fit
FW.fit = lambda *a: seen.append((a[1].width(), _fit(*a))) or seen[-1][1]
tight = D.button("Add to exclusion list"); tight.show(); tight.setFixedWidth(80); app.processEvents(); seen.clear(); tight.grab()
check('a button with far too little room ends in "..."', seen and seen[-1][1][0].startswith("Add") and seen[-1][1][0].endswith("\u2026"), seen)
combo = QComboBox(); combo.addItem("new version of the statement of work"); combo.show(); combo.setFixedWidth(120); app.processEvents(); seen.clear(); combo.grab()
check('a drop-down too narrow for its choice ends in "...", its words as written', seen and seen[-1][1][0].startswith("new") and seen[-1][1][0].endswith("\u2026"), seen)
FW.fit = _fit

t = QTableWidget(0, 2); t.show(); adaptive.tune(t)
for r in range(3):
    t.insertRow(r); c = QComboBox(); c.addItems(["Customer document", "Reference"]); t.setCellWidget(r, 0, c)
t.setColumnWidth(0, 220); t.resize(400, 200)
app.processEvents()
got = drawn(t)
check("rows that hold drop-downs are tall enough for their words", not got and t.rowHeight(0) >= t.cellWidget(0, 0).sizeHint().height(), (t.rowHeight(0), got))
t2 = QTableWidget(0, 1); adaptive.tune(t2); t2.setRowCount(10); t2.setCellWidget(7, 0, QComboBox()); app.processEvents()
check("... also when only a later row holds one", t2.rowHeight(7) >= t2.cellWidget(7, 0).sizeHint().height() + 2, t2.rowHeight(7))
plain = QTableWidget(3, 2); plain.show(); adaptive.tune(plain); app.processEvents()
check("... a table of words keeps its compact rows", plain.verticalHeader().defaultSectionSize() == adaptive.ROW_H)

panel = QWidget(); col = adaptive.TopColumn(panel)
note = D.label("Select a requirement to see the customer's words, where it came from and its topics.", "muted"); col.addWidget(note)
panel.resize(230, 400); panel.show(); got = drawn(panel)
check("a note in a narrow panel gets the height its lines need, at the top", not got and note.y() < 30, (note.geometry(), got))

title = D.label("Acronyms, Abbreviations, Measurements and Units", "display", wrap=False); title.show(); app.processEvents()
title.setFixedWidth(int(title.sizeHint().width() * 0.75)); got = drawn(title)
check("a page's long title gets smaller on a narrow screen, with every word", not got, got)

print(f"{sum(checks)}/{len(checks)} checks passed at {sys.argv[1]}%")
sys.stdout.flush()
hangguard.end(0 if all(checks) else 1)
