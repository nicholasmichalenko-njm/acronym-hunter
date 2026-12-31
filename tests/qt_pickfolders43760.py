"""4.376.0 offscreen (step SF-2 of claude/stationkeeper-documents-hub-direction.md, "Start an effort from files and
folders"). Nicholas 2026-12-30: "I want to be able to select one or multiple to assign the folder and type. Might be good
with checkboxes on the lefthand side"; "I want to be able to select folders that contain folders and files to upload."
Add Documents: a checkbox on each file, one for all and one on each folder; folders bring their files, listed under
them, and the files keep their folders. Fictional (Heron, Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import deliverables as DL, docfolders as F, docintake as DI, docxw, effortfolders as EF, effortrec as RR, owntypes as OT, pdfmini, programs as PG, typemarks as T
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import adddocs as AD
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def wait(cond, secs=60):
    t0 = time.time()
    while time.time() - t0 < secs and not cond():
        app.processEvents(); time.sleep(0.02)
    return cond()


def pdf(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True); pdfmini.write(path, [lines], size=9); return path


def docx(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = docxw.Doc(); [d.para(x) for x in lines]; d.save(path); return path


def words(box):
    return [box.itemText(i) for i in range(box.count())]


def said(dlg):
    return " ".join(x.text() for x in dlg.findChildren(QLabel) if x.isVisibleTo(dlg))


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
w.go("library"); app.processEvents()
pg = w.library_page; pg.refresh(); app.processEvents()
CUST = F.rel(pg.lib, EF.folder(LIST, "customer", make=False))
VOL = F.rel(pg.lib, EF.folder(LIST, "volumes", make=False))
rec = RR.Record(w.ws.root)
x = DL.add(rec, "Pricing Form", kind="Form"); DL.get(rec, x)["shred_kind"] = "form"; rec.save()
IN = os.path.join(tmp, "in")
P_RFP = pdf(IN + "/Heron RFP.pdf", ["L.1 GENERAL", "The offeror shall submit two volumes.", "Each volume is bound separately."])
P_VOL = docx(IN + "/Heron Vol 1 Technical.docx", ["1.0 Approach", "Our relay crew operates the northern stations."])
P_FORM = pdf(IN + "/Heron Pricing Form.pdf", ["Pricing form", "Enter the price for each line item."])
SIX = ["Customer Doc", "Deliverable Draft", "Redline", "Form to Fill In", "File to Submit", "Reference"]


def window(paths, put=None):
    pg._put_in = put
    return AD.window(pg, DI.plan(pg.lib, list(paths), DI.read))



SRC = os.path.join(tmp, "pick", "Kestrel RFP")
K1 = pdf(SRC + "/Section L.pdf", ["L.1 GENERAL", "The offeror shall submit two volumes."])
K2 = pdf(SRC + "/Attachments/Form A.pdf", ["Subcontracting form", "List each small business on the team."])
K3 = pdf(SRC + "/Attachments/Form B.pdf", ["Staffing form", "Name each key person on the relay crew."])
K4 = pdf(os.path.join(tmp, "pick", "Second Folder", "Notes.pdf"), ["Meeting notes", "The northern stations open in May."])
from PySide6.QtCore import Qt


def on(dlg):
    return [os.path.basename(dlg.plan[r]["path"]) for r in dlg.checked()]


# ------------------------------------------------------------------ checkboxes
dlg = window([P_RFP, P_VOL, P_FORM], CUST); dlg.show(); app.processEvents()
boxes = [dlg.table.item(r, 0) for r in range(3)]
check("every file has a checkbox on the left, none checked", all(b.flags() & Qt.ItemIsUserCheckable for b in boxes) and dlg.checked() == [])
check("with none checked the line says and sets all files", dlg.all_lbl.text() == "Set All Files To")
boxes[0].setCheckState(Qt.Checked); app.processEvents()
check("one checked: the line says so", dlg.all_lbl.text() == "Set 1 Checked File To" and on(dlg) == ["Heron RFP.pdf"], dlg.all_lbl.text())
boxes[2].setCheckState(Qt.Checked); app.processEvents()
check("two checked", dlg.all_lbl.text() == "Set 2 Checked Files To", dlg.all_lbl.text())
dlg.all_typ.pick("reference"); dlg.all_fol.pick(VOL); app.processEvents()
check("the type and folder go to the checked files alone, and they stay checked", [dlg.type_of(r) for r in range(3)] == ["reference", "customer", "reference"]
      and [dlg.place_of(r) for r in range(3)] == [VOL, CUST, VOL] and len(dlg.checked()) == 2, [(dlg.type_of(r), dlg.place_of(r)) for r in range(3)])
check("the box at the top shows that some are checked", dlg.check_all.checkState() == Qt.PartiallyChecked)
dlg.check_all.click(); app.processEvents()
check("... a click checks them all", len(dlg.checked()) == 3 and dlg.check_all.checkState() == Qt.Checked)
dlg.check_all.click(); app.processEvents()
check("... another unchecks them", dlg.checked() == [] and dlg.check_all.checkState() == Qt.Unchecked)
boxes[1].setCheckState(Qt.Checked); dlg.take_out(1); app.processEvents()
check("a file removed is no longer counted as checked", dlg.checked() == [] and dlg.all_lbl.text() == "Set All Files To")
dlg.close()
one = window([P_RFP], CUST)
check("one file alone needs no checkbox", not one.table.item(0, 0).flags() & Qt.ItemIsUserCheckable); one.close()

# ------------------------------------------------------------------ folders picked with the button
from PySide6.QtWidgets import QPushButton
from skqt import docfolderpick as DFP
seen = {}
PICKS = [[SRC], [os.path.join(tmp, "pick", "Second Folder")]]
DFP.ask = lambda parent, start="": PICKS.pop(0) if PICKS else []
AD.AddDialog.exec = lambda self: (seen["do"](self), self.accept(), self.result())[2]
ways = {a.text(): a for a in pg.bar.main.split.menu.actions()}; btn = ways.get("Add a Folder...")
from PySide6.QtWidgets import QPushButton
one = [b for b in pg.empty.findChildren(QPushButton) if b.isVisibleTo(pg.empty)]
check("Add a Folder... is under the arrow of Add Documents..., on an empty page too", btn is not None and not pg.bar.main.isVisibleTo(w)
      and [b.text() for b in one] == ["Add Documents..."] and [a.text() for a in one[0].split.menu.actions()] == list(ways),
      [b.text() for b in pg.empty.findChildren(QPushButton)])


def look(dlg):
    dlg.show(); app.processEvents()
    t = dlg.table
    seen["lines"] = [t.item(i, 0).text() for i in range(t.rowCount())]
    seen["places"] = [dlg.place_of(r) for r in range(len(dlg.rows))]
    heads = {t.item(i, 0).text(): t.item(i, 0) for i in range(t.rowCount())}
    heads["Kestrel RFP / Attachments"].setCheckState(Qt.Checked); app.processEvents()
    seen["on"] = on(dlg)
    dlg.all_typ.pick("customer"); app.processEvents()
    seen["after"] = [(dlg.type_of(r), dlg.place_of(r)) for r in range(len(dlg.rows))]


seen["do"] = look
if btn is not None:
    btn.trigger()
wait(lambda: "after" in seen and not pg.running())
check("the files are listed under their folders", seen.get("lines") == ["Kestrel RFP", "Section L.pdf", "Kestrel RFP / Attachments", "Form A.pdf", "Form B.pdf"], seen.get("lines"))
check("... and start in them", seen.get("places") == ["Kestrel RFP", "Kestrel RFP/Attachments", "Kestrel RFP/Attachments"], seen.get("places"))
check("a folder's checkbox checks its files", seen.get("on") == ["Form A.pdf", "Form B.pdf"], seen.get("on"))
check("a type set for them leaves them in their folder", seen.get("after") == [("", "Kestrel RFP"), ("customer", "Kestrel RFP/Attachments"), ("customer", "Kestrel RFP/Attachments")], seen.get("after"))
root = os.path.dirname(LIST)
check("once added, the folders are in the effort with their files", all(os.path.isfile(os.path.join(root, "Kestrel RFP", *x)) for x in
      (("Section L.pdf",), ("Attachments", "Form A.pdf"), ("Attachments", "Form B.pdf"))) and os.path.isfile(K1))
pg.refresh()
at = {d["name"]: F.place_of(pg.lib, d) for d in pg.lib.all}
check("... and on Documents", sorted(at.values()) == ["Kestrel RFP", "Kestrel RFP/Attachments", "Kestrel RFP/Attachments"], at)

from PySide6.QtCore import QPoint
from PySide6.QtTest import QTest
m, b, added = pg.bar.main.split.menu, pg.bar.main, []
check("... and in the bar once there are documents, behind the arrow of Add Documents..., so the bar still holds five", b.isVisibleTo(w)
      and list(ways) == ["Add Files...", "Add a Folder..."] and len(pg.bar.visible_commands()) <= 5, [x.text() for x in pg.bar.visible_commands()])
was, pg.add = pg.add, lambda *a, **k: added.append(a)
QTest.mouseClick(b, Qt.LeftButton, Qt.NoModifier, QPoint(b.width() - 12, b.height() // 2)); app.processEvents()
check("a click on the arrow opens the list and picks no files", m.isVisible() and not added); m.hide(); app.processEvents()
QTest.mouseClick(b, Qt.LeftButton, Qt.NoModifier, QPoint(20, b.height() // 2)); app.processEvents()
check("a click on the words picks files at once, as before", added == [()] and not m.isVisible(), added)
QTest.keyClick(b, Qt.Key_Down); app.processEvents()
check("Down opens the list from the keyboard", m.isVisible()); m.hide(); pg.add = was

# several folders dropped at once, onto a folder of the effort
seen.clear(); seen["do"] = lambda d: seen.update(places=[d.place_of(r) for r in range(len(d.rows))])
pg._put_in = CUST
pg.add_dropped([os.path.join(tmp, "pick", "Second Folder"), P_FORM])
wait(lambda: "places" in seen and not pg.running())
check("dropped on a folder: the folder goes in it, and a loose file straight into it", sorted(seen.get("places", [])) == [CUST, CUST + "/Second Folder"], seen.get("places"))

# more picked from inside the window: read with the ones there, and the answers are kept
seen.clear()
K5 = pdf(os.path.join(tmp, "pick", "Third", "Schedule.pdf"), ["Schedule", "The first review is held in the spring."])
P_NEW = pdf(IN + "/Heron Charter.pdf", ["Charter", "The crew meets each week at the relay house."])
P_NEW2 = pdf(IN + "/Heron Plan.pdf", ["Plan", "Spare parts are kept at the northern stations."])
times = []


def more(dlg):
    dlg.show(); app.processEvents()
    times.append([os.path.basename(e["path"]) for e in dlg.plan])
    if len(times) == 1:
        dlg.rows[0]["typ"].pick("reference"); dlg.rows[0]["fol"].pick(VOL); dlg.take_out(1); app.processEvents()
        dlg.bring(got=[os.path.dirname(K5)])
    else:
        seen.update(kept=(dlg.type_of(0), dlg.place_of(0)), out=dlg.rows[1]["out"], place=dlg.place_of(2), ok=dlg.ok.text(), heads=[(dlg.table.item(k, 0).text(), v) for k, v in dlg.heads.items()])


AD.AddDialog.exec = lambda self: (more(self), None if self.more else self.accept(), self.result())[2]
pg.add([P_NEW, P_NEW2]); wait(lambda: "ok" in seen and not pg.running())
check("Add a Folder... inside the window: the list grows and what was answered stays", len(times) == 2 and times[1] == ["Heron Charter.pdf", "Heron Plan.pdf", "Schedule.pdf"]
      and seen.get("kept") == ("reference", VOL) and seen.get("out") is True and seen.get("place") == "Third" and seen.get("ok") == "Add 2 Documents", (times, seen))
check("files added on their own have a line too when they come before a folder", seen.get("heads") == [("Files Added on Their Own", [0, 1]), ("Third", [2])], seen.get("heads"))
check("a folder with no documents says so", pg.add_folder(tempfile.mkdtemp(), watch=False) is None)
w.close(); app.processEvents()
print(f"{sum(checks)} of {len(checks)}"); print("QT PICK FOLDERS OK" if all(checks) else "QT PICK FOLDERS FAILED"); sys.stdout.flush()
hangguard.end(0 if all(checks) else 1)
