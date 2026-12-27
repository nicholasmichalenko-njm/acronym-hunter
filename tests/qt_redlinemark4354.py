"""4.354.0 offscreen (RL-A, open item 275; his words 2026-12-26 22:55 MT: "Redlining needs to allow users to redline the document
and have them added to an export", 23:03: "Needs to work on word and excel"). Redlining opens on the document: select words,
mark them, see the mark on the page and in the list, export. Fictional content (Kestrel)."""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import openpyxl
import app_gui as A
import docintake as DI, docversions as DV, effort as E, redlinesbook as RB, redlinewrite as RW, workspace as W
from _redlinekit import docx, p, r
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
import hangguard

oops = []
sys.excepthook = lambda k, v, tb: (oops.append(v), sys.__excepthook__(k, v, tb))
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
cell = lambda t: f"<w:tc><w:p><w:r><w:t>{t}</w:t></w:r></w:p></w:tc>"   # noqa: E731
TABLE = f"<w:tbl><w:tr>{cell('Item')}{cell('Due')}</w:tr><w:tr>{cell('Status report')}{cell('Monthly')}</w:tr></w:tbl>"
WD = docx(os.path.join(CD, "Kestrel_Contract.docx"), "".join([
    p("H.4 Deliverables and Data Rights", style="Heading1"), p("Deliver the report within five (5) calendar days of month end."),
    p("Keep all source code in the Government repository \U0001F680 at all times."), TABLE, p("Notify the Contracting Officer of any anomaly.")]))
wb = openpyxl.Workbook(); s1 = wb.active; s1.title = "Items"
for v in (["Item", "Hours", "Total"], ["Status report, five (5) days after month end", 12, "=B2*2"], ["Source code with unlimited rights", 8, "=B3*2"]):
    s1.append(v)
wb.create_sheet("Notes")["A1"] = "See the terms"
XL = os.path.join(CD, "Kestrel_Items.xlsx"); wb.save(XL)
lib = DV.Library(ws.p("documents")).load()
dW = lib.add(WD, DI.read(WD), doc_name="Contract", role="reference")[0]["id"]
dX = lib.add(XL, DI.read(XL), doc_name="Item list", role="reference")[0]["id"]
lib = DV.Library(ws.p("documents")).load(); lib.set_returns(dW, ["redline"]); lib.set_returns(dX, ["redline"])

app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
said = []; real = w.status; w.status = lambda t, *a, **k: (said.append(t), real(t, *a, **k))[1]
w.open_effort("Kestrel"); app.processEvents()
w.go("redline"); app.processEvents()
pg = w.redline_page
seen = lambda x: x.isVisibleTo(w)   # noqa: E731
check("Redlining is one page: no tabs", w._tab_keys == [], w._tab_keys)
check("the Word and the Excel document are on its list; nothing is prepared by itself", [x[3] for x in pg.rows] == ["word", "excel"] and seen(pg.table)
      and not seen(pg.desk) and not os.path.isfile(RB.path_of(LIST, "Kestrel")), pg.rows)
check("the chooser holds the list", [pg.pick_doc.itemText(i) for i in range(pg.pick_doc.count())] == ["All documents", "Contract", "Item list"])
pg.pick_doc.setCurrentIndex(1); pg.pick_doc.activated.emit(1); app.processEvents()
v = pg.page_view
check("choosing a document prepares it and opens its page", pg.doc_id == dW and seen(v) and not seen(pg.table) and v.document().toPlainText().count("Deliver the report") == 1)
check("... with one line on how the copy stands", pg.say.text() == "Word copy matches the customer's document.", pg.say.text())
check("one main button: Export to Word", pg.b_export.text() == "Export to Word" and pg.bar.main is pg.b_export and len(pg.bar.visible_commands()) == 2)
T = [b["text"] for b in pg.work.doc.blocks]
at = lambda n, s: (n, T[n].index(s), T[n].index(s) + len(s))   # noqa: E731

v.select([at(1, "five (5) calendar")]); app.processEvents()
bar = pg.mark_bar
shown = lambda: [k for k, b in bar.b.items() if seen(bar) and not b.isHidden() and not bar.row.isHidden()]   # noqa: E731
check("selecting words offers the four marks beside them", shown() == ["Strike", "Replace", "Insert", "Comment"], shown())
check("... their keys in the hover text only", [(b.text(), b.toolTip()[-1]) for b in bar.b.values()] == [("Strike", "1"), ("Replace", "2"), ("Insert after", "3"), ("Comment", "4")])
QTest.keyClick(v, Qt.Key_2); app.processEvents()
check("2 opens the box", seen(bar.box) and bar.b_ok.text() == "Put It In")
QTest.keyClicks(bar.words, "ten (10) business"); QTest.keyClick(bar.words, Qt.Key_Return); app.processEvents()
check("Enter puts it in", [(m["kind"], m["words"], m["new"]) for m in pg.work.marks] == [("Replace", "five (5) calendar", "ten (10) business")] and not seen(bar), pg.work.marks)
line = v.document().findBlockByNumber(v.block_of[1])
check("... and the page shows it at once", line.text() == "Deliver the report within five (5) calendar ten (10) business days of month end.", line.text())
fm = {}
it = line.begin()
while not it.atEnd():
    f = it.fragment(); fm[f.text().strip()] = (f.charFormat().foreground().color().name(), f.charFormat().fontStrikeOut(), f.charFormat().fontUnderline()); it += 1
check("removed red and struck, added red and underlined", fm.get("five (5) calendar") == ("#c00000", True, False) and fm.get("ten (10) business") == ("#c00000", False, True), fm)
check("... and it is in the workbook", [x["Our words"] for x in RB.read(RB.path_of(LIST, "Kestrel"))] == ["ten (10) business"])

v.select([at(2, "all times")]); QTest.keyClick(v, Qt.Key_1); app.processEvents()
check("1 strikes, past a letter Qt counts as two", pg.work.marks[-1]["words"].strip() == "all times", pg.work.marks[-1])
v.select([at(4, "Due")] if T[4] == "Due" else [(next(i for i, t in enumerate(T) if t == "Monthly"), 0, 7)]); app.processEvents()
n = next(i for i, t in enumerate(T) if t == "Monthly")
v.select([(n, 0, 7)]); QTest.keyClick(v, Qt.Key_4); QTest.keyClicks(bar.words, "Which day?"); QTest.keyClick(bar.words, Qt.Key_Return); app.processEvents()
check("a table cell's words take a comment", pg.work.marks[-1]["kind"] == "Comment" and "row 2, column 2" in pg.work.place(n), pg.work.place(n))

# a click between two words, by the mouse
m4 = next(i for i, t in enumerate(T) if t.startswith("Notify"))
bl = v.document().findBlockByNumber(v.block_of[m4])
c = v.textCursor(); c.setPosition(bl.position() + len("Notify the Contracting Officer")); v.setTextCursor(c); app.processEvents()
pos = v.cursorRect(c).center()
QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, pos); app.processEvents()
check("a click between two words offers Insert here", shown() == ["Insert"] and bar.b["Insert"].text() == "Insert here", (shown(), bar.b["Insert"].text()))
QTest.keyClick(v, Qt.Key_3); QTest.keyClicks(bar.words, "within one day"); QTest.keyClick(bar.words, Qt.Key_Return); app.processEvents()
check("... and puts words there, spaced", pg.work.after(m4) == "Notify the Contracting Officer within one day of any anomaly.", pg.work.after(m4))
c.setPosition(bl.position() + len("Notify the Contr")); QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, v.cursorRect(c).center()); app.processEvents()
check("a click inside a word goes to its nearer end", pg._spans and T[m4][pg._spans[0][1] - 1] != "r" and pg._spans[0][1] in (11, 22), pg._spans)
QTest.keyClick(v, Qt.Key_Escape); app.processEvents()
check("Esc puts the bar away", not seen(bar))

rows = pg.list.items()
check("the list beside the page, in page order", [x["kind"] for x in rows] == ["Replace", "Strike", "Comment", "Insert"] and pg.list.head.text() == "4 redlines", [x["kind"] for x in rows])
pg.list.list.setCurrentRow(3); QTest.keyClick(pg.list.list, Qt.Key_Return); app.processEvents()
check("going to one lights it on the page", v.lit == rows[3]["id"])
QTest.keyClick(pg.list.list, Qt.Key_F2); app.processEvents()
check("Edit opens the box with its words", seen(bar.box) and bar.words.toPlainText() == "within one day" and bar.b_ok.text() == "Save", bar.words.toPlainText())
bar.words.setPlainText("within two days"); QTest.keyClick(bar.words, Qt.Key_Return); app.processEvents()
check("... and saves them", "within two days" in pg.work.after(m4))
rc = pg.list.list.visualItemRect(pg.list.list.item(1))
d1 = pg.list.list.itemDelegate(); docu = d1.doc(pg.list.list.model().index(1, 0), rc.width())
hit = next((QPoint(x, y) for y in range(0, rc.height(), 3) for x in range(0, rc.width(), 4) if docu.documentLayout().anchorAt(QPointF(x, y)) == "off"), None)
QTest.mouseClick(pg.list.list.viewport(), Qt.LeftButton, Qt.NoModifier, rc.topLeft() + hit); app.processEvents()
check("Take It Off is on the row", [x["kind"] for x in pg.list.items()] == ["Replace", "Comment", "Insert"], [x["kind"] for x in pg.list.items()])
pg.b_undo.click(); app.processEvents()
check("Undo puts it back", [x["kind"] for x in pg.list.items()] == ["Replace", "Strike", "Comment", "Insert"])
got = pg.mark("Strike", [at(1, "(5)")])
check("words that already have a redline are refused, in words", got == [] and "already have a redline" in said[-1] and seen(bar.why) and "already" in bar.why.text(), said[-1:])

pg._export_menu()
acts = [a.text() for a in pg.menu.actions() if a.text()]
check("the plain copy is the first choice, the tracked one second", acts == ["Red text and strikethrough: the copy to send", "With tracked changes: for your team to review",
      "Exceptions table (Excel)", "Exceptions table (Word)"], acts)
res = pg.export("plain"); app.processEvents()
check("the copy to send: in the Redlines folder, checked, one line", os.path.isfile(res["path"]) and " - redlined - " in res["path"] and not res["differences"]
      and "made with 3 redlines" in pg.say.text() and "matches the page" in pg.say.text() and "1 comment left out" in pg.say.text(), pg.say.text())
t2 = pg.export("tracked"); app.processEvents()
check("the tracked copy beside it", (t2["made"], t2["comments"]) == (3, 1) and "3 redlines and 1 comment" in pg.say.text() and not t2["differences"] and t2["path"] != res["path"] and os.path.isfile(res["path"]), t2)
xl = pg.exceptions("xlsx")
check("the exceptions table, from the redlines", xl and openpyxl.load_workbook(xl).active.max_row >= 5, xl)
v.select([(1, T[1].index("month"), len(T[1])), (2, 0, 4)]); QTest.keyClick(v, Qt.Key_1); app.processEvents()
check("a selection over two paragraphs is one in each", sum(m["kind"] == "Strike" for m in pg.work.marks) == 3, [m["words"] for m in pg.work.marks])
pg._say()
check("... and the page says the last copy is out of date", "export it again" in pg.say.text(), pg.say.text())

# Excel
pg.open_doc(dX); app.processEvents()
sv = pg.sheet_view
check("the Excel file opens as its cells", seen(sv) and not seen(v) and [sv.tabs.tabText(i) for i in range(sv.tabs.count())] == ["Items", "Notes"] and sv.model.cell(sv.model.index(1, 1))["text"] == "12")
check("Export to Excel", pg.b_export.text() == "Export to Excel")
pg._export_menu(); acts = pg.menu.actions()
check("... says Excel has no tracked changes", any("no tracked changes" in a.text() and not a.isEnabled() for a in acts) and not any("With tracked" in a.text() for a in acts))
i = sv.model.index(1, 1); rc = sv.table.visualRect(i)
QTest.mouseClick(sv.table.viewport(), Qt.LeftButton, Qt.NoModifier, rc.center()); app.processEvents()
check("a number cell is redlined whole: Strike, Replace, Comment", shown() == ["Strike", "Replace", "Comment"], shown())
bar.press("2"); QTest.keyClicks(bar.words, "14"); QTest.keyClick(bar.words, Qt.Key_Return); app.processEvents()
i = sv.model.index(1, 0); rc = sv.table.visualRect(i); vp = sv.table.viewport()
a, b = rc.topLeft() + QPoint(6, 14), rc.topLeft() + QPoint(90, 14)
QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, a)
app.sendEvent(vp, QMouseEvent(QEvent.MouseMove, QPointF(b), QPointF(vp.mapToGlobal(b)), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, b); app.processEvents()
check("one press and drag selects words in a cell", pg._spans and pg._spans[0][0] == ("Items", "A2") and pg._spans[0][2] > pg._spans[0][1] and shown() == ["Strike", "Replace", "Insert", "Comment"], (pg._spans, shown()))
tx = "Status report, five (5) days after month end"
sv.select([(("Items", "A2"), tx.index("five"), tx.index(" days"))]); QTest.keyClick(sv.cell_view, Qt.Key_2)
QTest.keyClicks(bar.words, "ten (10)"); QTest.keyClick(bar.words, Qt.Key_Return); app.processEvents()
check("both are in the list, by sheet and cell", [(x["place"], x["new"]) for x in pg.list.items()] == [("Items, A2", "ten (10)"), ("Items, B2", "14")], [(x["place"], x["new"]) for x in pg.list.items()])
res = pg.export("plain"); app.processEvents()
check("the Excel copy: checked, and the total it upsets is listed", res["path"].endswith(".xlsx") and not res["differences"] and "1 formula" in pg.say.text() and "shows an error" in pg.say.text()
      and pg.found()[1][0][1] == "Items, C2", pg.say.text())

# the workbook's folder refuses the write: the redline waits, and is on the page and in the list all the same
import redlinesbook as RB
kept, n = RB.write, len(pg.work.marks)


def _refuse(*a, **k):
    raise OSError("refused")


RB.write = _refuse
got = pg.mark("Comment", [(("Notes", "A1"), 0, 0)], "Is this right?")
check("a redline that could not be saved yet is shown", len(got) == 1 and len(pg.list.items()) == n + 1 and pg.b_undo.isEnabled() and pg.retry.isActive() and "wait here" in said[-1],
      (got, len(pg.list.items()), pg.retry.isActive(), said[-1:]))
RB.write = kept
pg._save_waiting(); check("... and saved when it can be", pg.work.keeper.waiting == 0 and len(pg.work.marks) == n + 1)
pg.undo(); check("... and comes off with Undo", len(pg.work.marks) == n)

# opened again
w.go("library"); app.processEvents(); w.go("redline"); app.processEvents()
check("Redlining comes back on the document", pg.doc_id == dX and seen(sv))
w.close(); w2 = MainWindow(app, cfg, A.APP_VERSION); w2.resize(1300, 800); w2.show(); w2.open_effort("Kestrel"); app.processEvents()
w2.go("redline")
for _ in range(5):
    app.processEvents()
p2 = w2.redline_page
check("... and after a restart, with its redlines", p2.doc_id == dX and len(p2.work.marks) == 2, p2.doc_id)
p2.open_doc(dW); app.processEvents()
check("the Word document's redlines are there too", len(p2.work.marks) == 6 and p2.work.stale() is True, len(p2.work.marks))
p2.pick_doc.setCurrentIndex(0); p2.pick_doc.activated.emit(0); app.processEvents()
check("All documents goes back to the list", p2.table.isVisibleTo(w2) and not p2.desk.isVisibleTo(w2) and "ready to redline" in p2.say.text(), p2.say.text())
w2.close()
check("nothing went wrong unseen", not oops, oops)
print(f"REDLINEMARK4354 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
