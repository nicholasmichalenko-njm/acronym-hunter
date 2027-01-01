"""4.382.0 (NC-1, open item 313), offscreen: People's names on the Copy Review page. Each place says why; This Is Right keeps the name for this
effort and takes its places off; where the lists write a name more than one way Accept asks which, and the pick is kept with the effort; a name kept
in Word comes in at Review; the Style Sheet shows the names and takes one out. Every person is made up (Kestrel)."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("qt_names43820")
import app_gui as A
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import authorlist as AL, docxw, effort as E, effortrec as R, techsheet as TS
from skqt import design as theme
from skqt import mainwin as MW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
home = os.path.join(tmp, "Kestrel"); os.makedirs(home)
LIST = os.path.join(home, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
al = AL.load(cfg); al.add("Robert Tanner"); al.add("Joan Whitlock"); al.save()
d = docxw.Doc(); d.heading("2.1 Kestrel Operations", 2)
for p in ("Joan Whitlok runs the ground station for the whole crew.", "The lead is Bob Tanner, and he reports every week to the customer.",
          "Robert Tanner signs each plan before the crew begins the work.", "Later in the year Joan Whitlok hands over the night shift to others."):
    d.para(p)
draft = os.path.join(home, "Kestrel Volume II.docx"); d.save(draft)

app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.open_effort("Kestrel")
rec = R.Record(w.ws.root); rec.data.setdefault("team", []).append({"name": "Bob Tanner", "role": "Lead"}); rec.save()
w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
pg.add_files([draft]); app.processEvents()
names = lambda: [f for f in pg.found if f["rule"] == "names"]                                                         # noqa: E731


def pick(f):
    for r in range(pg.t.rowCount()):
        if pg.t.item(r, 0).data(Qt.UserRole) == f["key"]:
            pg.t.selectRow(r); app.processEvents()
            return f


pg.run(draft, "full")
check("the misspelled name twice, and the name the lists write two ways", [f["hit"] for f in names()] == ["Joan Whitlok", "Bob Tanner", "Robert Tanner", "Joan Whitlok"], [f["hit"] for f in names()])
pick(names()[0])
check("the place says why, and offers This Is Right", "Joan Whitlock is on the Author List." in pg.detail.toPlainText() and pg.b_sheet.text() == "This Is Right" and pg.b_sheet.isEnabled(), pg.detail.toPlainText())
two = names()[1]; pick(two)
check("... each form and where it is from", "Robert Tanner (the Author List)" in pg.detail.toPlainText() and "Bob Tanner (the Response Team)" in pg.detail.toPlainText(), pg.detail.toPlainText())
asked = []
QInputDialog.getItem = staticmethod(lambda _p, title, said, items, *a, **k: (asked.append((title, said, list(items))), (items[0], False))[1])
pg.mark("Accepted")
check("Accept asks which; Cancel answers nothing", asked and sorted(asked[0][2]) == ["Bob Tanner", "Robert Tanner"] and not pg.status.get(two["key"]), asked)
pg.mark("Accepted", names())
check("accepting several never picks for him", not pg.status.get(two["key"]) and pg.status.get(names()[0]["key"]) == "Accepted", pg.status)
QInputDialog.getItem = staticmethod(lambda _p, _t, _s, items, *a, **k: ("Robert Tanner", True))
pick(two); pg.mark("Accepted")
check("the one picked is the fix", next(f for f in names() if f["key"] == two["key"])["fix"] == "Robert Tanner" and pg.status[two["key"]] == "Accepted")
same = next(f for f in names() if f["hit"] == "Robert Tanner")
asked.clear()
QInputDialog.getItem = staticmethod(lambda _p, _t, _s, items, *a, **k: (asked.append(1), ("Robert Tanner", True))[1])
pg.t.clearSelection()
for r in range(pg.t.rowCount()):
    if pg.t.item(r, 0).data(Qt.UserRole) in (two["key"], same["key"]):
        pg.t.selectionModel().select(pg.t.model().index(r, 0), pg.t.selectionModel().SelectionFlag.Select | pg.t.selectionModel().SelectionFlag.Rows)
pg.mark("Accepted")
check("two places of one person are asked once; one already written that way is left as it is", asked == [1] and pg.status[two["key"]] == "Accepted" and pg.status[same["key"]] == "Skipped", (asked, pg.status))
out = pg.make_copy(os.path.join(tmp, "copy.docx"))
with zipfile.ZipFile(out) as z:
    x = z.read("word/document.xml").decode("utf-8")
check("... and goes in the edited copy", ">Bob Tanner<" in x and "<w:ins " in x and x.count(">Joan Whitlock<") == 2, x[-800:])
pg.run(draft, "full")
again = next(f for f in names() if f["hit"] == "Bob Tanner")
check("the pick is kept with the effort", again["fix"] == "Robert Tanner" and pg.status.get(again["key"]) == "Accepted", (again["fix"], pg.status.get(again["key"])))
pick(names()[0]); pg.to_sheet()
check("This Is Right takes off every place, for this effort", [f["hit"] for f in names()] == ["Bob Tanner"] and TS.sheet(w.ws)["names_right"] == [{"name": "Joan Whitlok", "from": "Added"}], [f["hit"] for f in names()])
pg.run(draft, "full")
check("... and it stays off", "Joan Whitlok" not in [f["hit"] for f in names()])
folder = os.path.join(home, "Stationkeeper Data"); os.makedirs(folder, exist_ok=True)
with open(os.path.join(folder, TS.NAMES_FILE), "w", encoding="utf-8") as fh:
    json.dump({"format": 1, "added": [{"name": "Bob Tanner", "document": "Kestrel Volume II.docx", "at": "2027-01-01T10:00:00"}]}, fh)
pg.run(draft, "full")
check("a name kept as right in Word is taken in at Review", "Bob Tanner" not in [f["hit"] for f in names()], [f["hit"] for f in names()])
ss = w.stylesheet_page; ss.refresh(); app.processEvents()
shown = {ss.proper.item(r, 0).text(): ss.proper.item(r, 1).text() for r in range(ss.proper.rowCount())}
check("the Style Sheet lists them and says where from", shown.get("Joan Whitlok") == "Name kept as right" and shown.get("Bob Tanner") == "Name, Added from Macro", shown)
r = next(r for r in range(ss.proper.rowCount()) if ss.proper.item(r, 0).text() == "Joan Whitlok")
ss.proper.selectRow(r); ss.remove_proper()
check("Remove takes one out", [x["name"] for x in TS.sheet(w.ws)["names_right"]] == ["Bob Tanner"])
p = ss.export_sheet(os.path.join(tmp, "sheet.docx"))
with zipfile.ZipFile(p) as z:
    check("the exported style sheet has them", "Bob Tanner" in z.read("word/document.xml").decode("utf-8"))
print(f"{sum(checks)}/{len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
