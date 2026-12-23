"""4.319.0 (AU-1; open item 251, Nicholas's card pick of 2026-12-23, "Add people first"), offscreen on the fictional
Kestrel effort: the Authors tab starts with people. Empty, its one button adds people to the effort's own list. Everyone
on that list has a row that says what they lead or write, or No Section Yet; those with no section and nothing owed come
last, and one button goes to Matrix, where the lead is set. Add a data call... shows only with the pages set aside."""
import datetime, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SHRED_CLASSIC"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "data")
import effort as E, workspace as W, office_pdf as OP, setupdoc as SD, datacalls as DC, authorsout as AO
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
from skqt import design as theme, mainwin as MW, guidestudio as GS, modes

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def days(n):
    return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()


# ---------------------------------------------------------------- the rows and the line, no window
class Rec:
    def __init__(self, calls):
        self.data = {"data_calls": calls}


late = {"id": "a", "num": 1, "owner": "Dana Ruiz", "status": "Sent", "due": days(-1), "question": "Osprey"}
rs = AO.rows(Rec([late]), None, people=["Ann Bell", "dana  ruiz", "Lee Okafor"])
check("everyone on the list has one row, however the name is spaced or capitalized; nothing owed comes last, by name",
      [AO.key(r["name"]) for r in rs] == ["dana ruiz", "ann bell", "lee okafor"], [r["name"] for r in rs])
check("the line counts as authors only those with a section or something owed, and says how many more there are",
      AO.line(rs) == "1 author: 1 out, 0 back, 1 late (Dana Ruiz). 2 more have no section yet.", AO.line(rs))
check("... one more", AO.line(rs[:2]).endswith(" 1 more has no section yet."), AO.line(rs[:2]))
check("... and with nobody given a section", AO.line(rs[1:]) == "2 people, none with a section yet."
      and AO.line(rs[1:2]) == "1 person, with no section yet.", (AO.line(rs[1:]), AO.line(rs[1:2])))
check("the Sections cell says No Section Yet, also for someone who only owes a data call",
      [AO.sections_text(r)[0] for r in rs] == ["No Section Yet"] * 3)
check("without the list the rows are as they were (the Overview's line)", [r["name"] for r in AO.rows(Rec([late]))] == ["Dana Ruiz"])

# ---------------------------------------------------------------- the page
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


w.open_effort("Kestrel")
pg = w.authors_page
w.go("authors"); app.processEvents()
btns = [b.text() for b in pg.empty.findChildren(QPushButton)]
check("empty: No authors yet, one line and Add people...; nothing about Setup or data calls", pg.empty.isVisibleTo(w) and btns == ["Add people..."]
      and pg.empty.title.text() == "No authors yet" and pg.empty.line.text() and "Setup" not in pg.empty.body_text
      and "data call" not in pg.empty.body_text, (btns, pg.empty.body_text))
check("closing the window with nothing typed changes nothing", pg.add_people("") == [] and pg.empty.isVisibleTo(w) and w.people() == [])
got = pg.add_people("Dana Ruiz\nLee Okafor, Ann Bell"); app.processEvents()
check("Add people... puts the names on the effort's own list", got == ["Dana Ruiz", "Lee Okafor", "Ann Bell"] and sorted(w.people()) == ["Ann Bell", "Dana Ruiz", "Lee Okafor"], (got, w.people()))
cells = lambda: [(pg.table.item(r, 0).text(), pg.table.item(r, 6).text()) for r in range(pg.table.rowCount())]
check("... each has a row at once, with No Section Yet, before there is a matrix", pg.table.isVisibleTo(w) and not pg.empty.isVisibleTo(w)
      and cells() == [(n, "No Section Yet") for n in ("Ann Bell", "Dana Ruiz", "Lee Okafor")]
      and pg.line.text() == "3 people, none with a section yet.", (cells(), pg.line.text()))
check("... the first name added is picked", [r["name"] for r in pg.picked()] == ["Dana Ruiz"] and pg.who.text() == "Dana Ruiz: no section yet.", pg.who.text())
ov = w.overview_page
w.go("overview"); app.processEvents()
check("the Overview shows no authors line for people with no section and nothing owed", not ov.authors_line.isVisibleTo(w), ov.authors_line.text())

w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
check("Kestrel has its matrix", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
M = w.review.M
SD.set_people(M, "1.1 Technical Approach", "Lee Okafor", "")
w.go("authors"); pg.refresh(); app.processEvents()
check("who leads a section comes first; those with none are last", cells() == [("Lee Okafor", "Leads 1"), ("Ann Bell", "No Section Yet"), ("Dana Ruiz", "No Section Yet")]
      and pg.line.text() == "1 author: 0 out, 0 back, 0 late. 2 more have no section yet.", (cells(), pg.line.text()))
w.go("overview"); app.processEvents()
check("the Overview's line counts only the one with a section", ov.authors_line.text() == "1 author: 0 out, 0 back, 0 late.", ov.authors_line.text())

w.go("authors"); app.processEvents()
pg.select("Lee Okafor"); app.processEvents()
check("someone with a section has no way to Matrix on their row", not pg.b_matrix.isVisibleTo(w))
pg.table.clearSelection(); app.processEvents()
check("with nobody picked it shows, as somebody has no section", pg.b_matrix.isVisibleTo(w))
pg.select("Ann Bell"); app.processEvents()
check("someone with none has it", pg.b_matrix.isVisibleTo(w) and pg.who.text() == "Ann Bell: no section yet.", pg.who.text())
said = []
w.status, was = (lambda t, *a, **k: said.append(t)), w.status
pg.b_matrix.click(); app.processEvents()
w.status = was
mp = w.pages["matrix"]
check("it opens Matrix By section, where the Lead is set, and says how", w.stack.currentWidget() is mp and mp.d.get("layout") == "outline" and mp._lead_col >= 0
      and any("Lead" in t and "Ann Bell" in t for t in said), (said, mp.d.get("layout"), mp._lead_col))
check("the lead set there is Ann's", mp.set_lead("1.2 Risk", "Ann Bell"))
w.go("authors"); app.processEvents()
check("... and Authors shows it", ("Ann Bell", "Leads 1") in cells(), cells())

out = os.path.join(tmp, "send")
pg.table.clearSelection()
check("a person with no section and nothing owed gets no packet", sorted(o for o, _p in pg.send(out)) == ["Ann Bell", "Lee Okafor"])
pg.select("Dana Ruiz"); app.processEvents()
check("... picked alone, nothing is written", pg.send(os.path.join(tmp, "send2")) == [] and not os.path.isdir(os.path.join(tmp, "send2")))

# ---------------------------------------------------------------- data calls: kept where they are, off the tab
check("More holds Add people..., not Add a data call...", pg.bar.action("Add people...").isVisible() and not pg.a_call.isVisible())
cid = pg.add({"question": "Past performance on Osprey", "owner": "Dana Ruiz", "due": days(3)}); app.processEvents()
pg.select("Dana Ruiz"); app.processEvents()
check("a data call in the effort still shows on its owner's row and goes in their packet", pg.items.item(0, 0).text() == "Data call DC-1"
      and [o for o, _p in pg.send(os.path.join(tmp, "send3"))] == ["Dana Ruiz"] and DC.get(pg.rec(), cid)["status"] == "Sent")
modes.save(show_set_aside=True); pg.refresh()
check("with the pages set aside showing, Add a data call... is back under More", pg.a_call.isVisible() and pg.a_call.text() == "Add a data call...")
modes.save(show_set_aside=False); pg.refresh()
check("... and gone again", not pg.a_call.isVisible())
words = " ".join([pg.bar.main.toolTip()] + [b.toolTip() for b in pg.bar.commands] + [str(GS.AUTHORS)])
check("the tab's words and the Guide say neither data call nor in Setup", "data call" not in words.casefold() and "in Setup" not in words, words)

w.close()
n = sum(checks)
print(f"QT AUTHORS PEOPLE 4.319.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
