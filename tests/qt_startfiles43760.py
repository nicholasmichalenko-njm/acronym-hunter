"""4.376.0 offscreen (step SF-1 of claude/stationkeeper-documents-hub-direction.md, "Start an effort from files and
folders"). Nicholas 2026-12-30: "Id like to be able to upload files for an effort and have it start an effort form there.
Right now I need to name an effort before uplaoding files"; "give me the option to use the same folder I imported from
as the place to save or to pick a new place"; "Would that double save them to that location?" One window: the name filled
in, Saved In, and each file's type and folder. Fictional (Kestrel, Heron, Osprey)."""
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
from skqt import adddocs as AD, design as D, doorsview as DVW, landing as LD, startfiles as SF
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



def files_in(root, own=True):
    """Every file under root by its place; own False leaves out the app's data and the workbooks it makes."""
    out = []
    for dp, dn, fn in os.walk(root):
        if not own:
            dn[:] = [x for x in dn if not x.endswith(" - app data") and x != "Stationkeeper Data"]
            fn = [f for f in fn if not f.endswith(".xlsx") and f != "Stationkeeper files.txt" and not f.endswith(".skeffort")]
        out += [os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/") for f in fn]
    return sorted(out)


def folders_in(root):
    return sorted(os.path.relpath(os.path.join(dp, x), root).replace(os.sep, "/") for dp, dn, _f in os.walk(root) for x in dn
                  if " - app data" not in os.path.join(dp, x) and "Stationkeeper Data" not in x)


def docs():
    lib = w.library_page.lib
    return {os.path.basename(lib.path_of(d["versions"][-1])): (F.place_of(lib, d), T.of(lib, d)) for d in lib.all}


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
statuses = []
_status = w.status
w.status = lambda t, *a, **k: (statuses.append(t), _status(t, *a, **k))[1]
lp = w.library_page
SAVED = os.path.join(tmp, "Saved"); os.makedirs(SAVED)
DL_ = os.path.join(tmp, "Downloads")
H1 = pdf(DL_ + "/Heron_RFP.pdf", ["L.1 GENERAL", "The offeror shall submit two volumes.", "Each volume is bound separately."])
H2 = docx(DL_ + "/Heron Approach.docx", ["1.0 Approach", "Our relay crew operates the northern stations."])


def kestrel(at):
    pdf(at + "/Section L.pdf", ["L.1 GENERAL", "The offeror shall submit three volumes."])
    pdf(at + "/Forms/Form.pdf", ["Pricing form", "Enter the price for each line item."])
    pdf(at + "/Staffing/Form.pdf", ["Staffing form", "Name each key person on the relay crew."])
    return at


def opened(paths):
    """The window for these files, once they are read."""
    d = SF.StartFiles(w, paths); d.show(); wait(lambda: d.table is not None and not d.reading()); app.processEvents()
    return d


def go(d):
    d.start_btn.click(); wait(lambda: not lp.running()); app.processEvents()
    return d.made


# ---------------------------------------------------------------- loose files, nothing open
shown = []
SF.StartFiles.exec = lambda self: shown.append(self) or 0
w.go("overview"); app.processEvents()
land = w.overview_page.landing
land.drop.on_files([H1, H2]); app.processEvents()
check("a drop with nothing open goes straight to the Start an Effort window", len(shown) == 1 and shown[0].windowTitle() == "Start an Effort")
DVW.choose(w, None, [H1]); app.processEvents()
check("... and so does Choose Files", len(shown) == 2)
for x in shown:
    x.reject()
check("the Overview has a way to choose files and one to choose a folder", land.choose_btn.isVisibleTo(w) and land.folder_btn.isVisibleTo(w)
      and (land.choose_btn.text(), land.folder_btn.text()) == ("Choose Files...", "Choose a Folder..."))
check("a file no reader takes is refused in a sentence", SF.start(w, [pdf(DL_ + "/x.pdf", ["x"])[:-4] + ".zzz"]) is None and statuses[-1] == DVW.CANNOT_READ, statuses[-1:])

d = opened([H1, H2])
check("once the files are read, the reading box and its Stop button are gone", d.panel.isHidden() and d.panel.state != "running", d.panel.state)
check("the name comes from the first file and can be changed", d.name.text() == "Heron RFP" and d.name.isEnabled())
check("Saved In starts empty for loose files, with no folder to use", d.saved.folder() == "" and not d.here.isVisibleTo(d) and d.saved.isVisibleTo(d))
check("each file has its own type and folder in the same window", len(d.table.rows) == 2 and d.table.isVisibleTo(d) and not d.table.foot.isVisibleTo(d))
check("the button waits, and the window says what for", not d.start_btn.isEnabled() and "Choose where it is saved." in said(d), said(d))
d.saved.edit.setText(SAVED); app.processEvents()
check("with a place picked it is ready and counts the documents", d.start_btn.isEnabled() and d.start_btn.text() == "Start Effort with 2 Documents", d.start_btn.text())
check("... and says where the effort's folder will be", os.path.join(SAVED, "Heron_RFP") in said(d), said(d))
d.name.setText(""); app.processEvents()
check("no name: said, and the button waits", not d.start_btn.isEnabled() and "name" in said(d).lower())
d.name.setText("Heron"); d.table.rows[0]["typ"].pick("customer"); d.table.rows[1]["typ"].pick("reference"); app.processEvents()
CUST = d.table.place_of(0)
check("a type puts the file in the default folder for it", "Customer" in CUST, CUST)
check("nothing is made before the button is pressed", os.listdir(SAVED) == [] and w.efforts.names() == [])
d.reject(); app.processEvents()
check("Cancel keeps nothing", os.listdir(SAVED) == [] and w.efforts.names() == [] and w.ws is None and not os.path.exists(d.stage_dir))

d = opened([H1, H2]); d.name.setText("Heron"); d.saved.edit.setText(SAVED)
d.table.rows[0]["typ"].pick("customer"); d.table.rows[1]["typ"].pick("reference")
made = go(d); HR = os.path.join(SAVED, "Heron")
check("one click: the effort is made and open on Documents with both files", made == "Heron" and w.effort_name == "Heron" and w.stack.currentWidget() is lp
      and len(lp.lib.all) == 2, (made, w.effort_name, len(lp.lib.all) if lp.lib else None))
check("... each in the folder its row said, with its type", docs().get("Heron_RFP.pdf", ("",))[0] == CUST and "customer" in str(docs()["Heron_RFP.pdf"][1]), docs())
check("... one copy of each, the originals where they were", [os.path.basename(x) for x in files_in(HR, False)] == ["Heron Approach.docx", "Heron_RFP.pdf"]
      or sorted(os.path.basename(x) for x in files_in(HR, False)) == ["Heron Approach.docx", "Heron_RFP.pdf"] and os.path.isfile(H1) and os.path.isfile(H2), files_in(HR, False))
check("... with the default folders", os.path.isdir(EF.folder(w.effort_path, "volumes", make=False)) and not EF.own_layout(w.effort_path))
check("... and the window's own temporary files are gone", not os.path.exists(d.stage_dir))
w.close_effort(); app.processEvents()

# ---------------------------------------------------------------- a folder, used where it is
K = kestrel(os.path.join(tmp, "Work", "Kestrel RFP")); open(os.path.join(K, "photo.bak"), "wb").write(b"x")
before, dirs = files_in(K), folders_in(K)
d = opened([K])
check("a folder: named after it, and Use This Folder is picked", d.name.text() == "Kestrel RFP" and d.here.isVisibleTo(d) and d.here.isChecked() and not d.saved.isVisibleTo(d))
check("... it says nothing is copied or moved", "Nothing is copied" in said(d), said(d))
check("... the files are listed under their folders, each where it is", len(d.table.heads) == 3 and [d.table.place_of(r) for r in range(3)] == ["", "Forms", "Staffing"],
      [d.table.place_of(r) for r in range(len(d.table.rows))])
d.name.setText("Kestrel"); app.processEvents()
made = go(d)
check("used where it is: the effort is that folder", made == "Kestrel" and EF.root(w.effort_path) == K, (made, w.effort_path))
check("... every file is where it was, and none is there twice", [x for x in files_in(K, False)] == [x for x in before], files_in(K, False))
check("... none of the default folders is made", folders_in(K) == dirs, folders_in(K))
check("... all three are documents in their folders", sorted(v[0] for v in docs().values()) == ["Forms", "Staffing"] or
      sorted(F.place_of(lp.lib, x) for x in lp.lib.all) == ["", "Forms", "Staffing"], docs())
import watch as WA
from skqt import watchauto as WAU
found = WA.check(lp.lib, w.ws.root, w.watch_customer_dir(), **WAU.where(w))
check("the folder check finds nothing new to add", not found["new"] and not found["auto"] and not found["missing"] and not found["moved"], found)
w.close_effort(); app.processEvents()
check("reopened, it still has no default folders", w.open_effort("Kestrel") and folders_in(K) == dirs, folders_in(K))
w.close_effort(); app.processEvents()

# ---------------------------------------------------------------- the same folder again, and places that cannot be used
d = opened([K])
check("a folder that is an effort already: said by name, and nothing can be started over it", not d.start_btn.isEnabled() and "Kestrel" in d.where.text(), d.where.text())
d.other.setChecked(True); d.saved.edit.setText(os.path.join(K, "Forms")); app.processEvents()
check("a place inside the folder is refused", not d.start_btn.isEnabled() and "inside" in d.where.text(), d.where.text())
d.saved.edit.setText(HR); app.processEvents()
check("a place inside another effort is refused, by name", not d.start_btn.isEnabled() and "Heron" in d.where.text(), d.where.text())
bk = os.path.join(tmp, "Backup"); os.makedirs(bk)
from skqt import starteffort as SE
_bf, SE.backup_folder = SE.backup_folder, lambda host: bk
d.saved.edit.setText(bk); app.processEvents()
check("the Effort Backup folder is refused", not d.start_btn.isEnabled() and "Backup" in d.where.text(), d.where.text())
SE.backup_folder = _bf
d.name.setText("heron"); d.saved.edit.setText(SAVED); app.processEvents()
check("a name in use is refused", not d.start_btn.isEnabled() and "already has that name" in d.where.text(), d.where.text())
d.name.setText("Heron"); app.processEvents()                 # its own folder's name too (on Windows "heron" is that folder)
check("... in the same words when the name gives the folder of that effort", not d.start_btn.isEnabled() and "already has that name" in d.where.text(), d.where.text())
d.reject()

# ---------------------------------------------------------------- a folder, saved somewhere else
O = kestrel(os.path.join(tmp, "Work", "Osprey RFP")); os.makedirs(O + "/Notes"); open(O + "/data.bak", "wb").write(b"x")
src = files_in(O)
d = opened([O])
d.table.rows[1]["typ"].pick("customer"); d.table.take_out(0); app.processEvents()
d.other.setChecked(True); app.processEvents()
check("Save Somewhere Else asks where", d.saved.isVisibleTo(d) and not d.start_btn.isEnabled())
d.saved.edit.setText(SAVED); app.processEvents(); wait(lambda: d.table is not None)
check("the answers given before are kept", d.table.type_of(1) == "customer" and d.table.rows[0]["out"] and d.start_btn.text() == "Start Effort with 2 Documents", d.start_btn.text())
d.name.setText("Osprey"); made = go(d); OR_ = os.path.join(SAVED, "Osprey")
check("copied with its folders kept, and only what was left in the list", files_in(OR_, False) == ["Forms/Form.pdf", "Staffing/Form.pdf"], files_in(OR_, False))
check("... with none of the default folders", folders_in(OR_) == ["Forms", "Staffing"], folders_in(OR_))
check("... the originals are untouched", files_in(O) == src)
w.close_effort(); app.processEvents()

# ---------------------------------------------------------------- the files are already in the place picked: never twice
IN = os.path.join(tmp, "Efforts2"); P = kestrel(os.path.join(IN, "Osprey Two")); n0 = files_in(IN)
d = opened([P]); d.other.setChecked(True); d.saved.edit.setText(IN); d.name.setText("Osprey Two"); app.processEvents()
check("saved where the folder already is: it says the folder is used", d.where.text().count("Nothing is copied") == 1, d.where.text())
go(d)
check("... and nothing is there twice", files_in(IN, False) == n0 and EF.root(w.effort_path) == P, files_in(IN, False))
w.close_effort(); app.processEvents()

# ---------------------------------------------------------------- more files, an effort he has, and nothing at all
d = opened([H1]); d.name.setText("Kept Name"); d.table.rows[0]["typ"].pick("reference"); app.processEvents()
d.more([H2]); wait(lambda: not d.reading() and d.table is not None and len(d.table.rows) == 2); app.processEvents()
check("Add Files... adds to the list and keeps the name and the answers", d.name.text() == "Kept Name" and d.table.type_of(0) == "reference" and len(d.table.rows) == 2)
d.more([O]); wait(lambda: not d.reading() and d.table is not None and len(d.table.rows) == 5); app.processEvents()
check("Add a Folder... after files: Use This Folder is offered, the choice stays his", d.here.isVisibleTo(d) and len(d.table.rows) == 5)
i = next(k for k in range(d.into.count()) if d.into.itemData(k) == ("home", "Heron"))
d.into.setCurrentIndex(i); app.processEvents()
check("the list at the top offers the efforts he has; the name and place are not asked", not d.name.isVisibleTo(d) and not d.saved.isVisibleTo(d)
      and not d.here.isVisibleTo(d) and "Heron" in d.start_btn.text() and d.start_btn.isEnabled(), d.start_btn.text())
got = []


def off(dlg):
    """The rows whose boxes are not on their own row, by how far."""
    dlg.show(); app.processEvents(); app.processEvents(); t = dlg.table
    return {r: far for r in dlg.at for c in range(1, t.columnCount()) if t.cellWidget(r, c) is not None
            and (far := t.cellWidget(r, c).geometry().center().y() - t.visualRect(t.model().index(r, c)).center().y()) not in (-1, 0, 1)}


AD.AddDialog.exec = lambda self: got.append((len(self.rows), self.type_of(1), self.windowTitle(), off(self))) or QDialog.Rejected
d.start_btn.click(); wait(lambda: got and not lp.running()); app.processEvents()
check("... it opens that effort on the Add Documents window with the files and answers", w.effort_name == "Heron" and got and got[0][0] == 5 and "Heron" in got[0][2], (w.effort_name, got))
check("... and every box is on its own row", got and got[0][3] == {}, got)
w.close_effort(); app.processEvents()
d = SF.StartFiles(w); d.show(); d.name.setText("Empty One"); d.saved.edit.setText(SAVED); app.processEvents()
check("with no files it still starts an effort", d.start_btn.isEnabled() and d.start_btn.text() == "Start Effort", d.start_btn.text())
d.reject()
empty = os.path.join(tmp, "Empty"); os.makedirs(empty)
check("a folder with no documents says so", SF.start(w, [empty]) is None and "No documents" in statuses[-1], statuses[-1:])

# ---------------------------------------------------------------- marked above CUI: nothing starts
S1 = pdf(tmp + "/sec/Note.pdf", ["SECRET//NOFORN", "The relay stations are listed here."])
d = SF.StartFiles(w, [H1, S1]); d.show(); wait(lambda: not d.reading()); app.processEvents()
check("a document marked above CUI stops it: nothing read is kept and nothing can start", not d.start_btn.isEnabled() and d.table is None and "above CUI" in said(d), said(d))
d.reject()

# ---------------------------------------------------------------- many files
BIG = os.path.join(tmp, "Big")
for i in range(200):
    p = os.path.join(BIG, f"Part {i // 20:02d}", f"Note {i:03d}.txt"); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(f"Note {i}. Relay station {i * 7919 % 1000} is checked in week {i}.")
from PySide6.QtCore import QTimer
beat, held = [time.time()], [0.0]                            # a beat that should come often: the longest wait is how long the window was held


def tock():
    held[0] = max(held[0], time.time() - beat[0]); beat[0] = time.time()


pulse = QTimer(); pulse.timeout.connect(tock); pulse.start(20)
t0 = time.time(); d = opened([BIG]); took = time.time() - t0; tock(); first = held[0]
rows = [id(r["typ"]) for r in d.table.rows]; beat[0], held[0] = time.time(), 0.0
t0 = time.time(); d.other.setChecked(True); d.saved.edit.setText(SAVED); app.processEvents(); again = time.time() - t0; tock(); pulse.stop()
print(f"200 files: {took:.1f} s to read and show, held {first:.1f} s at most; {again:.1f} s to change the place")
check("200 files are listed in a workable time", len(d.table.rows) == 200 and took < 30, took)
slow = max(2.5, took / 4)                                    # beside other tests everything takes longer: judged by this run's own time
check("... and the window is never held for long while they are", first < slow, (first, took))
check("another place changes the rows there are, at once", again < slow and [id(r["typ"]) for r in d.table.rows] == rows, again)
said_, sc = [], d.table.show_checks
d.table.show_checks = lambda: (said_.append(1), sc())[1]
d.table.check_all.click(); app.processEvents()
check("checking all 200 is worked out once, not once a file", len(d.table.checked()) == 200 and "200" in d.table.all_lbl.text() and len(said_) <= 2, len(said_))
seen_, ld = [], os.listdir
os.listdir = lambda p=".": (seen_.append(p), ld(p))[1]
for x in ("Osp", "Ospr", "Osprey"):
    d.name.setText(x)
os.listdir = ld
check("typing the name does not read the folders above it for every letter", len([p for p in seen_ if p == SAVED]) <= 1, seen_)
d.reject()
print(f"{sum(checks)} of {len(checks)}"); print("QT START FILES OK" if all(checks) else "QT START FILES FAILED"); hangguard.end(0 if all(checks) else 1)
