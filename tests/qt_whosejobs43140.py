"""4.314.0 (BD-D): Mine and Everyone on the board, the name on a row, and Whose Jobs, where the proposal manager gives a job or one
document of it to a person. Fictional content."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import docversions as DV, docxw, donelist as DL, effortrec as ER, jobpeople as JP, effort as E, effortdata as ED, standboard as SB, toollists as TL, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib = DV.Library(ws.p("documents")); files, ids = {}, {}
c, _ = lib.add(docx("Section L.docx", "The Offeror shall describe its approach."), [{"x": "The Offeror shall describe its approach."}], role="matrix")
for n, v in (("I", "Volume I technical & cost"), ("II", "Volume II Management")):
    files[n] = docx(f"Kestrel {v} Draft 1.docx", f"The KTV flies {n}.")
    d, _ = lib.add(files[n], [{"x": f"The KTV flies {n}."}], role="reference", category="ours", draft=True)
    d["draft"], d["volume"] = True, v; ids[n] = d["id"]
lib.save(); TL.add(ws, "shred", [c["id"]])

rec = ER.Record(ws.root); rec.add_member("Dana Reed", "Production"); rec.add_member("Lee Park", "Graphic designer")
from skqt import mainwin as MW, modes, standcard as SC, whosejobs as WJ
modes.save(hide_other_roles=False, my_name="Lee Park")
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.go("overview"); app.processEvents()
S = w.overview_page.stand
t1, t2 = f"techedit|{ids['I']}", f"techedit|{ids['II']}"
orange = lambda: [k for k, r in S.rows.items() if r.btn.property("kind") == "primary"]


def again():
    w.go("library"); w.go("overview"); app.processEvents()


# a Graphic designer (Lee Park): what the role opens
check("Everyone first: the whole board", S.whose == "all" and S.whos["all"].isChecked() and list(S.rows) == [r["key"] for r in w.board["jobs"]], list(S.rows))
check("only the proposal manager and Admin give jobs", S.give_link.isHidden())
S.whos["me"].click(); app.processEvents()
check("Mine: the jobs of the role only", "graphics" in S.rows and "techedit" not in S.rows, list(S.rows))
check("... the menu's counts stay the whole effort's", len(w.board["jobs"]) > len(S.rows))
check("... kept for next time", modes.settings().get(SC.WHOSE_KEY) == "me")
JP.give(w.ws, t2, "Lee Park"); again()
check("one draft given by name comes in, that draft only", [k["key"] for k in S.rows["techedit"].r["kids"]] == [t2], list(S.rows))
S.toggle("techedit"); app.processEvents()
check("... and its name is on its row in Everyone", S.rows[t2].who.text() == "Lee Park" and S.rows[t2].who.isVisible())
check("the orange button is on one of mine", len(orange()) == 1 and orange()[0] in S.rows)
S.by("docs"); app.processEvents()
check("Mine by document: that draft", ids["II"] in S.rows and ids["I"] not in S.rows, list(S.rows)); S.by("jobs"); app.processEvents(); app.processEvents()
check("no row is squeezed after a switch, and the card's buttons fit", all(r.height() >= SC.HIGH and r.geometry().bottom() <= S.box.height() for r in S.rows.values()) and S.settings_link.geometry().bottom() <= S.settings_link.parentWidget().height())

# the proposal manager gives them
rec = ER.Record(w.ws.root); rec.set_role("Lee Park", "Proposal Manager")
again()
check("the proposal manager has the link", not S.give_link.isHidden(), w.profile())
dlg = WJ.Dialog(w)
check("every job has a picker, with its roles when nobody is named", [k for k in dlg.picks if "|" not in k] == [r["key"] for r in w.board["jobs"]] and dlg.picks["formatting"].currentText().startswith("By role"), list(dlg.picks))
check("the effort's people are offered", [dlg.picks["techedit"].itemData(i) for i in range(dlg.picks["techedit"].count())][:3] == ["", "Dana Reed", "Lee Park"])
check("a job with a document given on its own opens to them", t2 in dlg.picks and not any(k.startswith("acronyms|") for k in dlg.picks))

from PySide6.QtWidgets import QPushButton
was = set(dlg.opened); b = next(x for x in dlg.findChildren(QPushButton) if x.text() == "By document" and x.accessibleName()); b.click(); app.processEvents()
job = [k for k in dlg.opened if k not in was]                    # 4.353.1: pressed, it opens that job
check("By document opens its job's documents", len(job) == 1 and any(k.startswith(f"{job[0]}|") for k in dlg.picks), job)
dlg.open_job(job[0], False); app.processEvents()
p = dlg.picks
check("... a document says it follows its job", p[t1].currentData() == "" and p[t2].currentData() == "Lee Park" and p[t1].currentText() == "Same as the job", p[t1].currentText())
p["techedit"].setCurrentIndex(p["techedit"].findData("Dana Reed")); p["techedit"].activated.emit(p["techedit"].currentIndex()); app.processEvents()
check("a pick is kept at once", JP.given(w.ws) == {"techedit": "Dana Reed", t2: "Lee Park"}, JP.given(w.ws))
dlg.accept(); S.whos["all"].click(); app.processEvents(); w.overview_page.refresh(); app.processEvents()
check("the board names them", S.rows["techedit"].who.text() == "Dana Reed" and not S.rows["graphics"].who.isVisible())
check("... not again on a draft that follows its job", t1 not in S.rows or not S.rows[t1].who.isVisible())
JP.give(w.ws, "techedit", "Pat Gone"); dlg = WJ.Dialog(w)
check("someone no longer in the effort is still shown", dlg.picks["techedit"].currentData() == "Pat Gone")
modes.save(my_name="Nobody Known"); JP.give(w.ws, "techedit", "Dana Reed"); 
for j in ("documents", "shred", "matrix", "setup", "acronyms", "formatting", "graphics", "redline", "submit", t2):
    JP.give(w.ws, j, "Dana Reed")
again(); S.whos["me"].click(); app.processEvents()
check("nothing mine: it says so", not S.rows and not S.none.isHidden() and "Everyone" in S.none.text(), list(S.rows))
modes.save(my_name=""); again()
check("no name in Settings: it says where to put it", "Settings" in S.none.text(), S.none.text())
S.whos["all"].click(); app.processEvents()
check("... never in Everyone", S.none.isHidden() and S.rows, S.none.text())
kept = S.board; S.fill(dict(kept, jobs=[], docs=[])); app.processEvents()
check("a board with every line left out says so in Everyone, not where to put a name", "left out" in S.none.text(), S.none.text()); S.fill(kept)
if os.environ.get("SHOT"):
    S.whos["all"].click(); S.toggle("techedit"); [QTest.qWait(30) for _ in range(5)]; w.grab().save(os.environ["SHOT"] + "-board.png"); d = WJ.Dialog(w); d.show(); app.processEvents(); d.grab().save(os.environ["SHOT"] + "-give.png")
n = sum(checks); print(f"{n}/{len(checks)}", flush=True)
sys.exit(0 if n == len(checks) else 1)
