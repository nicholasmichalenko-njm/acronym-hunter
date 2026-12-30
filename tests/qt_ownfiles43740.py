"""4.374.0, offscreen: a copied effort opened beside its original saves in its own files (D99); the stage shows on Overview and
moves from there (D100); an answer can change a formatting rule (D101); "Saving..." always ends in a save, a meeting with no end
says so, and what a person adds carries the name set in the app (D103). Fictional (Kestrel)."""
import hashlib, os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
SAID = []
QMessageBox.information = staticmethod(lambda *a, **k: SAID.append(a[2]))
from skqt import design as D
import docintake as DI, docversions as DV, effort as E, effortrec as R, meetings as MT, office_pdf as OP, qaanswers as QA, workspace as W
OP.available = lambda: False
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
reg = E.Registry(os.path.join(cfg, "efforts.json")); reg.put("Kestrel", path=path)
W.Workspace(W.data_dir_for(path), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
from skqt import mainwin as MW, modes
modes.save(hide_other_roles=False, my_name="Pat Lee")
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
rec = lambda: R.Record(w.ws.root)
see = lambda page: (w.go(page), app.processEvents())
MATRIX = os.path.join(eff, "Kestrel_Compliance_Matrix.xlsx")
w.read_page.read([os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", "Section_L_print.pdf")], MATRIX)
check("the matrix is made", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
M = w.review.M
wait(lambda: not M.pending)

# ---- D103: "Saving..." always ends in a save
w.save_timer.stop(); M.items[0]["notes"] = "Kestrel note"; M.pending = True; w.title()
check("the window says Saving...", w.saved.text() == "Saving...", w.saved.text())
check("... and it saves, with nothing else done", wait(lambda: not M.pending and w.saved.text() == "Saved", 15), (M.pending, w.saved.text()))
w.matrix_error = OSError("full"); M.pending = True; w.save_timer.stop(); w.title()
check("a save that could not go through keeps its own words and its own retry", w.saved.text() == "Not saved" and not w.save_timer.isActive())
w.matrix_error = None; w.title(); wait(lambda: not M.pending, 15)

# ---- D101: a formatting rule can take an answer's new direction
rule, kept = M.items[1], M.items[2]; kept["decision"] = "Keep"
w.assign_page.mark_rows("format", [rule["id"]])
QA.take(rec(), [{"no": "4", "question": "May text in tables be 8 point?", "answer": "Text in tables may be 9 point or larger.", "ref": ""}], "Q&A Set 1.xlsx", version="v1")
see("custqa"); cp = w.custqa_page; cp.view("answers"); av = cp.answers
av.select(QA.items(rec())[0]["key"]); av.radios["changes"].click(); app.processEvents()
ids = [av.req_new.itemData(i) for i in range(av.req_new.count())]
check("the requirement list holds the formatting rule and what is kept, and nothing else", ids == [rule["id"], kept["id"]], ids)
av.req_new.setCurrentIndex(0); av.direction.setPlainText("Text in tables is 9 point or larger."); av.save_btn.click(); app.processEvents()
check("the rule carries the new direction", rule["id"] in QA.notes(rec()), QA.notes(rec()))

# ---- D103: a meeting with no end
mid = MT.add_meeting(rec(), "Kickoff", "2026-12-03", start="09:00")
see("meetings"); mp = w.meetings_page if hasattr(w, "meetings_page") else w.record_page.meetings; mp.show(mid); app.processEvents()
check("no end is said, not shown as the start", mp.end.text() == "No end" and mp.start.text() == "09:00", (mp.start.text(), mp.end.text()))
mp.save_fields()
check("... and saving the page does not make one", MT.get(rec(), mid)["end"] == "")
mp.end.setFocus(); QTest.keyClicks(mp.end, "1030"); mp.save_fields()
check("an end can be typed over the words", MT.get(rec(), mid)["end"] == "10:30", MT.get(rec(), mid)["end"])
QTest.keyClick(mp.end, Qt.Key_Delete); mp.save_fields()
check("... and Delete takes it away", MT.get(rec(), mid)["end"] == "" and mp.end.text() == "No end", mp.end.text())
tid = mp.add_topic("Name the volume leads"); t0 = mp.topics; t0.selectRow(0); mp.mark("considered")
check("a topic marked Considered carries the name set in the app", MT.topic(rec(), mid, tid)["by"] == "Pat Lee", MT.topic(rec(), mid, tid))
p = os.path.join(tmp, "Kestrel notes.txt"); open(p, "w").write("The KTV flies.")
lib = DV.Library(w.ws.p("documents")).load()
_d, v = DI.apply(lib, DI.plan(lib, [p]), eff, who="Pat Lee")[0]
check("... and so does a document", v["who"] == "Pat Lee", v["who"])

# ---- D100: the stage on Overview
r = rec(); r.add_member("Pat Lee", "Proposal Manager"); r.save()
see("overview"); ov = w.overview_page
pill = ov.banner.stage
stage = rec().stage()["name"]
check("the stage shows beside the effort's name", pill.isVisibleTo(w) and pill.text() == f"Stage: {stage}", pill and pill.text())


def answer(d):
    d.api["reason"].setText("Kestrel is ready")
    d.api["action"].click()
    return d.result()


was = QDialog.exec; QDialog.exec = answer
pill.click(); app.processEvents()
QDialog.exec = was
now = rec().stage()["name"]
modes.save(my_name="")
check("with no name on this PC, the click asks for it once", ov.say_who("Pat  Lee") == "Pat Lee" and modes.settings()["my_name"] == "Pat Lee" and ov.say_who("Someone Else") == "")
check("a click moves it, and the line follows", now != stage and pill.text() == f"Stage: {now}", (stage, now, pill and pill.text()))

# ---- D99: a copy of the folder opened beside the original
w.save_now(); see("overview")
copy = os.path.join(tmp, "Kestrel - Copy"); shutil.copytree(eff, copy)
w.efforts.put("Kestrel (2)", path=os.path.join(copy, os.path.basename(path)))
before = sha(MATRIX)
SAID.clear(); w.open_effort("Kestrel (2)"); app.processEvents()
check("the copy's matrix is its own", w.review is not None and os.path.dirname(w.review.M.path) == copy, w.review and w.review.M.path)
check("... with nothing to say: the copy never saved into the original", not SAID, SAID)
w.review.M.items[0]["notes"] = "Work in the copy"; w.changed(); w.save_now()
check("work in the copy leaves the original as it was", sha(MATRIX) == before)
w.open_effort("Kestrel"); app.processEvents()
check("the original opens with its own matrix", w.review.M.path == MATRIX and w.review.M.items[0].get("notes") == "Kestrel note", w.review.M.path)
check("a document's type taken into the matrix while the effort opens is saved, not left at Saving... (D103)",
      w.review.M.pending and wait(lambda: w.saved.text() == "Saved" and not w.review.M.pending, 15), (w.review.M.pending, w.saved.text()))
import effortrelink as ER
third = os.path.join(tmp, "Kestrel - Copy 3"); shutil.copytree(eff, third)
w.efforts.put("Kestrel (3)", path=os.path.join(third, os.path.basename(path)))
was = ER.settle


def held(*_a, **_k):
    raise PermissionError("open in Excel")


ER.settle = held; SAID.clear()
check("a copy that cannot be given its own matrix is not opened, and says why", w.open_effort("Kestrel (3)") is False and w.ws is None
      and len(SAID) == 1 and "close it there" in SAID[0], SAID)
ER.settle = was
check("... and opens on its own once it can", w.open_effort("Kestrel (3)") and os.path.dirname(w.review.M.path) == third)
print(f"QT OWNFILES 43740 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
