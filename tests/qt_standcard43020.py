"""4.302.0 (BD-C): the board on the Overview, offscreen: By Job and By Document, rows that open, one orange button that goes to where the
person stopped and opens its tool on that draft, the menu's tips and the tool's line in step with it, pages over the limit.
Fictional content."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import docversions as DV, docxw, donelist as DL, effort as E, effortdata as ED, standboard as SB, toollists as TL, workrecord as WR, workspace as W

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def docx(name, text):
    d = docxw.Doc(); d.heading("1 Kestrel", 1); d.para(text); p = os.path.join(tmp, name); d.save(p); return p


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib = DV.Library(ws.p("documents")); files, ids = {}, {}
c, _ = lib.add(docx("Section L.docx", "The Offeror shall describe its approach."), [{"x": "The Offeror shall describe its approach."}], role="matrix")
for n, v in (("I", "Volume I technical & cost"), ("II", "Volume II Management")):
    files[n] = docx(f"Kestrel {v} Draft 1.docx", f"The KTV flies {n}.")
    d, _ = lib.add(files[n], [{"x": f"The KTV flies {n}."}], role="reference", category="ours", draft=True)
    d["draft"], d["volume"] = True, v; ids[n] = d["id"]
lib.save(); TL.add(ws, "shred", [c["id"]])

from skqt import mainwin as MW, modes, standcard as SC
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.go("overview"); app.processEvents()
S = w.overview_page.stand
orange = lambda: [k for k, r in S.rows.items() if r.btn.property("kind") == "primary"]
jobs = [r["key"] for r in w.board["jobs"]]
check("By Job first: every job, closed", S.view == "jobs" and list(S.rows) == jobs and S.tabs["jobs"].isChecked(), list(S.rows))
check("one orange button", len(orange()) == 1, orange())
check("a row says its state in words, not by color alone", all(r.r["state"] in r.state.text() for r in S.rows.values()))
w.go("library"); app.processEvents()
n_, of_ = w.finish_line.s["done"], w.finish_line.s["of"]
w.go("overview"); app.processEvents()
check("the counts agree with the tool's line", S.rows["documents"].r["says"].startswith(f"{n_} of {of_} done"), (n_, of_, S.rows["documents"].r["says"]))

check("every row has its percentage, and its bar is the same (4.325.0)", all(r.pct.text() == f"{r.bar.value()}%" and r.pct.isVisibleTo(w) for r in S.rows.values()),
      [(k, r.pct.text(), r.bar.value()) for k, r in S.rows.items()])
check("... the state and the percentage never touch", all(r.state.fontMetrics().horizontalAdvance(st) + r.pct.fontMetrics().horizontalAdvance("99%") + 8 <= SC.WIDE
      for r in S.rows.values() for st in DL.STATES))

# opening a row, by mouse and by keyboard
S.rows["techedit"].name.setFocus(); QTest.mouseClick(S.rows["techedit"].name, Qt.LeftButton); app.processEvents()
k1, k2 = f"techedit|{ids['I']}", f"techedit|{ids['II']}"
check("a click on the name opens its drafts", [k for k in S.rows if k.startswith("techedit|")] == [k1, k2], list(S.rows))
check("... a draft's name as written, a job's as a title", S.rows[k1].name.text().startswith("Volume I technical & cost") and "Technical Edit" in S.rows["techedit"].name.text(), S.rows[k1].name.text())
check("... the keyboard stays on the name", S.rows["techedit"].name.hasFocus())
QTest.keyClick(S.rows["techedit"].name, Qt.Key_Space); app.processEvents()
check("Space closes it", k1 not in S.rows)
S.toggle("techedit"); app.processEvents(); app.processEvents()
check("no row is squeezed", all(r.height() >= SC.HIGH and r.geometry().bottom() <= S.box.height() for r in S.rows.values()))

# a row's button: the tool on that draft
S.rows[k2].btn.click(); app.processEvents()
pg = w.techedit_page
check("a draft's button opens its tool on it", w.stack.currentWidget() is pg and os.path.normcase(str(pg.draft.currentData())) == os.path.normcase(S.rows[k2].r["go"]["path"] if k2 in S.rows else files["II"]),
      pg.draft.currentData())
check("... and the line there is that draft's", w.finish_line.s and w.finish_line.s["job"] == "techedit", w.finish_line.text())

# work there: a tick; the board remembers
eye = next(x[0] for x in DL.lines("techedit") if x[2])
w.finish_line.tick(eye, True); app.processEvents()
stop = SB.stopped(w.ws, w.finish_line.me() or __import__("sincelast").me())
check("a tick is work: where the person stopped is kept", stop and stop["job"] == "techedit" and stop.get("doc") == ids["II"], stop)
check("the board in hand is in step with the line at once", SB.every(w.board)[k2]["state"] == DL.IN_PROGRESS, SB.every(w.board)[k2])
w.go("overview"); app.processEvents()
check("the orange button is that draft's, and says so", S.next == k2 and orange() == [k2] and S.rows[k2].says.text().startswith("You stopped here today"), (S.next, orange(), S.rows[k2].says.text()))
S.toggle("techedit")
check("its job closed: the job's button is the orange one and goes there", orange() == ["techedit"] and S.rows["techedit"].btn.text() == "Continue", orange())
pg.draft.setCurrentIndex(0)
S.rows["techedit"].btn.click(); app.processEvents()
check("... to that draft", w.stack.currentWidget() is pg and SC.go_to is not None and WR.where(w.ws, str(pg.draft.currentData()))["doc"] == ids["II"], pg.draft.currentData())
check("looking is not work: opening a tool moves nothing", (w.go("matrix"), app.processEvents(), w.finish_line.flush(), SB.stopped(w.ws, w.finish_line.me() or __import__("sincelast").me())["job"])[-1] == "techedit")

# by document
w.go("overview"); S.tabs["docs"].click(); app.processEvents()
check("By Document: the drafts, the customer's document, the whole effort", list(S.rows) == [ids["I"], ids["II"], f"shred|{c['id']}", SB.WHOLE], list(S.rows))
check("... the same orange button, on that draft", orange() == [ids["II"]], orange())
S.toggle(ids["II"])
check("... opened: on the job itself, and only there", orange() == [k2] and not S.rows["%s" % ids["II"]].btn.property("kind"), orange())
check("the view is kept for the next time", modes.settings().get(SC.VIEW_KEY) == "docs" and SC.StandCard(w).view == "docs")
S.rows[f"shred|{c['id']}"].btn.click(); app.processEvents()
check("a customer's document opens Shred", w.stack.currentWidget() is w.assign_page)

# 4.325.0: one tick, on Shred's check box or in the line's list
import donefacts as DF
f_, rid = "Section L.docx", f"shred|{c['id']}"
w.assign_page.file = f_; w.assign_page.mark_reviewed(True); w.go("overview"); app.processEvents()
check("a document marked shredded on Shred is complete on the board", SB.every(w.board)[rid]["state"] == DL.COMPLETE and S.rows[rid].pct.text() == "100%", SB.every(w.board)[rid])
w.go("assign"); app.processEvents()
w.finish_line.tick("read", False, c["id"], c["versions"][-1]["id"]); app.processEvents()
check("... and unticked in the list, Shred's mark is off too", f_ not in w.assign_page.reviewed(), w.assign_page.reviewed())
# 4.329.0: Shred cannot be told, or the record cannot be written
real, said = DF.mark_shredded, []
w.go("assign"); app.processEvents()
DF.mark_shredded = lambda *a: (_ for _ in ()).throw(OSError("held"))
check("the tick is kept when Shred's own mark cannot be written, and the line goes on", w.finish_line.tick("read", True, c["id"], c["versions"][-1]["id"]) is True
      and next(x for x in w.finish_line.s["lines"] if x["line"] == "read")["done"], w.finish_line.s)
DF.mark_shredded = real; w.finish_line.tick("read", False, c["id"], c["versions"][-1]["id"])
save, status, w.status = W.write_json, w.status, lambda t, *a, **k: said.append(t)
W.write_json = lambda p, d: (_ for _ in ()).throw(OSError("held")) if p.endswith(WR.FILE) else save(p, d)
w.assign_page.file = f_; w.assign_page.mark_reviewed(True)
W.write_json, w.status = save, status
check("marked on Shred while the record cannot be written: it says so", any("was not kept" in t for t in said), said)
w.assign_page.mark_reviewed(False)
w.go("overview"); app.processEvents()
check("... and the board says so", SB.every(w.board)[rid]["state"] != DL.COMPLETE, SB.every(w.board)[rid])

# formatting: Audit on the draft, listed for it
w.go("overview"); S.go(SB.every(w.board)[f"formatting|{ids['I']}"]); app.processEvents()
check("Formatting opens Audit with the draft in its list", w.stack.currentWidget() is w.audit_page
      and WR.where(w.ws, w.audit_page.shown_path())["doc"] == ids["I"] and w.finish_line.s["job"] == "formatting", w.audit_page.shown_path())

# acronyms on a draft; a draft whose file is gone
w.go("overview"); check("Acronyms opens for a draft with no error", S.go(SB.every(w.board)[f"acronyms|{ids['I']}"]) is not False and w.stack.currentWidget() is w.acronym_page)
gone = dict(SB.every(w.board)[k1]); gone["go"] = dict(gone["go"], path=os.path.join(tmp, "gone.docx"))
check("a draft whose file is gone: the tool still opens", SC.go_to(w, gone) is not False and w.stack.currentWidget() is pg)

# pages against the limit (PL-4)
rows = w.board["drafts"]
os.makedirs(ED.folder(path), exist_ok=True)
with open(os.path.join(ED.folder(path), "page_count_word.json"), "w", encoding="utf-8") as fh:
    json.dump({"format": 1, "counts": [{"document": os.path.basename(SB.every(w.board)[k1]["go"]["path"]), "volume": "Volume I", "pages": 33, "limit": 30, "limit_by": "name",
                                       "at": "2026-12-22 10:00"}]}, fh)
w.go("overview"); S.by("docs"); app.processEvents()
r = S.rows[ids["I"]]
check("a draft over its limit says so on its row", "33" in r.pages.text() and "30" in r.pages.text() and r.r["over"] and r.pages.isVisibleTo(w), r.pages.text())
check("... short, so the draft's name still shows; the rest of it is the hover", r.pages.text() == "33 of 30 pages" and "3 over" in r.pages.toolTip()
      and r.name.width() > 200, (r.pages.text(), r.pages.toolTip(), r.name.width()))
r.name.setFixedWidth(90); app.processEvents()
check("... a name too long for its row ends with an ellipsis", r.name.text().endswith("\u2026") and "Volume I technical & cost" in r.name.toolTip(), (r.name.text(), r.name.toolTip()))
check("... one with no count says nothing", not S.rows[ids["II"]].pages.isVisibleTo(w))

# the menu
tip = w.step_btns["techedit"].toolTip() if "techedit" in w.step_btns else ""
check("the menu's tip says the same as the board", SB.of_entry(w.board, "techedit") in tip and SB.of_entry(w.board, "techedit"), tip)
check("... and no words beside the name", not any(b.badge.isVisibleTo(w) for b in w.step_btns.values()))

# nothing open
S.by("jobs"); w.close_effort() if hasattr(w, "close_effort") else None
n = sum(checks)
print(f"QT STANDCARD 43020 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
