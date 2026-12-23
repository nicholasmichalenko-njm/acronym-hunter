"""4.312.0 offscreen (UF-1, G3): the date the customer's documents give is on the Overview box, the Calendar and After
Submission alike, marked as read; a click on the box opens it filled in, and Save confirms it. Fictional (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import docversions as DV, effort as E, effortrec as RR, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
day = datetime.date.today() + datetime.timedelta(days=30)
later = day + datetime.timedelta(days=7)


def words(d):
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def S(*lines):
    return [{"s": "", "t": "", "x": x, "l": f"para {i}"} for i, x in enumerate(lines, 1)]


f1 = os.path.join(tmp, "rfp.docx"); open(f1, "wb").write(b"one")
lib = DV.Library(ws.p("documents")).load()
doc, _v = lib.add(f1, S(f"Proposals are due no later than {words(day)}, 2:00 p.m. Mountain Time."), doc_name="Kestrel RFP", when="2026-10-02T09:00")
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.work_on("Kestrel"); app.processEvents()

bn = w.home_page.banner; bn.fill(RR.Record(ws.root)); app.processEvents()
short = f"{day.strftime('%b')} {day.day}, {day.year}"
check("the Overview box counts down to the date that was read", bn.due_head.text() == "DUE IN" and bn.days.text() in ("29 days", "30 days"), (bn.due_head.text(), bn.days.text()))
check("... says the date, and that it was read, not confirmed", short in bn.due.text() and "Read, not confirmed" in bn.due.text(), bn.due.text())
check("... and where it was read", "Kestrel RFP" in bn.due_box.toolTip() and "Click" in bn.due_box.toolTip(), bn.due_box.toolTip())
check("nothing was written to the record", RR.Record(ws.root).data["due"] == "")
w.go("postsub"); app.processEvents()
pt = w.postsub_page.state.text()
check("After Submission counts from the same date and says so", short.rsplit(",", 1)[0] in pt and "read, not confirmed" in pt, pt)

from skqt import duedialog as DLG
d = DLG.DueDialog(bn)
check("the box opens filled in with the date read", d.date.date().toPython() == day and d.time.time().toString("HH:mm") == "14:00", d.answer())
check("... with the customer's sentence", "Proposals are due no later than" in d.said.text() and "Kestrel RFP" in d.said.text(), d.said.text())
check("... and Save says what it does", d.save.text() == "Confirm the date", d.save.text())
d.confirm()
rec = RR.Record(ws.root)
check("Save confirms it: the effort's own date, with the customer's zone", rec.data["due"] == day.isoformat() + "T14:00" and rec.zone_key() == "MT", (rec.data["due"], rec.data.get("zone_key")))
bn.fill(RR.Record(ws.root))
check("... and the mark goes", "Read, not confirmed" not in bn.due.text() and short in bn.due.text(), bn.due.text())

f2 = os.path.join(tmp, "amd.docx"); open(f2, "wb").write(b"two")
DV.Library(ws.p("documents")).load().add(f2, S(f"Proposals are due no later than {words(later)}, 2:00 p.m. Mountain Time."), doc_id=doc["id"], when="2026-10-14T09:00")
bn.fill(RR.Record(ws.root))
new = f"{later.strftime('%b')} {later.day}, {later.year}"
check("an amendment with another date is named on the box; the date set stays", new in bn.due.text() and short in bn.due.text(), bn.due.text())
d = DLG.DueDialog(bn)
check("the window keeps the date set and offers the documents' date", d.date.date().toPython() == day and d.use.isVisibleTo(d) and new in d.said.text() + d.use.text(), (d.said.text(), d.use.text()))
d.use.click()
check("... one click takes it", d.date.date().toPython() == later, d.answer())
d.confirm()
bn.fill(RR.Record(ws.root))
check("... and Save keeps it", RR.Record(ws.root).data["due"] == later.isoformat() + "T14:00" and "documents now say" not in bn.due.text(), bn.due.text())
check("clearing the date goes back to the documents' date, read", bn.due_dialog("") and "Read, not confirmed" in bn.due.text(), bn.due.text())

print(f"QT DUEDATE 43120 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
