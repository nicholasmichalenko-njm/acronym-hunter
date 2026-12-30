"""4.375.0 (error E42, PC night of 2026-12-29): the buttons that make a setup or a Word template, and Check Picture, keep the
window answering while Word or the reader works (Make the Setup held it for 43 s). The cover says what is being made, the
two-minute looks wait, and a refusal is said as before. Word is stood in for by a wait. Fictional (Kestrel)."""
import os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.SETTINGS_FILE = os.path.join(tmp, "settings.json")
import effort as E
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, effortbookview as EBV, offthread as OT, teamlibview as TV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
import workspace as W
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\nVolume II Management\n2.1 Program Management")
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read([os.path.join(os.path.dirname(HERE), "test_samples", "rfp_walk", "SOW.pdf")], os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
end = time.time() + 60
while (w.review is None or OT.busy(w)) and time.time() < end:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
import setupdoc as SD
M.items[0]["decision"] = M.items[1]["decision"] = "Keep"
SD.place(M, M.items[0]["id"], "1.1 Technical Approach"); SD.place(M, M.items[1]["id"], "2.1 Program Management")
app.processEvents()
MAIN = threading.current_thread()
SAID = []
w.status = lambda t, *a: SAID.append(t)
beat = {"last": time.time(), "gap": 0.0, "words": set(), "looks": []}


def tick():
    now = time.time(); beat["gap"] = max(beat["gap"], now - beat["last"]); beat["last"] = now
    ov = getattr(w, "overlay", None)
    if ov is not None and ov.isVisible():
        beat["words"].add((ov.title.text(), ov.detail.text()))
    if OT.busy(w):
        beat["looks"].append((TV.tick(w), EBV.tick(w)))


T = QTimer(interval=20); T.timeout.connect(tick); T.start()


def watched(fn):
    app.processEvents()
    beat.update(last=time.time(), gap=0.0, words=set(), looks=[])
    out = fn()
    tick()
    return out


ON = []


def slow(result, s=0.8):
    def f(*a, **k):
        ON.append(threading.current_thread() is not MAIN)
        for i in range(2):
            k.get("progress", lambda *_: None)(f"Setup for Volume {i + 1}")
            time.sleep(s / 2)
        return result() if callable(result) else result
    return f


def answered(name, out, ok):
    check(f"{name}: made on its own thread, and the window answers", ok(out) and ON and ON[-1] and beat["gap"] < 0.45, (out, ON, beat["gap"]))


import setuptemplate as ST
real = ST.make_all
ST.make_all = slow([{"volume": "Volume I: Technical", "setup": "x.docx"}])
out = watched(lambda: w.setup_page.make_on_templates(go=True))
answered("Make the Setup", out, lambda o: len(o) == 1)
check("the cover says what is made, volume by volume", {("Making the setup", "Setup for Volume 1"), ("Making the setup", "Setup for Volume 2")} <= beat["words"], beat["words"])
check("the two-minute looks wait for it", beat["looks"] and all(x == ([], []) for x in beat["looks"]))


def locked():
    raise PermissionError("open in Word")


ST.make_all = slow(locked, 0.1)
check("a file open in Word is said, as before", watched(lambda: w.setup_page.make_on_templates(go=True)) is None and "open in Word" in SAID[-1], SAID[-1:])
ST.make_all = real
out = watched(lambda: w.setup_page.make_on_templates(go=True))
check("the setup itself is made on that thread, a volume each", out and len(out) == 2 and all(os.path.isfile(x["setup"]) for x in out), out)

job = type("J", (), {"copy": os.path.join(tmp, "Kestrel.dotx"), "template_name": "Kestrel"})()
import namedtemplates as NT, ruleset as RS, settemplate as SET, templatesboard as TB
tp = w.templates_page
tp._allowed = lambda: True
TB.make, a = slow(job), TB.make
answered("Make .dotx", watched(lambda: tp.make({"state": TB.NEW, "name": "Kestrel"}, word=False)), lambda o: o is job)
TB.make = a
RS.make_template, a = slow(job), RS.make_template
answered("Make a template from the rules", watched(lambda: tp.make_from_rules(folder=tmp, name="Kestrel", word=False)), lambda o: o is job)
RS.make_template = a

from skqt import inappcheck as IC
from PySide6.QtGui import QImage
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
im = QImage(400, 200, QImage.Format_RGB32); im.fill(0xFFFFFF)
ba = QByteArray(); b = QBuffer(ba); b.open(QIODevice.WriteOnly); im.save(b, "PNG")
from PySide6.QtWidgets import QMainWindow, QPushButton


class Win(QMainWindow):
    pid, n = "p", 1
    check_items, check_host = [], w

    def version(self): return {"file": "x.png"}
    def data(self, _f): return bytes(ba)


win = Win(); win.check_btn = QPushButton(win); win.check_btn.setCheckable(True); win.resize(600, 400); win.show()
IC.draw = lambda _w: None
got = watched(lambda: IC.run(win, read=slow([])))
answered("Check Picture", got, lambda o: o == [])


def broken():
    raise ValueError("no picture")


watched(lambda: IC.run(win, read=slow(broken, 0.1)))
check("a picture that can't be read is said, as before", "could not be read (ValueError)" in win.statusBar().currentMessage(), win.statusBar().currentMessage())

T.stop()
print(f"{sum(checks)}/{len(checks)} passed")
import hangguard
hangguard.end(0 if all(checks) else 1)
