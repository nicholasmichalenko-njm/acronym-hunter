"""4.353.0, HT-3 (open item 274), offscreen: Submission Check lists a tagged section the draft renamed, with Accept and Keep Ours on
its row; Accept puts the name in our outline with one click and Undo puts it back; Keep Ours is kept with the effort.
SK_SHOT_DIR saves the offscreen pictures. Fictional content (Kestrel)."""
import os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import effort as E
import compliance as C, finalcheck as FC, setupdoc as SD
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []
SHOT = os.environ.get("SK_SHOT_DIR")


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def shot(name):
    if SHOT:
        w.toaster.hide()
        for _ in range(5):
            app.processEvents()
        w.grab().save(os.path.join(SHOT, name))


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read([os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", "SOW.pdf")], os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
M.outline = C.parse_outline("Volume I Technical\n1 Technical Approach\n1.1 Bus Design\n1.2 Payload\n2 Management\n2.1 Risk Management\n2.2 Staffing")
out = os.path.join(tmp, "out"); os.makedirs(out)
made = SD.export(M, out)[0]
vol = os.path.join(tmp, "Volume I Technical.docx")
with zipfile.ZipFile(made) as z, zipfile.ZipFile(vol, "w") as o:
    for i in z.infolist():
        b = z.read(i.filename)
        o.writestr(i, b.replace(b"2.1 Risk Management", b"2.1 Retiring Surprises").replace(b"1.1 Bus Design", b"1.1 The Kestrel Bus") if i.filename == "word/document.xml" else b)

fp = w.finalcheck_page
w.go("finalcheck"); app.processEvents()
w.review.snap("a step made on another page")
fp.add_volumes([vol]); fp.check(); app.processEvents()


def rows():
    """{our heading: (what, what the draft says, {button: it})} under the Outline line."""
    got = {}
    for i in range(fp.tree.topLevelItemCount()):
        top = fp.tree.topLevelItem(i)
        for s in (top.child(k) for k in range(top.childCount())):
            if s.text(0) == "Outline":
                for ln in (s.child(k) for k in range(s.childCount())):
                    for r in (ln.child(k) for k in range(ln.childCount())):
                        box = fp.tree.itemWidget(r, 3)
                        got[r.text(0)] = (r.text(1), r.text(2), {b.text(): b for b in box.findChildren(QPushButton)} if box else {})
    return got


def titles():
    return [C.outline_label(o) for o in w.review.M.outline]


r = rows()
check("each renamed section is a row with our heading and the draft's", set(r) == {"1.1 Bus Design", "2.1 Risk Management"}
      and r["2.1 Risk Management"][:2] == ("Renamed", "The draft reads \u201c2.1 Retiring Surprises\u201d."), r)
check("with Accept and Keep Ours on the row", all(set(x[2]) == {"Accept", "Keep Ours"} for x in r.values()), r)
check("no undo of ours yet: a step from another page is not offered here", w.undo_text() == "" and w.undo_here() is None and w.review.undo_label() == "a step made on another page")
shot("outline-rows.png")
w.resize(1240, 760); app.processEvents(); app.processEvents()
area = fp.parentWidget()                                    # what the window shows of the page
edge = lambda b: b.mapTo(area, b.rect().topRight()).x()
check("in a small window both buttons are in view without scrolling sideways", all(0 < edge(b) <= area.width() for x in rows().values() for b in x[2].values()),
      ([edge(b) for x in rows().values() for b in x[2].values()], area.width(), fp.width()))
shot("outline-small.png")
w.resize(1500, 950); app.processEvents()
check("... and in a wide one the columns are as they were", (fp.tree.columnWidth(0), fp.tree.columnWidth(1)) == (300, 250), (fp.tree.columnWidth(0), fp.tree.columnWidth(1)))
fails = fp.totals()[FC.FAIL]
r["2.1 Risk Management"][2]["Accept"].click(); app.processEvents()
check("Accept: one click, and our outline has the draft's name", "2.1 Retiring Surprises" in titles() and "2.1 Risk Management" not in titles(), titles())
check("... its row is gone and the other stays", set(rows()) == {"1.1 Bus Design"}, rows())
check("... Undo says what it would put back", w.undo_text() == "accept the draft's name for 2.1 Risk Management", w.undo_text())
w.undo_here(); app.processEvents()
check("Undo puts our outline back, and the row", "2.1 Risk Management" in titles() and set(rows()) == {"1.1 Bus Design", "2.1 Risk Management"}, (titles(), rows()))
check("... and only our own step", w.undo_text() == "" and w.review.undo_label() == "a step made on another page")
rows()["1.1 Bus Design"][2]["Keep Ours"].click(); app.processEvents()
r = rows()
check("Keep Ours: still listed, to fix in the draft, and our outline is as it was", r["1.1 Bus Design"][0] == "To fix in the draft" and set(r["1.1 Bus Design"][2]) == {"Accept"}
      and "1.1 Bus Design" in titles(), r)
shot("outline-kept.png")
fp.check(); app.processEvents()
check("... kept with the effort: the next check says the same", rows()["1.1 Bus Design"][0] == "To fix in the draft" and w.ws.get("outline_kept"), rows())
rows()["1.1 Bus Design"][2]["Accept"].click(); app.processEvents()
rows()["2.1 Risk Management"][2]["Accept"].click(); app.processEvents()
check("both accepted: the Outline line passes, and the counts follow", rows() == {} and fp.totals()[FC.FAIL] == fails - 1, (fails, fp.totals()))
check("the draft itself was not changed", b"Retiring Surprises" in zipfile.ZipFile(vol).read("word/document.xml"))
w.close()
print(f"SECTION ACCEPT {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
