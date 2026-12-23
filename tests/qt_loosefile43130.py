"""4.313.0 (UF-2, G14; his card of 2026-12-22 22:22 MT, "Yes, keep nothing unless I ask"), offscreen. With nothing open,
Acronyms on a file opens its finds straight away: no effort, name or folder is asked. Closing it asks whether to add the
file and the decisions to an effort or let them go; nothing is kept on this PC unless they are added. With an effort open,
or for the other doors, nothing changes. Fictional (Kestrel, Osprey)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import docxw, effort as E, picreadings as PR
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, doorsview as DV
from skqt.mainwin import MainWindow

hangguard.arm("QT LOOSE FILE 43130", 300)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
d = os.path.join(tmp, "Osprey"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Osprey_Effort_List.xlsx"), "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
doc = os.path.join(tmp, "Kestrel Note.docx")
x = docxw.Doc(); x.heading("Kestrel Note", 1); x.rich([("The Ground Relay Terminal (GRT) runs the link. The GRT is on call. " * 3, None)]); x.save(doc)


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def read(tw, secs=90):
    t = time.time()
    while (tw.page.worker is not None or not tw.holds()) and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    pump()


def everything():
    out = []
    for base in (cfg, os.environ["SK_DATA_DIR"]):
        for r, _d, fs in os.walk(base):
            for f in fs:
                p = os.path.join(r, f)
                with open(p, "rb") as h:
                    if b"Kestrel Note" in h.read():
                        out.append(os.path.relpath(p, tmp))
    return out


ASKED = []
DV.DoorDialog.exec = lambda self: ASKED.append(self) or 0
check("nothing is open at the start", w.ws is None)

# ---- the Acronyms card, then a file
DV.choose(w, "acronyms", [doc])
tw = getattr(w, "loose_check", None)
check("Choose a File on the Acronyms card asks nothing: a window opens on the file", tw is not None and not ASKED and tw.isVisible(), ASKED)
if tw is None:
    print("QT LOOSE FILE 43130 FAIL"); sys.exit(1)
read(tw)
check("... with its finds", "GRT" in tw.page.session.results, list(tw.page.session.results)[:8])
check("... and no effort made or opened", w.ws is None and list(w.efforts.names()) == ["Osprey"])
check("it says nothing is kept unless it is added", "Nothing is kept" in tw.effort_tag.said.text())
check("it is not one of the Acronym Finder's kept jobs", not tw.pick.isVisible() and tw.host.root != os.path.join(cfg, "acronym_tool"))
root = tw.host.root

# ---- the end
said = []
tw.ask_end = lambda: said.append(1) or ""
tw.close(); pump()
check("closing it asks; Go back leaves it open", said == [1] and tw.isVisible() and os.path.isdir(root))
moved = []
tw.ask_end = lambda: "add"
real, tw.move_to_effort = tw.move_to_effort, lambda answer=None: moved.append(1)
tw.close(); pump()
check("Add to an effort asks which, and the window stays until it is in", moved == [1] and tw.isVisible())
PR.put("a-picture", [((0, 0, 9, 9), "KRT", 0.9, "test")])
tw.ask_end = lambda: "go"
tw.close(); pump(); PR.flush()                           # the readings are written later: never back into a folder let go
check("Let them go: closed, and its folder is gone", not tw.isVisible() and not os.path.exists(root))
check("... the file itself is untouched", os.path.isfile(doc))
check("... and nothing on this PC names the file", not everything(), everything())

# ---- the question for a file with no door picked
real_init = DV.DoorDialog(w, w, [doc], "acronyms")
check("a dropped file: with Acronyms picked no home is asked, and OK is ready",
      real_init.where.isHidden() and real_init.ok_btn.isEnabled() and "No effort is needed" in real_init.goes.text())
keys = [real_init.list.item(i).data(256) for i in range(real_init.list.count())]
real_init.list.setCurrentRow(keys.index("check"))
check("... another door still asks where", not real_init.where.isHidden() and real_init.goes.isHidden())
real_init.deleteLater()

# ---- added to an effort
DV.choose(w, "acronyms", [doc]); tw = w.loose_check; read(tw); root = tw.host.root
got = tw.move_to_effort({"into": "Osprey", "what": "customer", "doc_name": "Kestrel Note"}); pump(30)
check("added to an effort: the effort is open with the file", got == "Osprey" and w.effort_name == "Osprey", got)
check("... with the finds, not read again", w.acronym_page.session is not None and "GRT" in w.acronym_page.session.results)
check("... and the check's window and folder are gone, with no question", not tw.isVisible() and not os.path.exists(root))

# ---- a check left open while an effort is opened: each keeps to its own readings
w.close_effort(); pump()
DV.choose(w, "acronyms", [doc]); tw = w.loose_check; read(tw)
w.open_effort("Osprey"); pump(); w.go("acronyms"); pump(20)
mine = w.ws.root
seen = []
end = tw.page._end
tw.page._end = lambda: (seen.append(PR._state["folder"]), end())[1]
tw.page.scan([doc]); t = time.time()
while not seen and time.time() - t < 60:
    app.processEvents(); time.sleep(0.02)
pump()
check("read again, the check's readings are its own, then the effort's are back in use",
      seen == [tw.host.ws.root] and PR._state["folder"] == mine, (mine, seen, PR._state["folder"]))
tw.ask_end = lambda: "go"; tw.close(); pump()
check("letting it go leaves the effort's readings in use", PR._state["folder"] == mine)

# ---- with an effort open nothing changes
w.loose_check = None
DV.ask(w, [doc], "acronyms"); pump()
check("with an effort open, Acronyms asks as before and opens no loose check", w.loose_check is None and len(ASKED) == 1)

n = sum(checks)
print(f"QT LOOSE FILE 43130 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
w.close(); app.quit()
sys.exit(0 if n == len(checks) else 1)
