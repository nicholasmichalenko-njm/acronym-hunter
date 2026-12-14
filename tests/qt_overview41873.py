"""4.187.3 (OV5; his "Start OV5", 2026-12-13 18:39 MT) offscreen: the Meetings page shows each topic's kind and sets it
when a topic is added or edited; words selected after Action: or Decision: make a topic of that kind; Overview's dates
name a review by its kind. Fictional data only."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, effortcal as EC, effortrec as R, meetings as MT
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QLineEdit, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


ANSWER = {}


def fake_exec(self):
    k = self.findChild(QComboBox, "topicKind")
    ANSWER["kinds"] = [k.itemText(i) for i in range(k.count())] if k else None
    ANSWER["shown"] = k.currentText() if k else None
    if k and ANSWER.get("kind"):
        k.setCurrentText(ANSWER["kind"])
    te = self.findChild(QLineEdit)
    if te is not None and not te.text():
        te.setText(ANSWER.get("text", "A topic"))
    return QDialog.Accepted


QDialog.exec = fake_exec
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.go("meetings"); app.processEvents()
mp = w.meetings_page
mid = mp.new_meeting("Kickoff", "2026-12-16")
mp.show(mid); app.processEvents()
heads = [mp.topics.horizontalHeaderItem(i).text() for i in range(mp.topics.columnCount())]
check("the topics list has a Kind column", "Kind" in heads, heads)
ANSWER.update(kind="Action", text="Send the outline to the authors")
tid = mp.add_topic()
check("+ Topic offers Topic, Action and Decision, Topic first", ANSWER["kinds"] == ["Topic", "Action", "Decision"] and ANSWER["shown"] == "Topic", ANSWER)
check("... and the kind picked is kept", MT.topic(R.Record(w.ws.root), mid, tid)["kind"] == "Action")
row = next(r for r in range(mp.topics.rowCount()) if mp.topics.item(r, 0).text() == "Send the outline to the authors")
check("... and shown in the list", mp.topics.item(row, heads.index("Kind")).text() == "Action")
mp.topics.selectRow(row)
ANSWER.update(kind="Decision", text="")
mp.edit_topic()
check("editing a topic shows its kind and changes it", ANSWER["shown"] == "Action" and MT.topic(R.Record(w.ws.root), mid, tid)["kind"] == "Decision")
mp.notes.setPlainText("Decision: we bid as prime\nNothing else.")
c = mp.notes.textCursor(); c.movePosition(QTextCursor.Start); c.movePosition(QTextCursor.EndOfLine, QTextCursor.KeepAnchor)
mp.notes.setTextCursor(c)
ANSWER.update(kind=None)
t2 = mp.topic_from_selection()
got = MT.topic(R.Record(w.ws.root), mid, t2) or {}
check("words selected after Decision: make a Decision topic, without the label", got.get("kind") == "Decision" and got.get("text") == "we bid as prime", got)
rec = R.Record(w.ws.root)
EC.add_entry(rec, kind="Review", date=(datetime.date.today() + datetime.timedelta(days=3)).isoformat(), title="Red team review")
w.go("home"); app.processEvents()
import overview as OV
words = [x[2] for x in OV.dates(R.Record(w.ws.root).calendar()) if "Red team review" in x[3]]
check("Overview names the review Review", words == ["Review"], words)
print(f"QT OVERVIEW 41873 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
