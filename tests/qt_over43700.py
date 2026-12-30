"""4.370.0 offscreen (open item 302): a matrix laid over the solicitation on Matrix > Coverage. The customer's words marked
Found, Look At and Not Found; a mark clicked for real; the answers and that they last; Matrix Rows; the new version made
as a copy; the ways in; nothing shredded; and that looking changes nothing. Fictional content (Kestrel)."""
import hashlib, os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, outsidematrix as OM
import outside_fixture as K
import openpyxl
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
told = []
QMessageBox.information = staticmethod(lambda _p, _t, text, *a, **k: told.append(text))
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
reg = E.Registry(os.path.join(cfg, "efforts.json"))
for name in ("Kestrel", "Osprey"):
    d = os.path.join(tmp, name); os.makedirs(d)
    L = E.EffortList(os.path.join(d, f"{name}_Effort_List.xlsx"), name); L.pending = True; L.save()
    reg.put(name, path=L.path)
CHANGED = K.CARGO.replace("3,000", "2,000")
OLD = "The Contractor shall repaint the launch gantry every spring before the review board convenes."
ROWS = [["1", "Section L", "L.2", K.SAYS, "L", "All", None, "Dana Whitfield", "Open", None],
        ["2", "Section L", "L.5.1", K.L51, "L", "I", "1.1", "Rita Okafor", "Drafted", None],
        ["3", "SOW", "4.3.1", CHANGED, "C", "I", "1.2", "Rita Okafor", "Open", None],
        ["4", "SOW", "4.6", K.SITES, "C", "I", None, "Tom Alvarez", "Open", None],
        ["5", "SOW", "9.9", OLD, "C", "I", None, None, "Open", None]]
X = K.book(os.path.join(tmp, "Capture matrix.xlsx"), rows=ROWS)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
was = sha(X)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(secs=0.3):
    t = time.time()
    while time.time() - t < secs:
        app.processEvents(); time.sleep(0.01)


def oranges(page):
    return [b.text() for b in page.findChildren(QPushButton) if b.isVisible() and b.property("kind") == "primary"]


# ---- the effort's own matrix, shredded, one piece not kept
w.open_effort("Kestrel"); w.go("matrix"); pump()
from skqt import outsidematrixview as V
V.start(w); K.read(w.review.M, [K.RFP, K.SOW])
for it in w.review.M.items:
    it["decision"] = "Keep"
V.done(w.matrix_page); pump()
mp = w.matrix_page
before = [dict(it) for it in w.review.M.items]
mp.lay_over(); pump()
o, cov = mp.cov.over, mp.cov
check("More > Lay a Matrix Over the Solicitation opens Coverage on the solicitation", mp.grids.currentWidget() is cov and cov.view == "doc" and o.stack.isVisible() and not o.none.isVisible())
check("our own matrix, all kept: everything is found", o.over.counts()["ok"] == o.over.counts()["all"] == 9, o.over.counts())
check("4.372.0 (D96): nothing left to look at: Next is not orange, Matrix's own button is", len(oranges(mp)) == 1 and oranges(mp) != ["Next to Look At"], oranges(mp))
from skqt import titlecase as TC
check("4.372.0 (D96): the empty page's title is in title case", TC.tc(o.none.title.text()) == "Nothing to Lay Over Yet", TC.tc(o.none.title.text()))

# ---- theirs
bk = OM.read(X); sh = bk["sheets"][bk["best"]]
o.pick_matrix(X, accept=True); pump()
c = o.over.counts()
check("theirs: found, changed and missing", (c["ok"], c["look"], c["no"]) == (3, 1, 5), c)
check("one orange button, and it is this view's", oranges(mp) == ["Next to Look At"], oranges(mp))
check("the counts are on the buttons, in words", [b.text() for b in o.chips.values()] == ["3 Found", "1 Look At", "5 Not Found"], [b.text() for b in o.chips.values()])
check("each document says how many of its requirements are found", any("2 of 5 found" in o.docs.itemText(i) for i in range(o.docs.count())), [o.docs.itemText(i) for i in range(o.docs.count())])
check("nothing brought in, nothing changed", [dict(it) for it in w.review.M.items] == before and sha(X) == was)

# ---- a mark clicked for real
pid = lambda text: next(p["id"] for p in o.over.passages if p["text"] == text)
o.docs.setCurrentIndex(o.docs.findData(K.RFP)); o.open_file(K.RFP); o.draw(); pump()
sheet = o.sheet
doc = sheet.document(); cur = doc.find(K.L51[:30]); cur.setPosition(cur.selectionStart() + 5)
sheet.setTextCursor(cur); sheet.ensureCursorVisible(); pump()
QTest.mouseClick(sheet.viewport(), Qt.LeftButton, Qt.NoModifier, sheet.cursorRect(cur).center() + QPoint(2, 0)); pump()
words = lambda: " | ".join(x.text() for x in o.side.widget().findChildren(__import__("PySide6.QtWidgets", fromlist=["x"]).QLabel))
check("a passage clicked shows the row that covers it", o.sel == pid(K.L51) and "Rita Okafor" in words() and "Found" in words(), (o.sel, words()))
check("... and what can be said about it", list(o.acts) == ["This Row Doesn't Cover It"], list(o.acts))

# ---- Next to Look At, and the answers
o.sel = ""
o.b_next.click(); pump()
first = o.sel
check("Next goes to the first that needs a look, in the solicitation's order", first == pid(K.VEH) and list(o.acts) == ["Add to the New Version", "A Row Covers It..."], (first, list(o.acts)))
o.go_to(pid(K.CARGO)); pump()
check("a changed number is said and marked on both sides", "3,000" in words() and "2,000" in words() and list(o.acts) == ["It's Covered", "Not Covered"] and o.file == K.SOW, words())
o.acts["Not Covered"].click(); pump()
check("Not Covered: it is Not Found now", o.over.state(pid(K.CARGO)) == "no")
o.go_to(pid(K.CARGO)); o.acts["Add to the New Version"].click(); pump()
check("added, and on to the next one", o.over.added(pid(K.CARGO)) and o.sel != pid(K.CARGO))
o.go_to(pid(K.END)); o.acts["A Row Covers It..."].click(); pump()
o.find.setText("gantry"); pump()
shown = [o.which.item(i).text() for i in range(o.which.count()) if not o.which.item(i).isHidden()]
check("A Row Covers It: find the row", len(shown) == 1 and "gantry" in shown[0], shown)
o.which.setCurrentRow(next(i for i in range(o.which.count()) if not o.which.item(i).isHidden())); o.use_row(); pump()
check("... and it is Found", o.over.state(pid(K.END)) == "ok")
o.go_to(pid(K.END)); o.acts["This Row Doesn't Cover It"].click(); pump()
check("taken back: Not Found", o.over.state(pid(K.END)) == "no")
o.go_to(pid(K.VEH)); o.acts["Add to the New Version"].click(); pump()
kept, o.over.todo = o.over.todo, lambda *_a: []; o.draw(); pump()
check("4.372.0 (D96): the last one answered: Next steps back at once", not o.b_next.isEnabled() and len(oranges(mp)) == 1 and oranges(mp) != ["Next to Look At"], oranges(mp))
o.over.todo = kept; o.draw(); pump()
check("... and comes forward when there is one again", oranges(mp) == ["Next to Look At"], oranges(mp))

# ---- Matrix Rows
cov.views["rows"].click(); pump()
check("Matrix Rows: the ones that match nothing (one, and the one answered Not Covered) are first", [x["cells"][1] for x in o.lines.lines[:2]] == [CHANGED, OLD]
      and o.lines.lines[1]["cells"][2] == "Not in the solicitation" and "2 of 5" in o.rows_note.text(), (o.lines.lines[:2], o.rows_note.text()))
i = o.lines.index(next(k for k, x in enumerate(o.lines.lines) if x["cells"][1] == K.L51), 1)
QTest.mouseClick(o.grid.viewport(), Qt.LeftButton, Qt.NoModifier, o.grid.visualRect(i).center()); pump()
check("a row clicked shows its places on the solicitation", cov.view == "doc" and cov.views["doc"].isChecked() and "came from 1 place" in words().casefold(), (cov.view, words()))
o.acts["Show Everything"].click(); pump()

# ---- New Version
cov.views["new"].click(); pump()
new = o.new
L = [x["cells"][2] for x in new.lines.lines]
check("New Version: every row, and the added ones after the row before them", L == [K.SAYS, K.L51, K.VEH, CHANGED, K.CARGO, K.SITES, OLD] or L == [K.SAYS, K.L51, K.VEH, K.CARGO, CHANGED, K.SITES, OLD], L)
check("one orange button: Make the New Version", oranges(mp) == ["Make the New Version"], oranges(mp))
new.b_make.click(); pump()
p = new.made
check("made in Matrix Versions, and the original is as it was", os.path.isfile(p) and os.path.basename(p) == "Capture matrix, version 2.xlsx" and "Matrix Versions" in p and sha(X) == was, p)
ws = openpyxl.load_workbook(p)["Matrix"]
got = [(r[3], r[9]) for r in ws.iter_rows(min_row=3, values_only=True)]
check("the file is what was shown", [g[0] for g in got] == L and [g[0] for g in got if g[1] == "New"] == [x for x in L if x in (K.VEH, K.CARGO)], got)
check("the page says so, with a way to open it", "version 2.xlsx" in new.line.text() and new.open() == p)
o.pick_matrix("own"); cov.views["new"].click(); pump()                   # 4.372.0 (D96)
check("another matrix picked: the page no longer names the first one's file", "Made:" not in new.line.text(), new.line.text())
o.pick_matrix(X, accept=True); cov.views["new"].click(); pump()
check("... and names it again beside its own matrix", "version 2.xlsx" in new.line.text(), new.line.text())

# ---- the answers last
w.open_effort("Osprey"); pump(); w.go("matrix"); pump()
check("another effort does not show it", o.over is None or o.src["kind"] == "own")
w.open_effort("Kestrel"); pump(); w.go("matrix"); mp.lay_over(); pump(); o.pick_matrix(X, accept=True); pump()
check("the answers are there when it is laid again", o.over.added(pid(K.CARGO)) and o.over.state(pid(K.CARGO)) == "no")
cov.views["file"].click(); pump()
check("By File is still there, with Matrix's own orange button back", cov.view == "file" and len(oranges(mp)) == 1 and oranges(mp) != ["Next to Look At"], oranges(mp))

# ---- a file that is not a matrix
bad = os.path.join(tmp, "bad.xlsx"); open(bad, "w").write("no")
o.pick_matrix(bad, accept=True); pump()
check("a file that cannot be read is said plainly", told and "bad.xlsx" in told[-1], told)

# ---- nothing shredded: the document's own words
import docx
w.open_effort("Osprey"); w.go("matrix"); pump()
d = docx.Document()
d.add_heading("4.6 Ground stations", 1); d.add_paragraph(K.SITES); d.add_paragraph(K.UPLINK)
sow = os.path.join(tmp, "Osprey SOW.docx"); d.save(sow)
import docversions as DV
lib = DV.Library(w.ws.p("documents")).load()
lib.add(sow, [{"x": K.SITES}, {"x": K.UPLINK}], role="matrix"); lib.save()
none = lambda: [b.text() for b in mp.findChildren(QPushButton) if b.isVisible() and b.property("kind") == "primary"]
check("before: the empty page", none() == ["Open Shred"], none())
mp.bring_in(X, accept=2); pump()
c = o.over.counts() if o.over else None
check("with nothing shredded, Bring In a Matrix can only lay it over", w.review is None and cov.view == "doc" and mp.grids.isVisible() and not mp.none.isVisible() and not mp.bar.isVisible(),
      (w.review, cov.view, mp.grids.isVisible(), mp.none.isVisible(), mp.bar.isVisible()))
check("... against the document's own words", c and (c["ok"], c["no"], c["all"]) == (1, 1, 2), c)
check("one orange button there too", oranges(mp) == ["Next to Look At"], oranges(mp))
w.go("home"); pump(); w.go("matrix"); pump()
check("left and come back to: still there", o.over is not None and o.isVisible())
cov.views["file"].click(); pump()
check("By File with nothing shredded: the empty page and its ways in", mp.none.isVisible() and oranges(mp) == ["Open Shred"], oranges(mp))

# ---- after bringing it in, one press lays it over
w.open_effort("Kestrel"); w.go("matrix"); pump()
mp.bring_in(X, accept=True); pump()
check("after Bring In a Matrix, a link lays it over the solicitation", "Lay It Over the Solicitation" in w.toaster.text())
w.toaster._on_link(); pump()
check("... and does", cov.view == "doc" and o.src["kind"] == "file" and o.over.counts()["all"] == 9, o.over.counts())

# ---- a matrix in a Word table, from the same file window
dw = docx.Document(); tb = dw.add_table(rows=0, cols=4)
for r in (["Para", "Requirement", "Owner", "Comments"], ["L.2", K.SAYS, "Dana Whitfield", ""], ["4.6", K.SITES, "Tom Alvarez", ""]):
    for c, x in zip(tb.add_row().cells, r):
        c.text = x
W_ = os.path.join(tmp, "Word matrix.docx"); dw.save(W_)
o.pick_matrix(W_, accept=True); pump()
check("a matrix in a Word table is laid over", o.over.counts()["ok"] == 2 and o.name() == "Word matrix.docx", o.over.counts())
o.go_to(pid(K.END)); [o.acts[k].click() for k in ("Add to the New Version",) if k in o.acts]; pump()
cov.views["new"].click(); pump(); q = o.new.make(); pump()
t2 = docx.Document(q).tables[0]
check("... and its new version is a Word file", q.endswith("Word matrix, version 2.docx") and [r.cells[1].text for r in t2.rows if r.cells[3].text == "New"][-1] == K.END, [[c.text for c in r.cells] for r in t2.rows])
check("the file window offers Excel and Word", "*.docx" in OM.FILES and "*.xlsx" in OM.FILES)

# ---- the customer's own pages: a PDF with nothing shredded
w.open_effort("Osprey"); w.go("matrix"); pump()
PDF = os.path.join(os.path.dirname(HERE), "test_samples", "rfp", "Kestrel_RFP_Section_L_Part2.pdf")
lib = DV.Library(w.ws.p("documents")).load(); lib.add(PDF, [], role="matrix"); lib.save()
import overrows as OR
ps = [p for p in OR.solicitation(w.ws).passages if p["file"] == os.path.basename(PDF) and p["kind"] in ("must", "eval")]
Y = K.book(os.path.join(tmp, "Pages.xlsx"), rows=[[str(n), "Section L", p["section"], p["full"], "L", "I", None, "Dana Whitfield", "Open", None] for n, p in enumerate(ps[:-2], 1)])
mp.bring_in(Y, accept=2); pump()
o.docs.setCurrentIndex(o.docs.findData(os.path.basename(PDF))); o.open_file(os.path.basename(PDF)); o.draw(); pump(1)
check("a PDF shows its own pages, marked", o.sheet is o.pages and len(o.pages.marks) >= 0.8 * len(ps), (o.sheet, len(o.pages.marks), len(ps)))
missed = [p["id"] for p in ps if p["id"] in o.pages.marks and o.over.state(p["id"]) == "no"]
m = o.pages.marks[missed[0]]; o.pages.show_one(missed[0]); pump()
QTest.mouseClick(o.pages.viewport(), Qt.LeftButton, Qt.NoModifier, o.pages.mapFromScene(m.rects[0].center())); pump()
check("a mark on the page clicked shows it in the panel", o.sel == missed[0] and "not found in the matrix" in words().casefold(), (o.sel, words()))
if os.environ.get("SK_SHOTS"):
    w.grab().save(os.path.join(os.environ["SK_SHOTS"], "pages.png"))
o._copied(None)                                     # a page copy made in the background ends: the marks are drawn anew
m = o.pages.marks[missed[0]]; was = m.state; m.state = ""
check("4.371.0: a requirement with no mark on the page is not picked", o.pages.at(o.pages.mapFromScene(m.rects[0].center())) == "")
m.state = was
import types
o._copying.update({k: types.SimpleNamespace(isRunning=lambda r=r: r) for k, r in (("tried", False), ("still", True))}); laid = []; lay0 = o.lay
o.lay = lambda *a, **k: (laid.append(1), lay0(*a, **k))[1]
o.refresh(); check("nothing changed: not laid again", not laid)
lib = DV.Library(w.ws.p("documents")).load(); d_ = next(d for d in lib.docs if d["versions"][-1]["file"] == os.path.basename(PDF))
new_ = os.path.join(tmp, "Section L revised.pdf"); shutil.copyfile(PDF, new_); open(new_, "ab").write(b"\n%revised\n")
lib.add(new_, [], doc_id=d_["id"]); lib.save(); o.refresh(); pump()
check("a new version of a customer document: laid again, on the new one", laid and "Section L revised.pdf" in o.sol.files and os.path.basename(PDF) not in o.sol.files, (laid, o.sol.files))
check("... and a PDF copy that failed may be tried again", "tried" not in o._copying)
check("... but not one still being made", "still" in o._copying); o._copying.pop("still", None)
o.lay = lay0
w.open_effort("Kestrel"); w.go("matrix"); mp.lay_over(); pump()

# ---- the room it needs, and the dark look
def cut(page):
    return [x.text() for x in page.findChildren(QPushButton) if x.isVisible() and x.text() and x.width() < x.sizeHint().width() - 2]
for size in ((1024, 700), (1500, 950)):
    w.resize(*size)
    for k in ("doc", "rows", "new"):
        cov.show_view(k); pump()
        check(f"{k} at {size[0]} x {size[1]}: it fits, no button cut short", w.width() <= size[0] and not cut(cov), (w.width(), cut(cov)))
        if os.environ.get("SK_SHOTS"):
            w.grab().save(os.path.join(os.environ["SK_SHOTS"], f"{k}-{size[0]}.png"))
if os.environ.get("SK_SHOTS"):
    cov.show_view("doc"); o.go_to(pid(K.CARGO)); pump(); w.grab().save(os.path.join(os.environ["SK_SHOTS"], "look.png"))
    D.apply(app, "dark"); cov.show_view("doc")
    pump(); w.grab().save(os.path.join(os.environ["SK_SHOTS"], "dark.png"))
print(f"OVER QT {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
