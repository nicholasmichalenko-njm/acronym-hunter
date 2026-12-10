"""4.117.0 offscreen (M3 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT):
Authors is a tab of the Overview, beside Calendar, Tasks and Meetings, not a menu entry. Inside it a switch, Authors |
Questions (the Question log), the side that is on filled. The Overview's at-a-glance carries the whole effort's line,
which opens the tab. Fictional content only."""
import datetime, os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SHRED_CLASSIC"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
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


effort = [k for k, _t in MW.RAIL[0][1]]
check("Authors is not a menu entry", "authors" not in effort and "authors" not in w.step_btns, effort)
check("... it is the Overview's tab after Meetings", [k for k, _t in MW.TABS["home"]][-4:] == ["meetings", "authors", "custqa", "datacalls"])   # 4.170.0 (DH1): Customer Q&A and Data calls are the Overview's
w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
check("Kestrel has its matrix", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
M = w.review.M
pg = w.authors_page
w.go("overview"); app.processEvents()
ov = w.overview_page
check("with no author, the Overview has no authors line", not ov.authors_line.isVisibleTo(w))
SD.set_people(M, "1.1 Technical Approach", "Dana Ruiz", "Lee Okafor"); SD.set_people(M, "1.2 Risk", "Lee Okafor")
w.go("overview"); app.processEvents()
check("the at-a-glance carries the whole effort's line", ov.authors_line.isVisibleTo(w) and ov.authors_line.text() == "2 authors: 0 out, 0 back, 0 late.",
      ov.authors_line.text())
ov.authors_line.click(); app.processEvents()
check("... which opens Authors, a tab of the Overview", w.stack.currentWidget() is pg and w.step_btns["home"].isChecked()
      and "authors" in w._tab_keys and w.page_tabs.tabText(w._tab_keys.index("authors")) == "Authors", w._tab_keys)
check("the switch at its top: Authors | Questions, Authors filled", [b.text() for b in pg.sw.values()] == ["Authors", "Questions"]
      and pg.sw[0].isChecked() and not pg.sw[1].isChecked() and pg.sw_row.isVisibleTo(w) and not pg.tabs.tabBar().isVisibleTo(w))
pg.sw[1].click(); app.processEvents()
check("Questions shows the Question log, filled on that side", pg.tabs.currentWidget() is pg.qlog and pg.sw[1].isChecked() and not pg.sw[0].isChecked())
pg.switch(0); app.processEvents()
check("... and back", pg.tabs.currentIndex() == 0 and pg.sw[0].isChecked())
w.go("authors"); app.processEvents()
check("go('authors') still opens it (Shred's Ask our team, the builder)", w.stack.currentWidget() is pg and w.step_btns["home"].isChecked())
w.close()
print(f"QT AUTHOR TAB 41170 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
