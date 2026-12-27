"""4.362.0 (FE-1 and FE-2, open item 294), offscreen: Check the drafts with nothing on the wall shows two volumes that give
different numbers side by side; Use This puts one on the wall and the other's sentence moves to the places that disagree;
Both Right takes the pair off. A changed name is then found in our other files, one row a file that opens on Documents,
read in the background with Stop; the line says what was read."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt_every43620"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw, draftvols as DV, factfiles as FF, walloftruth as WT
from PIL import Image, ImageDraw, ImageFont
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def word(name, *paras):
    d = docxw.Doc(); d.heading("Approach", 2)
    for p in paras:
        d.para(p)
    path = os.path.join(tmp, name); d.save(path)
    return path


def settle(pg, most=60):
    end = time.time() + most
    while pg.finds.busy() and time.time() < end:
        app.processEvents(); time.sleep(0.01)
    app.processEvents()


def press(box, text, k=0):
    got = [b for b in box.findChildren(QPushButton) if b.text() == text and b.isVisibleTo(box)]
    got[k].click()
    for _i in range(3):                                  # the page draws the answer after the press is done, then shows it
        app.processEvents()


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 1000); w.show()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Osprey"); f.saved.choose(tmp); f.create(); app.processEvents()
w.go("truth"); app.processEvents()
pg = w.truth_page
check("an empty wall and no drafts: one way in", not pg.check_card.isVisibleTo(pg) and pg.blank.isVisibleTo(pg))

S = [{"s": "1", "t": "Approach", "x": "Kestrel."}]
lib = DV._library(w.ws)
ONE, TWO = "Kestrel runs 3 ground station sites.", "Our four ground station sites are ready."
for name, vol, text in (("one.docx", "Volume I", (ONE, "Dana Whitfield leads. We bring 142 cleared staff.")),
                        ("two.docx", "Volume II", (TWO, "The program has 138 cleared staff."))):
    d, _v = lib.add(word(name, *text), S, doc_name=vol, category="ours", draft=True); d["draft"] = True; d["volume"] = vol
lib.save()
pg.refresh(); app.processEvents()
check("an empty wall with drafts: they can be checked", pg.check_card.isVisibleTo(pg))
check("nothing found yet: no empty list, and nothing to call right", not pg.found.isVisibleTo(pg) and not pg.right_btn.isVisibleTo(pg))
pg.check(); settle(pg)
box = pg.finds.pairs_box
check("two pairs, side by side", box.isVisibleTo(pg) and len(pg.finds.pairs) == 2, pg.finds.pairs)
check("... the line says so, and does not say every draft agrees", "2 pairs of volumes give different numbers" in pg.summary.text() and "agrees" not in pg.summary.text(), pg.summary.text())
texts = " ".join(x.text() for x in box.findChildren(__import__("PySide6.QtWidgets", fromlist=["x"]).QLabel))
check("... with both sentences and both volumes", all(x in texts for x in (ONE, TWO, "Volume I", "Volume II", "Ground station sites")), texts)
check("nothing is on the wall yet", WT.items(pg.rec()) == [])
press(box, "Use This", 0)
t = WT.items(pg.rec())
check("Use This puts the number on the wall", [(x["label"], x["value"]) for x in t] == [("Ground station sites", "3")] and pg.table.rowCount() == 1, t)
check("... the other sentence moves to the places that disagree", pg.found.rowCount() == 1 and pg.found.item(0, 1).text() == "Volume II" and "four" in pg.found.item(0, 4).text(), pg.found.rowCount())
check("... and the pair is gone", len(pg.finds.pairs) == 1)
press(box, "Both Right")
check("Both Right takes the pair off, and the group goes", pg.finds.pairs == [] and not box.isVisibleTo(pg))
pg.check(); settle(pg)
check("... at the next check too", pg.finds.pairs == [])

# a changed name, in our other files
tid = WT.add(pg.rec(), "Program manager", "Dana Whitfield", "Name"); WT.update(pg.rec(), tid, value="Robin Ames")
lib = DV._library(w.ws)
im = Image.new("RGB", (1000, 300), "white"); ImageDraw.Draw(im).text((40, 90), "Program Manager Dana Whitfield", fill="black", font=ImageFont.load_default(size=48))
im.save(os.path.join(tmp, "org.png"))
r, _v = lib.add(word("Resume DW.docx", "Dana Whitfield has led programs."), S, doc_name="Resume, program manager", category="ours")
g, _v = lib.add(os.path.join(tmp, "org.png"), S, doc_name="Org chart", category="graphics")
c, _v = lib.add(word("rfp.docx", "Dana Whitfield."), S, doc_name="RFP", category="customer")
l, _v = lib.add(word("letter.docx", "Ms. Whitfield signed."), S, doc_name="Letter", category="ours")
lib.save()
pg.check()
check("the drafts' places show at once, while the other files are read", pg.finds.busy() and any(x["found"] == "Dana Whitfield" for x in pg.findings) and pg.finds.panel.isVisibleTo(pg))
settle(pg)
rows = {pg.finds.files.item(k, 0).text(): [pg.finds.files.item(k, c).text() for c in range(pg.finds.files.columnCount())] for k in range(pg.finds.files.rowCount())}
check("In Your Other Files: one row a file, the customer's left out", sorted(rows) == ["Org chart", "Resume, program manager"] and pg.finds.files_box.isVisibleTo(pg), rows)
check("... with the old name, what it is now, how many places and where", rows.get("Resume, program manager", [])[1:4] == ["Dana Whitfield", "Robin Ames", "1"] and "In a picture" in rows.get("Org chart", [""])[-1], rows)
check("a last name alone is under To Look At, with the file it is in", any(pg.look.item(k, 1).text() == "Letter" for k in range(pg.look.rowCount())), pg.look.rowCount())
check("the line says what was read", "2 drafts, 3 other files" in pg.summary.text() and "2 other files still have" in pg.summary.text(), pg.summary.text())
check("Check can be pressed again", pg.check_btn.isEnabled() and not pg.finds.panel.isVisibleTo(pg) or pg.finds.panel.state == "done")
k = next(k for k in range(pg.finds.files.rowCount()) if pg.finds.files.item(k, 0).text().startswith("Resume"))
w.library_page.search.setText("nothing like it")
pg.finds.open_row(k); app.processEvents()
check("opening a row shows the file on Documents", w.stack.currentWidget() is w.library_page and w.library_page.current_id() == r["id"], w.library_page.current_id())
w.go("truth"); app.processEvents()
check("the findings are still there on the way back", pg.finds.files.rowCount() == 2)
out = pg.export_findings(os.path.join(tmp, "f.xlsx"))
from openpyxl import load_workbook
first = [r_[0].value for r_ in load_workbook(out).active.iter_rows(min_row=2)]
check("the export holds the other files too", "In another file" in first and "Disagrees" in first, first)
pg.finds.files.selectRow(k); pg.ignore(); app.processEvents()
check("Right as Written takes a file off, now and next time", pg.finds.files.rowCount() == 1)
pg.check(); settle(pg)
check("... next time", pg.finds.files.rowCount() == 1, pg.finds.files.rowCount())

# Stop
real = FF._file


def slow(f_, say):
    for _i in range(400):
        time.sleep(0.01); say("...")
    return real(f_, say)


FF._file = slow
pg.check(); t0 = time.time()
while time.time() - t0 < 0.2:
    app.processEvents()
pg.finds.panel._stop(); settle(pg, 10)
check("Stop ends it soon and leaves the page usable", not pg.finds.busy() and time.time() - t0 < 5 and pg.check_btn.isEnabled())
check("... the line says it was stopped", "Stopped" in pg.summary.text(), pg.summary.text())
check("... and the drafts' places are still listed", any(x["found"] == "Dana Whitfield" for x in pg.findings))
pg.check()
t0 = time.time()
while time.time() - t0 < 0.2:
    app.processEvents()
one = pg.finds.worker
FF._file = real
pg.check(); settle(pg, 20)
check("checked again while it reads: the first reading ends, the second is the one shown", one is not None and pg.finds.worker is None and not pg.finds.more["stopped"] and "Stopped" not in pg.summary.text() and pg.finds.files.rowCount() == 1, pg.summary.text())
FF._file = slow
pg.check(); app.processEvents()
ours, FF.ours = FF.ours, lambda ws, drafts: []
pg.check(); settle(pg, 20)
check("checked again with no other file left: the first reading's rows do not come back", not pg.finds.busy() and pg.finds.files.rowCount() == 0 and not pg.finds.more["files"], pg.finds.more)
FF.ours = ours
pg.check(); app.processEvents()
w.close_effort(); t0 = time.time()
while pg.finds.worker is not None and time.time() - t0 < 10:
    app.processEvents(); time.sleep(0.01)
check("closing the effort ends the read and keeps nothing of it", pg.finds.worker is None and pg.finds.files.rowCount() == 0)
FF._file = real
w.close()
n = sum(checks)
print(f"QT EVERY FACT {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")

__import__("hangguard").end(0 if n == len(checks) else 1)
