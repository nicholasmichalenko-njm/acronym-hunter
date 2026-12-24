"""RF-1 (4.345.0): a range of tables on Copy Review, offscreen, on Unfiled with made-up Kestrel drafts. The row says Range not
linked and names both targets; there is no single target to choose; Accept sends it to Word as one range; one that has to be
corrected in Word is not accepted, and the page says so; a range fixed since the last draft is compared by the word on Rules."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
import ruleset as RS, unfiled as UF, xrefchanges as XC, xrefreview as XR
from tests.pefix.fixtures_doc import Builder


def make(path, text, live=False):
    b = Builder(); b.p("Introduction", "Heading 1"); b.p("Approach", "Heading 1")
    for k in range(1, 7):
        b.caption(b.p(), "Table", "2", k, f"Kestrel cost, year {k}", bookmark=f"_Ref30000000{k}")
    b.p(text)
    b.p("The totals are in Tables 2-1 through 2-9 for the review.")
    x = b.p("The rest is in Tables ")
    b.field(x, "REF _Ref300000001 \\h", "2-1"); x.add_run(" to "); b.field(x, "REF _Ref300000006 \\h", "2-6"); x.add_run(".")
    b.doc.save(path)
    return path


draft = make(os.path.join(tmp, "Kestrel Volume II draft 3.docx"), "The plan is in Tables 2-1 to 2-6 of this volume.")
old = make(os.path.join(tmp, "Kestrel Volume II draft 2.docx"), "The plan is in one table.")
from skqt import mainwin as MW
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.work_on(UF.NAME); w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
pg.add_files([draft], run=True)
pg.f_group.setCurrentText(XR.GROUP); app.processEvents()
states = [pg.t.item(r, 1).text() for r in range(pg.t.rowCount())]
check("the Found column says what is wrong", {"Range not linked", "Range", "Range wording"} <= set(states), states)


def select(state):
    r = next(r for r in range(pg.t.rowCount()) if pg.t.item(r, 1).text() == state)
    pg.t.clearSelection(); pg.t.selectRow(r); app.processEvents()
    return pg.selected()[0]


f = select("Range not linked")
said = pg.detail.toPlainText()
check("the selected one names both targets and says it as Rules writes it", "year 1" in said and "year 6" in said and "Tables 2-1 through 2-6" in said, said)
check("there is no one target to choose", not pg.b_sheet.isEnabled() and pg.b_acc.isEnabled() and pg.choose_target([f]) is None)
pg.mark("Accepted"); app.processEvents()
check("Accept", pg.status.get(f["key"]) == "Accepted")
asked = []
QInputDialog.getItem = staticmethod(lambda *a, **k: (asked.append(a), ("", False))[1])
said = []
w.status = lambda t, *a, **k: said.append(t)
g = select("Range")
pg.mark("Accepted"); app.processEvents()
check("one to correct in Word is not accepted, and the page says so", g["key"] not in pg.status and not asked and said and "in Word" in said[-1], (said, asked))
pg.mark("Skipped", [g])
check("... it can be skipped", pg.status.get(g["key"]) == "Skipped")
pg.make_copy(os.path.join(tmp, "Kestrel Volume II draft 3 - edited.docx"))
data = json.load(open(os.path.join(pg.fixes_folder(), XR.FILE), encoding="utf-8"))
rows = data["drafts"][os.path.basename(draft)]["fixes"]
check("Word gets the range once, each number with its target", [r["do"] for r in rows] == ["range"]
      and [p["target"]["bookmark"] for p in rows[0]["parts"] if "target" in p] == ["_Ref300000001", "_Ref300000006"], rows)

# the earlier draft is judged by the same word
XC.earlier = lambda ws, path: {"path": old, "label": "Draft 2", "doc": "Volume II", "filed": ""}
pg.run(); app.processEvents()
of = {f["rule"]: pg.cmp["of"].get(f["key"]) for f in pg.found if f.get("xref")}
check("compared with the last draft: the worded one is still there", pg.cmp and of.get("xref_range_word") == XC.STILL, of)
RS.set_value(cfg, "xref_range_word", "to")
pg.run(); app.processEvents()
fixed = [f["rule"] for f in pg.cmp["groups"][XC.FIXED]]
check("with to on Rules it is fine in both, not fixed since", "xref_range_word" not in fixed and not any(f["rule"] == "xref_range_word" for f in pg.found), fixed)

# 4.349.0: a joining word of his own, typed on the Rules row
w.go("rules"); app.processEvents()
v = w.rules_page.view; v.set_scope("standards"); v.select("xref_range_word"); app.processEvents()
check("the row offers the three words and a box for his own", [b.text() for b in v.opt_buttons] == ["through", "to", "En dash"] and v.p_value.isVisibleTo(w) and v.p_value.lineEdit().placeholderText() == "Or your own word or mark",
      [b.text() for b in v.opt_buttons])
v.p_value.setCurrentText("up to"); v.b_set.click(); app.processEvents(); v.select("xref_range_word"); app.processEvents()
check("his own is kept, and is one of the choices", RS.get(cfg, "xref_range_word")["value"] == "up to" and [b.text() for b in v.opt_buttons if b.isChecked()] == ["up to"], RS.get(cfg, "xref_range_word")["value"])
v.p_value.setCurrentText("and"); v.b_set.click(); app.processEvents()
check("a word that makes a list is not used", RS.get(cfg, "xref_range_word")["value"] == "up to")
w.close(); app.processEvents()
print(f"QT XREF RANGE {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
