"""4.366.0 offscreen (open item 293, OX-1 and OX-2): Bring In a Matrix from Matrix's More menu and from the empty page;
the one window (columns, sections and status words asked once, the groups, the number on the button); one Undo; the
line on Matrix after a document is shredded later; our own export sent on, an outside file picked at Bring the edited
matrix back opened here; and a 25,000-row matrix that keeps the window usable. Fictional content (Kestrel)."""
import copy, hashlib, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import compliance as C, effort as E, matrixdesign as MD, setupdoc as SD
import outside_fixture as K
import outsideplan as OP
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox, QPushButton
told = []
QMessageBox.information = staticmethod(lambda _p, _t, text, *a, **k: told.append(text))
from skqt import design as D, outsidematrixview as V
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
X = K.book(os.path.join(tmp, "Capture matrix.xlsx"))
sha = hashlib.sha256(open(X, "rb").read()).hexdigest()
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(secs=0.3):
    t = time.time()
    while time.time() - t < secs:
        app.processEvents(); time.sleep(0.01)


def tick(dlg, row):
    dlg.lines.setData(dlg.lines.index(row, 0), Qt.Checked, Qt.CheckStateRole)


# ------------------------------------------------------------------ 1. starting from theirs, on the empty page
w.open_effort("Kestrel"); w.go("matrix"); pump()
mp = w.matrix_page
ways = [b.text() for b in mp.none.findChildren(QPushButton) if b.isVisible()]
check("the empty page: Open Shred, and the quieter Bring In a Matrix...", ways == ["Open Shred", "Bring In a Matrix..."]
      and mp.none.findChildren(QPushButton)[1].property("kind") != "primary", ways)
mp.bring_in(X, accept=False)
d = mp.outside_dialog; d.show(); pump()
check("cancelled: no matrix is made", w.review is None)
check("their headings, each with what it was read as", d.cols.columnCount() == 10 and [cb.currentText() for cb in d.boxes.values()][:5]
      == ["Not used", "Source", "Reference", "Requirement", "Type"], [cb.currentText() for cb in d.boxes.values()])
check("with nothing shredded: only the rows and the repeats", [b.text() for b in d.tabs.values() if b.isVisible()] == ["Their Rows (9)", "Same Row Twice (1)"],
      [b.text() for b in d.tabs.values() if b.isVisible()])
check("their sections start as Add Theirs; Open is asked once", [d.ask.item(r, 0).text() for r in range(d.ask.rowCount())]
      == ["Section 1.1", "Section 1.2", "Section 2", "Section 3", "Status Open"] and d.picks[0][1].currentText() == "Add Theirs"
      and [d.picks[4][1].itemText(i) for i in range(3)] == ["Not Started", "Drafted", "Addressed"], [d.ask.item(r, 0).text() for r in range(d.ask.rowCount())])
check("the button says how many", d.b_ok.text() == "Bring In 9 Rows" and d.b_ok.isEnabled(), d.b_ok.text())
check("every field has a name a screen reader can say", all(cb.accessibleName() for cb in d.findChildren(QComboBox)) and d.grid.accessibleName() and d.cols.accessibleName())
d.set_role(3, "notes"); pump()
check("with no column of wording the button waits and says why", not d.b_ok.isEnabled() and "requirement" in d.note.text(), d.note.text())
d.set_role(3, "requirement"); d.set_role(0, "own"); d.set_role(9, "notes")
d.picks[4][1].setCurrentIndex(1); pump()
d.grid.selectRow(0); QTest.keyClick(d.grid, Qt.Key_Space); pump()
check("Space clears a row and the number follows", d.b_ok.text() == "Bring In 8 Rows", d.b_ok.text())
QTest.keyClick(d.grid, Qt.Key_Space); pump()
n = d.apply(); d.close(); pump()
M = w.review.M
check("the matrix starts with their rows, marked, and their outline", n["rows"] == 9 and len(M.items) == 9 and len(OP.theirs(M)) == 9 and len(M.outline) == 4
      and K.by_text(M, K.SAYS)["status"] == "Drafted", n)
check("the page shows the matrix now", mp.bar.isVisible() and not mp.none.isVisible() and not mp.theirs_line.isVisible())
mp.switch("sentences"); pump()
cells = [mp.grid.table.item(r, 0).text() for r in range(mp.grid.table.rowCount())]
check("By Requirement marks each of them From their matrix", len(cells) == 9 and all("From their matrix" in c for c in cells), cells)
t = mp.grid.table                                     # the words are on the screen, not only in the cell (seen cut off in the built app)
wants = [t.itemDelegate().sizeHint(__import__("PySide6.QtWidgets", fromlist=["x"]).QStyleOptionViewItem(), t.model().index(r, 0)) for r in range(9)]
check("the mark is on the row's one line, and the column is wide enough for it", all("\n" not in c for c in cells)
      and all(t.fontMetrics().horizontalAdvance(c) <= t.columnWidth(0) for c in cells) and all(z.height() <= t.rowHeight(r) for r, z in enumerate(wants)),
      (t.columnWidth(0), [(z.height(), t.rowHeight(r)) for r, z in enumerate(wants)][:3]))
w.go("assign"); pump()
docs = [w.assign_page.files.itemText(i) for i in range(w.assign_page.files.count())]
check("Shred does not offer their workbook as a customer document", not any("Capture matrix" in x for x in docs), docs)
w.go("matrix"); pump()
check("the columns he set are remembered", V.OM.roles_for(d.sheet, w.config_dir)[0] == "own")
check("a dated copy is with the effort and theirs is unchanged", os.listdir(os.path.join(tmp, "Kestrel", "Matrix Versions"))
      and hashlib.sha256(open(X, "rb").read()).hexdigest() == sha)
check("the foot of the window offers the Undo", "their matrix" in w.undo_line.text(), w.undo_line.text())
w.undo_here(); pump()
check("one Undo: empty again, with the same two ways in", not w.review.M.items and not w.review.M.outline and mp.none.isVisible())
mp.bring_in(X, accept=True); pump()
M = w.review.M
check("brought in again", len(M.items) == 9)

# ------------------------------------------------------------------ 2. a document shredded later: the line on Matrix
work = {it["id"]: (it["owner"], it["status"], it["notes"], it["map"]) for it in M.items}
K.read(M, (K.RFP, K.SOW)); w.changed(); w.go("matrix"); mp.refresh(); pump()
check("the line says how many are in it", mp.theirs_line.isVisible() and mp.theirs_line.b.text() == "8 of 9 rows from their matrix are in the documents shredded. Look at Them",
      mp.theirs_line.b.text())
V.look(mp, accept=False); d = mp.outside_dialog; d.show(); pump()
check("the same groups open, with no columns to set", d.b_ok.text() == "Match 8 Rows" and not hasattr(d, "cols")
      and [b.text() for b in d.tabs.values() if b.isVisible()] == ["Matches (8)", "Words Differ (1)", "Not in the Documents Shredded (0)"],
      [b.text() for b in d.tabs.values() if b.isVisible()])
d.apply(); d.close(); pump()
check("matched: the customer's words, and no owner, status, note or section lost",
      all((it["owner"], it["status"], it["notes"], it["map"]) == work[it["id"]] for it in M.items if it["id"] in work) and len(M.items) == 10
      and K.by_text(M, K.VEH)["file"] == K.RFP)
check("the line stays for the one not found", mp.theirs_line.b.text() == "1 row from their matrix is not in the documents shredded. Look at Them", mp.theirs_line.b.text())
M.items = [it for it in M.items if it["text"] != K.END]; mp.refresh()
V.look(mp, accept=False); d = mp.outside_dialog; d.show(); d.show_group("new"); pump()
check("a row not found: Keep These Rows or Take Them Out", d.b_keep.isVisible() and d.b_out.isVisible() and len(d.lines.lines) == 1)
d.grid.selectRow(0); d.settle(False); pump()
check("taken out, one Undo puts it back", len(M.items) == 8 and w.undo_here() is not False and len(w.review.M.items) == 9 and len(OP.theirs(w.review.M)) == 1)
V.look(mp, accept=False); d.close(); d = mp.outside_dialog
d.show_group("new"); d.settle(True, [x["cells"][0] for x in d.lines.lines]); pump()
check("kept: the mark and the line are gone", len(w.review.M.items) == 9 and not OP.theirs(w.review.M) and not mp.theirs_line.isVisible())
d.close()

# ------------------------------------------------------------------ 3. onto a shredded effort
w.open_effort("Osprey"); pump()
M = K.matrix(os.path.join(tmp, "m2")); w.set_matrix(M, new=True)
ims = K.by_text(M, K.IMS); ims.update(decision="Keep", owner="Our Person", map="1.2 Vehicle Design", lm="L")
w.go("matrix"); mp = w.matrix_page; mp.refresh(); pump()
check("Bring In a Matrix... is in the More menu, not on the bar", "Bring In a Matrix..." in [a.text() for a in mp.bar.more_menu.actions()]
      and "Bring In a Matrix..." not in [b.text() for b in mp.bar.findChildren(QPushButton)])
was = copy.deepcopy((M.items, M.outline))
mp.bring_in(X, accept=False); d = mp.outside_dialog; d.show(); pump()
check("the groups, with their counts", [b.text() for b in d.tabs.values() if b.isVisible()]
      == ["Matches (8)", "Words Differ (1)", "We Already Have a Value (2)", "Not in the RFP as Read (0)", "Same Row Twice (1)"],
      [b.text() for b in d.tabs.values() if b.isVisible()])
d.show_group("differ"); tick(d, 0); pump()
check("a row ticked under Words Differ counts", d.b_ok.text() == "Bring In 9 Rows", d.b_ok.text())
d.show_group("clash"); tick(d, next(k for k, x in enumerate(d.lines.lines) if x["cells"][2].startswith("Owner"))); pump()
d.apply(); d.close(); pump()
ims = K.by_text(w.review.M, K.IMS)
check("theirs where ticked, ours where not", ims["owner"] == "Dana Whitfield" and ims["map"] == "1.2 Vehicle Design", ims)
w.undo_here(); pump()
check("one Undo puts all of it back", (w.review.M.items, w.review.M.outline) == was)

# ------------------------------------------------------------------ 4. files that belong somewhere else
for it in w.review.M.items:
    it["decision"] = "Keep"
ours = os.path.join(tmp, "ours.xlsx"); MD.export(w.review.M, ours, mp.d, mp._effort_name())
went = []
mp.bring_back = lambda p, *a, **k: went.append(p)
mp.bring_in(ours, accept=True)
check("a file exported from this effort goes to Bring the edited matrix back", went == [ours], went)
del mp.bring_back
mp.outside_dialog = None
mp.bring_back(X, accept=False)
check("an outside file picked there opens this window", mp.outside_dialog is not None and mp.outside_dialog.plan.count() == 8)
w.review.M.save(); told.clear()
check("this effort's own workbook: says it comes in by itself", mp.bring_in(w.review.M.path, accept=True) is None and "by itself" in told[0], told)
bad = os.path.join(tmp, "bad.xlsx"); open(bad, "w").write("not a workbook"); told.clear()
check("a file that does not open is said in plain words", mp.bring_in(bad, accept=True) is None and "was not read" in told[0], told)

# ------------------------------------------------------------------ 5. 25,000 rows
N = 25000
rows = [[str(k), "TRD", f"3.{k % 90}.{k}", f"The system shall record sample {k} from sensor {k * 7 % 9973} at rate {k % 13} without loss.", "C", "I", f"1.{k % 60}",
         "Rita Okafor", "Open", None] for k in range(N)]
big = K.book(os.path.join(tmp, "big.xlsx"), rows=rows, first="")
M = w.review.M
M.items = [K.piece("Big.docx", r[2], r[3], k) for k, r in enumerate(rows)]; C.assign_ids(M.items)
t = time.time(); mp.bring_in(big, accept=False); d = mp.outside_dialog; d.show(); pump(0); t0 = time.time() - t
slow = {}
for name, fn in (("a group", lambda: d.show_group("match")), ("a tick", lambda: tick(d, 5)), ("the number", d.count), ("the foot", lambda: d.grid.scrollToBottom()), ("tick all", d.tick_all)):
    t = time.time(); fn(); app.processEvents(); slow[name] = round(time.time() - t, 2)
print("  25,000 rows: opened in", round(t0, 1), "s;", slow)
check("25,000 rows: the window stays usable", t0 < 60 and all(v < 3 for v in slow.values()), (t0, slow))
d.close()

print(f"QT OUTSIDE MATRIX 43660 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
import hangguard
hangguard.end(0 if all(checks) else 1)
