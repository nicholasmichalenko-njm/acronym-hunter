"""4.99.0, the Authors page (step A1 of the setup-to-the-author-packet direction; UX decision 98), offscreen, on an
effort read from the fictional RFP. Authors is a menu entry after Setup; with no effort open it says what it is for;
with no author it shows one sentence and one button; one row per author (whoever leads or writes a section, or owns a
data call) with what is out, back and late, late first, and a line for the whole effort; picking a row lists that
person's items; Send data calls... writes the files of the authors picked, or of everyone with something open; Read
answers... puts a returned answer back; a program does not show it; Data calls stays set aside. Fictional content only."""
import datetime, os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SHRED_CLASSIC"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import saydate
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, setupdoc as SD, datacalls as DC, authorsout as AO, programs as PG
import menufocus as MF
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, modes, noeffort as NE
from skqt import mainwin as MW
from skqt.commandbar import CommandBar

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def days(n):
    return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()


# ---------------------------------------------------------------- the logic alone
class Rec:
    def __init__(self, calls):
        self.data = {"data_calls": calls}


def call(num, owner, status, due):
    return {"id": f"c{num}", "num": num, "owner": owner, "status": status, "due": due, "question": f"Need {num}"}


r0 = Rec([call(1, "Dana Ruiz", "Sent", days(-3)), call(2, "dana  ruiz", "Answered", days(-3)), call(3, "Lee Okafor", "Draft", days(-1)),
          call(4, "Sam Whitlow", "Sent", days(4)), call(5, "", "Draft", days(2)), call(6, "Dana Ruiz", "Sent", days(6))])
rs = AO.rows(r0)
check("one row per author, the same name written two ways is one author", [r["name"] for r in rs] == ["Dana Ruiz", "Sam Whitlow", "Lee Okafor"], [r["name"] for r in rs])
check("late first, then whoever has something out, then the rest", (rs[0]["late"], rs[1]["out"], rs[2]["out"]) == (1, 1, 0))
check("Out counts every call the author has, Back what came back", (rs[0]["out"], rs[0]["back"]) == (2, 1), rs[0])
check("a call not sent yet is never late, even past its date", rs[2]["late"] == 0 and rs[2]["tosend"] == 1)
check("Next due is the soonest open date", rs[0]["next"] == days(-3) and rs[1]["next"] == days(4))
check("an author's items: late, out, then back", [c["num"] for c in rs[0]["calls"]] == [1, 6, 2], [c["num"] for c in rs[0]["calls"]])
check("the line for the whole effort", AO.line(rs, len(AO.unowned(r0))) == "3 authors: 3 out, 1 back, 1 late (Dana Ruiz). 1 not sent yet. 1 data call has no owner.",
      AO.line(rs, len(AO.unowned(r0))))
check("... and with nobody", AO.line([]) == "No authors yet." and AO.rows(Rec([])) == [])

# ---------------------------------------------------------------- the menu and the page
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
modes.save(show_set_aside=False, hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


# 4.117.0 (M3): Authors is a tab of the Overview, after Meetings, not a menu entry (rewritten at Nicholas's card answer of 2026-12-05).
effort = [k for k, _t in MW.RAIL[0][1]]
check("Authors is a tab of the Overview after Schedule, not in the menu", "authors" not in effort
      and [k for k, _t in MW.TABS["home"]][-4:] == ["schedule", "authors", "datacalls", "notes"], effort)   # 4.170.0 (DH1): Customer Q&A and Data calls are the Overview's
check("... it is not one of the six steps", "authors" not in MW.STEP_KEYS and len(MW.STEP_KEYS) == 7, MW.STEP_KEYS)
check("... it is not set aside, and Data calls still is", "authors" not in MF.hidden(modes.settings()) and "datacalls" in MF.hidden(modes.settings()))
check("... a program never shows it (decision 81)", "authors" in PG.OUT)
w.go("authors"); app.processEvents()
check("with no effort open the entry says what it is for, with one way in", w.stack.currentWidget() is w.noeffort_page
      and w.noeffort_page.say.text() == NE.SAY["authors"] and w.step_btns["home"].isChecked())

w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
check("Kestrel has its matrix", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
M = w.review.M
pg = w.authors_page
w.go("authors"); app.processEvents()
check("the tab opens the page under Overview, with Overview lit", w.stack.currentWidget() is pg and w.page_title.text() == "Overview"
      and w._tab_keys[-3:] == ["schedule", "authors", "notes"] and w.step_btns["home"].isChecked(), (w.page_title.text(), w._tab_keys))
btns = [b.text() for b in pg.empty.findChildren(QPushButton)]
check("with no author: one sentence and one button", pg.empty.isVisibleTo(w) and btns == ["Add people..."] and not pg.bar.isVisibleTo(w)
      and not pg.table.isVisibleTo(w) and not pg.items.isVisibleTo(w), btns)

TA = "1.1 Technical Approach"
SD.set_people(M, TA, "Dana Ruiz", "Lee Okafor"); SD.set_people(M, "1.2 Risk", "Lee Okafor")
pg.refresh(); app.processEvents()
names = [pg.table.item(r, 0).text() for r in range(pg.table.rowCount())]
check("whoever leads or writes a section is an author, with nothing out", sorted(names) == ["Dana Ruiz", "Lee Okafor"] and pg.table.isVisibleTo(w)
      and not pg.empty.isVisibleTo(w) and pg.line.text() == "2 authors: 0 out, 0 back, 0 late.", (names, pg.line.text()))
lee = names.index("Lee Okafor")
check("... the row says the sections, the labels on hover", pg.table.item(lee, 6).text() == "Leads 1, writes in 1"
      and "1.2 Risk" in pg.table.item(lee, 6).toolTip(), pg.table.item(lee, 6).text())
check("the bar: one main button, Send author packets... (4.100.0: was Send data calls...), and Read answers...; Add people... under More (4.319.0: Add a data call... only with the pages set aside showing)",
      [b.text() for b in pg.bar.visible_commands()][:2] == ["Send author packets...", "Read answers..."] and len(pg.bar.visible_commands()) <= 5
      and pg.bar.action("Add people...") is not None and not pg.a_call.isVisible(),
      [b.text() for b in pg.bar.visible_commands()])

# data calls: one late for Dana, one not sent for Lee, one out for Sam (no section), one answered
pg.select("Dana Ruiz")
c1 = pg.add({"question": "Past performance on Osprey", "section": TA, "owner": "Dana Ruiz", "due": days(-2)})
c2 = pg.add({"question": "Staffing numbers", "section": TA, "owner": "Lee Okafor", "due": days(5)})
c3 = pg.add({"question": "Risk register", "section": "1.2 Risk", "owner": "Sam Whitlow", "due": days(3)})
rec = pg.rec()
check("Add a data call... makes a call for its owner", [c["owner"] for c in DC.items(rec)] == ["Dana Ruiz", "Lee Okafor", "Sam Whitlow"] and c1 and c2 and c3)
check("... not sent yet: nobody is late, three wait for you", pg.line.text() == "3 authors: 0 out, 0 back, 0 late. 3 not sent yet.", pg.line.text())
out_dir = os.path.join(tmp, "send1")
pg.select("Dana Ruiz"); pg.select("Dana Ruiz")
sent = pg.send(out_dir)
check("Send data calls... with an author picked writes that author's file only", [o for o, _p in sent] == ["Dana Ruiz"] and os.path.isfile(sent[0][1])
      and DC.get(pg.rec(), c1)["status"] == "Sent" and DC.get(pg.rec(), c2)["status"] == "Draft", sent)
names = [pg.table.item(r, 0).text() for r in range(pg.table.rowCount())]
check("the late author is first, and the line names them", names[0] == "Dana Ruiz" and pg.table.item(0, 3).text() == "1"
      and pg.line.text() == "3 authors: 2 out, 0 back, 1 late (Dana Ruiz). 2 not sent yet.", (names, pg.line.text()))
pg.table.clearSelection(); app.processEvents()
check("with no row picked the items say so", pg.who.text() == "Pick an author to see their items." and pg.items.rowCount() == 0, pg.who.text())
sent = pg.send(os.path.join(tmp, "send2"))
check("... with no row picked, everyone with something open", sorted(o for o, _p in sent) == ["Dana Ruiz", "Lee Okafor", "Sam Whitlow"]
      and all(c["status"] == "Sent" for c in DC.items(pg.rec())), sent)
check("the line: three data calls and two storyboards out (4.101.0: a storyboard that went out is on its lead's row), one late",
      pg.line.text() == "3 authors: 5 out, 0 back, 1 late (Dana Ruiz).", pg.line.text())

pg.select("Dana Ruiz"); app.processEvents()
row = [pg.items.item(0, k).text() for k in range(pg.items.columnCount())]
check("picking a row lists that person's items, the late one first, then the storyboard that is out (4.101.0)",
      pg.who.text() == "Dana Ruiz: 2 items" and row[0] == "Data call DC-1" and row[1] == "Out, late"
      and row[4] == "Past performance on Osprey" and row[2] == saydate.day(days(-2)) and pg.items.item(1, 0).text().startswith("Storyboard SB-")
      and pg.items.item(1, 1).text() == "Out", (pg.who.text(), row))


def pick_call():
    for r_ in range(pg.items.rowCount()):
        if pg.items.item(r_, 0).text().startswith("Data call"):
            pg.items.selectRow(r_)


pick_call()
check("an item opens in the data call's own window; a change is kept", pg.open_item({"due": days(7)}) and DC.get(pg.rec(), c1)["due"] == days(7)
      and pg.line.text() == "3 authors: 5 out, 0 back, 0 late.", pg.line.text())
pick_call(); pg.open_item({"due": days(-2)})

# a returned file: Sam's answer typed into the Your answer box
sam = next(p for o, p in sent if o == "Sam Whitlow")
back = os.path.join(tmp, "sam_back.docx")
import docx
d = docx.Document(sam)
done = False
for t in d.tables:
    for row_ in t.rows:
        if row_.cells[0].text.strip() == "Your answer":
            row_.cells[1].text = "Twelve open risks, three high."; done = True
d.save(back)
got = pg.read([back])
check("Read answers... puts the answer back: Sam has one back", done and got and got["answered"] == 1 and DC.get(pg.rec(), c3)["status"] == "Answered"
      and pg.line.text() == "3 authors: 4 out, 1 back, 1 late (Dana Ruiz).", (got, pg.line.text()))
names = [pg.table.item(r, 0).text() for r in range(pg.table.rowCount())]
check("... the order: late, then out, then the rest", names == ["Dana Ruiz", "Lee Okafor", "Sam Whitlow"], names)
pg.select("Sam Whitlow"); app.processEvents()
check("... and Sam's item reads Back", pg.items.item(0, 1).text() == "Back")
pg.select("Lee Okafor"); app.processEvents()
sent3 = pg.send(os.path.join(tmp, "send3"))
check("sending again asks only for what is still open", [o for o, _p in sent3] == ["Lee Okafor"])
pg.select("Sam Whitlow"); app.processEvents()
check("an author with nothing open: nothing is written and the status line says so", pg.send(os.path.join(tmp, "send4")) == [] and not os.path.isdir(os.path.join(tmp, "send4")))

w.go("library"); app.processEvents()
check("Data calls is still set aside: not a tab of Documents", "datacalls" not in w._tab_keys, w._tab_keys)
w.go("home"); app.processEvents()

w.close()
n = sum(checks)
print(f"QT AUTHORS 4.99.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
