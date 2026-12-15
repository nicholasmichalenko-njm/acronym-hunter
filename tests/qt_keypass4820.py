"""4.82.0 (K1): the Submission Formatting Requirements pass on the screen. Shred's first tab; Key Date (4 or D) asks the
kind with the app's reading suggested; Proposal due and Questions due fill Customer information; the other kinds go on
the calendar; an amendment's date asks Replace or Keep; Other is named and offered again; the calendar's way back to the
sentence; Key date off the Deliverables bar. Fictional (Kestrel); the pieces' words are changed in memory for the test.
4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": Key Date is in
the one menu's Submission group, for the other dates (his answer 4); Proposal due and Questions due are Customer info's,
read as a date the same way; no number keys, no D, no X, no tab counts."""
import datetime, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox, QAbstractButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
import compmark as CM, custinfo as CI, effortrec as RR, keydatemark as KM
from skqt import comppass as CP, keypass as KP, shredselbar as SSB
pg = w.assign_page


def bar():
    SSB.refresh(pg); app.processEvents()
    return pg.sel_bar


def rec():
    return RR.Record(w.ws.root)


def key(k):
    QTest.keyClick(pg.view, k); app.processEvents()


SM = __import__("skqt.shredmenu", fromlist=["x"])


def pick(k):
    SM.pick(pg, k); app.processEvents(); app.processEvents()
    return bar()


w.go("subpass"); app.processEvents()
check("the old tab's key opens the one Shred, titled Shred", w.stack.currentWidget() is pg and SM.active(pg) and w.page_title.text() == "Shred")
M = pg.R.M
rows = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]
q, p, p2, sv, aw, nd, x_ = rows[2], rows[3], rows[4], rows[5], rows[6], rows[7], rows[8]
q["text"] = "Questions are due no later than March 1, 2027 at 2:00 PM Eastern Time."
p["text"] = "Proposals shall be received by 4:00 p.m. MT on December 15, 2026."
p2["text"] = "Amendment 1: proposals shall now be received by 4:00 p.m. MT on December 22, 2026."
sv["text"] = "A site visit will be held on January 20, 2027 at 10:00 AM CT."
aw["text"] = "Contract award is expected by June 1, 2027."
nd["text"] = "Answers will be posted to the website after the question period closes."

pg.select(q["id"]); app.processEvents(); f = bar()
check("Key Date is in the Submission group, with Customer info's Questions due beside it", f.options["keydate"].text() == "Key Date"
      and "fact:Questions due" in f.options)
f = pick("fact:Questions due")
check("Questions due asks under its own option, the date read and editable, the one kind suggested", f.key_edit is not None
      and f.key_edit.text() == "Mar 1, 2027, 2:00 p.m. ET" and list(f.key_kinds) == ["questions"] and f.key_kinds["questions"].property("kind") == "primary",
      (f.key_edit.text() if f.key_edit else None, list(f.key_kinds)))
QTest.keyClick(pg.view, Qt.Key_Return); app.processEvents(); f = bar()
fq = CI.fact(rec(), "Questions due")
check("Enter takes it: Questions due is in Customer information, captured from the piece", fq["value"] == "Mar 1, 2027, 2:00 p.m. ET"
      and fq["how"] == "captured" and fq["source"].get("sid") == q["id"], fq)
cal = w.calendar_page.load(datetime.date(2026, 12, 1))
check("... and on the calendar at once, from the one value", any(k == "questions" and t == "2:00 p.m. ET" for k, t in cal.get(datetime.date(2027, 3, 1), [])),
      cal.get(datetime.date(2027, 3, 1)))
check("the option is pressed and the count above the page follows", f.options["fact:Questions due"].isChecked() and not f.options["keydate"].isChecked()
      and "Key Date" in pg.mark_count.text(), pg.mark_count.text())

pg.select(p["id"]); app.processEvents(); bar()
f = pick("fact:Proposal due")
check("Proposal due is suggested the same way", f.key_edit is not None and f.key_kinds["proposal"].property("kind") == "primary")
QTest.keyClick(pg.view, Qt.Key_Return); app.processEvents()
r = rec()
check("Proposal due is the effort's due date and Customer information's, one value", r.data.get("due") == "2026-12-15T16:00" and r.data.get("zone") == "MT"
      and CI.fact(r, "Proposal due")["how"] == "captured", (r.data.get("due"), r.data.get("zone")))
pg.select(p2["id"]); app.processEvents(); bar()
pick("fact:Proposal due"); QTest.keyClick(pg.view, Qt.Key_Return); app.processEvents(); f = bar()
check("an amendment's different date asks once, under the option: Replace (Enter) or Keep the earlier", f.replace is not None and f.keep is not None
      and rec().data.get("due") == "2026-12-15T16:00")
QTest.keyClick(pg.view, Qt.Key_Return); app.processEvents()
r = rec()
cal = w.calendar_page.load(datetime.date(2026, 12, 1))
check("Replace: the newer date, and the calendar says what it replaced", r.data.get("due") == "2026-12-22T16:00"
      and any(k == "due" and "replaces Dec 15, 2026" in t for k, t in cal.get(datetime.date(2026, 12, 22), [])), cal.get(datetime.date(2026, 12, 22)))

pg.select(sv["id"]); app.processEvents(); bar()
f = pick("keydate")
check("Key Date: the other dates only (answer 4), Site visit suggested, no numbers", f.key_edit is not None and f.key_kinds["visit"].property("kind") == "primary"
      and "proposal" not in f.key_kinds and "questions" not in f.key_kinds and not any(b.text()[:1].isdigit() for b in f.key_kinds.values()))
QTest.keyClick(pg.view, Qt.Key_Return); app.processEvents()
ev = [e for e in rec().data.get("events", []) if e.get("key_sid") == sv["id"]]
check("a site visit is a calendar entry that keeps the piece", len(ev) == 1 and ev[0]["kind"] == "Meeting" and ev[0]["key_kind"] == "visit", ev)

pg.select(aw["id"]); app.processEvents(); bar()
f = pick("keydate"); f.key_kinds["other"].click(); app.processEvents(); f = bar()
check("Other asks its name", f.key_name is not None)
f.key_name.setText("Award"); QTest.keyClick(f.key_name, Qt.Key_Return); app.processEvents()
check("named Other is on the calendar; the name is kept for the effort", any(e.get("title") == "Award" for e in rec().data.get("events", []))
      and KM.own_names(rec()) == ["Award"])
pg.select(x_["id"]); app.processEvents(); bar()
x_["text"] = "Debriefings will be offered by July 1, 2027."
f = pick("keydate"); f.key_kinds["other"].click(); app.processEvents(); f = bar()
names = [b.text() for b in f.ask_box.findChildren(QAbstractButton)]
check("a name given to Other is offered again", "Award" in names, names)
SM.escape(pg); app.processEvents()
x_["text"] = "The Government will hold no discussions."

pg.select(nd["id"]); app.processEvents(); bar()
f = pick("keydate")
check("no date in the words: the date is typed under the option", f.key_edit is not None and f.key_edit.text() == "")
f.key_edit.setText("Feb 2, 2027"); f.key_kinds["answers"].click(); app.processEvents()
ev = [e for e in rec().data.get("events", []) if e.get("key_sid") == nd["id"]]
check("Answers expected, on the typed date", len(ev) == 1 and ev[0]["date"] == "2027-02-02" and ev[0]["title"] == "Answers expected", ev)

pg.select(sv["id"]); app.processEvents(); f = bar()
check("a marked piece shows Key Date pressed", f.options["keydate"].isChecked())
pick("keydate")
check("clicked again, the mark comes off, and the entry it made", not [e for e in rec().data.get("events", []) if e.get("key_sid") == sv["id"]] and KM.of_piece(M, sv) is None)
for k in (Qt.Key_4, Qt.Key_D, Qt.Key_X):
    QTest.keyClick(pg.view, k); app.processEvents()
check("4, D and X mark nothing (answer 1)", KM.of_piece(M, sv) is None and CM.state(M, sv, "subm_marks") == "")

w.go("calendar"); app.processEvents()
w.calendar_page.pick(datetime.date(2027, 3, 1)); app.processEvents()
back = getattr(w.calendar_page, "back", [])
check("the calendar's day has a way back to the words", len(back) == 1 and "Questions due" in back[0].text(), [b.text() for b in back])
back[0].click(); app.processEvents()
check("... which opens Shred on the sentence", w.stack.currentWidget() is pg and SM.active(pg) and [it["id"] for it in pg.selected()] == [q["id"]])
print(f"{sum(checks)}/{len(checks)}")
if not all(checks):
    sys.exit(1)
print("ok qt_keypass4820")
