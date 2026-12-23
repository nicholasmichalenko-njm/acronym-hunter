"""4.326.0 (OS-1; his card 2026-12-23 12:13 MT, "A. Fewer tabs, customer up front"), offscreen: the Overview's tabs, none
named for the page; Schedule holds Calendar, Tasks and Meetings and opens on the one last used; the customer card at the
top right, always open; the banner no longer says the customer. Fictional content (Kestrel)."""
import datetime, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import custinfo as CI, effort as E, effortrec as R, workspace as W
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, mainwin as MW, modes

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- the card's rows, with no window
root = os.path.join(tmp, "rules"); os.makedirs(root)
rec = R.Record(root)
check("nothing known: no rows", CI.card(rec) == {"name": "", "rows": []}, CI.card(rec))
CI.add_contact(rec, "Sam Ortiz", role="Contract Specialist", email="sam.ortiz@noia.example")
check("nobody is named for questions: the person shows by their own role", CI.card(rec)["rows"] == [("Contract Specialist", "Sam Ortiz\nsam.ortiz@noia.example")], CI.card(rec))
CI.add_contact(rec, "Lee Park", role="Technical POC / COR", email="lee@noia.example")
CI.add_contact(rec, "Jordan Reyes", role="Contracting Officer", phone="555-0142")
check("... the contracting officer before the specialist, a phone where there is no e-mail", CI.card(rec)["rows"] == [("Contracting Officer", "Jordan Reyes\n555-0142")], CI.card(rec))
CI.add_contact(rec, "Kim Doe", role="questions go to", email="kim@noia.example")
check("the person questions go to comes first", CI.card(rec)["rows"] == [("Questions go to", "Kim Doe\nkim@noia.example")], CI.card(rec))
CI.set_fact(rec, "Solicitation type", "RFP"); CI.set_fact(rec, "Contract type", "Firm fixed price"); CI.set_fact(rec, "Submit to", "NOIA proposal portal")
check("a type with no number, and the rest in order", [a for a, _b in CI.card(rec)["rows"]] == ["Solicitation", "Contract type", "Questions go to", "Submit to"]
      and CI.card(rec)["rows"][0][1] == "RFP", CI.card(rec))

# ---- the window
app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()


def go(step):
    w.go(step)
    for _ in range(3):
        app.processEvents()


go("overview")
op, bar = w.overview_page, w.schedule_bar
names = [w.page_tabs.tabText(i).replace("&&", "&") for i in range(w.page_tabs.count())]
check("the tabs: none is named Overview", names[:5] == ["Where Things Stand", "Customer", "Customer Q&A", "Schedule", "Authors"], names)
check("the page is still Overview", w.page_title.text() == "Overview", w.page_title.text())
check("no switch above the first tab", not bar.isVisibleTo(w))
check("Schedule opens on the calendar the first time", (go("schedule"), w.stack.currentWidget())[1] is w.calendar_page and bar.isVisibleTo(w) and bar.btns["calendar"].isChecked())
check("... on the Schedule tab, under Overview", w._tab_keys[w.page_tabs.currentIndex()] == "schedule" and w.page_title.text() == "Overview" and w.step_btns["home"].isChecked(),
      (w._tab_keys, w.page_title.text()))
bar.btns["meetings"].click(); app.processEvents()
check("the switch changes the view", w.stack.currentWidget() is w.meetings_page and bar.btns["meetings"].isChecked() and not bar.btns["calendar"].isChecked())
go("authors")
check("another tab hides the switch", not bar.isVisibleTo(w))
w.page_tabs.setCurrentIndex(w._tab_keys.index("schedule")); app.processEvents()
check("the tab opens on the view last used", w.stack.currentWidget() is w.meetings_page)
go("tasks")
check("a link opens straight on its own view", w.stack.currentWidget() is w.tasks_page and bar.btns["tasks"].isChecked())
real = w.blocked
w.blocked = lambda k: {"kind": "role", "roles": ["Proposal Manager"], "source": ""} if k == "tasks" else real(k)
check("a view another role keeps: Schedule opens the calendar", bar.last() == "calendar")
w.blocked = real

# ---- the customer card
go("overview")
check("nothing known yet: it says so, with the way in", op.cust.isVisibleTo(op) and "not set yet" in op.cust.name.text() and op.cust.open_btn.isVisibleTo(op) and op.cust.none.isVisibleTo(op))
from skqt import sharedfacts as SF
LONG = "National Orbital Imaging Agency <Range & Launch Directorate>, Office of Contracting for Very Long Names Indeed"
SF.set_fact(w, "Customer", LONG, replace=True); SF.set_fact(w, "Solicitation number", "NOIA-26-R-0099", replace=True)
rec = R.Record(w.ws.root)
CI.set_fact(rec, "Solicitation type", "RFP"); CI.add_contact(rec, "Jordan Reyes", role="Questions go to", email="jordan.reyes@noia.example")
go("overview")
text = "\n".join(x.text() for x in op.cust.findChildren(QLabel) if x.isVisibleTo(op))
check("the card: name as written, solicitation and type, who questions go to", LONG in text and "NOIA-26-R-0099, RFP" in text and "Jordan Reyes\njordan.reyes@noia.example" in text
      and not op.cust.none.isVisibleTo(op), text)
check("a fact that is empty is not listed", "Submit to" not in text and "Contract type" not in text)
at = lambda x: x.mapTo(op, QPoint(0, 0))
check("it is at the top right, Next Dates under it", at(op.cust).x() > at(op.stand).x() and at(op.cust).y() <= at(op.stand).y() < at(op.cal).y() and op.cal.title.text() == "Next dates"
      and at(op.cal).x() == at(op.cust).x(), (at(op.cust), at(op.stand), at(op.cal)))
spots = [a for a, _b in op.banner.spots]
check("the banner no longer says the customer or the solicitation", "CLIENT" not in spots and "CUSTOMER" not in spots and "SOLICITATION" not in spots
      and not op.banner.sub.isVisibleTo(op) and "PROPOSAL MANAGER" in spots, spots)
check("the board has no heading of its own; its switch and links stay", getattr(op.stand, "title", None) is None and op.stand.tabs["jobs"].isVisibleTo(op) and op.stand.settings_link.isVisibleTo(op))
op.cust.open_btn.click(); app.processEvents()
check("Open the Profile opens the Customer tab", w.stack.currentWidget() is w.custinfo_page and w._tab_keys[w.page_tabs.currentIndex()] == "custinfo")
print(f"QT OVERVIEWTABS 43260 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
