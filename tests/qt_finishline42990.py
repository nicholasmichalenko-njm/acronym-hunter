"""4.299.0 (BD-B): the line at the top of each tool and its list, offscreen: every page of a job shows that job's line and
the others none; the list opens under it; a by-eye tick is kept with the name; Audit writes Formatting's lines for its
draft; a new draft is not yet audited; the proposal manager leaves a line out and puts it back; nothing shows with no
effort open. Fictional content."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QCheckBox, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
import docxw, donelist as DL, roleaccess as RA, unfiled as UF, workrecord as WR
from skqt import finishline as FN, mainwin as MW


def draft(n, *paras):
    d = docxw.Doc(); d.heading("2.1 Kestrel Operations", 2)
    for p in paras:
        d.para(p)
    p = os.path.join(tmp, f"Kestrel Volume II draft {n}.docx"); d.save(p); return p


w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1280, 800); w.show(); app.processEvents()
L = w.finish_line
w.go("library"); app.processEvents()
check("no effort open: no line", w.ws is not None or not L.isVisible(), L.text())
w.work_on(UF.NAME); app.processEvents()
for step, job in FN.JOB_OF.items():
    w.go(step); app.processEvents()
    here = w.stack.currentWidget() is not None
    if job in DL.BY_DRAFT:
        check(f"{step}: no draft picked, no line", not L.isVisible() or L.s["job"] == job, L.text())
    else:
        check(f"{step}: the line of {job}", L.isVisible() and L.s and L.s["job"] == job and L.text().startswith(L.s["says"]), (step, L.text(), L.isVisible()))
w.go("home"); app.processEvents()
check("the Overview has no line of its own", not L.isVisible(), L.text())

w.go("library"); app.processEvents()
t0 = time.perf_counter(); L.refresh(); dt = time.perf_counter() - t0
check("reading a line is quick", dt < 0.5, dt)
pn = L.open(); app.processEvents()
check("the list opens, one row a line", pn.isVisible() and set(pn.rows) == {"typed", "changes", "sent"}, pn.rows.keys())
m, _r = pn.rows["sent"]
check("the by-eye line is a tick box; the others are marks", isinstance(m, QCheckBox) and not isinstance(pn.rows["typed"][0], QCheckBox))
m.setFocus(); m.click(); app.processEvents()
check("the keyboard stays on the line just ticked", pn.rows["sent"][0].hasFocus() and pn.rows["sent"][0] is not m)
row = next(x for x in L.s["lines"] if x["line"] == "sent")
check("ticked, and kept in the record", row["done"] and WR.Record(w.ws).job("documents", DL.EFFORT) is not None, row)
check("the open list shows it", pn.rows["sent"][0].isChecked() and pn.rows["sent"][1].text(), pn.rows["sent"][1].text())
pn.rows["sent"][0].setChecked(False); app.processEvents()
check("unticked again", not next(x for x in L.s["lines"] if x["line"] == "sent")["done"])
pn.close()

# the proposal manager
check("this person may leave a line out", L.may_leave_out() == (w.profile()[0] in (RA.PM, RA.ADMIN)))
of = L.s["of"]
L.may_leave_out = lambda: True
L.leave_out("changes"); check("left out: one fewer to do", L.s["of"] == of - 1, L.s)
L.leave_out("changes", False); check("put back", L.s["of"] == of, L.s)
L.may_leave_out = lambda: False
check("an author cannot", L.leave_out("changes") is False and L.s["of"] == of)
del L.may_leave_out

# Audit writes Formatting's lines
w.go("audit"); app.processEvents()
a = w.audit_page
d1 = draft(1, "The crew staffs the ground station.")
a.add_files([d1]); L.refresh()
check("a draft listed: Formatting is Not started", L.isVisible() and L.s["job"] == "formatting" and L.s["state"] == DL.NOT_STARTED, (L.text(), a.shown_path()))
a.run(wait=True); L.refresh()
got = {x["line"]: x for x in L.s["lines"]}
check("audited: the lines Audit reads are known", L.s["state"] != DL.NOT_STARTED and WR.Record(w.ws).job("formatting", WR.where(w.ws, d1)), L.s)
check("no customer rule: that line is not counted", not got["customer"]["counts"] and got["customer"]["detail"] == "No customer rule", got["customer"])
d2 = draft(2, "The crew staffs the ground station.", "It never closes.")
a.files.clear(); a.results.clear(); a.fill(); a.add_files([d2]); L.refresh()
check("the next draft is not finished because the last one was", L.s["state"] != DL.COMPLETE and L.s["done"] < L.s["of"], L.s)

w.go("techedit"); app.processEvents()
w.techedit_page.add_files([d1]); app.processEvents(); L.refresh()
check("Copy Review: the technical edit of the picked draft", L.isVisible() and L.s["job"] == "techedit", L.text())
w.techedit_page.run(); app.processEvents(); L.refresh()
check("reviewed: started", L.s["state"] != DL.NOT_STARTED, L.s)
pn = L.open(); app.processEvents()
if len(sys.argv) > 1:
    w.grab().save(os.path.join(sys.argv[1], "line.png")); pn.grab().save(os.path.join(sys.argv[1], "list.png"))
check("ten lines, four by eye", len(pn.rows) == 10 and sum(isinstance(m, QCheckBox) for m, _ in pn.rows.values()) == 4, len(pn.rows))
check("the line asks for no more room than the page (Audit's own width is what it was)", w.minimumSizeHint().width() <= 1280, w.minimumSizeHint().width())
pn.close()

# the pages that write a line of their own
w.go("acronyms"); app.processEvents()
L.decided(2, 5); L.flush(); L.refresh()
got = next(x for x in L.s["lines"] if x["line"] == "decided")
check("Decide's count reaches the acronym line", not got["done"] and "2" in got["detail"], got)
L.decided(0, 5); L.flush(); L.refresh()
check("... and every find decided is done", next(x for x in L.s["lines"] if x["line"] == "decided")["done"], L.s["lines"])
L.decided(0, 0); check("an empty scan decides nothing", L._due is None)
w.go("library"); L.decided(1, 5); check("off the acronym pages nothing is written", L._due is None)
long = draft(3, "The crew staffs the ground station."); far = os.path.join(tmp, "Kestrel " + "Technical Volume " * 9 + ".docx"); os.replace(long, far)
w.go("techedit"); w.techedit_page.add_files([far]); w.techedit_page.draft.setCurrentIndex(w.techedit_page.draft.findData(far)); L.refresh()
check("a long name is cut, not the page pushed wide", L.sizeHint().width() < 640 and "…" in L.text() and "…" not in L.toolTip(), L.text())
w.close(); app.processEvents()
print(f"{sum(checks)}/{len(checks)}"); sys.exit(0 if all(checks) else 1)
