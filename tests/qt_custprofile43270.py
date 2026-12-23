"""4.327.0 (OS-2; his card 2026-12-23 12:13 MT, "A. Fewer tabs, customer up front"), offscreen: the Customer tab is a
profile. Who they are at the top, people, the buy, dates and delivery, what they stress; a value is changed by clicking
it; a tag names what uses a fact; empty facts are one line that opens. The readable copy has every filled fact.
Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import contactcard as CC, custfocus as F, custinfo as CI, effort as E, effortrec as R, readable as RD, workspace as W
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFocusEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, mainwin as MW, modes

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# ---- the profile, with no window
root = os.path.join(tmp, "rules"); os.makedirs(root)
rec = R.Record(root)
placed = list(CI.HEAD) + [x for _t, labels in CI.SECTIONS for x in labels]
check("every fact has one place on the profile", sorted(placed) == sorted(CI.LABELS), set(placed) ^ set(CI.LABELS))
check("a tag is only on a fact there is", set(CI.USES) <= set(CI.LABELS))
p = CI.profile(rec)
check("nothing known: no head, no section, every fact missing", not p["head"] and not p["sections"] and len(p["missing"]) == len(CI.LABELS) and p["about"] == "")
CI.set_fact(rec, "Issue date", "Dec 1, 2026"); check("an issue date with no type", CI.profile(rec)["about"] == "issued Dec 1, 2026")
CI.set_fact(rec, "Solicitation type", "RFP"); check("... and with one", CI.profile(rec)["about"] == "RFP, issued Dec 1, 2026")
rec.data.setdefault("identity", {})["fields"] = [{"label": "naics", "value": "336414"}, {"label": "Team room", "value": "B-12"}, {"label": "Customer", "value": "Older spot"}]
det = RD.more(rec, None, info={"client": "NOIA", "solicitation": "NOIA-26-R-0099"})["Effort details.csv"][1]
check("the readable copy: every filled fact once, the effort's own spots kept", [r for r in det if r[0].casefold() == "naics"] == [["NAICS", "336414"]]
      and ["Team room", "B-12"] in det and ["Solicitation type", "RFP"] in det and ["Issue date", "Dec 1, 2026"] in det
      and ["Customer", "NOIA"] in det and ["Customer", "Older spot"] in det, det)
cid = CI.add_contact(rec, "Jordan Reyes", role="Contracting Officer, questions go to", email="jordan@noia.example", phone="555-0142")
CI.add_contact(rec, "Kim Doe", role="Contract Specialist")
c = rec.contact(cid); c["multi"]["email"].append({"label": "Other", "value": "second@noia.example", "source": None})
c["field_sources"]["title"] = [{"doc": "RFP", "page": 1}]; c["title"] = "CO"
check("one person can hold two roles", CI.questions_to(rec)["name"] == "Jordan Reyes" and CI.card(rec)["rows"][-1][0] == "Questions go to")
vals = dict(name="Jordan Reyes", role="Contracting Officer", title="", org="NOIA", email="j.reyes@noia.example", phone="")
check("a contact changed: what is given is the value, an empty one is cleared", CI.change_contact(rec, cid, **vals) and
      {k: CI.contacts(rec)[0][k] for k in vals} == vals, CI.contacts(rec)[0])
check("... a second e-mail stays, and a cleared title no longer names its document", [v["value"] for v in CC.values(rec.contact(cid), "email")] == ["j.reyes@noia.example", "second@noia.example"]
      and "title" not in rec.contact(cid)["field_sources"])
check("... the same again is no change; a name is needed", not CI.change_contact(rec, cid, **vals) and not CI.change_contact(rec, cid, **dict(vals, name=" "))
      and CI.contacts(R.Record(root))[0]["email"] == "j.reyes@noia.example")

# ---- the window
app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
paths = {}
for name in ("Kestrel", "Osprey"):
    eff = os.path.join(tmp, name); os.makedirs(eff)
    paths[name] = os.path.join(eff, f"{name}_Effort_List.xlsx"); L = E.EffortList(paths[name], name); L.pending = True; L.save()
    E.Registry(os.path.join(cfg, "efforts.json")).put(name, path=paths[name])
    W.Workspace(W.data_dir_for(paths[name]), name)
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()


def go(step):
    w.go(step)
    for _ in range(3):
        app.processEvents()


def record():
    return R.Record(w.ws.root)


go("custinfo"); cp = w.custinfo_page
seen = lambda page: [x.text() for x in page.findChildren(QLabel) if x.isVisibleTo(page)]
check("nothing filled in: the facts are open, with where each is found", cp.missing_card.isVisibleTo(cp) and "Customer not set yet" in seen(cp))
row = cp.rows["Customer"]
QTest.mouseClick(row.value, Qt.LeftButton); app.processEvents()
check("a click on a value opens a box in its place", row.editing() and row.box.isVisibleTo(cp) and not row.value.isVisibleTo(cp))
QTest.keyClicks(row.box, "National Orbital Imaging Agency"); QTest.keyClick(row.box, Qt.Key_Escape); app.processEvents()
check("Esc leaves it as it was", not row.editing() and CI.fact(record(), "Customer", E.EffortList(paths["Kestrel"]).load())["value"] == "")
QTest.mouseClick(row.value, Qt.LeftButton); QTest.keyClicks(row.box, "National Orbital Imaging Agency"); QTest.keyClick(row.box, Qt.Key_Return); app.processEvents()
check("Enter keeps it: the effort's one value, at the top of the profile", E.EffortList(paths["Kestrel"]).load().client == "National Orbital Imaging Agency"
      and cp.shown("Customer") == "National Orbital Imaging Agency" and cp.rows["Customer"].big)
check("... the facts not filled in fold to one line", not cp.missing_card.isVisibleTo(cp) and cp.more.text() == "20 facts not filled in. Show them and where to look", cp.more.text())
for lab, val in (("Department", "Department of the Kestrel Range"), ("Buying office", "NOIA Contracting, Bldg 4"), ("Solicitation number", "NOIA-26-R-0099"), ("Contract type", "Firm fixed price"),
                 ("Solicitation type", "RFP"), ("Issue date", "Dec 1, 2026"), ("Questions due", "Jan 8, 2027 4:00 PM ET"), ("Paying office", "NOIA Finance")):
    cp.set_value(lab, val)
app.processEvents()
check("the head: who they are, who buys, the number, the type and its date", cp.rows["Buying office"].value.text() == "Bought by NOIA Contracting, Bldg 4" and cp.number.text() == "NOIA-26-R-0099"
      and cp.about.text() == "RFP, issued Dec 1, 2026")
check("the sections, in order", [t for t in seen(cp) if t in ("People", "What they stress", "The buy", "Dates and delivery", "Their other offices")] and
      [cp.sections_v.itemAt(i).widget().title.text() for i in range(cp.sections_v.count())] == ["The buy", "Dates and delivery", "Their other offices"])
check("a tag names what uses a fact; no tag where nothing does", cp.rows["Solicitation number"].tag.text() == "Word headers and covers" and cp.rows["Questions due"].tag.isVisibleTo(cp)
      and not cp.rows["Solicitation type"].tag.isVisibleTo(cp))
CI.set_fact(record(), "Place of performance", "Kestrel Range", "captured", source={"doc": "Kestrel RFP", "page": 9}); go("custinfo")
check("under a captured value, where it came from", cp.rows["Place of performance"].src.text() == "Kestrel RFP, page 9")
check("under a typed one, who and a day as people read it", cp.rows["Contract type"].src.text().startswith("typed by") and "-" not in cp.rows["Contract type"].src.text().split(",")[-1], cp.rows["Contract type"].src.text())
cp.rows["Contract type"].type_in(""); app.processEvents()
check("cleared: it goes back with the ones not filled in", CI.fact(record(), "Contract type")["value"] == "" and cp.shown("Contract type") == "" and not cp.rows["Contract type"].isVisibleTo(cp))
QTest.mouseClick(cp.more, Qt.LeftButton); app.processEvents()
check("the line opens them, and closes them", cp.missing_card.isVisibleTo(cp) and cp.more.text().endswith("Hide them"))
r2 = cp.rows["NAICS"]; r2.edit(); r2.box.setText("3364")
CI.set_fact(record(), "Set-aside", "None"); cp.refresh(); app.processEvents()
check("what changed elsewhere does not take the box away while he types", cp.rows["NAICS"] is r2 and r2.editing() and r2.box.text() == "3364")
r2.box.setText("336414"); QTest.keyClick(r2.box, Qt.Key_Return); app.processEvents()
check("... both are there once he is done", cp.shown("NAICS") == "336414" and cp.shown("Set-aside") == "None")
r3 = cp.rows["Submit to"]; r3.edit(); r3.box.setText("NOIA por")
QApplication.sendEvent(r3.box, QFocusEvent(QEvent.FocusOut, Qt.ActiveWindowFocusReason)); app.processEvents()
check("going to another window to look something up keeps the box and what is typed, and saves nothing yet", r3.editing() and r3.box.text() == "NOIA por"
      and CI.fact(record(), "Submit to")["value"] == "")
CI.set_fact(record(), "Paying office", "", replace=True); cp.refresh()
QTest.keyClick(r3.box, Qt.Key_Escape); app.processEvents()
check("Esc after a change elsewhere: the page catches up", cp.shown("Paying office") == "" and cp.shown("Submit to") == "" and "Their other offices" not in seen(cp))
cp.rows["Proposal due"].type_in("soon"); app.processEvents()
check("a due date with no date in it is not kept", record().data.get("due", "") == "" and cp.shown("Proposal due") == "")
rec = record(); rec.data.setdefault("identity", {})["pm"] = "Someone Else"; rec.save()
cp.rows["Proposal due"].type_in("Jan 26, 2027 2:00 PM ET"); app.processEvents()
check("only the proposal manager sets Proposal due", record().data.get("due", "") == "" and cp.shown("Proposal due") == "")
cid = cp.add_contact({"role": "Contracting Officer", "name": "Jordan Reyes", "title": "", "org": "NOIA", "email": "jordan.reyes@noia.example", "phone": "555-0142"}); app.processEvents()
check("a person shows with role, name and how to reach them", {"Contracting Officer", "Jordan Reyes", "jordan.reyes@noia.example   555-0142"} <= set(seen(cp.people_card)), seen(cp.people_card))
cp.change_contact(cid, {"role": "Questions go to", "name": "Jordan Reyes", "title": "", "org": "NOIA", "email": "", "phone": "555-0142"}); app.processEvents()
check("... and is changed by clicking the name", "Questions go to" in seen(cp.people_card) and "555-0142" in seen(cp.people_card))
check("what they stress: nothing marked yet says how", any("Hot button" in t for t in seen(cp.stress_card)))
F.add_hot(record(), "Schedule realism", source={"doc": "Kestrel RFP", "loc": "Section M"}); go("custinfo")
check("... a hot button marked in Shred shows with where it is", {"Schedule realism", "Kestrel RFP, Section M"} <= set(seen(cp.stress_card)), seen(cp.stress_card))
CI.set_fact(record(), "Program office or end user", "<b>Range & Ops</b>"); go("custinfo")
check("words from a document are shown as written", cp.rows["Program office or end user"].value.textFormat() == Qt.PlainText and cp.shown("Program office or end user") == "<b>Range & Ops</b>")
cp.rows["Submit to"].edit(); cp.rows["Submit to"].box.setText("Kestrel portal"); held = cp.rows["Submit to"]
w.open_effort("Osprey"); go("custinfo")
check("another effort shows its own profile, and nothing typed for the first lands in it", cp.shown("Customer") == "" and cp.number.text() == "" and not cp.people
      and CI.fact(record(), "Submit to")["value"] == "")
w.close_effort(); go("custinfo")
check("with no effort open: one way in", cp.none.isVisibleTo(w) and not cp.body.isVisibleTo(w))
w.close()
print(f"QT CUSTPROFILE 43270 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
