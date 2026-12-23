"""4.320.0 (QA-1): the questions to the customer on the Overview, on Deliverables and on their own page, offscreen: the line above the board says
how many, how many approved and the days left, and opens Customer Q&A; it is a row among the Overview's deliverables and never a
card on the Deliverables board; More marks them Submitted or Not Sending; sent, the line goes quiet. Fictional (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import custqa as Q, effort as E, effortrec as R, roleaccess as RA, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
from skqt import mainwin as MW, modes
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
rec = lambda: R.Record(w.ws.root)
see = lambda page: (w.go(page), app.processEvents())
ov, dl, cp = w.overview_page, w.deliverables_page, w.custqa_page
words = lambda box: " | ".join(x.text() for x in box.findChildren(QLabel) if x.isVisibleTo(w))

see("overview")
check("no question and no due date: no line", not ov.questions.isVisibleTo(w))
r = rec()
r.data.setdefault("events", []).append({"id": "e1", "kind": "Questions due", "title": "Questions due", "date": (datetime.date.today() + datetime.timedelta(days=3)).isoformat()})
ids = [Q.add(r, f"Question {k}?") for k in range(1, 4)]
Q.update(r, ids[0], status="Approved")
see("overview")
check("the line: how many, how many approved, the days left", ov.questions.isVisibleTo(w)
      and ov.questions.text() == "Questions to the Customer: 3 questions, 1 approved, due in 3 days", ov.questions.text())
lay = ov.stand.parentWidget().layout()
check("... on top of the board", ov.questions.mapTo(w, ov.questions.rect().topLeft()).y() < ov.stand.mapTo(w, ov.stand.rect().topLeft()).y())
check("... and it stands out", ov.questions.loud)
check("it is listed with the deliverables", "Questions to the Customer" in words(ov.deliv) and "Not sent" in words(ov.deliv)
      and ov.deliv.title.text().endswith(" 1"), (words(ov.deliv), ov.deliv.title.text()))
if os.environ.get("SHOT_DIR"):
    w.grab().save(os.path.join(os.environ["SHOT_DIR"], "overview_until_sent.png"))
ov.questions.btn.click(); app.processEvents()
check("a click opens Customer Q&A", w.stack.currentWidget() is cp)
see("deliverables")
check("Deliverables shows the same line, and no card for it", dl.questions.isVisibleTo(w) and dl.questions.text() == ov.questions.text() and not dl.cards, dl.questions.text())

# ---- Customer Q&A: More
see("custqa")
act = lambda t: next((a for a in cp.bar.more_menu.actions() if a.text() == t), None)
check("More has Submitted and Not Sending", act("Mark as Submitted") is not None and act("Not Sending") is not None, [a.text() for a in cp.bar.more_menu.actions()])
cp.select_id(ids[2]); act("Not Sending").trigger(); app.processEvents()
check("Not Sending", Q.get(rec(), ids[2])["status"] == "Not Sending" and cp.table.rowCount() == 3)
cp.filter.setCurrentText("Not answered"); app.processEvents()
check("... is not among the ones not answered", [q["id"] for q in cp.rows] == ids[:2], [q["id"] for q in cp.rows])
cp.filter.setCurrentText("All"); app.processEvents()
from skqt import custqapage as CQP
x = CQP.ExportDialog(cp, rec(), "xlsx")
check("... and an export leaves it unticked", not x.boxes["Not Sending"].isChecked()); x.deleteLater()
cp.table.selectAll(); cp.set_status("Submitted", only=("Draft", "Approved")); app.processEvents()
check("Mark as Submitted leaves a Not Sending one alone", [Q.get(rec(), i)["status"] for i in ids] == ["Submitted", "Submitted", "Not Sending"])
see("overview")
today = datetime.date.today()
check("sent: one quiet line", ov.questions.text() == f"Questions to the Customer: Submitted {today:%b} {today.day}, waiting on answers" and not ov.questions.loud, ov.questions.text())
check("... its row says Submitted", "Submitted" in words(ov.deliv))
if os.environ.get("SHOT_DIR"):
    w.grab().save(os.path.join(os.environ["SHOT_DIR"], "overview_sent.png"))
Q.add(rec(), "May résumés be in an appendix?"); see("overview")
check("a new question brings the line back, for it alone", ov.questions.loud and "1 new question, none approved" in ov.questions.text(), ov.questions.text())

# ---- two rounds of questions: the next date counts
r = rec(); r.data["events"].insert(0, {"id": "e0", "kind": "Questions due", "title": "Questions due", "date": (today - datetime.timedelta(days=20)).isoformat()}); r.save()
see("custqa")
d3 = today + datetime.timedelta(days=3)
check("the page's own date is the next one too", f"{d3:%b} {d3.day}" in cp.due.text(), cp.due.text())

# ---- a role without Customer Q&A
was = RA.allowed
RA.allowed = lambda prof, page, *a, **k: False if page == "custqa" else was(prof, page, *a, **k)
see("overview")
check("a role that does not open Customer Q&A does not see the line", not ov.questions.isVisibleTo(w))
RA.allowed = was
n = sum(checks)
print(f"QT QADELIV 43200 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
import hangguard
hangguard.end(0 if n == len(checks) else 1)
