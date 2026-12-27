"""4.354.0 offscreen (RL-B, open item 275; his decision of 2026-11-25 14:21): a returned copy comes into Redlining, the app
asks Update or Replacement, every version is kept and opens, and any two are compared. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docintake as DI, docversions as DV, effort as E, workspace as W
from _redlinekit import dele, docx, ins, p, r
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import redlinecome as RCM
from skqt.mainwin import MainWindow
import redlinework as RK
import hangguard

oops = []
sys.excepthook = lambda k, v, tb: (oops.append(v), sys.__excepthook__(k, v, tb))
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
T = ["H.4 Deliverables", "Deliver the report within five (5) calendar days of month end.", "Keep all source code in the Government repository.", "Notify the Contracting Officer of any anomaly."]
WD = docx(os.path.join(CD, "Kestrel_Contract.docx"), p(T[0], style="Heading1") + "".join(p(t) for t in T[1:]))
lib = DV.Library(ws.p("documents")).load()
dW = lib.add(WD, DI.read(WD), doc_name="Contract", role="reference")[0]["id"]
lib = DV.Library(ws.p("documents")).load(); lib.set_returns(dW, ["redline"])
RET = docx(os.path.join(tmp, "Contract from B. Lin.docx"), p(T[0], style="Heading1")
           + p("Deliver the report within ", dele("five (5) calendar"), ins(r("fifteen (15) business"), "B. Lin"), " days of month end.").replace('w:author="Avery Cole"', 'w:author="B. Lin"')
           + p("Keep all the source code in the Government repository", ins(r(" and in escrow"), "B. Lin"), ".") + p(T[3]))

app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
said = []; real = w.status; w.status = lambda t, *a, **k: (said.append(t), real(t, *a, **k))[1]
w.open_effort("Kestrel"); app.processEvents()
w.go("redline"); app.processEvents()
pg = w.redline_page; pg.open_doc(dW); app.processEvents()
seen = lambda x: x.isVisibleTo(w)   # noqa: E731
at = lambda n, s: (n, T[n].index(s), T[n].index(s) + len(s))   # noqa: E731
more = lambda: [a.text() for a in pg.bar.more_menu.actions() if a.isVisible() and a.text()]   # noqa: E731
check("one way in for a copy that came back, in place of the two before it", "Bring In a Returned Copy..." in more() and not [x for x in more() if "Read a Redline" in x or "Check a Returned" in x], more())
check("with one version there is no version to pick, and nothing to compare", not seen(pg.pick_ver) and "Compare Versions" not in more())
pg.mark("Replace", [at(1, "five (5) calendar")], "ten (10) business"); pg.mark("Strike", [at(3, "Contracting ")])
n0 = len(said)
check("our own copy, back as it went, is said to be the same and is not asked about", pg.bring_in(pg.export("tracked")["path"]) is None and "same redlines as Version 1" in said[-1], said[n0:])

import redlineversions as RV
back = RV.read_back(pg.work, RET)
d = RCM.ask(w, "Contract from B. Lin.docx", "Contract", pg.work.have, RV.compare(pg.work.marks, back["marks"], pg.work.order), back)
words = [x.text() for x in d.findChildren(QLabel) if not x.isHidden()]
check("the question, and what each answer does", words[0] == "Is this an update or a replacement?" and d.b_update.text() == "Update" and d.b_replace.text() == "Replacement"
      and "Update to Version 1. It becomes Version 2." in words and "Replaces Version 1. Version 1 is kept, under Replaced." in words, words)
check("... with what it holds, and the edit made with no redline", "1 new, 1 changed, 1 no longer there" in words[1] and any("1 edit was made without marking it" in x for x in words), words)
check("... nothing to pick while there is one version", d.which.isHidden())
d.reject(); check("closing it keeps nothing", d.how == "" and len(RV.versions(pg.keeper(), "Contract")) == 1)

n = pg.bring_in(RET, how="update"); app.processEvents()
t = pg.pane.table
rows = [[t.item(r, c).text() for c in range(4)] for r in range(t.rowCount())]
check("the compare with the version before shows first", n == 2 and seen(pg.pane) and not seen(pg.desk) and [x[0] for x in rows] == ["New", "Changed", "No longer there"], rows)
check("... his wording and the colleague's side by side", rows[1][2:] == ["Replaced: five (5) calendar to ten (10) business", "Replaced: five (5) calendar to fifteen (15) business"], rows[1])
check("no export or undo beside a compare", not seen(pg.b_export) and not seen(pg.b_undo))
t.cellActivated.emit(1, 0); app.processEvents()
check("a row opens the page on that redline", seen(pg.desk) and not seen(pg.pane) and pg.list.current() == next(m["id"] for m in pg.work.marks if "fifteen" in m["new"]))
check("the copy that came in is the one on the page", pg.work.version == 2 and "fifteen (15) business" in pg.page_view.document().toPlainText())
check("the line says which it is, and what was not taken in", "Version 2, Update to Version 1" in pg.say.text() and "1 thing" in pg.say.text(), pg.say.text())
f = pg.show_came()
check("... one click away", [f.table.item(0, c).text() for c in (0, 2, 3)] == ["Edited without a redline", T[2], "Keep all the source code in the Government repository."])
check("the versions, newest first", [pg.pick_ver.itemText(i) for i in range(pg.pick_ver.count())] == ["Version 2 (current)", "Version 1"] and seen(pg.pick_ver))

pg.open_doc(dW, version=1); app.processEvents()
check("Version 1 opens as it was, to look at only", pg.work.version == 1 and "ten (10) business" in pg.page_view.document().toPlainText() and not seen(pg.b_export)
      and pg.mark("Strike", [at(2, "all ")]) == [] and "kept as it was" in said[-1] and "to look at only" in pg.say.text(), (said[-1], pg.say.text()))
mid = pg.work.marks[0]["id"]; pg.take_off(mid)
check("... nothing can be taken off it", any(m["id"] == mid for m in pg.work.marks))

back = RV.read_back(RK.Work(pg.keeper(), "Contract", pg.work.base, pg.work.folder, version=2), WDX := docx(os.path.join(tmp, "Third.docx"), p(T[0], style="Heading1") + p(T[1])
                    + p("Keep all source code in the Government repository", ins(r(" and with us"), "B. Lin"), ".") + p(T[3])))
d = RCM.ask(w, "Third.docx", "Contract", pg.work.have, [], back)
check("with two versions he can say which one it replaces", not d.which.isHidden() and [d.which.itemText(i) for i in range(2)] == ["Version 2 (current)", "Version 1"])
d.which.setCurrentIndex(1); d.b_replace.click()
check("... and the line follows", (d.how, d.of) == ("replacement", 1) and "Replaces Version 1." in d.l_replace.text())
n = pg.bring_in(WDX, how="replacement", of=2); pg._mode(); app.processEvents()
check("the replaced version is listed apart, and opens", n == 3 and [pg.pick_ver.itemText(i) for i in range(pg.pick_ver.count()) if pg.pick_ver.itemText(i)] == ["Version 3 (current)", "Version 1", "Replaced: Version 2"]
      and pg.open_doc(dW, version=2) and "fifteen" in pg.page_view.document().toPlainText())
r12 = pg.compare(1, 2)
check("any two versions compare", (pg.pane.a.currentData(), pg.pane.b.currentData()) == (1, 2) and len(r12) == 3)
pg.pane.b.setCurrentIndex(pg.pane.b.findData(3)); pg.pane.b.activated.emit(0); app.processEvents()
check("... picked at the top", [t.item(r, 0).text() for r in range(t.rowCount())] == ["New", "No longer there", "No longer there"])
pg.pane.b_page.click(); pg.open_doc(dW); app.processEvents()
pg.mark("Strike", [at(1, "calendar ")]); res = pg.export("plain")
check("the page goes on from the current version", len(pg.work.marks) == 2 and res["made"] == 2 and not res["differences"], res)
n0 = len(said); pg.bring_in(WD)
check("a copy with nothing in it is refused, in words", "no tracked changes or comments" in said[-1], said[n0:])
w.close()
check("nothing went wrong unseen", not oops, oops)
print(f"REDLINEVERSIONS4354 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
