"""4.298.0 (BD-A, open item 235): Copy Review remembers, offscreen: Accepted and Skipped are there after the app closes; a
new draft with a paragraph added above keeps both; what was written to an edited copy and is still in the new draft comes
back To decide; a skip kept the old way (by place) is carried over; the line under the filters says where a draft stands
before Review and what is new since the last draft after it; another effort's list never shows; the count of controls is
as it was. Fictional content."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
import docxw, techeditdocx as TD, unfiled as UF, workrecord as WR, xrefreview as XR
from skqt import mainwin as MW
from tests import xreffix as XF


def draft(n, *paras):
    d = docxw.Doc(); d.heading("2.1 Kestrel Operations", 2)
    for p in paras:
        d.para(p)
    p = os.path.join(tmp, f"Kestrel Volume II draft {n}.docx"); d.save(p)
    return p


THE = "The the operations team staffs the ground station around the clock."
PASSIVE = "The process was reviewed by the board, and the tool logs each fault."
SHALL = "The spacecraft shall carry two receivers on every flight."
d2 = draft(2, THE, PASSIVE, SHALL)
d3 = draft(3, "The crew opens each shift with a short talk.", THE, PASSIVE, SHALL, "The site in in Utah stays open all year.")


def window(effort=UF.NAME):
    w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
    w.work_on(effort); w.rail_go("techedit"); app.processEvents()
    return w, w.techedit_page


def one(pg, rule, hit=None):
    return next((f for f in pg.found if f["rule"] == rule and (hit is None or f["hit"] == hit)), None)


def st(pg, rule, hit=None):
    f = one(pg, rule, hit)
    return "gone" if f is None else pg.status.get(f["key"], "To decide")


w, pg = window()
pg.add_files([d2]); app.processEvents()
check("a draft never reviewed: the line says so", pg.sum.text() == "Not reviewed yet.", pg.sum.text())
pg.run()
pg.mark("Accepted", [one(pg, "doubled")]); pg.mark("Skipped", [one(pg, "passive")])
n_left = sum(1 for f in pg.found if f["key"] not in pg.status and f["level"] != XR.OK)
w.close(); app.processEvents()

w, pg = window()
pg.add_files([d2]); app.processEvents()
check("opened again: where the draft stands, before Review", pg.found == [] and f"{n_left} to decide, 1 accepted, 1 skipped" in pg.sum.text()
      and "Press Review to go on" in pg.sum.text(), pg.sum.text())
pg.run()
check("the accepted one is still Accepted after the app closed", st(pg, "doubled") == "Accepted" and pg.b_copy.isEnabled(), st(pg, "doubled"))
check("the skipped one stays out", st(pg, "passive") == "gone")
check("... and is counted", "1 skipped before" in pg.sum.text(), pg.sum.text())

pg.add_files([d3]); app.processEvents()
pg.found = []; pg.fill()
check("a new draft says what the last one had", "Not reviewed yet." in pg.sum.text() and "draft 2" in pg.sum.text(), pg.sum.text())
pg.run(d3)
check("a new draft, a paragraph added above: the skip holds", st(pg, "passive") == "gone")
check("... and the accepted one, not yet in an edited copy, stays Accepted", st(pg, "doubled", "The the") == "Accepted")
check("... the new words are To decide", st(pg, "doubled", "in in") == "To decide")
check("... and the line says how many are new (in in, and the capital in the new sentence)", "2 new since Kestrel Volume II draft 2.docx" in pg.sum.text(), pg.sum.text())
rec = WR.Record(w.ws)
e2, e3 = rec.job("techedit", WR.where(w.ws, d2)), rec.job("techedit", WR.where(w.ws, d3))
check("the record: each draft on its own, with who and when", e2["lines"]["spelling"]["left"] == 0 and e2["lines"]["spelling"]["done"]
      and e3["lines"]["spelling"]["left"] == 1 and e3["by"] and e3["at"], (e2, e3))
pg.mark("Skipped", [one(pg, "doubled", "in in")])
check("... follows each decision", WR.Record(w.ws).job("techedit", WR.where(w.ws, d3))["lines"]["spelling"]["left"] == 0)

pg.run(d2)
out = pg.make_copy(os.path.join(tmp, "edited.docx"))
pg.run(d2)
check("after the edited copy is made the same draft still shows it Accepted", out and st(pg, "doubled") == "Accepted")
pg.run(d3)
check("a new draft that still has it: To decide again", st(pg, "doubled", "The the") == "To decide")
pg.t.selectRow(next(r for r in range(pg.t.rowCount()) if pg.t.item(r, 2).text() == "The the")); app.processEvents()
check("... and it says why", "Accepted on Kestrel Volume II draft 2.docx" in pg.detail.toPlainText(), pg.detail.toPlainText())

# a skip kept the old way, by its place
d4 = draft(4, SHALL, THE)
f4 = next(f for f in pg.run(d4) if f["rule"] == "shall")
s = pg.sheet(); s["skips"] = [f4["key"], "passive|99|0|was kept"]; pg.save_sheet(s)
pg.run(d4)
check("an older skip is honoured at its place and kept by its words", st(pg, "shall") == "gone" and pg.sheet()["skips"] == ["passive|99|0|was kept"],
      pg.sheet()["skips"])
d5 = draft(5, "A line above.", SHALL, THE)
pg.run(d5)
check("... so the next draft keeps it", st(pg, "shall") == "gone")

# cross-references: an accepted target is kept, and looked for again in the next draft
x3 = os.path.join(tmp, "Kestrel Volume III draft 3.docx")
XF.make(x3)
pg.run(x3)
br = next(f for f in pg.found if f["rule"] == "xref_broken")
tg = XR.targets(x3, pg.standard())[0]
pg.choose_target([br], tg)
pg.run(x3)
g = next(f for f in pg.found if f["key"] == br["key"])
check("a chosen target is there after the next review", pg.status.get(br["key"]) == "Accepted" and XR.fix_of(g) is not None
      and g["xref"]["target"]["text"] == tg["text"])
a = [dict(x) for x in WR.Record(w.ws).answers(WR.where(w.ws, x3)) if x.get("target")]
a[0]["target"] = dict(a[0]["target"], text="A heading that is gone")
WR.Record(w.ws).answer(WR.where(w.ws, x3), a)
pg.run(x3)
check("... a target the draft no longer has: To decide", pg.status.get(br["key"]) is None, pg.status.get(br["key"]))

# another effort never shows this one's list or answers
pg.run(d2)
w.tools_page.files_in([d2], use="copyreview", home=("new_effort", "Kestrel review", tmp)); app.processEvents()
check("another effort: its own answers", w.techedit_page is pg and st(pg, "doubled") == "To decide" and st(pg, "passive") == "To decide",
      (st(pg, "doubled"), st(pg, "passive")))
w.work_on(UF.NAME); w.rail_go("techedit"); app.processEvents()
check("... and going back does not show the other effort's list", pg.found == [] and pg.cur is None, len(pg.found))
w.close(); app.processEvents()
print(f"QT TECH KEEP {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
