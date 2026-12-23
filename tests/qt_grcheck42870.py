"""4.287.0 (GI-C, claude/stationkeeper-roles-direction.md; his card "Read-only check, in app"): Check acronyms in
Graphics Review inside Stationkeeper. It reads the picture in view and outlines each term not on the open effort's list
or written in a form the Wall of Truth says is wrong, with a tip saying why; nothing is saved, decided or kept (no mark,
no change to the review, the list or the Wall of Truth, no training sample); another version turns it off and pressing it
there reads that one. The Author edition has no such button."""
import hashlib, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, effortrec as RR, grmodel as M, grstore, picacrcheck as PC, walloftruth as WT, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QMessageBox, QToolButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, modes as MO, inappcheck as IC
from skqt.mainwin import MainWindow
from skqt.grwin import ReviewWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---------------------------------------------------------------- the rules
r = [((0, 0, 300, 20), "KTV orbit at PoP POP for NASA KTVs", 0.9, "read"), ((0, 0, 300, 20), "NASA", 0.8, "lines removed")]
got = PC.check(r, {"KTV", "PoP"}, [("PoP", ["POP"])])
check("a term on the list (and its plural) is not outlined; a wrong form is, with its right form; a term not listed is",
      [(f["term"], f["why"], f["right"]) for f in got] == [("POP", PC.WRONG, "PoP"), ("NASA", PC.NOT_LISTED, "")]
      and all(0 <= f["box"][0] < f["box"][2] <= 300 for f in got), got)
check("words with fewer than two capitals are not terms", PC.candidates("Orbit at the Station x Y") == [])
check("the line says what was outlined and that nothing was saved", "1 not on the effort's list" in PC.say(got)
      and "1 in a wrong form" in PC.say(got) and "Nothing was saved" in PC.say(got) and "Nothing was saved" in PC.say([]))

# ---------------------------------------------------------------- in the app
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.add_or_update("KTV", Definition="Kestrel Test Vehicle"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel")
MO.save(my_name="R. Diaz", home_layout={}, hide_other_roles=False, rail_collapsed=[], stage_tools=True)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
rec = RR.Record(w.ws.root)
WT.add(rec, "Period of performance", "PoP", kind="Term", wrong=["POP"])
rec.save()
w.go("graphicsreview"); app.processEvents()
rw = w.graphicsreview_page.win
img = QImage(300, 60, QImage.Format_ARGB32); img.fill(QColor("#ffffff")); pic = os.path.join(tmp, "kestrel_ops.png"); img.save(pic)
rw.upload([pic]); app.processEvents()
pid = rw.pid
check("the in-app review has Check Picture beside the zoom", isinstance(rw.check_btn, QToolButton)
      and rw.check_btn.isVisibleTo(w) and rw.check_btn.text() == "Check Picture")
review_before = open(os.path.join(rw.store.folder(rw.eid), "review.json"), encoding="utf-8").read()
list_before = hashlib.sha1(open(LIST, "rb").read()).hexdigest()
seen = []
found = IC.run(rw, read=lambda data: seen.append(len(data)) or [((10, 10, 290, 40), "KTV docks at POP with NASA", 0.9, "read")])
rw.check_btn.blockSignals(True); rw.check_btn.setChecked(True); rw.check_btn.blockSignals(False)
terms = {f["term"]: f for f in found}
check("it reads the picture in view and outlines the terms to look at", seen and "NASA" in terms and "KTV" not in terms
      and len(rw.check_items) == len(found) and all(it.scene() is rw.canvas.scene() for it in rw.check_items), found)
check("... a Wall of Truth wrong form is outlined in red with its right form", terms.get("POP", {}).get("why") == PC.WRONG
      and any(it.toolTip() == "POP: write it as PoP" and it.pen().color().name() == IC.COLORS[PC.WRONG] for it in rw.check_items), terms)
check("... a term not listed in amber, its tip says so", any(it.toolTip() == "NASA: not on the effort's list"
      and it.pen().color().name() == IC.COLORS[PC.NOT_LISTED] for it in rw.check_items))
check("... and the status line says nothing was saved", "Nothing was saved" in rw.statusBar().currentMessage())
check("the outlines are not marks", rw.version()["marks"] == [] and not any(it in rw.canvas.items.values() for it in rw.check_items))
rw.drawn("box", [5, 5, 20, 20]); app.processEvents()
check("they stay on that version while the button is on (redrawn after a change)", rw.check_btn.isChecked()
      and len(rw.check_items) == len(found) and rw.check_items[0].scene() is rw.canvas.scene())
rw.delete_mark(rw.version()["marks"][0]["id"]); app.processEvents()
rw.undo_stack.clear()
check("nothing was saved: the review is as it was but for the mark drawn and deleted, the list untouched",
      hashlib.sha1(open(LIST, "rb").read()).hexdigest() == list_before
      and M.newest(M.picture(rw.st, pid))["marks"] == [] and not os.path.exists(os.path.join(w.ws.root, "training_samples.json")))
img2 = QImage(300, 60, QImage.Format_ARGB32); img2.fill(QColor("#eeeeee")); pic2 = os.path.join(tmp, "kestrel_ops_v2.png"); img2.save(pic2)
rw.upload_version(pid, pic2); app.processEvents()
check("another version turns it off and takes the outlines away", not rw.check_btn.isChecked() and rw.check_items == [])
rw.check_btn.setChecked(False)
def broken(data):
    raise OSError("no reader")
check("a picture the reader cannot read says so and outlines nothing", IC.run(rw, read=broken) == [] and rw.check_items == []
      and "could not be read" in rw.statusBar().currentMessage())
# review: a drawing (SVG) and a GIF reach the reader as PNG, and outlines land where the picture shows the words
svg = os.path.join(tmp, "kestrel_diagram.svg")
open(svg, "w").write('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="100"><rect width="300" height="100" '
                     'fill="#fff"/><text x="10" y="60" font-size="30">NASA</text></svg>')
rw.upload([svg]); app.processEvents()
got = []
def as_drawn(data):
    got.append(grstore.picture_kind(data))
    return [((80, 80, 320, 200), "NASA", 0.9, "read")]          # in the larger drawing's pixels (x4 at most)
found = IC.run(rw, read=as_drawn)
k = min(4.0, IC.LONG_SIDE / 300)
check("a drawing (SVG) is drawn for the reader as a PNG, larger, and its outlines come back to the picture's size",
      got == ["png"] and found and abs(found[0]["box"][0] - 80 / k) < 1 and found[0]["box"][2] <= 300, (got, found))
gif = os.path.join(tmp, "kestrel_anim.gif"); QImage(120, 40, QImage.Format_RGB32).save(gif, "GIF")
rw.upload([gif]); app.processEvents(); got.clear()
IC.run(rw, read=as_drawn)
check("... a GIF too, at its own size", got == ["png"])
IC.run(rw, read=lambda data: [])
check("a picture with no words read says so, not that every term is fine", rw.statusBar().currentMessage() == IC.NOTHING_READ)
zw = ReviewWindow(grstore.Store(os.path.join(tmp, "zip")), "", edition="author")
check("the Author edition has no Check Picture", not hasattr(zw, "check_btn")
      and not any(b.text() == "Check Picture" for b in zw.findChildren(QToolButton)))
# 4.323.0 (GV-1): the same reading finds text too small at the printed width
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPainter
import grjoin as J
sm = QImage(1950, 400, QImage.Format_RGB32); sm.fill(QColor("#ffffff"))
p = QPainter(sm); p.setPen(QColor("#000000")); LINES = []
for y, px, words in ((40, 25, "KTV pass times"), (160, 50, "KTV flight path")):       # 6 pt and 12 pt at 6.5 in
    f = QFont("DejaVu Sans"); f.setPixelSize(px); p.setFont(f); m = p.fontMetrics()
    p.drawText(40, y + m.ascent(), words); LINES.append(((35, y, 45 + m.horizontalAdvance(words), y + m.height()), words, 0.9, "read"))
p.end(); pic4 = os.path.join(tmp, "kestrel_small.png"); sm.save(pic4); rw.upload([pic4]); app.processEvents()
reads = []
rw.check_btn.blockSignals(True); rw.check_btn.setChecked(True); rw.check_btn.blockSignals(False)
found = IC.run(rw, read=lambda d: reads.append(1) or LINES)
blue = [i for i in rw.check_items if i.pen().color().name() == IC.SMALL]
check("a line under the effort's smallest graphic text at full width is outlined in blue, with its size", found == [] and len(blue) == 1
      and blue[0].toolTip() == "About 6 pt when printed 6.5 in wide; the smallest allowed is 8 pt", [i.toolTip() for i in blue])
check("... and the status line says so, as an estimate", "1 line that looks too small when printed (an estimate)" in rw.statusBar().currentMessage(),
      rw.statusBar().currentMessage())
IC.show_widths(rw)
check("the button's menu has the three widths, from the effort's page", [a.text() for a in rw.width_acts.values()]
      == ["Full Width (6.5 in)", "Half Width (3.25 in)", "Sideways Page (9 in)"] and rw.width_acts["full"].isChecked())
rw.width_acts["half"].trigger(); app.processEvents()
check("Half Width judges it again with no new reading, and is kept with the picture", len(rw.check_small) == 2 and reads == [1]
      and J.printed(M.picture(rw.st, rw.pid)) == "half" and rw.check_btn.isChecked()
      and grstore.Store(rw.store.home).load(rw.eid)["pics"][-1]["printed"]["w"] == "half", rw.check_small)
rw.check_btn.setChecked(False)
check("turning it off takes every outline away", rw.check_items == [] and rw.check_lines == [])


def reader_here():
    try:
        A.scan_readings(open(pic, "rb").read())
        return True
    except Exception:                                  # noqa: BLE001  no picture reader on this machine (the cloud)
        return False


if reader_here():
    from PySide6.QtGui import QFont, QPainter
    big = QImage(900, 160, QImage.Format_RGB32); big.fill(QColor("#ffffff"))
    p = QPainter(big); p.setPen(QColor("#000000")); p.setFont(QFont("DejaVu Sans", 40)); p.drawText(30, 100, "KTV and NASA"); p.end()
    pic3 = os.path.join(tmp, "kestrel_words.png"); big.save(pic3)
    rw.upload([pic3]); app.processEvents()
    real = IC.run(rw)
    check("with the real reader, a typed picture's terms are read and checked", any(f["term"] == "NASA" for f in real)
          and not any(f["term"] == "KTV" for f in real), real)

MO.save(my_name="", home_layout={}, hide_other_roles=False, rail_collapsed=[])
n = sum(checks)
print(f"QT CHECK PICTURE 4.287.0, 4.323.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
