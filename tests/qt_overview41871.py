"""4.187.1 (claude/stationkeeper-overview-direction.md, "Walk 1", OV2): only the proposal manager sets the due date and
moves the stage (anyone when none is named), from every place in the app that does it: Overview's due date, Effort
Settings, Customer information, Shred's captures and a new version's due date; Move stage, with or without a gate.
Fictional data only (the Kestrel set)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
import app_gui as A
import branding as BR, effort as E, effortrec as RR, workspace as W
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
OPENED = []
QDialog.exec = lambda self: (OPENED.append(self.windowTitle()), QDialog.Rejected)[1]
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as theme, modes, sharedfacts as SF, captureview as CV
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel")
app = QApplication([]); theme.apply(app)
modes.save(my_name="")
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
rec = lambda: RR.Record(w.ws.root)
said = []
_status = w.status
w.status = lambda t, *a, **k: (said.append(t), _status(t, *a, **k))[1]
w.go("home"); app.processEvents()
hp = w.home_page
ov = w.stack.currentWidget()
brand = hp.banner

# no proposal manager named: anyone sets the due date and moves the stage
check("with no proposal manager named, anyone sets the due date", brand.save_details({"due": "2027-01-22T14:00"}) is not False
      and rec().data.get("due", "").startswith("2027-01-22"), rec().data.get("due"))
nxt = rec().stages[1]["id"]
check("... and moves the stage", hp.move_stage(nxt) and rec().data["stage"] == nxt, rec().data["stage"])

# a proposal manager named; this PC is an author
BR.set_identity(rec(), pm="Pat Lane"); r = rec(); r.set_role("Dana Ruiz", "Author")
modes.save(my_name="Dana Ruiz"); hp.refresh(); app.processEvents()
said.clear()
check("an author cannot set the due date from Overview", brand.save_details({"due": "2027-02-05T14:00"}) is False
      and rec().data.get("due", "").startswith("2027-01-22"), rec().data.get("due"))
check("... and is told who can", said and said[-1].startswith("Only the proposal manager sets the due date") and "Pat Lane" in said[-1], said)
OPENED.clear()
check("... the due date dialog does not open", brand.due_dialog() is False and not OPENED, OPENED)
said.clear()
out = SF.set_fact(w, "Proposal due", "Feb 5, 2027 2:00 PM ET", replace=True)
check("... nor from Customer information or Effort Settings", out in SF.MESSAGES and rec().data.get("due", "").startswith("2027-01-22")
      and said and "Pat Lane" in said[-1], (out, rec().data.get("due"), said))
said.clear()
CV.file_rules(w, [], ("2027-02-05T14:00", "ET"), {"doc": "Kestrel RFP"})
check("... nor from a due date captured in Shred", rec().data.get("due", "").startswith("2027-01-22") and said, (rec().data.get("due"), said))
said.clear()
CV.file_key_date(w, {"kind": "Proposal due", "date": "2027-02-05", "start": "14:00", "zone": "ET"}, {"doc": "Kestrel RFP"}) \
    if hasattr(CV, "file_key_date") else None
check("... nor from a key date marked Proposal due in Shred", rec().data.get("due", "").startswith("2027-01-22"), rec().data.get("due"))
said.clear()
brand.save_details({"pm": "Dana Ruiz"})
check("... nor name themselves proposal manager in Edit details", BR.proposal_manager(rec(), BR.identity(rec())) == "Pat Lane"
      and said and said[0].startswith("Only the proposal manager names"), (BR.proposal_manager(rec(), BR.identity(rec())), said))
stage = rec().data["stage"]
said.clear()
check("an author cannot move the stage, gate or none", hp.move_stage(rec().stages[2]["id"]) is None and rec().data["stage"] == stage
      and said and said[-1].startswith("Only the proposal manager changes stages"), (rec().data["stage"], said))
dlg = hp.move_dialog(run=False)
check("... Move stage shows what is not done, with no move button and why", dlg is not None
      and not dlg.api["action"].isVisibleTo(dlg) and "Only the proposal manager" in dlg.api["gate"].text(), dlg and dlg.api["gate"].text())

# the proposal manager on this PC
modes.save(my_name="Pat Lane"); hp.refresh(); app.processEvents()
check("the proposal manager sets the due date", brand.save_details({"due": "2027-01-29T14:00"}) is not False
      and rec().data.get("due", "").startswith("2027-01-29"), rec().data.get("due"))
check("... and moves the stage", hp.move_stage(rec().stages[2]["id"]) and rec().data["stage"] == rec().stages[2]["id"])
check("... and Move stage opens", hp.move_dialog(run=False) is not None)
modes.save(my_name="")

w.go("custqa"); app.processEvents()
labels = [w.page_tabs.tabText(i) for i in range(w.page_tabs.count())]
check("the tab reads Customer Q&A, not Customer QA (the & is shown)", "Customer Q&&A" in labels, labels)

w.close(); app.processEvents()
print(f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
