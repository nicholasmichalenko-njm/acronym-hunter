"""4.261.0 offscreen (open item 209, the parked walk fixes; his card picks of 2026-12-20 14:55, 14:56 and 15:00 MT), on
screen: OP1 the window's search finds meeting notes; OP2 Overview names the Excel changes waiting for the proposal manager;
OP3 Overview and the Calendar card say so while Excel holds the workbook; OP4 a contact captured again in Shred joins the
one on the list; OP5 a captured fact's "by" is the name in Settings; OP8 the due box shows its whole text; SP3 a question
For our team keeps the section the piece is placed in; MP5 the outline tree shows a lead from the parent; MP6 Bring back
offers nothing to take on a row left out of the workbook. Fictional (an Osprey Section L)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, workspace as W, pdfmini
import authorq as AQ, branding as BR, contactcard as CC, custinfo as CI, effortbook as EB, effortrec as RR, meetings as MT
import openpyxl, setupdoc as SD
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, modes
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Osprey"); os.makedirs(EDIR)
LINES = ["L.2 PROPOSAL SUBMISSION",
         "Proposals shall be submitted electronically no later than 2:00 p.m. Eastern Time on December 15, 2026.",
         "Questions shall be sent to the Contracting Officer, Sam Ortiz, at sam.ortiz@osprey.example or by phone at 555-0142.",
         "The Offeror shall describe its Integrated Master Schedule (IMS) approach.",
         "This solicitation is issued by the Department of the Osprey Range, Office of Procurement.",
         "The Government intends to award a single contract."]
PDF = os.path.join(tmp, "Section_L.pdf"); pdfmini.write(PDF, [LINES], size=9)
LIST = os.path.join(EDIR, "Osprey_Effort_List.xlsx")
L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Osprey").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Schedule")
app = QApplication([]); theme.apply(app)
modes.save(my_name="Dana Ruiz", my_zone="MT")
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def settle():
    for _ in range(8):
        app.processEvents(); time.sleep(0.02)


w.open_effort("Osprey")
w.read_page.read([PDF], os.path.join(EDIR, "Osprey_Compliance_Matrix.xlsx"))
wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page)
pg = w.assign_page
M = w.review.M
by = lambda s: next(it for it in M.items if s in it["text"])          # noqa: E731
rec = lambda: RR.Record(w.ws.root)                                       # noqa: E731
from skqt import sharedfacts as SF, shredmenu as SM  # noqa: E402

# ------------------------------------------------------------------ OP5
check("OP5: who captures is the name in Settings, not the Windows login", SF.who() == "Dana Ruiz", SF.who())
SF.set_fact(w, "Department", "Department of the Osprey Range", "captured", {"doc": "Section_L.pdf", "page": "1"})
check("OP5: a captured fact's 'by' is that name", CI.fact(rec(), "Department").get("by") == "Dana Ruiz", CI.fact(rec(), "Department"))

# ------------------------------------------------------------------ SP3 (on Shred's one menu)
w.go("assign"); settle()
ims = by("Integrated Master Schedule")
lab = next(x for x in __import__("outline_ops").labels(M) if x.startswith("1.2"))
SD.place(M, ims["id"], lab)
pg.select(ims["id"]); settle()
SM.pick(pg, "ask"); settle()
SM.ask_take(pg, "team", "Who owns the schedule?")
q = AQ.items(rec())[-1] if AQ.items(rec()) else {}
check("SP3: a question For our team keeps the section we answer the piece in", q.get("section") == lab
      and AQ.about_text(rec(), q).endswith("for " + lab), q)
check("SP3: ... asked by the name in Settings", q.get("author") == "Dana Ruiz", q.get("author"))

# ------------------------------------------------------------------ OP4 (the capture card, in the older focus)
from skqt import shredfocus as SFo  # noqa: E402
SM.off(pg); pg.page_side.setVisible(True); SFo.apply(pg, "shred")
first = CC.save_card(rec(), {"name": "Sam Ortiz", "title": "", "org": "", "phone": [],
                             "email": [{"label": "Main", "value": "sam.ortiz@osprey.example"}], "address": [], "sources": {}})
co = by("Sam Ortiz")
pg.select(co["id"]); settle()
pg.do_capture("contact"); settle()
card = pg.capture_card
check("OP4: the card reads the phone with no area code from the sentence (SP2)", [x["value"] for x in card.values()["phone"]] == ["555-0142"],
      card.values())
got = card.save(); settle()
cs = rec().data.get("contacts", [])
check("OP4: Sam Ortiz captured again joins the one on the list, not a second", got == first and len(cs) == 1, [c.get("name") for c in cs])
check("OP4: ... and gains the phone", rec().contact(first)["phone"] == "555-0142", rec().contact(first))
from types import SimpleNamespace as _NS  # noqa: E402
from skqt import captureview as CV  # noqa: E402
host = _NS(ws=w.ws, toast=lambda *a, **k: None)
got = CV.file_contact(host, {"name": "Sam Ortiz", "phone": "555-0199", "title": "Program Analyst"}, None,
                      {"doc": "Osprey", "loc": "p1", "text": "Sam Ortiz, Program Analyst, 555-0199"})
sam = rec().contact(first)
check("OP4 review: filed again from Assign, Sam Ortiz keeps the phone and title on the list and adds the new phone",
      got == first and [x["value"] for x in CC.values(sam, "phone")] == ["555-0142", "555-0199"] and sam["title"] == "Contracting Officer"
      and len(rec().data.get("contacts", [])) == 1, sam)

# ------------------------------------------------------------------ OP1
mid = MT.add_meeting(rec(), "Kickoff", "2026-12-01", notes="We agreed the thermal margin is ten degrees.")
w.search.setText("thermal margin")
out = w.find_go(); settle()
mp = w.meetings_page
check("OP1: words only meeting notes hold open that meeting on Meetings", out == mid and w.stack.currentWidget() is mp and mp.mid == mid,
      (out, mp.mid))
check("OP1: ... with the words selected in its notes", mp.notes.textCursor().selectedText() == "thermal margin", mp.notes.textCursor().selectedText())
w.search.setText("Integrated Master")
check("OP1: a piece still comes first", w.find_go() == ims["id"])
w.search.setText("nothing like this anywhere")
check("OP1: words nothing holds open nothing", w.find_go() is None)

# ------------------------------------------------------------------ OP2, OP3
from skqt import effortbookview as BV  # noqa: E402
r_ = rec(); r_.set_due("2026-12-15T14:00", "ET"); BR.set_identity(r_, pm="Pat Lee"); r_.save()
BV.tick(w, force=True)
BOOK = EB.book_path(w.effort_path, w.effort_name)
wb = openpyxl.load_workbook(BOOK)
for row in wb["Effort"].iter_rows(min_row=2):
    if row[0].value == "Proposal manager":
        row[1].value = "Lee Park"
wb.properties.lastModifiedBy = "R. Diaz"; wb.save(BOOK); wb.close()
BV.tick(w, force=True)
w.go("overview"); settle()
ov = w.overview_page
check("OP2: Overview names the change typed in Excel that waits for the proposal manager", ov.waiting_line.isVisibleTo(w)
      and "1 change typed in Excel waits for the proposal manager: Proposal manager" == ov.waiting_line.text(), ov.waiting_line.text())
check("OP3: nothing held: no line", not ov.open_line.isVisibleTo(w))
real = EB._replace
EB._replace = lambda a, b: (_ for _ in ()).throw(PermissionError("open in Excel"))
r_ = rec(); r_.data["opportunity"] = "OPP-9"; r_.save()
BV.tick(w, force=True); settle()
check("OP3: while Excel holds the workbook, Overview says so", ov.open_line.isVisibleTo(w) and "open in Excel" in ov.open_line.text(),
      ov.open_line.text())
line = w.effort_book_lines[0] if getattr(w, "effort_book_lines", None) else None
check("OP3: ... and so does the Calendar card's line", line is not None and line.l_open.isVisibleTo(line))
BV.tick(w, force=True); settle()
check("OP3: ... and still does at the next tick", ov.open_line.isVisibleTo(w))
EB._replace = real
BV.tick(w, force=True); settle()
check("OP3: once written, the line goes", not ov.open_line.isVisibleTo(w))

# ------------------------------------------------------------------ OP8
ov.refresh(); settle()
lab_due = ov.banner.due
fm = lab_due.fontMetrics()
lines = lab_due.text().split("\n")
check("OP8: the due box holds the customer's time and yours, on two lines", len(lines) == 2 and lines[1].endswith("your time"), lines)
need = max(fm.horizontalAdvance(x) for x in lines)
check("OP8: the due box shows its whole text: as wide as its longest line, as tall as both",
      not lab_due.wordWrap() and lab_due.width() >= need and lab_due.height() >= 2 * fm.height(),
      (lab_due.width(), need, lab_due.height(), fm.height()))

# ------------------------------------------------------------------ MP5
vol = next(x for x in __import__("outline_ops").labels(M) if x.startswith("Volume"))
SD.set_people(M, vol, "Kim Reyes")
w.go("setups"); settle()
b = w.setups_page.builder
b.fill_tree(); settle()
from PySide6.QtWidgets import QTreeWidgetItemIterator  # noqa: E402
nodes = {}
itr = QTreeWidgetItemIterator(b.btree)
while itr.value():
    n = itr.value(); nodes[n.text(0)] = n; itr += 1
sub = nodes.get(lab)
check("MP5: a section with no lead of its own shows its parent's in the tree", sub is not None and sub.text(5) == "Kim Reyes"
      and vol in sub.toolTip(5), (sub.text(5) if sub else None, list(nodes)[:6]))
SD.set_people(M, lab, "Lee Park")
b.fill_tree(); settle()
itr = QTreeWidgetItemIterator(b.btree)
while itr.value():
    n = itr.value(); nodes[n.text(0)] = n; itr += 1
check("MP5: its own lead wins", nodes[lab].text(5) == "Lee Park" and not nodes[lab].toolTip(5))

# ------------------------------------------------------------------ MP6
from skqt.versionsview import ChangesTable  # noqa: E402
t = ChangesTable([{"i": 0, "kind": "Row left out of the workbook", "what": "row", "section": "L.2", "old": "A row", "new": "", "both": False},
                  {"i": 1, "kind": "Changed", "what": "Section", "section": "L.2", "old": "1.1", "new": "1.2", "both": False}])
cb0, cb1 = t.combos[0], t.combos[1]
check("MP6: a row left out of the workbook offers no Take it: it is kept, and the pick is fixed",
      [cb0.itemText(i) for i in range(cb0.count())] == ["Kept in the effort"] and not cb0.isEnabled() and t.values[0] == "ours",
      [cb0.itemText(i) for i in range(cb0.count())])
check("MP6: a change still offers Take it", cb1.itemText(0) == "Take it" and cb1.isEnabled() and t.values[1] == "theirs")

n = sum(checks)
print(f"WALK FIXES QT 4.261.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
__import__("hangguard").end(0 if n == len(checks) else 1)
