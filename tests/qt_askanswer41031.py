"""4.103.1 a question's answer is read right (error E4: Settings > Updates > Install update pack... did nothing), offscreen,
with the button-use counter and the table tuner on, as in the installed program: the real question is shown and Update
now is pressed with the mouse, and the pack is installed (before 4.103.1 the box closed and nothing happened: the sweep
that looks for new buttons made Python lose its hold on the box's buttons, so the button pressed never matched and the
answer read as Not now); Not now changes nothing; Enter is Update now; a question box's buttons stay Python's own
through the sweeps, pressed or not; the same for the children of any part Qt made itself; what the tuner holds on to
does not grow with every box shown. qt_update passes the answer in and never shows the box, which is how this got by."""
import os, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["AH_OCR_ENGINE"] = "tesseract"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.KNOWLEDGE_INFO_FILE = os.path.join(A.CONFIG_DIR, "knowledge_installed.json")
A.KNOWLEDGE_BACKUP_DIR = os.path.join(A.CONFIG_DIR, "knowledge_backups")
A.MODELS_DIR = os.path.join(A.CONFIG_DIR, "models")
A.DB_FILE = os.path.join(tmp, "db.csv"); open(A.DB_FILE, "w", encoding="utf-8").write("Term,Category,Definition,Action\nSOW,Acronym,Statement of Work,Include\n")
A.OCR_FIXES_FILE = os.path.join(A.CONFIG_DIR, "ocr_corrections.csv"); A.OCR_IGNORE_FILE = os.path.join(A.CONFIG_DIR, "ocr_ignore.csv")
A.COMPLIANCE_LEARNED_FILE = os.path.join(A.CONFIG_DIR, "compliance_learned.json")
A.CHOICES_FILE = os.path.join(tmp, "choices.json"); A.SETTINGS_FILE = os.path.join(tmp, "settings.json")
A.LOG_DIR = os.path.join(tmp, "logs")
import edsign
import updatepack as U
import effort as E
from PySide6.QtWidgets import QApplication, QMessageBox, QLabel
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt import updates as UP
from skqt.mainwin import MainWindow
import skqt_main

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


KEY = bytes(range(32))
U.PUBLIC_KEYS = [edsign.public_key(KEY).hex()]


def build(folder, version, exe, extra=None):
    files = {"Stationkeeper.exe": exe, "_internal/python311.dll": "python", "_internal/base_library.zip": "lib " + version,
             "README.txt": "readme " + version}
    files.update(extra or {})
    for rel, text in files.items():
        p = os.path.join(folder, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(text)
    return U.write_manifest(folder, "Stationkeeper", version)


APP = os.path.join(tmp, "Stationkeeper")
M76 = build(APP, "2.76.0", "exe 2.76")
os.makedirs(os.path.join(APP, "config")); open(os.path.join(APP, "config", "app_settings.json"), "w").write('{"mine": 1}')
open(os.path.join(APP, "acronym_database.csv"), "w").write("Term\nMY ROW\n")
B77 = os.path.join(tmp, "b77"); build(B77, "2.77.0", "exe 2.77")
PACK = os.path.join(tmp, "Stationkeeper_US_Update_2.77.0.skupdate")
U.make_pack(B77, PACK, KEY, [M76], notes="Authors from one list")
BAD = os.path.join(tmp, "bad.skupdate")
U.make_pack(B77, BAD, bytes(range(1, 33)), [M76])
UP.app_dir = lambda: APP


def files():
    return {rel: open(os.path.join(APP, *rel.split("/")), "rb").read() for rel in
            ("Stationkeeper.exe", "README.txt", "acronym_database.csv", "config/app_settings.json")}


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Heron"); CDIR = os.path.join(EDIR, "Customer documents"); os.makedirs(CDIR)
LIST = os.path.join(EDIR, "Heron_Effort_List.xlsx")
L = E.EffortList(LIST, "Heron"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Heron", path=LIST, customer_dir=CDIR)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
sp = w.settings_page
w.go("settings"); sp.refresh(); app.processEvents()
import shiboken6
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QDialogButtonBox, QPushButton
from skqt import usage as US
w.usage = US.install(w)                               # skqt_main does this after the window is up; no test did
tuner = getattr(app, "_sk_tuner", None)
check("the counter and the tuner are on, as in the installed program", w.usage is not None and tuner is not None)
seen = {}


def press(words, how="mouse", wait=700):
    """After the box has been up long enough for the sweeps: press the button with these words, as a person does."""
    def go():
        box = app.activeModalWidget()
        seen["box"] = type(box).__name__
        seen["buttons"] = [b.text() for b in box.findChildren(QPushButton)]
        seen["swept"] = all(bool(b.property("sk_usage")) for b in box.findChildren(QPushButton))
        if how == "enter":
            QTest.keyClick(box, Qt.Key_Return)
        else:
            QTest.mouseClick([b for b in box.findChildren(QPushButton) if b.text() == words][0], Qt.LeftButton)
    QTimer.singleShot(wait, go)


before = files()
restarted = []
press("Not now")
r0 = sp.install_update(PACK, restart=lambda: restarted.append(0))
check("the real question is shown: Update now and Not now", seen.get("box") == "QMessageBox" and seen.get("buttons") == ["Update now", "Not now"], str(seen))
check("the sweep reached the box's buttons before the press (the counter listens to them)", seen.get("swept") is True, str(seen))
check("Not now: nothing changes", r0 is None and files() == before and not restarted and U.installed_version(APP) == "2.76.0")
press("Update now")
r = sp.install_update(PACK, restart=lambda: restarted.append(1))
check("Update now pressed with the mouse: the pack is installed", r is not None and r.get("to") == "2.77.0", str(r))
check("the program files changed and the new version restarts", U.installed_version(APP) == "2.77.0" and restarted == [1]
      and open(os.path.join(APP, "Stationkeeper.exe")).read() == "exe 2.77", str(restarted))
check("the data stayed", files()["acronym_database.csv"] == before["acronym_database.csv"] and files()["config/app_settings.json"] == before["config/app_settings.json"])
press("Update now", "enter")
check("Enter is Update now", UP._confirm(w, "Install update pack", "text", "Update now") is True)
press("Not now")
check("Not now is no", UP._confirm(w, "Install update pack", "text", "Update now") is False)


def ask(words, pressed, wait=700):
    box = QMessageBox(w); box.setText("A question")
    mine = [box.addButton(t, role) for t, role in words]
    press(pressed, wait=wait)
    box.exec()
    return box, mine


box, (keep, theirs) = ask([("Keep mine", QMessageBox.AcceptRole), ("Open theirs", QMessageBox.RejectRole)], "Keep mine")
check("a question's buttons are still Python's own after the sweeps", shiboken6.isValid(keep) and shiboken6.isValid(theirs))
check("the button pressed is the button that was added (Keep mine is not read as Open theirs)", box.clickedButton() is keep)
box, (a, b_, c) = ask([("Keep working", QMessageBox.AcceptRole), ("Save a report...", QMessageBox.ActionRole),
                       ("Restart Stationkeeper", QMessageBox.DestructiveRole)], "Save a report...")
check("three buttons: the middle one is read as itself", box.clickedButton() is b_ and box.clickedButton() is not a and box.clickedButton() is not c)
box2 = QMessageBox(w); held = box2.addButton("Put them back", QMessageBox.AcceptRole)
part = held.parentWidget()                             # the row of buttons, made by Qt, never kept by Python
check("the part is Qt's own", isinstance(part, QDialogButtonBox))
tuner.within(part); del part
import gc
gc.collect()
check("a part Qt made, looked through and let go: its children stay Python's own", shiboken6.isValid(held) and held.text() == "Put them back")
n0 = len(getattr(tuner, "_held", {}))
for _i in range(12):
    bx, _m = ask([("Yes", QMessageBox.AcceptRole), ("No", QMessageBox.RejectRole)], "Yes", wait=250)
    bx.deleteLater(); del bx, _m
box.deleteLater(); box2.deleteLater(); del box, box2, held, keep, theirs, a, b_, c
gc.collect(); app.processEvents(); app.sendPostedEvents(None, 0); app.processEvents()
tuner.sweep(True)
n1 = len(getattr(tuner, "_held", {}))
check("what the tuner holds on to does not grow with every box shown", n1 <= n0 + 3, f"{n0} -> {n1}")

n = sum(checks)
print(f"QT ASKANSWER 41031 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
